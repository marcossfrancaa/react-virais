"""Layout "bolinha" (em pé): o original em tela cheia e você numa bolinha de tamanho fixo.

Tudo aqui é MEDIDO, não chutado:
- recorte da bolinha: do seu rosto na gravação, ao longo de todos os trechos usados (rosto.py), parado o vídeo todo;
- rostos do convidado no vídeo todo; a faixa de cima nunca corta testa (o original desce se precisar);
- lugar da bolinha: um canto livre, fora de rosto, faixa, legenda e da área dos botões e textos do TikTok e
  do Shorts; o mesmo lugar o vídeo todo. Não coube: tenta outro corte do original; ainda não: PARA e diz por quê.
- folha de conferência: quadros do vídeo pronto com os botões e textos do app desenhados por cima.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import efeitos as fx
import rosto
from comum import RECORTE, tamanho

DIAM = 260                      # tamanho fixo da bolinha (px num vídeo 1080x1920)
TOPO_FAIXA = 252                # logo abaixo das abas do app (zona segura começa em 240)
LARG_FAIXA = 780
# áreas do app (TikTok e Shorts somados) num vídeo 1080x1920: nada de texto ou bolinha aqui
ZOOM_MAX = 1.18               # quanto o original pode aproximar pra faixa não cortar testa
MIN_CARTAO = 170              # menor altura em que cartão, nota e pergunta ainda leem no celular
UI = [("abas e busca", (0, 0, 1080, 240)),
      ("botões da direita", (920, 700, 1080, 1720)),
      ("nome, descrição e música", (0, 1420, 1080, 1920))]


def _bate(a, b, folga=0):
    return not (a[2] + folga <= b[0] or b[2] + folga <= a[0] or a[3] + folga <= b[1] or b[3] + folga <= a[1])


def _bate_circ(cx, cy, r, b):
    nx, ny = min(max(cx, b[0]), b[2]), min(max(cy, b[1]), b[3])
    return (nx - cx) ** 2 + (ny - cy) ** 2 < r * r


def trecho_do_bloco(b):
    """De onde vem a imagem do original em cada bloco (segundos do original)."""
    it = b["item"]
    if b["tipo"] == "clipe":
        return [(b["de"], b["ate"])]
    if b["tipo"] == "eu":
        c = b["congela"]
        tr = [(max(c - 0.6, 0), c + 0.1)]
        if it.get("por_cima"):
            tr.append((max(c - b["dur"] * 0.5, 0), c))
        return tr
    return []


def trechos_usados(blocos, eu_arq):
    tp, te = [], []
    for b in blocos:
        it = b["item"]
        if b["tipo"] == "clipe":
            tp.append((b["de"], b["ate"]))
        elif b["tipo"] == "eu":
            c = b["congela"]
            tp.append((max(c - 0.6, 0), c + 0.1))
            if it.get("por_cima"):
                tp.append((max(c - b["dur"] * 0.5, 0), c))
            if b.get("audio") == eu_arq and b["de"] is not None:
                te.append((b["de"], b["ate"]))
    return tp, te


def _rostos_px(lista, w0, h0, Wp, Hp, pcx, pcy, mapa):
    out = []
    for (x, y, w, h, *_n) in lista:
        x0, y0 = mapa(x, y, w0, h0, Wp, Hp, pcx, pcy)
        x1, y1 = mapa(x + w, y + h, w0, h0, Wp, Hp, pcx, pcy)
        # cabeça inteira: o detector pega das sobrancelhas ao queixo; sobe ~45% pro cabelo, 8% nas laterais
        fw, fh = x1 - x0, y1 - y0
        out.append((x0 - fw * 0.10, y0 - fh * 0.35, x1 + fw * 0.10, y1 + fh * 0.10))
    return [b for b in out if b[2] > 0 and b[0] < Wp and b[3] > 0 and b[1] < Hp]


def prepara(cfg, L, blocos, principal, eu, w0, h0, reacao, mapa):
    """Mede tudo e decide. Volta um dict com o que o render precisa. Sai com motivo claro se não couber."""
    bc = cfg.get("bolinha") or {}
    D = int(bc.get("diametro", DIAM))
    R = D / 2 + 22                       # raio com anel, contorno e sombra
    avisos = []
    tp, te = trechos_usados(blocos, eu)
    if reacao and eu:
        te.append((reacao[0], reacao[1]))
    # ---- 1) recorte da sua gravação
    ew, eh = tamanho(eu)
    if bc.get("eu"):                     # na mão: [cx, cy, lado] de 0 a 1 (lado = fração da altura)
        cx, cy, lf = bc["eu"]
        lado = min(lf * eh, ew, eh)
        x0 = min(max(cx * ew - lado / 2, 0), ew - lado)
        y0 = min(max(cy * eh - lado / 2, 0), eh - lado)
        recorte, nota = (int(x0), int(y0), int(lado)), {"manual": True}
    else:
        try:
            recorte, nota, av = rosto.recorte_bolinha(eu, te, ew, eh)
            avisos += av
        except rosto.SemDetector as e:
            sys.exit(f"bolinha: não achei seu rosto na gravação ({e}). Informe na mão no react.json: "
                     '"bolinha": {"eu": [centro_x, centro_y, lado]} (0 a 1; lado = fração da altura; '
                     "cabeça inteira com folga em cima e um pouco de ombro)")
    RECORTE[eu] = recorte
    # ---- 2) rostos do convidado no vídeo todo
    if cfg.get("rostos_original") is not None:
        r_orig = [tuple(r) + (1.0,) for r in cfg["rostos_original"]]
        r_t = [(None, r) for r in r_orig]
    else:
        try:
            r_t = rosto.rostos_no_original(principal, tp, com_tempo=True)
            r_orig = [r for _, r in r_t]
        except rosto.SemDetector as e:
            sys.exit(f"bolinha: não deu pra achar os rostos do original ({e}). Informe na mão: "
                     '"rostos_original": [[x, y, w, h], ...] (0 a 1, um por rosto/posição)')
    if not r_orig:
        avisos.append("não achei rosto no original: confira se a bolinha e os textos não ficam em cima de ninguém")
    Wp, Hp = L.W, L.H
    enq = (cfg.get("enquadra") or {}).get("principal")
    if enq:
        pcx0, pcy = enq
    else:                                # o corte em pé segue o rosto principal (o maior, mediana no vídeo)
        if r_orig:
            maiores = sorted(r_orig, key=lambda r: -r[2] * r[3])[:max(1, len(r_orig) // 2)]
            pcx0 = float(np.median([r[0] + r[2] / 2 for r in maiores]))
        else:
            pcx0 = 0.5
        pcy = 0.45
    faixa_linhas = cfg.get("caixa") or fx.quebra(cfg.get("capa", ""), 22)
    if len(faixa_linhas) > 2:
        faixa_linhas = fx.quebra(" ".join(faixa_linhas), 22)[:2]
    etiqueta = cfg.get("etiqueta", "POLÊMICA")
    faixa_img, sp = fx.faixa_tv(etiqueta, faixa_linhas, LARG_FAIXA)
    fx0 = (L.seguro[0] + L.seguro[2]) // 2 - LARG_FAIXA // 2
    faixa_box = (fx0, TOPO_FAIXA, fx0 + LARG_FAIXA, TOPO_FAIXA + faixa_img.height - 2 * sp)
    leg_box = (L.seguro[0], L.leg_y - 70, L.seguro[2], L.seguro[3])
    tentativas = [pcx0] + [min(max(pcx0 + d, 0), 1) for d in (0.08, -0.08, 0.16, -0.16, 0.25, -0.25)]
    motivo = ""
    motivos = []
    ordem = ["direita", "esquerda"] if bc.get("lado", "direita") == "direita" else ["esquerda", "direita"]
    xs = {"direita": L.seguro[2] - R, "esquerda": L.seguro[0] + R}
    for pcx in dict.fromkeys(tentativas):
        rp0 = _rostos_px(r_orig, w0, h0, Wp, Hp, pcx, pcy, mapa)
        principais = [b for b in rp0 if (b[2] - b[0]) > Wp * 0.08] or rp0
        topo = min((b[1] for b in principais), default=Hp)
        # 1º: bolinha ao lado do rosto (o original só desce o que a faixa pedir);
        # 2º: "cabeçalho": o original desce mais e a bolinha ganha uma linha própria embaixo da faixa
        tentativas_z = []
        for modo in ("lado", "cabecalho"):
            alvo = faixa_box[3] + 26 if modo == "lado" else faixa_box[3] + 16 + 2 * R + 14
            # 1º aproxima o original (até ZOOM_MAX, ancorado em cima e centrado no rosto): o rosto desce sozinho;
            # o que faltar, o original desce e o topo é estendido com o fundo do próprio vídeo (nunca barra lisa).
            # Se a aproximação empurrar o rosto pra cima da bolinha, tenta menos zoom.
            zmax = min(ZOOM_MAX, alvo / topo) if alvo > topo and topo > 30 else 1.0
            tentativas_z += [(modo, alvo, z_) for z_ in dict.fromkeys([zmax, 1 + (zmax - 1) / 2, 1.0])]
        for modo, alvo, z in tentativas_z:
            zx0 = 0.0
            if z > 1.001:
                cxf = float(np.median([(b_[0] + b_[2]) / 2 for b_ in principais])) if principais else Wp / 2
                zx0 = min(max(cxf - Wp / (2 * z), 0), Wp - Wp / z)
            rz = [((a - zx0) * z, b * z, (c - zx0) * z, d * z) for a, b, c, d in rp0]
            topo_z = min((b_[1] for b_, o_ in zip(rz, rp0) if o_ in principais), default=Hp)
            dy = max(0, int(alvo - topo_z))
            if dy > Hp * 0.26:
                motivo = f"o rosto do original fica alto demais (precisaria descer {dy}px)"
                continue
            rp = [(a, b + dy, c, d + dy) for a, b, c, d in rz]
            proib = [("rosto do original", b) for b in rp] + [("faixa", faixa_box), ("legenda", leg_box)] + UI
            lugar = bc.get("lugar")
            cand = []
            if isinstance(lugar, (list, tuple)):
                cand = [(float(lugar[0]), float(lugar[1]))]
            else:
                y_ini, y_fim = faixa_box[3] + 16 + R, leg_box[1] - 16 - R
                if modo == "cabecalho":
                    y_fim = y_ini
                for y in np.arange(y_ini, y_fim + 1, 12):
                    for lado in ordem:
                        cand.append((xs[lado], float(y)))
            achou, pior = None, None
            for cx, cy in cand:
                bate = [n for n, b in proib if _bate_circ(cx, cy, R, b)]
                if cx - R < L.seguro[0] - 2 or cx + R > L.seguro[2] + 2 or cy - R < L.seguro[1] or cy + R > L.seguro[3]:
                    bate.append("zona segura")
                if not bate:
                    achou = (cx, cy)
                    break
                if pior is None or len(bate) < len(pior[1]):
                    pior = ((cx, cy), bate)
            if not achou:
                motivo = "nenhum canto livre: " + (", ".join(sorted(set(pior[1]))) if pior else "sem lugar")
                if os.environ.get("BOLINHA_DEBUG"):
                    print("  debug", modo, pcx, dy, motivo)
                continue
            if pcx != pcx0:
                avisos.append(f"reenquadrei o original pra bolinha caber (centro {pcx0:.2f} -> {pcx:.2f})")
            if modo == "cabecalho":
                avisos.append(f"rosto do original grande pra bolinha caber do lado: o original desceu {dy}px e a "
                              "bolinha ficou numa linha embaixo da faixa")
            if dy:
                avisos.append(f"o topo do original foi estendido {dy}px com o fundo do próprio vídeo (confira a emenda "
                              "na folha de conferência)")
            cx, cy = achou
            bol_box = (int(cx - D / 2), int(cy - D / 2), int(cx + D / 2), int(cy + D / 2))
            # por bloco: onde o rosto está NAQUELE trecho (o original muda de enquadramento ao longo do vídeo)
            def zona(rostos_b):
                obst = rostos_b + [(cx - R, cy - R, cx + R, cy + R)]
                y_a, y_b = faixa_box[3] + 20, L.seguro[3]
                ys = sorted({y_a, y_b} | {int(min(max(o[1] - 18, y_a), y_b)) for o in obst} |
                            {int(min(max(o[3] + 18, y_a), y_b)) for o in obst})
                livres = []
                for a_, b_ in zip(ys, ys[1:]):
                    fx_ = (L.seguro[0], a_ + 1, L.seguro[2], b_ - 1)
                    if b_ - a_ > 40 and not any(_bate(fx_, o) for o in obst):
                        if livres and a_ <= livres[-1][1] + 1:
                            livres[-1] = (livres[-1][0], b_)
                        else:
                            livres.append((a_, b_))
                lv = max(livres, key=lambda z: z[1] - z[0]) if livres else None
                if lv and lv[1] - lv[0] < MIN_CARTAO:
                    lv = None
                cede = False
                if lv is None:
                    # sem lugar embaixo do rosto: o cartão entra NO LUGAR DA FAIXA (ela sai enquanto ele aparece),
                    # acima do rosto e da bolinha
                    teto_r = min([o[1] for o in obst] + [L.seguro[3]])
                    alt_ = (L.seguro[1] + 6, int(teto_r) - 12)
                    if alt_[1] - alt_[0] >= MIN_CARTAO:
                        lv, cede = alt_, True
                ly = None
                # a legenda pode passar no queixo/pescoço, nunca nos olhos e na boca: usa o rosto "de dentro"
                nucleo = [(o[0] + (o[2] - o[0]) * 0.08, o[1] + (o[3] - o[1]) * 0.21, o[2] - (o[2] - o[0]) * 0.08,
                           o[3] - (o[3] - o[1]) * 0.17) for o in rostos_b] + [(cx - R, cy - R, cx + R, cy + R)]
                for y in [L.leg_y + k_ * 10 for k_ in range(0, 8)] + [L.leg_y - k_ * 10 for k_ in range(1, 80)]:
                    c_ = (L.seguro[0], y - 52, L.seguro[2], y + 52)
                    if c_[1] < faixa_box[3] + 10 or c_[3] > L.seguro[3]:
                        continue
                    if not any(_bate(c_, o) for o in nucleo):
                        ly = y
                        break
                return lv, ly, cede
            por_bloco, falta = [], []
            # a pergunta final fica sozinha por cima do original escurecido: não precisa de lugar sem rosto
            k_ult_pergunta = max([i for i, b_ in enumerate(blocos) if b_["tipo"] == "eu" and
                                  (b_["item"].get("pergunta") or b_["item"].get("veredito"))] or [-1])
            for kb, b_ in enumerate(blocos):
                trs = trecho_do_bloco(b_)
                rb = [r for t_, r in r_t if t_ is None or any(a - 0.3 <= t_ <= z + 0.3 for a, z in trs)] if trs else []
                rbp = [((a - zx0) * z, b * z + dy, (c - zx0) * z, d * z + dy)
                       for a, b, c, d in _rostos_px(rb, w0, h0, Wp, Hp, pcx, pcy, mapa)]
                lv, ly, cede = zona(rbp)
                it_ = b_["item"]
                if lv is None and kb != k_ult_pergunta and any(it_.get(c_) for c_ in ("cartao", "nota", "pergunta", "veredito")):
                    falta.append(f"bloco {kb + 1}: sem lugar sem rosto pro cartão/nota/pergunta")
                if ly is None and b_["tipo"] in ("clipe", "eu"):
                    falta.append(f"bloco {kb + 1}: a legenda cairia no rosto")
                nuc = [(o[0] + (o[2] - o[0]) * 0.08, o[1] + (o[3] - o[1]) * 0.21, o[2] - (o[2] - o[0]) * 0.08,
                        o[3] - (o[3] - o[1]) * 0.17) for o in rbp]
                por_bloco.append({"livre": lv, "leg_y": ly if ly is not None else L.leg_y, "rostos": rbp, "nucleo": nuc,
                                  "faixa_cede": cede})
            if falta:
                motivo = "; ".join(falta[:3])
                motivos.append(motivo)
                if os.environ.get("BOLINHA_DEBUG"):
                    print("  debug", modo, pcx, dy, motivo)
                continue
            livre = max((p_["livre"] for p_ in por_bloco if p_["livre"]), key=lambda z: z[1] - z[0], default=None)
            leg_y, leg_livre = L.leg_y, True
            return {"D": D, "R": R, "recorte": recorte, "nota": nota, "pcx": pcx, "pcy": pcy, "dy": dy,
                    "faixa": faixa_img, "faixa_sombra": sp, "faixa_box": faixa_box, "etiqueta": etiqueta,
                    "faixa_linhas": faixa_linhas, "centro": (cx, cy), "box": bol_box, "livre": livre,
                    "rostos": rp, "avisos": avisos, "modo": modo, "leg_y": leg_y, "leg_livre": leg_livre, "por_bloco": por_bloco,
                    "zoom": (z, zx0)}
    motivos.append(motivo)
    sys.exit(f"bolinha: não coube sem cobrir rosto ou texto ({'; '.join(dict.fromkeys(m for m in motivos if m))}). Saídas: escolher outro trecho do original, "
             'informar "bolinha": {"lugar": [x, y]} ou um original com mais espaço em volta do rosto.')


def estende_topo(rp, dy):
    """Original desce dy px e o espaço de cima é preenchido com o FUNDO DO PRÓPRIO VÍDEO: o topo espelhado,
    bem borrado e escurecido aos poucos pra cima, com a emenda dissolvida. Nunca barra lisa."""
    H, W = rp.shape[:2]
    if dy <= 0:
        return rp
    alt = min(H, max(dy + 80, 160))
    faixa = Image.fromarray(np.ascontiguousarray(rp[:alt][::-1]))
    peq = faixa.resize((max(W // 8, 2), max(alt // 8, 2)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3))
    ext = np.asarray(peq.resize((W, alt), Image.BICUBIC)).astype(np.float32)
    ext = ext[alt - dy - 80 if alt - dy - 80 > 0 else 0:][:dy + 80]
    if ext.shape[0] < dy + 80:
        ext = np.concatenate([np.repeat(ext[:1], dy + 80 - ext.shape[0], axis=0), ext])
    luz = np.linspace(0.62, 0.9, dy + 80)[:, None, None]
    ext = ext * luz
    out = np.empty_like(rp)
    out[dy:] = rp[:H - dy]
    out[:dy] = ext[:dy].astype(np.uint8)
    # emenda: 80 px em que o vídeo aparece aos poucos por cima da extensão
    k = np.linspace(0, 1, 80)[:, None, None] ** 1.5
    a, b = dy, min(dy + 80, H)
    out[a:b] = (rp[:b - a].astype(np.float32) * k[:b - a] + ext[dy:dy + (b - a)] * (1 - k[:b - a])).astype(np.uint8)
    return out


def nivel_voz(arq):
    """Volume da sua voz (0..1) a cada 1/50 s da gravação, pro anel amarelo acompanhar a fala."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", arq, "-ac", "1", "-ar", "8000", "-f", "f32le", "-"],
                       capture_output=True).stdout
    x = np.frombuffer(p, np.float32)
    if not len(x):
        return np.zeros(1), 50
    jan = 160
    n = len(x) // jan
    e = np.sqrt((x[:n * jan].reshape(n, jan) ** 2).mean(axis=1))
    ref = np.percentile(e, 95) or 1e-4
    v = np.clip((e - ref * 0.12) / (ref * 0.88), 0, 1)
    # suaviza (ataque rápido, soltura de 0,15 s): nada piscando
    out = np.zeros_like(v)
    a = 0.0
    for i, s in enumerate(v):
        a = s if s > a else a * 0.87 + s * 0.13
        out[i] = a
    return out, 50


def folha(video, saida, info, n=8):
    """Folha de conferência: n quadros do vídeo pronto com as áreas do app (TikTok e Shorts) por cima,
    os rostos medidos e a bolinha. É o que se olha antes de entregar."""
    from comum import duracao
    dur = duracao(video)
    ims = []
    for i in range(n):
        t = dur * (i + 0.5) / n
        png = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1",
                              "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
        if not png:
            continue
        import io
        im = Image.open(io.BytesIO(png)).convert("RGB")
        d = ImageDraw.Draw(im, "RGBA")
        for nome, b in UI:
            d.rectangle(b, fill=(255, 0, 80, 70), outline=(255, 0, 80, 255), width=4)
        # ícones simulados do app na coluna da direita
        for k, y in enumerate((820, 980, 1140, 1300, 1460)):
            d.ellipse([968, y, 1048, y + 80], outline=(255, 255, 255, 230), width=5)
        for b in info["rostos"][:12]:
            d.rectangle([int(v) for v in b], outline=(0, 220, 255, 200), width=3)
        d.ellipse(info["box"], outline=(0, 255, 90, 255), width=5)
        d.text((24, 1880), f"{t:.1f}s", fill=(255, 255, 255, 255), font=fx.fonte(34))
        ims.append(im.resize((360, 640)))
    if not ims:
        return None
    cols = 4
    rows = (len(ims) + cols - 1) // cols
    g = Image.new("RGB", (cols * 360, rows * 640), (0, 0, 0))
    for i, im in enumerate(ims):
        g.paste(im, ((i % cols) * 360, (i // cols) * 640))
    g.save(saida, quality=88)
    return saida
