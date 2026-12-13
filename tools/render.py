#!/usr/bin/env python3
"""Monta o react inteiro a partir do react.json: layout, sua voz comentando, pausas, efeitos, legenda, sons,
capa no 1º quadro, loop no fim e um vídeo pra cada plataforma no volume dela.

Uso: python tools/render.py projetos/meu-react
     TELA=horizontal python tools/render.py projetos/meu-react     (vídeo deitado 16:9 + thumb 1280x720)

Saída em projetos/meu-react/render/: video_<plataforma>.mp4, capa.png (deitado: capa_horizontal.png e thumb.jpg)
e eventos.json (o medir.py lê).
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import efeitos as fx  # noqa: E402
import legenda as lg  # noqa: E402
import plataformas  # noqa: E402
import sons  # noqa: E402
from comum import FORMATOS, FPS, SR, audio, caminho, carregar_env, duracao, projeto, quadros, tamanho, um_quadro  # noqa: E402

T_CAPA = 1.6          # a capa (texto grande) fica até aqui
T_TROCA = 0.25        # tempo da animação do tamanho das telas
T_LOOP = 0.35         # fim emenda no começo


# ------------------------------------------------------------------ layout
class Layout:
    """Onde fica cada coisa. m = 0 (vídeo original rodando) ... 1 (você falando, sua tela cresce)."""

    def __init__(self, tela, cfg=None):
        cfg = cfg or {}
        f = FORMATOS[tela]
        self.tela, self.W, self.H = tela, f["W"], f["H"]
        self.seguro = f["seguro"]
        if tela == "vertical":
            self.d0, self.d1 = 760, 1060                       # divisão (y): você em cima ~40% / ~55%
            self.max_eu = (self.W, self.d1)
            self.max_pr = (self.W, self.H - self.d0)
            self.leg_y = 1420
            self.leg_larg = 820
            self.leg_x = 490                                   # um pouco à esquerda (botões do app à direita)
            self.caixa_larg = int(self.W * 0.92)
        else:
            # deitado: original na tela toda; você pequeno num canto, do lado pra onde seu olhar aponta
            # (olhando pra esquerda -> canto direito, olhando pro vídeo). "canto" no react.json manda mais.
            canto = cfg.get("canto")
            if not canto:
                lado = "direita" if cfg.get("olhar", "esquerda") == "esquerda" else "esquerda"
                canto = f"{cfg.get('altura_canto', 'baixo')}-{lado}"
            self.canto = canto
            self.pip0, self.pip1 = (300, 400), (390, 520)       # seu tamanho: original rodando / você falando
            self.max_eu = self.pip1
            self.max_pr = (self.W, self.H)
            self.leg_y = 960
            self.leg_larg = 1300
            self.leg_x = self.W // 2
            self.caixa_larg = 1100
            # tarja de telejornal embaixo, de ponta a ponta (você fica logo acima dela)
            self.tarja_h = 96 + (40 if cfg.get("tarja_contexto", True) else 0)
            self.tarja_top = self.H - 40 - self.tarja_h

    def div(self, m):
        return int(round(self.d0 + (self.d1 - self.d0) * fx.suave(m)))

    def pip(self, m):
        """Deitado: retângulo (x0, y0, x1, y1) da sua tela no canto."""
        k = fx.suave(m)
        w = int(self.pip0[0] + (self.pip1[0] - self.pip0[0]) * k)
        h = int(self.pip0[1] + (self.pip1[1] - self.pip0[1]) * k)
        mx, my = 40, 36
        x0 = self.W - mx - w if "direita" in self.canto else mx
        y0 = self.tarja_top - 18 - h if "baixo" in self.canto else my
        return (x0, y0, x0 + w, y0 + h)

    def areas(self, m):
        """(x0, y0, x1, y1) da sua tela e do original."""
        if self.tela == "vertical":
            d = self.div(m)
            return (0, 0, self.W, d), (0, d, self.W, self.H)
        return self.pip(m), (0, 0, self.W, self.H)

    def centro_caixa(self, m, alt):
        if self.tela == "vertical":
            return self.W // 2, self.div(m)
        return self.W // 2, self.tarja_top + alt // 2


# ------------------------------------------------------------------ roteiro -> blocos
def compila(cfg, raiz):
    principal = caminho(raiz, cfg["principal"])
    eu = caminho(raiz, cfg["eu"]) if cfg.get("eu") else None
    blocos, t = [], 0.0
    ult_fim = None
    rot = cfg["roteiro"]
    for i, it in enumerate(rot):
        if "clipe" in it:
            a, b = it["clipe"]
            if b <= a:
                sys.exit(f"roteiro[{i}]: clipe com fim antes do começo")
            blocos.append({"tipo": "clipe", "t0": t, "dur": b - a, "de": a, "ate": b, "item": it})
            t += b - a
            ult_fim = b
        elif "eu" in it or "texto" in it:
            if "eu" in it:
                a, b = it["eu"]
                fonte_audio, dur = eu, b - a
                if not eu:
                    sys.exit('Falta "eu" (sua gravação) no react.json')
            else:
                arq = os.path.join(raiz, "voz", f"fala_{i:02d}.wav")
                if not os.path.exists(arq):
                    sys.exit(f"roteiro[{i}] é fala gerada (sem \"eu\"): rode antes python tools/voz.py {raiz}")
                a, b, fonte_audio, dur = 0.0, None, arq, duracao(arq)
            cong = it.get("congela_em")
            if cong is None:
                if ult_fim is not None:
                    cong = max(ult_fim - 0.05, 0)
                else:
                    prox = next((x["clipe"][0] for x in rot[i + 1:] if "clipe" in x), 0.0)
                    cong = prox
            blocos.append({"tipo": "eu", "t0": t, "dur": dur, "de": a, "ate": b, "audio": fonte_audio,
                           "congela": cong, "item": it})
            t += dur
        else:
            sys.exit(f"roteiro[{i}] precisa de \"clipe\": [ini, fim] ou \"eu\": [ini, fim] (ou \"texto\" com voz gerada)")
    return blocos, t, principal, eu


def modo(blocos, t):
    """m(t) com a troca animada (T_TROCA) centrada em cada corte."""
    for b in blocos:
        if b["t0"] <= t < b["t0"] + b["dur"]:
            alvo = 1.0 if b["tipo"] == "eu" else 0.0
            ant = next((x for x in reversed(blocos) if x["t0"] < b["t0"]), None)
            if ant is None:
                return alvo
            vem = 1.0 if ant["tipo"] == "eu" else 0.0
            k = (t - b["t0"]) / T_TROCA
            return vem + (alvo - vem) * fx.suave(k) if k < 1 else alvo
    return 0.0


# ------------------------------------------------------------------ mapear ponto do original na tela
def mapa_ponto(px, py, w0, h0, Wd, Hd, cx, cy):
    """Ponto (fração do vídeo original) -> pixel no quadro decodificado (Wd x Hd, cobrindo e cortado em cx, cy)."""
    s = max(Wd / w0, Hd / h0)
    sw, sh = w0 * s, h0 * s
    ox = min(max(sw * cx - Wd / 2, 0), sw - Wd)
    oy = min(max(sh * cy - Hd / 2, 0), sh - Hd)
    return px * sw - ox, py * sh - oy


def esconde(arr, caixas_px):
    if not caixas_px:
        return arr
    img = Image.fromarray(arr)
    for (x0, y0, x1, y1) in caixas_px:
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(img.width, int(x1)), min(img.height, int(y1))
        if x1 - x0 > 4 and y1 - y0 > 4:
            reg = img.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(18))
            img.paste(reg, (x0, y0))
    return np.asarray(img)


def recorta(arr, w, h, ancora_y=0.5):
    H, W = arr.shape[:2]
    x0 = (W - w) // 2
    y0 = int((H - h) * ancora_y)
    return arr[y0:y0 + h, x0:x0 + w], x0, y0


# ------------------------------------------------------------------ principal
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pasta")
    ap.add_argument("--so-video", action="store_true", help="não refaz o áudio")
    a = ap.parse_args()
    cfg, raiz = projeto(a.pasta)
    carregar_env(raiz)
    tela = cfg["tela"]
    L = Layout(tela, cfg)
    blocos, DUR, principal, eu = compila(cfg, raiz)
    DUR_TOTAL = DUR
    N = int(round(DUR_TOTAL * FPS))
    os.makedirs(os.path.join(raiz, "render"), exist_ok=True)
    enq = cfg.get("enquadra", {})
    pcx, pcy = enq.get("principal", [0.5, 0.45])
    ecx, ecy = enq.get("eu", [0.5, 0.4])
    w0, h0 = tamanho(principal)
    Wp, Hp = L.max_pr
    We, He = L.max_eu
    caixas_esc = []
    for c in cfg.get("esconder", []):
        x0, y0 = mapa_ponto(c["x"], c["y"], w0, h0, Wp, Hp, pcx, pcy)
        x1, y1 = mapa_ponto(c["x"] + c["w"], c["y"] + c["h"], w0, h0, Wp, Hp, pcx, pcy)
        caixas_esc.append((x0, y0, x1, y1))

    # ---------------- legenda (palavras com tempo no vídeo final)
    idioma = cfg.get("idioma", "pt")
    palavras = []
    for b in blocos:
        it = b["item"]
        if b["tipo"] == "clipe" and (cfg.get("principal_tem_legenda") or it.get("legenda") is False):
            continue
        if b["tipo"] == "clipe":
            x = audio(principal, b["de"], b["dur"])
        else:
            x = audio(b["audio"], b["de"], b["dur"])
        ws = None if it.get("texto") and os.environ.get("REACT_SO_TEXTO") else lg.transcreve(x, idioma)
        if not ws and it.get("texto"):
            ws = lg.estimadas(it["texto"], x)
        for p, t0, t1 in ws or []:
            palavras.append((p, b["t0"] + t0, b["t0"] + t1))
    grupos = []
    for g, ts in lg.grupos(palavras):
        grupos.append((g, ts))

    # ---------------- peças prontas
    linhas_caixa = cfg.get("caixa") or fx.quebra(cfg.get("capa", ""), 18)
    if tela == "vertical":
        def faz_caixa(marca=1.0):
            return fx.caixa_jornal(linhas_caixa, L.caixa_larg, 104, marca)
        capa_linhas = fx.quebra(cfg.get("capa", "").upper(), 14)
        caixa_capa = fx.caixa_jornal(capa_linhas, L.caixa_larg, 128, semente=3)
    else:
        # deitado: tarja de telejornal fina embaixo. Na barra: a capa no começo, depois a pergunta
        # (última linha da caixa). No letreiro passando: o resto da caixa.
        contexto = " ".join(linhas_caixa[:-1]) if cfg.get("tarja_contexto", True) else ""
        tarja = fx.Tarja(L.W, cfg.get("tarja_rotulo", "REACT"), contexto or cfg.get("titulo", ""))
        pergunta = cfg.get("tarja_texto") or linhas_caixa[-1]

        def faz_caixa(marca=1.0):
            return tarja.quadro(pergunta, t_atual[0], marca)
        caixa_capa = None
    t_atual = [0.0]
    caixa_ok = faz_caixa() if tela == "vertical" else None
    pausa_img = fx.pilula(cfg.get("rotulo_pausa", "PAUSEI"), 40)
    cartoes, carimbos, pontos = {}, {}, {}
    for k, b in enumerate(blocos):
        it = b["item"]
        if it.get("cartao"):
            c = it["cartao"]
            cartoes[k] = fx.cartao(c["titulo"], c["texto"], c.get("fonte", ""), 880 if tela == "vertical" else 900)
        if it.get("carimbo"):
            carimbos[k] = fx.carimbo(it["carimbo"], 120)
        if it.get("ponto"):
            pontos[k] = fx.pilula(it["ponto"], 40, fundo=fx.AMARELO, cor=fx.PRETO)

    # ---------------- sons (t, nome) e eventos (pro medir.py)
    sfx, eventos = [(T_CAPA, "pop")], [(0.0, "capa"), (T_CAPA, "caixa")]
    for k, b in enumerate(blocos):
        it, t0 = b["item"], b["t0"]
        if k > 0:
            sfx.append((max(t0 - 0.2, 0), "whoosh"))
            eventos.append((t0, "corte"))
        if b["tipo"] == "eu":
            if k > 0 and blocos[k - 1]["tipo"] == "clipe":
                sfx.append((t0, "scratch"))
                eventos.append((t0, "pausa"))
            for ri, _ in enumerate(it.get("risca", [])):
                sfx.append((t0 + 0.3 + 0.5 * ri, "tique"))
                eventos.append((t0 + 0.3 + 0.5 * ri, "risca"))
            if it.get("circulo"):
                sfx += [(t0 + 0.05, "boom"), (t0 + 0.35, "tique")]
                eventos.append((t0 + 0.35, "circulo"))
            if k in cartoes:
                tc = t0 + it["cartao"].get("em", 0.6)
                sfx.append((tc, "ding"))
                eventos.append((tc, "cartao"))
            if k in carimbos:
                tc = t0 + it.get("carimbo_em", max(b["dur"] - 1.6, 0.3))
                sfx += [(max(tc - 0.8, t0), "subida"), (tc, "boom")]
                eventos.append((tc, "carimbo"))
            if k in pontos:
                sfx.append((t0 + 0.15, "pop"))
                eventos.append((t0 + 0.15, "ponto"))
        for z in it.get("zoom", []):
            sfx.append((t0 + z, "whoosh"))
            eventos.append((t0 + z, "zoom"))
        for z in it.get("punch", []) if b["tipo"] == "eu" else []:
            sfx.append((t0 + z, "pop"))
            eventos.append((t0 + z, "punch"))
    for g, ts in grupos:
        eventos.append((ts[0][0], "legenda"))

    # ---------------- áudio
    if not a.so_video:
        falas, original = [], []
        for b in blocos:
            if b["tipo"] == "clipe":
                original.append((b["t0"], audio(principal, b["de"], b["dur"])))
            else:
                falas.append((b["t0"], audio(b["audio"], b["de"], b["dur"])))
        tr = cfg.get("trilha", {"semente": abs(hash(cfg.get("titulo", ""))) % 10000})
        musica = None
        if tr:
            if tr.get("arquivo"):
                musica = sons.musica_externa(caminho(raiz, tr["arquivo"]), DUR_TOTAL)
            else:
                musica = sons.trilha(DUR_TOTAL, int(tr.get("semente", 1)))
        mix, fala_mask = sons.mix(DUR_TOTAL, falas, original, sfx, musica, tr.get("volume_db", -26) if tr else -26,
                                  cfg.get("original_db", -3.0))
        pk = float(np.abs(mix).max()) or 1.0
        mix *= 0.9 / pk                       # sem estourar antes de nivelar
        n = len(mix)
        f = int(0.2 * SR)
        mix[-f:] *= np.linspace(1, 0, f)[:, None]
        os.makedirs(os.path.join(raiz, "audio"), exist_ok=True)
        bruto = os.path.join(raiz, "audio", "mix_bruto.wav")
        sons.salva_wav(bruto, mix)
        volumes = {}
        for p in plataformas.lista(cfg):
            alvo = plataformas.PLATAFORMAS[p]
            volumes[p] = sons.nivela(bruto, os.path.join(raiz, "audio", f"mix_{p}.wav"), alvo["lufs"], alvo["pico"])
        print("volume:", ", ".join(f"{p} {v:.1f} LUFS" for p, v in volumes.items()))
        _ = n

    # ---------------- fontes de imagem por bloco
    reacao = cfg.get("reacao") or ([0.0, min(4.0, duracao(eu))] if eu else None)   # imagem sem som
    loop_reacao = []
    if eu and reacao:
        loop_reacao = [q.copy() for q in quadros(eu, reacao[0], min(reacao[1] - reacao[0], 4.0), We, He, ecx, ecy)]
        loop_reacao = loop_reacao + loop_reacao[::-1]          # ping-pong: sem pulo na emenda

    def gera_blocos():
        for k, b in enumerate(blocos):
            n_q = int(round((b["t0"] + b["dur"]) * FPS)) - int(round(b["t0"] * FPS))
            if b["tipo"] == "clipe":
                gp = quadros(principal, b["de"], b["dur"] + 0.2, Wp, Hp, pcx, pcy)
                ult_p = None
                for j in range(n_q):
                    qp = next(gp, None)
                    ult_p = qp if qp is not None else ult_p
                    if loop_reacao:
                        qe = loop_reacao[(int(b["t0"] * FPS) + j) % len(loop_reacao)]
                    else:
                        qe = ultimo_eu[0]
                    yield k, j, ult_p, qe
            else:
                congelado = um_quadro(principal, b["congela"], Wp, Hp, pcx, pcy)
                if b["de"] is not None and b["ate"] is not None and b["audio"] == eu:
                    ge = quadros(eu, b["de"], b["dur"] + 0.2, We, He, ecx, ecy)
                else:
                    ge = None
                ult_e = None
                for j in range(n_q):
                    if ge is not None:
                        qe = next(ge, None)
                        ult_e = qe if qe is not None else ult_e
                    else:
                        ult_e = loop_reacao[j % len(loop_reacao)] if loop_reacao else ult_e
                    if ult_e is not None:
                        ultimo_eu[0] = ult_e
                    yield k, j, congelado, ult_e

    ultimo_eu = [None]
    if eu:
        ultimo_eu[0] = um_quadro(eu, (reacao or [0])[0], We, He, ecx, ecy)
    elif loop_reacao:
        ultimo_eu[0] = loop_reacao[0]
    else:
        sys.exit('Falta "eu" (sua gravação) no react.json')

    # ---------------- encoder
    sem_audio = os.path.join(raiz, "render", "_video_sem_audio.mp4")
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{L.W}x{L.H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), sem_audio], stdin=subprocess.PIPE)
    textos = []          # caixas de texto desenhadas (pro medir.py conferir a zona segura)
    primeiro = None
    idx_g = 0
    for qi, (k, j, qp, qe) in enumerate(gera_blocos()):
        if qi >= N:
            break
        t = qi / FPS
        b = blocos[k]
        it = b["item"]
        tl = j / FPS                              # tempo dentro do bloco
        m = modo(blocos, t)
        (ex0, ey0, ex1, ey1), (px0, py0, px1, py1) = L.areas(m)
        quadro = Image.new("RGB", (L.W, L.H), (0, 0, 0))

        # --- original
        arr = esconde(qp, caixas_esc)
        if b["tipo"] == "eu":
            arr = fx.congela_visual(arr, tl, b["dur"])
            arr = fx.flash(arr, tl)
        for z in it.get("zoom", []):
            dz = tl - z
            if 0 <= dz < 1.0:
                arr = fx.zoom(arr, 1 + 0.18 * (fx.sai_rapido(dz / 0.12) if dz < 0.75 else 1 - fx.suave((dz - 0.75) / 0.25)))
        anc_p = 0.5
        rp, ox_p, oy_p = recorta(arr, px1 - px0, py1 - py0, anc_p)
        quadro.paste(Image.fromarray(np.ascontiguousarray(rp)), (px0, py0))

        # --- você
        arr_e = qe
        for z in it.get("punch", []) if b["tipo"] == "eu" else []:
            dz = tl - z
            if 0 <= dz < 0.9:
                arr_e = fx.zoom(arr_e, 1 + 0.14 * (fx.sai_rapido(dz / 0.1) if dz < 0.65 else 1 - fx.suave((dz - 0.65) / 0.25)),
                                0.5, 0.35)
        if tela == "vertical":
            re_, _, _ = recorta(arr_e, ex1 - ex0, ey1 - ey0, 0.3)
            quadro.paste(Image.fromarray(np.ascontiguousarray(re_)), (ex0, ey0))

        # --- caixa de jornal (capa grande no começo)
        t_atual[0] = t
        if tela == "horizontal":
            peca = tarja.quadro(cfg.get("capa") or pergunta, t) if t < T_CAPA else \
                faz_caixa(min(max((t - T_CAPA - 0.05) / 0.4, 0), 1))
            esc = 1.0
        elif t < T_CAPA:
            peca = caixa_capa
            esc = 1.0
        else:
            peca = caixa_ok
            esc = fx.pop(t - T_CAPA)
            if t - T_CAPA < 0.6:
                peca = faz_caixa(min(max((t - T_CAPA - 0.15) / 0.4, 0), 1))
        ccx, ccy = L.centro_caixa(m, peca.height)
        caixa_box = fx.cola(quadro, peca, ccx, ccy, esc)
        if caixa_box:
            textos.append(("caixa", t, caixa_box))
        cb_y1 = caixa_box[3] if caixa_box else py0

        # zona livre do original (abaixo da caixa, acima da legenda)
        if tela == "vertical":
            livre_y0 = max(py0, cb_y1) + 24
            livre_y1 = L.leg_y - 80
            fundo_livre = L.seguro[3]
        else:
            livre_y0 = L.seguro[1] + 20
            livre_y1 = int(L.H * 0.72) - 90
            fundo_livre = L.tarja_top - 20

        # --- efeitos do bloco em que você fala
        mostra_leg = True
        if b["tipo"] == "eu":
            if k > 0 and blocos[k - 1]["tipo"] == "clipe" and k not in cartoes:
                bx = fx.cola(quadro, pausa_img, max(px0, L.seguro[0]) + 10 + pausa_img.width // 2, livre_y0 + pausa_img.height // 2,
                             fx.pop(tl))
                if bx:
                    textos.append(("pausa", t, bx))
            if k in pontos:
                p_img = pontos[k]
                dir_lim = min(px1, L.seguro[2])
                if tela == "horizontal" and "cima-direita" in L.canto:
                    dir_lim = ex0 - 20
                bx = fx.cola(quadro, p_img, dir_lim - 20 - p_img.width // 2,
                             livre_y0 + p_img.height // 2, fx.pop(tl - 0.15))
                if bx:
                    textos.append(("ponto", t, bx))
            def na_tela(fx_, fy_):
                x, y = mapa_ponto(fx_, fy_, w0, h0, Wp, Hp, pcx, pcy)
                z = 1 + 0.07 * fx.suave(tl / max(b["dur"], 0.1))      # mesmo zoom do congelado
                return (x - Wp / 2) * z + Wp / 2 - ox_p + px0, (y - Hp * 0.45) * z + Hp * 0.45 - oy_p + py0

            for ri, rs in enumerate(it.get("risca", [])):
                (a0, a1), (b0, b1) = rs[0], rs[1]
                ti = 0.3 + 0.5 * ri
                fx.risco(quadro, na_tela(a0, a1), na_tela(b0, b1), (tl - ti) / 0.4,
                         larg=16 if tela == "vertical" else 14, semente=ri + 5)
            if it.get("circulo"):
                x, y = na_tela(*it["circulo"])
                fx.circulo(quadro, int(x), int(y), int(it.get("raio", 0.12) * (px1 - px0)),
                           min(max((tl - 0.35) / 0.9, 0), 1), it.get("rotulo"), y_min=livre_y0)
                eventos_circ = True
                _ = eventos_circ
            if k in cartoes:
                c = cartoes[k]
                tc = it["cartao"].get("em", 0.6)
                ate = it["cartao"].get("ate", b["dur"] - 0.2)
                if tc <= tl <= ate:
                    alt_disp = fundo_livre - livre_y0 - 20
                    esc = min(1.0, alt_disp / c.height) * fx.pop(tl - tc)
                    sai = 1 - fx.suave((tl - (ate - 0.25)) / 0.25) if tl > ate - 0.25 else 1
                    bx = fx.cola(quadro, c, (px0 + min(px1, L.seguro[2])) // 2,
                                 livre_y0 + 10 + c.height * min(1.0, alt_disp / c.height) / 2, esc, sai)
                    if bx:
                        textos.append(("cartao", t, bx))
                    mostra_leg = False
            if k in carimbos:
                tc = it.get("carimbo_em", max(b["dur"] - 1.6, 0.3))
                if tl >= tc:
                    c = carimbos[k]
                    alt = max(livre_y1 - livre_y0, 120)
                    esc = min(1.0, alt / c.height) * (1 + 0.6 * (1 - fx.sai_rapido((tl - tc) / 0.18)))
                    dx, dy = fx.tremida(tl - tc, 16)
                    bx = fx.cola(quadro, c, (px0 + min(px1, L.seguro[2])) // 2 + dx, (livre_y0 + livre_y1) // 2 + dy, esc)
                    if bx and tl - tc > 0.2:
                        textos.append(("carimbo", t, bx))
            if it.get("circulo") or (k > 0 and blocos[k - 1]["tipo"] == "clipe"):
                dx, dy = fx.tremida(tl, 8, 0.25, k)
                if dx or dy:
                    quadro = Image.fromarray(np.roll(np.asarray(quadro), (dy, dx), axis=(0, 1)))

        # --- deitado: você por cima de tudo, no canto
        if tela == "horizontal":
            fr = fx.moldura(arr_e, ex1 - ex0, ey1 - ey0)
            fx.cola(quadro, fr, (ex0 + ex1) // 2, (ey0 + ey1) // 2)

        # --- legenda
        if mostra_leg and t >= T_CAPA * 0.6:
            while idx_g < len(grupos) and grupos[idx_g][1][-1][1] < t - 0.05 and \
                    (idx_g + 1 < len(grupos) and grupos[idx_g + 1][1][0][0] <= t):
                idx_g += 1
            if idx_g < len(grupos):
                g, ts = grupos[idx_g]
                if ts[0][0] - 0.05 <= t <= ts[-1][1] + 0.25:
                    atual = max([i for i, (a0, _) in enumerate(ts) if a0 <= t] or [0])
                    if tela == "vertical":
                        lx, ly, larg = L.leg_x, L.leg_y + int(60 * fx.suave(m)), L.leg_larg
                    else:                      # deitado: embaixo, fora do seu canto
                        a0, a1 = L.seguro[0], L.seguro[2]
                        if "baixo" in L.canto:
                            if "direita" in L.canto:
                                a1 = min(a1, ex0 - 30)
                            else:
                                a0 = max(a0, ex1 + 30)
                        # original com legenda gravada: a sua sobe pra não brigar com a dele
                        ly = int(L.H * 0.72)              # acima da tarja e da legenda gravada do original
                        lx, larg = (a0 + a1) // 2, min(a1 - a0 - 40, 1200)
                    img = fx.legenda(g, atual, larg, 86 if tela == "vertical" else 74, t - ts[atual][0])
                    bx = fx.cola(quadro, img, lx, ly)
                    if bx:
                        textos.append(("legenda", t, bx))

        # --- loop: o fim emenda no 1º quadro
        if primeiro is None:
            primeiro = quadro.copy()
        if t > DUR_TOTAL - T_LOOP:
            k_ = fx.suave((t - (DUR_TOTAL - T_LOOP)) / T_LOOP)
            quadro = Image.blend(quadro, primeiro, k_)
        enc.stdin.write(quadro.tobytes())
    enc.stdin.close()
    enc.wait()

    # ---------------- capa e thumb
    salvas = [plataformas.limpa_imagem(c) for c in plataformas.salva_capa(primeiro, raiz, tela)]
    # ---------------- junta áudio de cada plataforma
    saidas = []
    for p in plataformas.lista(cfg):
        out = plataformas.arquivo_video(raiz, p, tela)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", sem_audio, "-i",
                        os.path.join(raiz, "audio", f"mix_{p}.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-af", "apad", "-t", f"{DUR_TOTAL:.3f}",
                        "-movflags", "+faststart"] + plataformas.LIMPA_FFMPEG + [out], check=True)
        saidas.append(out)
    os.remove(sem_audio)

    # ---------------- registro pro medir.py
    reg = {"tela": tela, "duracao": DUR_TOTAL,
           "blocos": [{"tipo": b["tipo"], "t0": b["t0"], "dur": b["dur"]} for b in blocos],
           "eventos": sorted(eventos), "seguro": L.seguro, "W": L.W, "H": L.H,
           "textos": [(k, round(t, 2), list(map(int, bx))) for k, t, bx in textos[::3]],
           "capa": cfg.get("capa", ""), "caixa": linhas_caixa, "plataformas": plataformas.lista(cfg),
           "saidas": [os.path.relpath(s, raiz) for s in saidas], "capas": [os.path.relpath(s, raiz) for s in salvas]}
    json.dump(reg, open(os.path.join(raiz, "render", "eventos.json"), "w"), ensure_ascii=False, indent=1)
    for s in saidas + salvas:
        print("ok", os.path.relpath(s, raiz))
    print(f"duração {DUR_TOTAL:.1f}s. Agora: python tools/medir.py {a.pasta}")


if __name__ == "__main__":
    main()
