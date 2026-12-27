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
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import efeitos as fx  # noqa: E402
import legenda as lg  # noqa: E402
import plataformas  # noqa: E402
import sons  # noqa: E402
from comum import FORMATOS, FPS, SR, audio, caminho, carregar_env, duracao, projeto, quadros, tamanho, um_quadro  # noqa: E402

T_CAPA = 1.6          # a capa (texto grande) fica até aqui
T_TROCA = 0.25        # tempo da animação do tamanho das telas
T_LOOP = 0.35         # fim emenda no começo
T_CONGELA_AB = 0.22   # abertura: congela no auge antes de rebobinar
T_REBOBINA = 0.62     # abertura: fita voltando até o começo do react
PAUSAS = {"pt": ["PAUSEI", "PERAÍ", "VOLTA ISSO", "ESPERA AÍ", "OPA"],
          "es": ["PAUSA", "ESPERA", "REGRESA ESO", "UN MOMENTO"],
          "en": ["PAUSE", "WAIT", "RUN IT BACK", "HOLD ON"]}
PERGUNTA_TIT = {"pt": "E VOCÊ?", "es": "¿Y TÚ?", "en": "WHAT DO YOU THINK?"}
PERGUNTA_CHAMADA = {"pt": "RESPONDE NOS COMENTÁRIOS", "es": "RESPONDE EN LOS COMENTARIOS", "en": "TELL ME IN THE COMMENTS"}
TAM_LEG_BOL = 74                           # legenda do layout bolinha: tamanho fixo, nunca encolhe
LADOS_PADRAO = {"pt": ("CONCORDO", "DISCORDO"), "es": ("DE ACUERDO", "EN CONTRA"), "en": ("AGREE", "DISAGREE")}
NOTA_TITULO = {"pt": "CONTEXTO QUE FALTOU", "es": "CONTEXTO QUE FALTÓ", "en": "MISSING CONTEXT"}


# ------------------------------------------------------------------ layout
class Layout:
    """Onde fica cada coisa. m = 0 (vídeo original rodando) ... 1 (você falando, sua tela cresce)."""

    def __init__(self, tela, cfg=None):
        cfg = cfg or {}
        f = FORMATOS[tela]
        self.tela, self.W, self.H = tela, f["W"], f["H"]
        self.seguro = f["seguro"]
        # layout "bolinha" (em pé): original em tela cheia e você numa bolinha de tamanho fixo (tools/bolinha.py)
        self.bolinha = tela == "vertical" and cfg.get("layout") == "bolinha"
        self.bol_rect = (0, 0, 1, 1)
        if tela == "vertical":
            self.d0, self.d1 = 760, 1060                       # divisão (y): você em cima ~40% / ~55%
            self.max_eu = (self.W, self.d1)
            self.max_pr = (self.W, self.H - self.d0)
            self.leg_y = 1330
            self.leg_larg = 760
            self.leg_x = 510                                   # meio da zona segura (botões do app à direita)
            self.caixa_larg = int(self.W * 0.92)
            if self.bolinha:
                self.max_pr = (self.W, self.H)
                d_ = int((cfg.get("bolinha") or {}).get("diametro", 260))
                self.max_eu = (d_, d_)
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
        if self.bolinha:
            return self.bol_rect, (0, 0, self.W, self.H)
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
    # abertura crua: o trecho mais polêmico, tela cheia, sem você e sem texto; congela no auge e rebobina
    ab = cfg.get("abertura")
    bolinha_ = cfg.get("tela") == "vertical" and cfg.get("layout") == "bolinha"
    if ab and bolinha_:
        # bolinha: a abertura é o auge do original JÁ com a pergunta na faixa e você na bolinha, desde o
        # 1º quadro (sem tela crua e sem rebobinar)
        trechos = ab if isinstance(ab[0], (list, tuple)) else [ab]
        for a, b in trechos:
            it_ab = {"abertura": True}
            if cfg.get("abertura_texto"):              # o que o original fala na abertura (grafia da legenda)
                it_ab["texto"] = cfg["abertura_texto"]
            blocos.append({"tipo": "clipe", "t0": t, "dur": b - a, "de": a, "ate": b, "item": it_ab})
            t += b - a
            ult_fim = b
        ab = None
    if ab:
        trechos = ab if isinstance(ab[0], (list, tuple)) else [ab]
        for a, b in trechos:
            if b <= a:
                sys.exit("abertura: trecho com fim antes do começo")
            blocos.append({"tipo": "abertura", "t0": t, "dur": b - a, "de": a, "ate": b, "item": {}})
            t += b - a
        blocos.append({"tipo": "rebobina", "t0": t, "dur": T_CONGELA_AB + T_REBOBINA, "de": None, "ate": None,
                       "item": {}})
        t += T_CONGELA_AB + T_REBOBINA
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


def alvo_m(b):
    """Tamanho da sua tela no bloco: 1 = você falando com o original pausado; por_cima = o vídeo segue grande."""
    if b["tipo"] != "eu":
        return 0.0
    it = b["item"]
    if it.get("por_cima"):
        return 0.3
    if it.get("nota") or it.get("veredito") or it.get("cartao"):
        return 0.6          # sobra espaço pro cartão sem esconder o seu rosto
    return 1.0


def modo(blocos, t):
    """m(t) com a troca animada (T_TROCA) centrada em cada corte."""
    for b in blocos:
        if b["t0"] <= t < b["t0"] + b["dur"]:
            alvo = alvo_m(b)
            ant = next((x for x in reversed(blocos) if x["t0"] < b["t0"]), None)
            if ant is None:
                return alvo
            vem = alvo_m(ant)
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


def zoom_reg(arr, z, cx, cy, tfs):
    """fx.zoom guardando a transformação (as marcações no original acompanham o zoom)."""
    if z <= 1.001:
        return arr
    h, w = arr.shape[:2]
    nw, nh = int(w / z), int(h / z)
    x0 = int(min(max(cx * w - nw / 2, 0), w - nw))
    y0 = int(min(max(cy * h - nh / 2, 0), h - nh))
    tfs.append((x0, y0, w / nw, h / nh))
    return fx.zoom(arr, z, cx, cy)


def aplica_tf(x, y, tfs):
    for x0, y0, sx, sy in tfs:
        x, y = (x - x0) * sx, (y - y0) * sy
    return x, y


def recorta(arr, w, h, ancora_y=0.5):
    H, W = arr.shape[:2]
    x0 = (W - w) // 2
    y0 = int((H - h) * ancora_y)
    return arr[y0:y0 + h, x0:x0 + w], x0, y0


# ------------------------------------------------------------------ principal
def textos_tela(cfg):
    """Tudo que vai escrito ou falado (capa, caixa, falas, perguntas), pro medir.py procurar isca proibida."""
    out = [cfg.get("capa", ""), " ".join(cfg.get("caixa", [])), cfg.get("comentario_fixado", ""), cfg.get("titulo", "")]
    for it in cfg.get("roteiro", []):
        out.append(it.get("texto", ""))
        for c in ("pergunta", "veredito"):
            v = it.get(c)
            if isinstance(v, dict):
                out += [v.get("texto", ""), v.get("pergunta", "")]
            elif isinstance(v, str):
                out.append(v)
    return [x for x in out if x]


def aviso_tapada(ts):
    """Avisa quando sua legenda some atrás de um cartão por mais de 3 s seguidos (sem espaço pra desviar)."""
    if not ts:
        return []
    runs, ini, ant = [], ts[0], ts[0]
    for t in ts[1:] + [None]:
        if t is None or t - ant > 2.5 / FPS:
            if ant - ini > 3:
                runs.append((ini, ant))
            if t is not None:
                ini = t
        if t is not None:
            ant = t
    return [f"sua legenda some {b - a:.1f}s ({a:.1f}s a {b:.1f}s) atrás de um cartão: encurte o cartão (\"ate\") "
            "ou divida a fala, pra quem assiste sem som não perder o comentário" for a, b in runs]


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
    bol = None
    if L.bolinha:
        import bolinha as bl
        reac_ = cfg.get("reacao") or ([0.0, min(4.0, duracao(eu))] if eu else None)
        if not eu:
            sys.exit('layout bolinha precisa da sua gravação ("eu")')
        bol = bl.prepara(cfg, L, blocos, principal, eu, w0, h0, reac_, mapa_ponto)
        pcx, pcy = bol["pcx"], bol["pcy"]
        ecx, ecy = 0.5, 0.5
        L.bol_rect = bol["box"]
        voz_niv, voz_hz = bl.nivel_voz(eu)
        for av in bol["avisos"]:
            print("AVISO (bolinha):", av)
    caixas_esc = []
    for c in cfg.get("esconder", []):
        x0, y0 = mapa_ponto(c["x"], c["y"], w0, h0, Wp, Hp, pcx, pcy)
        x1, y1 = mapa_ponto(c["x"] + c["w"], c["y"] + c["h"], w0, h0, Wp, Hp, pcx, pcy)
        caixas_esc.append((x0, y0, x1, y1))
    # T0 = onde começa o react de verdade (depois da abertura crua + rebobinada)
    T0 = next((b["t0"] for b in blocos if b["tipo"] not in ("abertura", "rebobina")), 0.0)
    # abertura em tela cheia: se o formato do original bate com a tela, cobre; se não, centraliza com fundo borrado
    asp_o, asp_t = w0 / h0, L.W / L.H
    ab_cobre = max(asp_o, asp_t) / min(asp_o, asp_t) < 1.35
    acx, acy = 0.5, 0.5
    if ab_cobre:
        FW, FH = L.W, L.H
    else:
        # formato diferente (ex.: podcast deitado num vídeo em pé): aproxima pra não ficar uma faixa pequena
        # no meio da tela; corta as laterais em volta do "enquadra.principal". "abertura_zoom": 1 = vídeo inteiro.
        s_ = min(L.W / w0, L.H / h0) * max(float(cfg.get("abertura_zoom", 1.6)), 1.0)
        FW, FH = min(int(w0 * s_), L.W) // 2 * 2, min(int(h0 * s_), L.H) // 2 * 2
        acx, acy = pcx, 0.5
    caixas_ab = []
    for c in cfg.get("esconder", []):
        x0, y0 = mapa_ponto(c["x"], c["y"], w0, h0, FW, FH, acx, acy)
        x1, y1 = mapa_ponto(c["x"] + c["w"], c["y"] + c["h"], w0, h0, FW, FH, acx, acy)
        caixas_ab.append((x0, y0, x1, y1))
    # legenda gravada do original: borrada só enquanto você fala (senão brigam as duas legendas)
    caixas_leg = []
    for c in cfg.get("legenda_original", []):
        x0, y0 = mapa_ponto(c["x"], c["y"], w0, h0, Wp, Hp, pcx, pcy)
        x1, y1 = mapa_ponto(c["x"] + c["w"], c["y"] + c["h"], w0, h0, Wp, Hp, pcx, pcy)
        caixas_leg.append((x0, y0, x1, y1))
    avisos = []
    if cfg.get("abertura") and not cfg.get("esconder"):
        avisos.append("abertura sem \"esconder\": na abertura aparece o vídeo inteiro; confira se tem logo ou @ e esconda")
    if cfg.get("principal_tem_legenda") and not caixas_leg and Wp / Hp * 1.3 < w0 / h0:
        avisos.append("original deitado com legenda gravada: o corte em pé corta as laterais da legenda dele. Esconda a faixa "
                      "da legenda (\"esconder\") e use \"principal_tem_legenda\": false, ou marque \"legenda_original\"")
    for av in avisos:
        print("AVISO:", av)

    def tela_cheia(fr):
        fr = esconde(fr, caixas_ab)
        if ab_cobre:
            return Image.fromarray(np.ascontiguousarray(fr))
        peq = Image.fromarray(fr).resize((max(FW // 10, 2), max(FH // 10, 2)))
        s2 = max(L.W / peq.width, L.H / peq.height)
        fundo = peq.resize((int(peq.width * s2) + 2, int(peq.height * s2) + 2)).filter(ImageFilter.GaussianBlur(3))
        fundo = fundo.crop(((fundo.width - L.W) // 2, (fundo.height - L.H) // 2,
                            (fundo.width - L.W) // 2 + L.W, (fundo.height - L.H) // 2 + L.H))
        fundo = Image.fromarray((np.asarray(fundo) * 0.45).astype(np.uint8))
        fundo.paste(Image.fromarray(np.ascontiguousarray(fr)), ((L.W - FW) // 2, (L.H - FH) // 2))
        return fundo

    # ---------------- legenda (palavras com tempo no vídeo final)
    idioma = cfg.get("idioma", "pt")
    palavras = []
    legenda_trocas = []
    for b in blocos:
        it = b["item"]
        if b["tipo"] in ("abertura", "rebobina"):
            continue                          # abertura crua: sem nada escrito por cima
        if b["tipo"] == "clipe" and (cfg.get("principal_tem_legenda") or it.get("legenda") is False):
            continue
        if b["tipo"] == "clipe":
            x = audio(principal, b["de"], b["dur"])
        else:
            x = audio(b["audio"], b["de"], b["dur"])
        ws = None if it.get("texto") and os.environ.get("REACT_SO_TEXTO") else lg.transcreve(x, idioma)
        if ws and it.get("texto"):
            # o tempo vem do whisper, a grafia vem do seu texto (o whisper erra "folga", "para"...)
            ws, troc = lg.corrige_pelo_texto(ws, it["texto"])
            for de_, para_ in troc:
                legenda_trocas.append(f"{b['t0']:.1f}s: \"{de_}\" -> \"{para_}\"")
        if not ws and it.get("texto"):
            ws = lg.estimadas(it["texto"], x)
        for p, t0, t1 in ws or []:
            palavras.append((p, b["t0"] + t0, b["t0"] + t1))
    grupos = []
    if L.bolinha:
        cabe = lambda ws_: fx.largura_legenda(ws_, TAM_LEG_BOL) <= L.leg_larg   # noqa: E731
        grupos_ = lg.grupos(palavras, cabe=cabe, idioma=idioma)
    else:
        grupos_ = lg.grupos(palavras, idioma=idioma)
    for g, ts in grupos_:
        grupos.append((g, ts))
    # texto da legenda inteiro num arquivo, pra conferir antes de postar
    os.makedirs(os.path.join(raiz, "render"), exist_ok=True)
    with open(os.path.join(raiz, "render", "legenda.txt"), "w", encoding="utf-8") as f_:
        for g, ts in grupos:
            f_.write(f"{ts[0][0]:6.2f}s  {' '.join(g).upper()}\n")
    for tr_l in legenda_trocas:
        print("legenda corrigida pelo texto:", tr_l)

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
    rp_cfg = cfg.get("rotulo_pausa")
    lista_pausa = [rp_cfg] if isinstance(rp_cfg, str) else (rp_cfg or PAUSAS.get(idioma, PAUSAS["en"]))
    pausas_img, n_pausa = {}, 0
    replay_img = fx.pilula("REPLAY 0.5x", 36, fundo=fx.PRETO)
    cartoes, carimbos, pontos, notas, selos_img = {}, {}, {}, {}, {}
    cartoes_largos = {}
    letras = {}                                   # menor letra de cada peça na tela (px no quadro 1080x1920)

    def anota_letra(nome, px):
        letras[nome] = round(min(letras.get(nome, 999), px), 1)
    selos_ate = []                     # placar: selos já mostrados até cada bloco
    LARG_PECA = 760 if tela == "vertical" else 900
    ENC_CAIXA = 0.35
    # ENC_CAIXA: quanto a caixa encolhe quando entra um cartão
    for k, b in enumerate(blocos):
        it = b["item"]
        if b["tipo"] == "eu" and k > 0 and blocos[k - 1]["tipo"] == "clipe" and not it.get("por_cima"):
            pausas_img[k] = fx.pilula(it.get("rotulo_pausa") or lista_pausa[n_pausa % len(lista_pausa)], 40)
            n_pausa += 1
        if it.get("nota"):
            nt = it["nota"]
            notas[k] = fx.nota_contexto(nt["texto"], nt.get("fonte", ""), LARG_PECA,
                                        nt.get("titulo") or NOTA_TITULO.get(idioma, NOTA_TITULO["en"]))
        if it.get("selo"):
            selos_img[k] = fx.selo(it["selo"].upper(), 44)
            selos_ate.append((k, it["selo"].upper()))
        if it.get("cartao"):
            c = it["cartao"]
            cartoes[k] = fx.cartao(c["titulo"], c["texto"], c.get("fonte", ""), 760 if tela == "vertical" else 900)
        if it.get("carimbo"):
            carimbos[k] = fx.carimbo(it["carimbo"], 120)
        if it.get("ponto"):
            pontos[k] = fx.pilula(it["ponto"], 40, fundo=fx.AMARELO, cor=fx.PRETO)

    def resumo_selos(k):
        cont = {}
        for kk, sl in selos_ate:
            if kk <= k:
                cont[sl] = cont.get(sl, 0) + 1
        return "  ·  ".join(f"{n} {sl}" for sl, n in cont.items())
    ROT_MEDIDOR = {"pt": ("VERDADE", "MEIA", "EXAGERO", "FALSO"), "es": ("VERDAD", "MEDIA", "EXAGERO", "FALSO"),
                   "en": ("TRUE", "HALF", "EXAGGERATED", "FALSE")}.get(idioma, ("TRUE", "HALF", "EXAGGERATED", "FALSE"))
    TIT_MEDIDOR = {"pt": "VEREDITO", "es": "VEREDICTO"}.get(idioma, "VERDICT")

    def pergunta_de(it):
        """Pergunta aberta do bloco: a chave "pergunta", ou o "veredito" no modo aberto (o padrão).
        O veredito fechado (régua com ponteiro) encerra a discussão, então só sai com "modo": "fechado"."""
        pg = it.get("pergunta")
        vd = it.get("veredito")
        if not pg and vd and vd.get("modo", "aberto") != "fechado":
            pg = {"texto": vd.get("pergunta") or vd.get("texto", ""), "lados": vd.get("lados"), "em": vd.get("em"),
                  "titulo": vd.get("titulo")}
        if isinstance(pg, str):
            pg = {"texto": pg}
        if not pg:
            return None
        # lados = as DUAS respostas da própria pergunta ("faria" x "deixaria"), só se vierem escritos.
        # Nada de concordo/discordo solto nem selos (FATO, EXAGERO) virando botão.
        pg["lados"] = [str(x) for x in (pg.get("lados") or [])][:2]
        return pg

    def info_eu(b):
        """Tempos do bloco em que você fala: replay em câmera lenta, foco, por cima."""
        it = b["item"]
        rep_ = min(float(it.get("replay", 0) or 0), 2.0)
        t_rep = min(rep_ / 0.5, max(b["dur"] - 0.6, 0)) if rep_ > 0 else 0.0
        foco_em = it.get("foco_em", t_rep + 0.35) if it.get("foco") else None
        return rep_, t_rep, foco_em

    def cartao_na_tela(k, b, tl, t_rep):
        """0..1: quanto um cartão (dado, nota, pergunta, veredito) está na tela agora. A caixa encolhe pra ele caber."""
        it = b["item"]
        ws = []
        if k in cartoes:
            ws.append((it["cartao"].get("em", 0.6), it["cartao"].get("ate", b["dur"] - 0.2)))
        if k in notas:
            ws.append((it["nota"].get("em", t_rep + 0.5), it["nota"].get("ate", b["dur"] - 0.2)))
        pg = pergunta_de(it)
        if pg:
            tq = pg.get("em") if pg.get("em") is not None else max(b["dur"] - 3.0, 0.3)
            ws.append((tq, pg.get("ate", b["dur"] + 1)))
        elif it.get("veredito"):
            ws.append((it["veredito"].get("em", max(b["dur"] - 2.6, 0.3)), b["dur"] + 1))
        r = 0.0
        for a, z in ws:
            r = max(r, fx.suave(max(0.0, min((tl - a + 0.3) / 0.3, (z + 0.2 - tl) / 0.3, 1.0))))
        return r

    # ---------------- sons (t, nome) e eventos (pro medir.py)
    sfx, eventos = [(T0 + T_CAPA, "pop")], [(T0, "capa"), (T0 + T_CAPA, "caixa")]
    funcoes, checagens = [], []
    perguntas, vereditos_fechados = [], []
    for k, b in enumerate(blocos):
        it, t0 = b["item"], b["t0"]
        if b["tipo"] == "abertura":
            if k == 0:
                eventos.append((0.0, "abertura"))
            continue
        if b["tipo"] == "rebobina":
            sfx += [(t0, "boom"), (t0 + T_CONGELA_AB, "rebobina")]
            eventos.append((t0, "rebobina"))
            continue
        if k > 0 and blocos[k - 1]["tipo"] != "rebobina":
            sfx.append((max(t0 - 0.2, 0), "whoosh"))
            eventos.append((t0, "corte"))
        if b["tipo"] == "eu":
            rep_, t_rep, foco_em = info_eu(b)
            funcoes.append(it.get("funcao") or "")
            if k in pausas_img:
                sfx.append((t0, "scratch"))
                eventos.append((t0, "pausa"))
            if rep_:
                sfx.append((t0 + 0.05, "rebobina"))
                eventos.append((t0, "replay"))
            if foco_em is not None:
                sfx += [(t0 + max(foco_em - 0.15, 0), "whoosh"), (t0 + foco_em, "impacto")]
                eventos.append((t0 + foco_em, "foco"))
            if it.get("por_cima"):
                eventos.append((t0, "por_cima"))
            if k in notas:
                tn = t0 + it["nota"].get("em", t_rep + 0.5)
                sfx.append((tn, "nota"))
                eventos.append((tn, "nota"))
                checagens.append({"tipo": "nota", "t": round(tn, 2), "fonte": bool(it["nota"].get("fonte"))})
            if k in selos_img:
                ts_ = t0 + it.get("selo_em", max(b["dur"] - 1.2, 0.4))
                sfx.append((ts_, "pop"))
                eventos.append((ts_, "selo"))
            pg = pergunta_de(it)
            if pg:
                tq = t0 + (pg.get("em") if pg.get("em") is not None else max(b["dur"] - 3.0, 0.3))
                sfx += [(max(tq - 0.4, t0), "subida"), (tq + 0.1, "pop")]
                eventos.append((tq, "pergunta"))
                perguntas.append({"t": round(tq, 2), "texto": pg.get("texto", ""), "lados": list(pg["lados"]),
                                  "veredito": bool(it.get("veredito"))})
            elif it.get("veredito"):
                tv = t0 + it["veredito"].get("em", max(b["dur"] - 2.6, 0.3))
                sfx += [(max(tv - 0.6, t0), "subida"), (tv + 0.8, "boom")]
                eventos.append((tv, "veredito"))
                vereditos_fechados.append(round(tv, 2))
            if it.get("cartao"):
                checagens.append({"tipo": "cartao", "t": round(t0, 2), "fonte": bool(it["cartao"].get("fonte"))})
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
            if b["tipo"] in ("clipe", "abertura"):
                original.append((b["t0"], audio(principal, b["de"], b["dur"])))
            elif b["tipo"] == "eu":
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

    def lento(arq, ini, dur_src, vel, W_, H_, cx_, cy_, n):
        """n quadros do trecho tocando em 'vel' (0.5 = metade da velocidade)."""
        g = quadros(arq, max(ini, 0), dur_src + 0.2, W_, H_, cx_, cy_)
        atual, lidos = None, 0
        for j in range(n):
            alvo = int(j * vel)
            while lidos <= alvo:
                q = next(g, None)
                if q is None:
                    break
                atual, lidos = q, lidos + 1
            yield atual

    def gera_blocos():
        for k, b in enumerate(blocos):
            n_q = int(round((b["t0"] + b["dur"]) * FPS)) - int(round(b["t0"] * FPS))
            if b["tipo"] == "abertura":
                n_ult = -1
                for j, q in enumerate(quadros(principal, b["de"], b["dur"] + 0.2, FW, FH, acx, acy)):
                    if j >= n_q:
                        break
                    yield k, j, q, None
                    n_ult = j
                for j in range(n_ult + 1, n_q):          # vídeo acabou antes: segura o último
                    yield k, j, None, None
                continue
            if b["tipo"] == "rebobina":
                for j in range(n_q):
                    yield k, j, None, None
                continue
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
                it = b["item"]
                congelado = um_quadro(principal, b["congela"], Wp, Hp, pcx, pcy)
                rep_, t_rep, _ = info_eu(b)
                fonte_p = None
                if it.get("por_cima"):
                    vel = float(it.get("velocidade", 0.5))
                    ini = it.get("por_cima_de", max(b["congela"] - b["dur"] * vel, 0))
                    fonte_p = lento(principal, ini, b["dur"] * vel, vel, Wp, Hp, pcx, pcy, n_q)
                elif rep_:
                    fonte_p = lento(principal, b["congela"] - rep_, rep_, 0.5, Wp, Hp, pcx, pcy, int(t_rep * FPS))
                if b["de"] is not None and b["ate"] is not None and b["audio"] == eu:
                    ge = quadros(eu, b["de"], b["dur"] + 0.2, We, He, ecx, ecy)
                else:
                    ge = None
                ult_e = None
                ult_p = congelado
                for j in range(n_q):
                    qp_ = congelado
                    if fonte_p is not None:
                        q_ = next(fonte_p, None)
                        if q_ is not None:
                            ult_p = q_
                            qp_ = q_
                        elif it.get("por_cima"):
                            qp_ = ult_p
                    if ge is not None:
                        qe = next(ge, None)
                        ult_e = qe if qe is not None else ult_e
                    else:
                        ult_e = loop_reacao[j % len(loop_reacao)] if loop_reacao else ult_e
                    if ult_e is not None:
                        ultimo_eu[0] = ult_e
                    yield k, j, qp_, ult_e

    ultimo_eu = [None]
    if eu:
        ultimo_eu[0] = um_quadro(eu, (reacao or [0])[0], We, He, ecx, ecy)
    elif loop_reacao:
        ultimo_eu[0] = loop_reacao[0]
    else:
        sys.exit('Falta "eu" (sua gravação) no react.json')

    # pergunta final: a última placa de pergunta do vídeo fica SOZINHA na tela (sem faixa, legenda, selo,
    # carimbo, pausa ou cartão), com você na bolinha
    k_final, t_final = None, None
    for k_, b_ in enumerate(blocos):
        pg_f = pergunta_de(b_["item"]) if b_["tipo"] == "eu" else None
        if pg_f:
            k_final = k_
            t_final = b_["t0"] + (pg_f.get("em") if pg_f.get("em") is not None else max(b_["dur"] - 3.0, 0.3))

    # ---------------- encoder
    sem_audio = os.path.join(raiz, "render", "_video_sem_audio.mp4")
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{L.W}x{L.H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), sem_audio], stdin=subprocess.PIPE)
    textos = []          # caixas de texto desenhadas (pro medir.py conferir a zona segura)
    primeiro = None
    capa_quadro = None
    idx_g = 0
    ab_ult = None                     # último quadro da abertura (congela no auge)
    ab_guarda = []                    # quadros guardados pra rebobinar (meia resolução)
    n_ab = sum(int(round(b["dur"] * FPS)) for b in blocos if b["tipo"] == "abertura")
    n_reb = int(round(T_REBOBINA * FPS))
    passo_ab = max(n_ab // max(n_reb, 1), 1)
    i_ab = 0
    icone = fx.icone_rebobina(90)
    leg_tapada = []                        # instantes em que sua legenda sumiu atrás de um cartão
    for qi, (k, j, qp, qe) in enumerate(gera_blocos()):
        if qi >= N:
            break
        t = qi / FPS
        b = blocos[k]
        it = b["item"]
        tl = j / FPS                              # tempo dentro do bloco
        if b["tipo"] == "abertura":
            quadro = tela_cheia(qp) if qp is not None else ab_ult
            ab_ult = quadro
            if i_ab % passo_ab == 0:
                ab_guarda.append(quadro.resize((L.W // 2, L.H // 2)))
            i_ab += 1
        elif b["tipo"] == "rebobina":
            if tl < T_CONGELA_AB or not ab_guarda:
                arr_ = fx.flash(np.asarray(ab_ult), tl, 0.1)
                arr_ = fx.zoom(arr_, 1 + 0.06 * fx.sai_rapido(tl / T_CONGELA_AB))
                dx, dy = fx.tremida(tl, 14, T_CONGELA_AB)
                quadro = Image.fromarray(np.roll(arr_, (dy, dx), axis=(0, 1)))
            else:
                pr = min((tl - T_CONGELA_AB) / T_REBOBINA, 1.0)
                idx = int(round((len(ab_guarda) - 1) * (1 - pr)))
                arr_ = np.asarray(ab_guarda[idx].resize((L.W, L.H)))
                quadro = Image.fromarray(fx.vhs(arr_, 0.6 + 0.4 * math.sin(pr * math.pi), semente=qi))
                fx.cola(quadro, icone, L.seguro[0] + 30 + icone.width // 2, L.seguro[1] + 30 + icone.height // 2)
        if b["tipo"] in ("abertura", "rebobina"):
            if primeiro is None:
                primeiro = quadro.copy()
            if t > DUR_TOTAL - T_LOOP:
                quadro = Image.blend(quadro, primeiro, fx.suave((t - (DUR_TOTAL - T_LOOP)) / T_LOOP))
            enc.stdin.write(quadro.convert("RGB").tobytes())
            continue
        if b["tipo"] == "eu":
            rep_, t_rep, foco_em = info_eu(b)
        else:
            rep_, t_rep, foco_em = 0, 0.0, None
        tfs = []
        m = modo(blocos, t)
        (ex0, ey0, ex1, ey1), (px0, py0, px1, py1) = L.areas(m)
        quadro = Image.new("RGB", (L.W, L.H), (0, 0, 0))

        # --- original
        arr = esconde(qp, caixas_esc + (caixas_leg if b["tipo"] == "eu" else []))
        congelou = b["tipo"] == "eu" and not it.get("por_cima") and tl >= t_rep
        tc_ = tl - t_rep
        if b["tipo"] == "eu" and not it.get("por_cima"):
            if congelou:
                arr = fx.congela_visual(arr, tc_, b["dur"] - t_rep)
            arr = fx.flash(arr, tl if tl < t_rep or not rep_ else tc_)
        elif it.get("por_cima"):
            arr = (arr * 0.85).astype(np.uint8)            # mudo e mais escuro: a sua voz manda
        for z in it.get("zoom", []):
            dz = tl - z
            if 0 <= dz < 1.0:
                arr = zoom_reg(arr, 1 + 0.18 * (fx.sai_rapido(dz / 0.12) if dz < 0.75 else 1 - fx.suave((dz - 0.75) / 0.25)),
                               0.5, 0.45, tfs)
        if foco_em is not None and tl >= foco_em - 0.05:
            fxp, fyp = mapa_ponto(*it["foco"], w0, h0, Wp, Hp, pcx, pcy)
            if congelou:
                zc = 1 + 0.07 * fx.suave(tc_ / max(b["dur"] - t_rep, 0.1))
                fxp, fyp = (fxp - Wp / 2) * zc + Wp / 2, (fyp - Hp * 0.45) * zc + Hp * 0.45
            df = tl - foco_em
            fim_f = b["dur"] - tl
            k_f = fx.sai_rapido(df / 0.22) if df < 0.22 else 1.0
            if fim_f < 0.25:
                k_f *= fx.suave(fim_f / 0.25)
            zf = 1 + (float(it.get("foco_zoom", 1.5)) - 1) * k_f
            arr = zoom_reg(arr, zf, fxp / Wp, fyp / Hp, tfs)
            hx, hy = aplica_tf(fxp, fyp, tfs[-1:])
            arr = fx.holofote(arr, hx, hy, 0.22 * min(Wp, Hp), k_f)
            if 0 <= df < 0.25:
                dxf, dyf = fx.tremida(df, 18, 0.25, k)
                arr = np.roll(arr, (dyf, dxf), axis=(0, 1))
        anc_p = 0.5
        rp, ox_p, oy_p = recorta(arr, px1 - px0, py1 - py0, anc_p)
        if bol and (bol["dy"] or bol["zoom"][0] > 1.001):
            # faixa não pode cortar testa: o original aproxima (ancorado em cima) e, se ainda faltar, desce com o
            # topo estendido pelo fundo do próprio vídeo. Tela sempre cheia, nunca barra lisa.
            z_, zx_ = bol["zoom"]
            if z_ > 1.001:
                cw, ch = int(round(L.W / z_)), int(round(L.H / z_))
                x_ = int(round(zx_))
                rp = np.asarray(Image.fromarray(np.ascontiguousarray(rp[:ch, x_:x_ + cw])).resize((L.W, L.H), Image.LANCZOS))
            quadro.paste(Image.fromarray(np.ascontiguousarray(bl.estende_topo(rp, bol["dy"]))), (0, 0))
        else:
            quadro.paste(Image.fromarray(np.ascontiguousarray(rp)), (px0, py0))
        final_on = t_final is not None and t >= t_final - 0.1 and k == k_final
        if bol and final_on:
            # fechamento: o original some no fundo (escurece) e a pergunta fica sozinha, com você na bolinha
            k_esc = fx.suave((t - t_final + 0.1) / 0.45)
            quadro = Image.fromarray((np.asarray(quadro).astype(np.float32) * (1 - 0.72 * k_esc)).astype(np.uint8))

        # --- você
        arr_e = qe
        for z in it.get("punch", []) if b["tipo"] == "eu" else []:
            dz = tl - z
            if 0 <= dz < 0.9:
                arr_e = fx.zoom(arr_e, 1 + 0.14 * (fx.sai_rapido(dz / 0.1) if dz < 0.65 else 1 - fx.suave((dz - 0.65) / 0.25)),
                                0.5, 0.35)
        if tela == "vertical" and not L.bolinha:
            re_, _, _ = recorta(arr_e, ex1 - ex0, ey1 - ey0, 0.3)
            quadro.paste(Image.fromarray(np.ascontiguousarray(re_)), (ex0, ey0))

        # --- caixa de jornal (capa grande no começo)
        tr_ = t - T0                              # tempo desde que o react começou
        t_atual[0] = tr_
        if L.bolinha:
            peca, esc = None, 0.0
        elif tela == "horizontal":
            peca = tarja.quadro(cfg.get("capa") or pergunta, tr_) if tr_ < T_CAPA else \
                faz_caixa(min(max((tr_ - T_CAPA - 0.05) / 0.4, 0), 1))
            esc = 1.0
        elif tr_ < T_CAPA:
            peca = caixa_capa
            esc = 1.0 if T0 == 0 else fx.pop(tr_)
        else:
            peca = caixa_ok
            esc = fx.pop(tr_ - T_CAPA)
            if tr_ - T_CAPA < 0.6:
                peca = faz_caixa(min(max((tr_ - T_CAPA - 0.15) / 0.4, 0), 1))
        ccx, ccy = L.centro_caixa(m, peca.height) if peca is not None else (0, 0)
        if tela == "vertical" and tr_ >= T_CAPA and not L.bolinha:
            # cartão na tela: a caixa encolhe pra cima (o topo fica parado) e abre espaço pro cartão
            # caber inteiro acima da descrição do app, sem precisar ficar miúdo
            enc_c = 1 - ENC_CAIXA * cartao_na_tela(k, b, tl, t_rep)
            ccy -= peca.height * esc * (1 - enc_c) / 2
            esc *= enc_c
        caixa_box = fx.cola(quadro, peca, ccx, ccy, esc) if peca is not None else None
        if caixa_box:
            textos.append(("caixa", t, caixa_box))
        cb_y1 = caixa_box[3] if caixa_box else (bol["faixa_box"][3] if bol else py0)

        # zona livre do original (abaixo da caixa, acima da legenda)
        if bol and bol["por_bloco"][k]["livre"]:
            livre_y0, fundo_livre = bol["por_bloco"][k]["livre"][0] + 4, bol["por_bloco"][k]["livre"][1]
            livre_y1 = min(fundo_livre, L.leg_y - 80)
        elif bol:                              # sem lugar sem rosto: nenhum cartão entra (avisado)
            livre_y0, fundo_livre, livre_y1 = L.H, L.H, L.H
        elif tela == "vertical":
            livre_y0 = max(py0, cb_y1) + 24
            livre_y1 = L.leg_y - 80
            fundo_livre = L.seguro[3]
        else:
            livre_y0 = L.seguro[1] + 20
            livre_y1 = int(L.H * 0.72) - 90
            fundo_livre = L.tarja_top - 20

        # --- efeitos do bloco em que você fala
        mostra_leg = True
        cards_bx = []                      # cartões na tela: a legenda desvia deles em vez de sumir
        if b["tipo"] == "eu":
            nota_vis = k in notas and tl >= it["nota"].get("em", t_rep + 0.5)
            pg_ = pergunta_de(it)
            if pg_:                            # a placa da pergunta ocupa o mesmo lugar do selo da pausa
                nota_vis = nota_vis or tl >= (pg_.get("em") if pg_.get("em") is not None else max(b["dur"] - 3.0, 0.3)) - 0.1
            if k in pausas_img and k not in cartoes and not nota_vis and not final_on:
                pi_ = pausas_img[k]
                bx = fx.cola(quadro, pi_, max(px0, L.seguro[0]) + 10 + pi_.width // 2, livre_y0 + pi_.height // 2,
                             fx.pop(tl))
                if bx:
                    textos.append(("pausa", t, bx))
            if rep_ and tl < t_rep and not final_on:
                x_r = max(px0, L.seguro[0]) + 10 + (pausas_img[k].width + 16 if k in pausas_img else 0)
                bx = fx.cola(quadro, replay_img, x_r + replay_img.width // 2,
                             livre_y0 + max(replay_img.height, 40) // 2 + 4, fx.pop(tl - 0.1))
                if bx:
                    textos.append(("replay", t, bx))
            if k in pontos and not final_on:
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
                if congelou:
                    z = 1 + 0.07 * fx.suave(tc_ / max(b["dur"] - t_rep, 0.1))      # mesmo zoom do congelado
                    x, y = (x - Wp / 2) * z + Wp / 2, (y - Hp * 0.45) * z + Hp * 0.45
                x, y = aplica_tf(x, y, tfs)                                     # zoom e foco por cima
                return x - ox_p + px0, y - oy_p + py0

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
            if k in cartoes and not final_on:
                c = cartoes[k]
                if bol and bol["por_bloco"][k].get("faixa_cede"):
                    cc = it["cartao"]
                    c = cartoes_largos.get(k) or cartoes_largos.setdefault(
                        k, fx.cartao_largo(cc["titulo"], cc["texto"], cc.get("fonte", ""), L.seguro[2] - L.seguro[0] - 70,
                                           fundo_livre - livre_y0 - 20))
                    if os.environ.get("BOLINHA_DEBUG"):
                        print("cartão largo", k, c.size, fundo_livre - livre_y0 - 20, c.info)
                tc = it["cartao"].get("em", 0.6)
                ate = it["cartao"].get("ate", b["dur"] - 0.2)
                if tc <= tl <= ate:
                    alt_disp = fundo_livre - livre_y0 - 20
                    ps_ = c.info.get("pad", 0)               # margem transparente da sombra não conta na altura
                    e0 = min(1.0, alt_disp / max(c.height - 2 * ps_, 1))
                    esc = e0 * fx.pop(tl - tc)
                    sai = 1 - fx.suave((tl - (ate - 0.25)) / 0.25) if tl > ate - 0.25 else 1
                    bx = fx.cola(quadro, c, (max(px0, L.seguro[0]) + min(px1, L.seguro[2])) // 2,
                                 livre_y0 + 10 + (c.height - 2 * ps_) * e0 / 2, esc, sai)
                    if bx:
                        textos.append(("cartao", t, bx))
                        if "letra_min" in c.info:
                            anota_letra("cartão do bloco %d" % (k + 1), c.info["letra_min"] * e0)
                        cards_bx.append(bx)
            if k in carimbos and not final_on:
                tc = it.get("carimbo_em", max(b["dur"] - 1.6, 0.3))
                if tl >= tc:
                    c = carimbos[k]
                    alt = max(livre_y1 - livre_y0, 120)
                    esc = min(1.0, alt / c.height) * (1 + 0.6 * (1 - fx.sai_rapido((tl - tc) / 0.18)))
                    dx, dy = fx.tremida(tl - tc, 16)
                    bx = fx.cola(quadro, c, (max(px0, L.seguro[0]) + min(px1, L.seguro[2])) // 2 + dx, (livre_y0 + livre_y1) // 2 + dy, esc)
                    if bx and tl - tc > 0.2:
                        textos.append(("carimbo", t, bx))
            if k in notas and not final_on:
                c = notas[k]
                tn = it["nota"].get("em", t_rep + 0.5)
                ate = it["nota"].get("ate", b["dur"] - 0.2)
                if tn <= tl <= ate:
                    alt_disp = fundo_livre - livre_y0 - 20
                    e_ = min(1.0, alt_disp / c.height)
                    sai = 1 - fx.suave((tl - (ate - 0.25)) / 0.25) if tl > ate - 0.25 else 1
                    sobe = int(40 * (1 - fx.sai_rapido((tl - tn) / 0.3)))
                    bx = fx.cola(quadro, c, (max(px0, L.seguro[0]) + min(px1, L.seguro[2])) // 2,
                                 fundo_livre - 50 - c.height * e_ / 2 + sobe, e_, sai)
                    if bx:
                        textos.append(("nota", t, bx))
                        cards_bx.append(bx)
            pg = pergunta_de(it)
            if pg:
                tq = pg.get("em") if pg.get("em") is not None else max(b["dur"] - 3.0, 0.3)
                ate_q = pg.get("ate", b["dur"] + 1)
                if tq <= tl <= ate_q:
                    pa = fx.pergunta_final(pg.get("texto", ""), pg["lados"], (tl - tq) / 0.45, LARG_PECA - 60,
                                           titulo=pg.get("titulo") or PERGUNTA_TIT.get(idioma, PERGUNTA_TIT["en"]),
                                           chamada=pg.get("chamada") or PERGUNTA_CHAMADA.get(idioma, PERGUNTA_CHAMADA["en"]))
                    if bol and final_on:            # sozinha: no meio da tela, abaixo da bolinha, tamanho cheio
                        y_top = bol["box"][3] + 40 if bol["box"][3] < L.H * 0.5 else L.seguro[1] + 40
                        y_bot = L.seguro[3] if bol["box"][1] > L.H * 0.5 or bol["box"][3] < L.H * 0.5 else bol["box"][1] - 30
                        e_ = min(1.0, (y_bot - y_top) / pa.height)
                        if tl - tq > 0.5 and "letra_min" in pa.info:
                            anota_letra("pergunta final", pa.info["letra_min"] * e_)
                        bx = fx.cola(quadro, pa, (L.seguro[0] + L.seguro[2]) // 2, (y_top + y_bot) / 2,
                                     e_ * (0.94 + 0.06 * fx.sai_rapido((tl - tq) / 0.3)), min(1.0, (tl - tq + 0.05) / 0.2))
                    else:
                        alt_disp = fundo_livre - livre_y0 - 20
                        e_ = min(1.0, alt_disp / pa.height)
                        bx = fx.cola(quadro, pa, (max(px0, L.seguro[0]) + min(px1, L.seguro[2])) // 2,
                                     livre_y0 + 10 + pa.height * e_ / 2, e_ * fx.pop(tl - tq))
                    if bx:
                        textos.append(("pergunta", t, bx))
                        cards_bx.append(bx)
            elif it.get("veredito"):
                vd = it["veredito"]
                tv = vd.get("em", max(b["dur"] - 2.6, 0.3))
                if tl >= tv:
                    md = fx.medidor(float(vd.get("nivel", 0.5)), (tl - tv) / 0.9, LARG_PECA,
                                    rotulos=vd.get("rotulos") or ROT_MEDIDOR, titulo=vd.get("titulo") or TIT_MEDIDOR,
                                    resumo=vd.get("texto") or resumo_selos(k))
                    alt_disp = fundo_livre - livre_y0 - 20
                    e_ = min(1.0, alt_disp / md.height)
                    bx = fx.cola(quadro, md, (max(px0, L.seguro[0]) + min(px1, L.seguro[2])) // 2,
                                 livre_y0 + 10 + md.height * e_ / 2, e_ * fx.pop(tl - tv))
                    if bx:
                        textos.append(("veredito", t, bx))
                        cards_bx.append(bx)
            if k in selos_img and not final_on:
                ts_ = it.get("selo_em", max(b["dur"] - 1.2, 0.4))
                if tl >= ts_:
                    sl = selos_img[k]
                    if tela == "vertical":
                        sx = min(ex1, L.seguro[2]) - 24 - sl.width // 2
                        sy = max(ey0, L.seguro[1]) + 24 + sl.height // 2
                    else:
                        sx = min(px1, L.seguro[2]) - 24 - sl.width // 2
                        if "cima-direita" in L.canto:
                            sx = ex0 - 24 - sl.width // 2
                        sy = livre_y0 + 80 + sl.height // 2
                    bx = fx.cola(quadro, sl, sx, sy, fx.pop(tl - ts_) * (1 + 0.5 * (1 - fx.sai_rapido((tl - ts_) / 0.15))))
                    if bx:
                        textos.append(("selo", t, bx))
            if it.get("circulo") or k in pausas_img:
                dx, dy = fx.tremida(tl, 8, 0.25, k)
                if dx or dy:
                    quadro = Image.fromarray(np.roll(np.asarray(quadro), (dy, dx), axis=(0, 1)))

        # --- deitado: você por cima de tudo, no canto
        if tela == "horizontal":
            fr = fx.moldura(arr_e, ex1 - ex0, ey1 - ey0)
            fx.cola(quadro, fr, (ex0 + ex1) // 2, (ey0 + ey1) // 2)

        # --- bolinha: faixa de cima e você (layout bolinha)
        if bol:
            sai_f = fx.suave((t - t_final) / 0.3) if final_on else 0.0
            if bol["por_bloco"][k].get("faixa_cede") and b["tipo"] == "eu":
                cn_ = cartao_na_tela(k, b, tl, t_rep)                  # cartão no lugar da faixa
                if k_final is not None and k == k_final - 1 and k in cartoes and tl >= it["cartao"].get("em", 0.6):
                    cn_ = max(cn_, fx.suave((tl - it["cartao"].get("em", 0.6) + 0.3) / 0.3))   # não volta antes do fim
                sai_f = max(sai_f, cn_)
            if sai_f < 0.999:
                fimg, sp_ = bol["faixa"], bol["faixa_sombra"]      # inteira desde o 1º quadro (é a capa)
                fbx = bol["faixa_box"]
                bx = fx.cola(quadro, fimg, (fbx[0] + fbx[2]) / 2, fbx[1] - sp_ + fimg.height / 2, 1.0, 1 - sai_f)
                if bx:
                    textos.append(("faixa", t, fbx))
                    anota_letra("faixa", fimg.info.get("letra_min", 999))
            fal = 0.0
            if b["tipo"] == "eu" and b.get("audio") == eu and b["de"] is not None:
                ii = int((b["de"] + tl) * voz_hz)
                fal = float(voz_niv[min(max(ii, 0), len(voz_niv) - 1)])
            bo = fx.bolinha(np.asarray(Image.fromarray(qe).resize((bol["D"], bol["D"]), Image.LANCZOS))
                            if qe.shape[0] != bol["D"] else qe, bol["D"], falando=fal, entrada=t / 0.3)
            cxb, cyb = bol["centro"]
            fx.cola(quadro, bo, cxb, cyb + 3)
            textos.append(("bolinha", t, bol["box"]))

        # --- legenda
        if final_on:
            mostra_leg = False
        if mostra_leg and tr_ >= T_CAPA * 0.6:
            while idx_g < len(grupos) and grupos[idx_g][1][-1][1] < t - 0.05 and \
                    (idx_g + 1 < len(grupos) and grupos[idx_g + 1][1][0][0] <= t):
                idx_g += 1
            if idx_g < len(grupos):
                g, ts = grupos[idx_g]
                if ts[0][0] - 0.05 <= t <= ts[-1][1] + 0.25:
                    atual = max([i for i, (a0, _) in enumerate(ts) if a0 <= t] or [0])
                    if bol:
                        lx, ly, larg = L.leg_x, bol["por_bloco"][k]["leg_y"], L.leg_larg   # fora de rosto e da bolinha
                    elif tela == "vertical":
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
                    if bol:
                        img = fx.legenda_fixa(g, atual, TAM_LEG_BOL, t - ts[atual][0])
                        anota_letra("legenda", TAM_LEG_BOL)
                    else:
                        img = fx.legenda(g, atual, larg, 86 if tela == "vertical" else 74, t - ts[atual][0])
                    if img.width > larg and not bol:                 # palavra comprida: encolhe pra não sair da zona segura
                        img = img.resize((larg, max(int(img.height * larg / img.width), 1)), Image.LANCZOS)
                    hh, ww = img.height, img.width
                    ly = min(ly, L.seguro[3] - hh / 2 - 4)     # nunca desce pra descrição do app
                    caixa_leg = (lx - ww / 2, ly - hh / 2, lx + ww / 2, ly + hh / 2)

                    def bate(c1, c2):
                        return not (c1[2] < c2[0] or c2[2] < c1[0] or c1[3] < c2[1] or c2[3] < c1[1])
                    teto = max(L.seguro[1], cb_y1 + 10)
                    obst_leg = list(cards_bx) + ([bol["box"]] + [tuple(r) for r in bol["por_bloco"][k]["nucleo"]]
                                                 if bol else [])
                    for cb in obst_leg:
                        if bate(caixa_leg, cb):
                            if cb[1] - 16 - hh >= teto:              # cabe acima do cartão
                                ly = cb[1] - 16 - hh / 2
                            elif cb[3] + 16 + hh <= L.seguro[3]:      # ou abaixo
                                ly = cb[3] + 16 + hh / 2
                            else:
                                ly = None
                                leg_tapada.append(t)
                                break
                            caixa_leg = (lx - ww / 2, ly - hh / 2, lx + ww / 2, ly + hh / 2)
                    if ly is not None and bol and any(bate(caixa_leg, o) for o in obst_leg):
                        ly = None                          # desviou e caiu em rosto ou na bolinha: não entra
                        leg_tapada.append(t)
                    if ly is not None:
                        if b["tipo"] == "eu" and cfg.get("principal_tem_legenda"):
                            # fundo escuro atrás da sua legenda: não mistura com a legenda gravada do original
                            fundo_l = Image.new("RGBA", (ww + 36, hh + 16), (0, 0, 0, 0))
                            ImageDraw.Draw(fundo_l).rounded_rectangle([0, 0, ww + 35, hh + 15], radius=22,
                                                                      fill=(0, 0, 0, 175))
                            fx.cola(quadro, fundo_l, lx, int(ly))
                        bx = fx.cola(quadro, img, lx, int(ly))
                        if bx:
                            textos.append(("legenda", t, bx))

        # --- loop: o fim emenda no 1º quadro
        if primeiro is None:
            primeiro = quadro.copy()
        if capa_quadro is None:
            capa_quadro = quadro.copy()            # capa = 1º quadro do react (com a caixa grande)
        if t > DUR_TOTAL - T_LOOP:
            k_ = fx.suave((t - (DUR_TOTAL - T_LOOP)) / T_LOOP)
            quadro = Image.blend(quadro, primeiro, k_)
        enc.stdin.write(quadro.tobytes())
    enc.stdin.close()
    enc.wait()

    # ---------------- capa e thumb
    salvas = [plataformas.limpa_imagem(c) for c in plataformas.salva_capa(capa_quadro, raiz, tela)]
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
           "blocos": [{"tipo": b["tipo"], "t0": b["t0"], "dur": b["dur"], "por_cima": bool(b["item"].get("por_cima")),
                       "funcao": b["item"].get("funcao", "")} for b in blocos],
           "inicio_react": T0, "avisos": avisos + aviso_tapada(leg_tapada), "funcoes": funcoes, "checagens": checagens,
           "perguntas": perguntas, "vereditos_fechados": vereditos_fechados,
           "textos_tela": textos_tela(cfg), "comentario_fixado": cfg.get("comentario_fixado", ""), "escolha": cfg.get("escolha"),
           "eventos": sorted(eventos), "seguro": L.seguro, "W": L.W, "H": L.H,
           "textos": [(k, round(t, 2), list(map(int, bx))) for k, t, bx in textos[::3]],
           "capa": cfg.get("capa", ""), "caixa": linhas_caixa, "plataformas": plataformas.lista(cfg),
           "saidas": [os.path.relpath(s, raiz) for s in saidas], "capas": [os.path.relpath(s, raiz) for s in salvas],
           "legenda_trocas": legenda_trocas, "letras": letras, "final": {"bloco": k_final, "t": t_final},
           "bolinha": ({"box": bol["box"], "centro": bol["centro"], "D": bol["D"], "recorte": bol["recorte"],
                        "nota": bol["nota"], "rostos": [list(map(int, r)) for r in bol["rostos"]],
                        "rostos_bloco": [[list(map(int, r)) for r in pb["rostos"]] for pb in bol["por_bloco"]],
                        "nucleo_bloco": [[list(map(int, r)) for r in pb["nucleo"]] for pb in bol["por_bloco"]],
                        "faixa": bol["faixa_box"], "dy": bol["dy"], "avisos": bol["avisos"],
                        "ui": bl.UI} if bol else None)}
    json.dump(reg, open(os.path.join(raiz, "render", "eventos.json"), "w"), ensure_ascii=False, indent=1)
    for s in saidas + salvas:
        print("ok", os.path.relpath(s, raiz))
    if bol and saidas:
        fl_ = bl.folha(saidas[0], os.path.join(raiz, "render", "conferencia_bolinha.jpg"), bol)
        if fl_:
            print("ok", os.path.relpath(fl_, raiz), "(olhe antes de postar: botões e textos do app desenhados por cima)")
    print(f"duração {DUR_TOTAL:.1f}s. Agora: python tools/medir.py {a.pasta}")


if __name__ == "__main__":
    main()
