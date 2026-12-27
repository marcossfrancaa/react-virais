"""Animações desenhadas em Python (PIL), quadro a quadro. Nada de imagem de IA, nada de template de terceiros.

O que tem aqui (é o que os canais de react/comentário que mais crescem nos EUA usam; ver referencias/efeitos-eua.md):
- caixa_jornal: caixa branca de recorte de jornal (borda rasgada, sombra), letra preta enorme e a última
  linha com marca-texto amarelo que "passa" na hora que aparece. Entra com pop.
- pilula: etiqueta pequena (PAUSEI, PONTO 1/3, FATO...).
- circulo: círculo vermelho desenhado à mão em volta de um detalhe + seta + rótulo (no congelamento).
- cartao: cartão de checagem (versículo, lei, número) com a fonte embaixo. Só com fato verdadeiro.
- carimbo: carimbo do veredito (CONCORDO / DISCORDO / VERDADE / EXAGERO) que cai com tremida.
- legenda: 1 a 3 palavras por vez, amarela com contorno preto, palavra falada dá um pulinho.
- utilidades: easing, tremida, flash, zoom (punch-in), colar com escala.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from comum import fonte, fonte_cond, fonte_texto

AMARELO = (255, 212, 0)          # 0xFFD400, o amarelo aprovado
VERMELHO = (235, 30, 45)
PRETO = (12, 12, 12)
BRANCO = (255, 255, 255)
PAPEL = (250, 249, 244)


# ------------------------------------------------------------------ tempo
def suave(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def sai_rapido(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def pop(t, dur=0.35):
    """Escala de entrada com 'pulinho': 0 -> 1.08 -> 1."""
    if t <= 0:
        return 0.0
    if t >= dur:
        return 1.0
    x = t / dur
    return sai_rapido(x) * (1 + 0.08 * math.sin(x * math.pi))


def tremida(t, forca=10, dur=0.3, semente=1):
    if t < 0 or t > dur:
        return 0, 0
    k = (1 - t / dur) * forca
    r = random.Random(int(t * 1000) + semente)
    return int(r.uniform(-k, k)), int(r.uniform(-k, k))


# ------------------------------------------------------------------ texto
def _tam_texto(d, txt, f, contorno=0):
    b = d.textbbox((0, 0), txt, font=f, stroke_width=contorno)
    return b[2] - b[0], b[3] - b[1], b[0], b[1]


def ajusta_fonte(linhas, larg_max, tam_max, tam_min=34, contorno=0):
    img = Image.new("L", (10, 10))
    d = ImageDraw.Draw(img)
    tam = tam_max
    while tam > tam_min:
        f = fonte(tam)
        if max(_tam_texto(d, ln, f, contorno)[0] for ln in linhas) <= larg_max:
            return f
        tam -= 2
    return fonte(tam_min)


def quebra(texto, n_max=18):
    """Quebra uma frase em linhas curtas (até n_max letras)."""
    linhas, atual = [], ""
    for p in texto.split():
        if atual and len(atual) + 1 + len(p) > n_max:
            linhas.append(atual)
            atual = p
        else:
            atual = (atual + " " + p).strip()
    if atual:
        linhas.append(atual)
    return linhas


_FRACAS_Q = {"a", "o", "as", "os", "e", "é", "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas", "um",
             "uma", "que", "se", "pra", "para", "por", "com", "sem", "ao", "à", "mas", "ou", "nem", "seu", "sua",
             "the", "a", "an", "of", "to", "in", "and", "or", "y", "el", "la", "con", "como"}


def quebra_sentido(texto, n_max=18, n_linhas=None):
    """Quebra por sentido: linhas equilibradas, nenhuma palavra sozinha na última linha, e linha não termina
    em palavra fraca ("de", "ou", "como"...) se der pra evitar. Testa todas as divisões e fica com a melhor."""
    ws = texto.split()
    if not ws:
        return []
    n = len(ws)
    melhor = None

    def custo(lins):
        lens = [len(" ".join(l)) for l in lins]
        if max(lens) > n_max:
            return 1e9
        c = (max(lens) - min(lens)) * 0.6 + len(lins) * 4
        for i, l in enumerate(lins):
            if len(l) == 1 and len(lins) > 1:
                c += 14
            if i < len(lins) - 1 and l[-1].lower().strip(",.:;!?") in _FRACAS_Q:
                c += 9
            if i < len(lins) - 1 and l[-1][-1:] in ",.:;":
                c -= 3                     # quebra boa: depois de vírgula ou dois-pontos
            if i > 0 and l[0].lower() in ("ou", "or", "o", "mas", "but", "pero"):
                c -= 5                     # quebra boa: antes do "ou" (cada lado da escolha numa linha)
        return c
    from itertools import combinations
    ks = [n_linhas] if n_linhas else range(1, min(n, 5) + 1)
    for k in ks:
        for cortes in combinations(range(1, n), k - 1):
            idx = (0,) + cortes + (n,)
            lins = [ws[idx[i]:idx[i + 1]] for i in range(k)]
            c = custo(lins)
            if melhor is None or c < melhor[0]:
                melhor = (c, lins)
    if melhor is None or melhor[0] >= 1e9:
        return quebra(texto, n_max)
    return [" ".join(l) for l in melhor[1]]


# ------------------------------------------------------------------ peças
def _borda_rasgada(w, h, semente, passo=14, amp=9):
    r = random.Random(semente)
    pts = []
    x = 0
    while x < w:                                  # topo
        pts.append((x, r.uniform(0, amp)))
        x += passo * r.uniform(0.6, 1.4)
    pts.append((w, r.uniform(0, amp)))
    y = 0
    while y < h:                                  # direita
        pts.append((w - r.uniform(0, amp * 0.4), y))
        y += passo * 2
    x = w
    while x > 0:                                  # base
        pts.append((x, h - r.uniform(0, amp)))
        x -= passo * r.uniform(0.6, 1.4)
    pts.append((0, h - r.uniform(0, amp)))
    y = h
    while y > 0:                                  # esquerda
        pts.append((r.uniform(0, amp * 0.4), y))
        y -= passo * 2
    return pts


def caixa_jornal(linhas, largura, tam_max=104, marca=1.0, semente=7, pad=None):
    """Recorte de jornal: papel branco rasgado, sombra leve, letra preta grossa enorme.
    A última linha (a pergunta) ganha marca-texto amarelo; marca (0-1) é quanto dele já passou."""
    linhas = [ln.upper() for ln in linhas if ln.strip()]
    pad_x, pad_y, gap = int(largura * 0.045), int(largura * 0.04), int(largura * 0.012)
    if pad:
        pad_x, pad_y = pad
    f = ajusta_fonte(linhas, largura - 2 * pad_x - 20, tam_max)
    tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
    medidas = [_tam_texto(tmp, ln, f) for ln in linhas]
    alt_ln = max(m[1] for m in medidas) + int(f.size * 0.18)
    h = 2 * pad_y + len(linhas) * alt_ln + (len(linhas) - 1) * gap
    sombra_off = int(largura * 0.012)
    W, H = largura + 3 * sombra_off, h + 3 * sombra_off
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    forma = _borda_rasgada(largura, h, semente)
    som = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(som).polygon([(x + sombra_off * 1.6, y + sombra_off * 1.8) for x, y in forma], fill=(0, 0, 0, 110))
    img = Image.alpha_composite(img, som.filter(ImageFilter.GaussianBlur(sombra_off)))
    d = ImageDraw.Draw(img)
    d.polygon(forma, fill=PAPEL + (255,))
    r = random.Random(semente)                    # textura leve de papel
    for _ in range(int(largura * h / 900)):
        x, y = r.randrange(6, largura - 6), r.randrange(6, h - 6)
        d.point((x, y), fill=(225, 222, 212, 255))
    y = pad_y
    for i, (ln, (tw, th, ox, oy)) in enumerate(zip(linhas, medidas)):
        x = (largura - tw) // 2
        if i == len(linhas) - 1 and marca > 0:
            mx0, mx1 = x - 14, x + tw + 14
            d.rectangle([mx0, y + int(alt_ln * 0.08), mx0 + (mx1 - mx0) * min(marca, 1.0), y + alt_ln - 2],
                        fill=AMARELO + (255,))
        d.text((x - ox, y - oy + int(f.size * 0.09)), ln, font=f, fill=PRETO)
        y += alt_ln + gap
    return img


def faixa(linhas, tam=52, larg_max=1100, marca=1.0, semente=7):
    """Faixa estreita pro vídeo deitado: o mesmo recorte de jornal, só do tamanho do texto."""
    linhas = [ln.upper() for ln in linhas if ln.strip()]
    tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
    f = ajusta_fonte(linhas, larg_max - 60, tam)
    tw = max(_tam_texto(tmp, ln, f)[0] for ln in linhas)
    pad_x, pad_y = int(f.size * 0.6), int(f.size * 0.28)
    return caixa_jornal(linhas, tw + 2 * pad_x + 30, f.size, marca, semente, pad=(pad_x, pad_y))


class Tarja:
    """Tarja de telejornal pro vídeo deitado: barra fina de ponta a ponta embaixo da tela.
    Etiqueta vermelha à esquerda, frase preta grossa em papel branco com marca-texto amarelo,
    e embaixo uma linha escura com o contexto passando (letreiro). Sem logo de emissora nenhuma."""

    def __init__(self, largura, rotulo="REACT", contexto="", alt=96, alt_letreiro=40):
        self.W, self.alt, self.alt_l = largura, alt, alt_letreiro
        self.rot = pilula(rotulo, int(alt * 0.36), fundo=VERMELHO, cor=BRANCO) if rotulo else None
        self.f = fonte(int(alt * 0.5))
        self.fl = fonte(int(alt_letreiro * 0.55))
        self.contexto = contexto.upper()
        self._letreiro = None
        if self.contexto:
            tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
            txt = self.contexto + "   •   "
            _, th, ox, oy = _tam_texto(tmp, txt, self.fl)
            tw = int(math.ceil(self.fl.getlength(txt)))       # largura com os espaços do fim
            peca = Image.new("RGBA", (tw, alt_letreiro), (0, 0, 0, 0))
            ImageDraw.Draw(peca).text((0, (alt_letreiro - th) // 2 - oy), txt, font=self.fl, fill=BRANCO)
            reps = largura // tw + 2
            self._letreiro = Image.new("RGBA", (tw * reps, alt_letreiro), (0, 0, 0, 0))
            for i in range(reps):
                self._letreiro.paste(peca, (i * tw, 0))
            self._passo = tw
        self._cache = {}

    @property
    def altura(self):
        return self.alt + (self.alt_l if self.contexto else 0)

    def _barra(self, texto, marca):
        chave = (texto, round(marca, 2))
        if chave in self._cache:
            return self._cache[chave]
        W, h = self.W, self.alt
        img = Image.new("RGBA", (W, h), PAPEL + (255,))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, 5], fill=VERMELHO + (255,))                 # filete vermelho em cima
        x = 70
        if self.rot:
            img.paste(self.rot, (x, (h - self.rot.height) // 2 + 2), self.rot)
            x += self.rot.width + 28
        larg_txt = W - x - 70
        f = ajusta_fonte([texto.upper()], larg_txt, self.f.size, 30)
        tw, th, ox, oy = _tam_texto(d, texto.upper(), f)
        y = (h - th) // 2 - oy + 3
        if marca > 0:
            d.rectangle([x - 10, h * 0.2, x - 10 + (tw + 20) * min(marca, 1.0), h * 0.86], fill=AMARELO + (255,))
        d.text((x - ox, y), texto.upper(), font=f, fill=PRETO)
        if len(self._cache) > 40:
            self._cache.clear()
        self._cache[chave] = img
        return img

    def quadro(self, texto, t, marca=1.0):
        out = Image.new("RGBA", (self.W, self.altura), (0, 0, 0, 0))
        out.paste(self._barra(texto, marca), (0, 0))
        if self.contexto:
            fundo = Image.new("RGBA", (self.W, self.alt_l), (18, 18, 22, 235))
            off = int(t * 90) % self._passo                               # letreiro andando 90 px/s
            fundo.alpha_composite(self._letreiro.crop((off, 0, off + self.W, self.alt_l)))
            out.paste(fundo, (0, self.alt))
        return out


def pilula(texto, tam=40, fundo=VERMELHO, cor=BRANCO):
    f = fonte(tam)
    tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
    tw, th, ox, oy = _tam_texto(tmp, texto.upper(), f)
    pad = int(tam * 0.45)
    img = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=img.height // 2, fill=fundo + (255,))
    d.text((pad - ox, pad - oy), texto.upper(), font=f, fill=cor)
    return img


def circulo(img, cx, cy, r, prog, rotulo=None, semente=3, y_min=20):
    """Desenha (com prog 0-1) um círculo vermelho 'à mão' em volta de (cx, cy), seta e rótulo."""
    if prog <= 0:
        return img
    d = ImageDraw.Draw(img)
    rr = random.Random(semente)
    n = 64
    fim = int(n * 1.12 * min(prog / 0.7, 1.0))
    pts = []
    for i in range(fim + 1):
        a = -math.pi / 2 + 2 * math.pi * i / n
        k = 1 + 0.05 * math.sin(i * 0.7) + rr.uniform(-0.015, 0.015)
        pts.append((cx + r * k * 1.15 * math.cos(a), cy + r * k * math.sin(a)))
    if len(pts) > 1:
        d.line(pts, fill=VERMELHO, width=max(8, r // 12), joint="curve")
    if prog > 0.7 and rotulo:
        p = pilula(rotulo, 44)
        a = min((prog - 0.7) / 0.3, 1.0)
        s = max(pop(a * 0.35), 0.01)
        p = p.resize((max(1, int(p.width * s)), max(1, int(p.height * s))))
        x = int(min(max(cx - p.width / 2, 20), img.width - p.width - 20))
        y = int(cy - r - p.height - 50)
        if y < y_min:
            y = int(cy + r + 50)
        # seta do rótulo até o círculo
        ay = y + p.height if y < cy else y
        d.line([(cx, ay), (cx, cy - r if y < cy else cy + r)], fill=VERMELHO, width=8)
        img.paste(p, (x, y), p)
    return img


def risco(img, p0, p1, prog, cor=VERMELHO, larg=14, semente=5):
    """Risca à mão (marca-texto) de p0 até p1, aparecendo com prog 0-1. Serve pra riscar ou sublinhar."""
    if prog <= 0:
        return img
    d = ImageDraw.Draw(img)
    rr = random.Random(semente)
    n = 40
    fim = max(2, int(n * min(prog, 1.0)))
    (x0, y0), (x1, y1) = p0, p1
    pts = []
    for i in range(fim + 1):
        k = i / n
        onda = math.sin(k * math.pi * 3) * larg * 0.35 + rr.uniform(-1.5, 1.5)
        pts.append((x0 + (x1 - x0) * k, y0 + (y1 - y0) * k + onda))
    d.line(pts, fill=cor, width=larg, joint="curve")
    return img


def moldura(arr, w, h, raio=26, borda=6):
    """Sua tela pequena no canto: cantos arredondados, borda branca e sombra. Devolve RGBA."""
    img = Image.fromarray(np.ascontiguousarray(arr)).resize((w, h), Image.BILINEAR)
    m = 24
    out = Image.new("RGBA", (w + 2 * borda + 2 * m, h + 2 * borda + 2 * m), (0, 0, 0, 0))
    sombra = Image.new("L", out.size, 0)
    ImageDraw.Draw(sombra).rounded_rectangle([m + 6, m + 10, m + w + 2 * borda + 6, m + h + 2 * borda + 10],
                                             radius=raio + borda, fill=150)
    sombra = sombra.filter(ImageFilter.GaussianBlur(12))
    out.paste((0, 0, 0, 255), (0, 0), sombra)
    ImageDraw.Draw(out).rounded_rectangle([m, m, m + w + 2 * borda, m + h + 2 * borda], radius=raio + borda,
                                          fill=BRANCO + (255,))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=raio, fill=255)
    out.paste(img, (m + borda, m + borda), mask)
    return out


def cartao(titulo, texto, fonte_txt, largura):
    """Cartão de checagem: faixa amarela com o título, texto do fato e a fonte embaixo."""
    pad = int(largura * 0.05)
    ft, fx, fs = fonte(int(largura * 0.075)), fonte(int(largura * 0.062)), fonte(int(largura * 0.036))
    linhas = quebra(texto, 24)
    tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
    alt_t = _tam_texto(tmp, titulo.upper(), ft)[1] + 2 * pad // 2
    alt_ln = int(fx.size * 1.3)
    alt_f = int(fs.size * 1.6) if fonte_txt else 0
    h = alt_t + pad + len(linhas) * alt_ln + alt_f + pad
    img = Image.new("RGBA", (largura, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, largura - 1, h - 1], radius=28, fill=BRANCO + (250,))
    d.rounded_rectangle([0, 0, largura - 1, alt_t + 10], radius=28, fill=AMARELO + (255,))
    d.rectangle([0, alt_t - 18, largura - 1, alt_t + 10], fill=AMARELO + (255,))
    tw, th, ox, oy = _tam_texto(d, titulo.upper(), ft)
    d.text(((largura - tw) // 2 - ox, (alt_t + 10 - th) // 2 - oy), titulo.upper(), font=ft, fill=PRETO)
    y = alt_t + 10 + pad // 2
    for ln in linhas:
        d.text((pad, y), ln, font=fx, fill=PRETO)
        y += alt_ln
    if fonte_txt:
        d.text((pad, y + 6), "Fonte: " + fonte_txt, font=fs, fill=(90, 90, 90))
    return img


MIN_LETRA = 34      # menor letra legível no celular (px num quadro 1080x1920); o medir.py reprova abaixo disso
MIN_FATO = 42       # menor letra do fato de um cartão


def _corte_medido(ws, fnt, larg, n_max=3, estrito=False):
    """Melhor quebra em até n_max linhas pela largura medida e pelo sentido (nenhuma linha acaba em palavra
    fraca, prefere quebrar em pontuação, linhas parecidas)."""
    from itertools import combinations
    tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
    mede = lambda t: tmp.textbbox((0, 0), t, font=fnt)[2]   # noqa: E731
    melhor = None
    for n in range(1, min(n_max, len(ws)) + 1):
        for cortes in combinations(range(1, len(ws)), n - 1):
            idx = (0,) + cortes + (len(ws),)
            lin = [" ".join(ws[idx[a]:idx[a + 1]]) for a in range(n)]
            larg_ = [mede(l) for l in lin]
            if max(larg_) > larg:
                continue
            c = n * 120 + (max(larg_) - min(larg_)) * 0.3
            if estrito and any(ws[idx[a] - 1].lower().strip(",.:;") in _FRACAS_Q or idx[a + 1] - idx[a] == 1
                               for a in range(1, n)):
                continue
            for a in range(1, n):
                ult = ws[idx[a] - 1]
                if ult.lower().strip(",.:;") in _FRACAS_Q:
                    c += 400
                if ult[-1] in ".,:;":
                    c -= 150
                if idx[a + 1] - idx[a] == 1:
                    c += 500                        # palavra sozinha na linha
            if melhor is None or c < melhor[0]:
                melhor = (c, lin)
        if melhor:
            break
    return melhor[1] if melhor else None


def cartao_largo(titulo, texto, fonte_txt, largura=780, alt_max=None):
    """Cartão baixo e largo (pro lugar da faixa): título numa etiqueta amarela, o fato em até 3 linhas e a
    fonte, nunca abaixo da letra mínima. Sem altura pra fonte embaixo, ela sobe pra linha do título. Se nem
    assim couber, sai na letra mínima e img.info["alt_ok"] fica False (o medir.py reprova: corte palavras)."""
    pad = 14
    tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
    mede = lambda t, f: tmp.textbbox((0, 0), t, font=f)[2]   # noqa: E731
    ws = texto.split()
    ft, fs = fonte(36), fonte_texto(MIN_LETRA, 700)
    _, th_ = _altura_maiusc(ft)
    eh = int(th_ * 2.0)
    tw = mede(titulo.upper(), ft) + 36
    fonte_lin = ("Fonte: " + fonte_txt) if fonte_txt else ""
    lin_fonte = _corte_medido(fonte_lin.split(), fs, largura - 2 * pad, 2) if fonte_lin else []
    fonte_no_topo_cabe = bool(fonte_lin) and tw + 24 + mede(fonte_lin, fs) <= largura - 2 * pad
    alt_max = None if alt_max is None else alt_max - 12          # a sombra de baixo (a margem transparente pode sobrar)
    escolha = None
    tentativas = [(t_, True) for t_ in range(54, MIN_FATO - 1, -2)] + [(MIN_FATO, False)]
    for tam_, estr in tentativas:                # primeiro sem quebra feia (linha acabando em "de"); só no fim aceita
        fx_ = fonte_texto(tam_, 800)
        linhas = _corte_medido(ws, fx_, largura - 2 * pad, 3, estrito=estr)
        if not linhas:
            continue
        xa, _ = _altura_maiusc(fx_)
        passo = int(tam_ * 1.12)
        base = pad + eh + 10 + passo * len(linhas) + pad
        alt_baixo = int(fs.size * 1.2) * len(lin_fonte) + 6 if lin_fonte else 0
        for topo in ((False, True) if fonte_no_topo_cabe else (False,)):
            h = base + (0 if topo else alt_baixo)
            if escolha is None or (escolha[4] > (alt_max or 0) and h < escolha[4]) or alt_max is None or h <= alt_max:
                escolha = (fx_, linhas, xa, passo, h, topo)
            if alt_max is None or h <= alt_max:
                break
        if alt_max is None or escolha[4] <= alt_max:
            break
    if escolha is None:
        fx_ = fonte_texto(MIN_FATO, 800)
        linhas = quebra(texto, 30)
        xa, _ = _altura_maiusc(fx_)
        passo = int(MIN_FATO * 1.12)
        escolha = (fx_, linhas, xa, passo, pad + eh + 10 + passo * len(linhas) + pad, fonte_no_topo_cabe)
    fx_, linhas, xa, passo, h, topo = escolha
    img = Image.new("RGBA", (largura, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, largura - 1, h - 1], radius=CANTO, fill=BRANCO + (255,), outline=ESCURO + (255,), width=CONTORNO)
    d.rounded_rectangle([pad, pad, pad + tw, pad + eh], radius=10, fill=AMARELO + (255,))
    _txt_meio(d, pad + tw / 2, pad + eh / 2, titulo.upper(), ft, PRETO)
    if topo:
        fa, _ = _altura_maiusc(fs)
        d.text((largura - pad, pad + eh / 2 + fa / 2), fonte_lin, font=fs, fill=(80, 82, 88), anchor="rs")
    y = pad + eh + 10
    for ln in linhas:
        d.text((pad, y + xa + (passo - xa) // 2 - 2), ln, font=fx_, fill=PRETO, anchor="ls")
        y += passo
    if not topo:
        y += 6
        for ln in lin_fonte:
            d.text((pad, y + int(fs.size * 0.9)), ln, font=fs, fill=(80, 82, 88), anchor="ls")
            y += int(fs.size * 1.2)
    out, pad_s = _sombra(img, desl=6, raio=8)
    out.info["pad"] = pad_s - 6
    out.info["letra_min"] = min(fx_.size, fs.size if fonte_lin else 999, ft.size)
    out.info["alt_ok"] = alt_max is None or h <= alt_max
    return out


def carimbo(texto, tam=120, cor=VERMELHO):
    f = fonte(tam)
    tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
    tw, th, ox, oy = _tam_texto(tmp, texto.upper(), f)
    pad = int(tam * 0.35)
    base = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([4, 4, base.width - 5, base.height - 5], radius=18, outline=cor + (255,), width=12)
    d.text((pad - ox, pad - oy), texto.upper(), font=f, fill=cor + (255,))
    r = random.Random(len(texto))
    px = base.load()
    for _ in range(base.width * base.height // 60):           # falhas de tinta
        x, y = r.randrange(base.width), r.randrange(base.height)
        if px[x, y][3]:
            px[x, y] = (0, 0, 0, 0)
    return base.rotate(-9, expand=True, resample=Image.BICUBIC)


def legenda(palavras, atual, larg_max, tam=86, t_palavra=1.0):
    """1 a 3 palavras, amarelas, contorno preto grosso. A palavra falada agora dá um pulinho."""
    txt = [p.upper() for p in palavras]
    contorno = max(6, tam // 12)
    f = ajusta_fonte([" ".join(txt)], larg_max, tam, 40, contorno)
    tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
    # espaço um pouco maior que o normal: a palavra falada cresce 12% e não pode encostar na vizinha
    esp = int((_tam_texto(tmp, " ", f)[0] or f.size // 3) * 1.3)
    ws = [_tam_texto(tmp, p, f, contorno) for p in txt]
    W = sum(w[0] for w in ws) + esp * (len(ws) - 1) + 2 * contorno + 12
    H = int(max(w[1] for w in ws) * 1.3) + 2 * contorno
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = contorno + 6
    for i, (p, (tw, th, ox, oy)) in enumerate(zip(txt, ws)):
        y = (H - th) // 2 - oy
        if i == atual:
            s = 1 + 0.12 * math.sin(min(t_palavra / 0.18, 1.0) * math.pi)
            if s > 1.001:
                fz = fonte(int(f.size * s))
                tw2, th2, ox2, oy2 = _tam_texto(d, p, fz, contorno)
                d.text((x + (tw - tw2) // 2 - ox2, (H - th2) // 2 - oy2), p, font=fz, fill=AMARELO,
                       stroke_width=contorno, stroke_fill=PRETO)
                x += tw + esp
                continue
        d.text((x - ox, y), p, font=f, fill=AMARELO if i == atual else BRANCO,
               stroke_width=contorno, stroke_fill=PRETO)
        x += tw + esp
    return img


# ------------------------------------------------------------------ quadro
def cola(base, peca, cx, cy, escala=1.0, alfa=1.0):
    """Cola peca (RGBA) com centro em (cx, cy), com escala e transparência. Devolve a caixa usada."""
    if escala <= 0.01 or alfa <= 0.01:
        return None
    if abs(escala - 1) > 0.005:
        peca = peca.resize((max(1, int(peca.width * escala)), max(1, int(peca.height * escala))), Image.BICUBIC)
    if alfa < 0.999:
        a = peca.getchannel("A").point(lambda v: int(v * alfa))
        peca = peca.copy()
        peca.putalpha(a)
    x, y = int(cx - peca.width / 2), int(cy - peca.height / 2)
    base.paste(peca, (x, y), peca)
    return (x, y, x + peca.width, y + peca.height)


def zoom(arr, z, cx=0.5, cy=0.45):
    """Punch-in: aproxima z vezes em volta de (cx, cy) sem sair do quadro."""
    if z <= 1.001:
        return arr
    h, w = arr.shape[:2]
    nw, nh = int(w / z), int(h / z)
    x0 = int(min(max(cx * w - nw / 2, 0), w - nw))
    y0 = int(min(max(cy * h - nh / 2, 0), h - nh))
    return np.asarray(Image.fromarray(arr[y0:y0 + nh, x0:x0 + nw]).resize((w, h), Image.BILINEAR))


def congela_visual(arr, t, dur):
    """Quadro congelado: cor um pouco lavada + aproximação lenta (nunca fica parado)."""
    z = 1 + 0.07 * suave(t / max(dur, 0.1))
    a = zoom(arr, z)
    cinza = a.mean(axis=2, keepdims=True)
    return (a * 0.72 + cinza * 0.28).astype(np.uint8)


def flash(arr, t, dur=0.12):
    if t < 0 or t > dur:
        return arr
    k = 1 - t / dur
    return (arr.astype(np.float32) * (1 - 0.75 * k) + 255 * 0.75 * k).astype(np.uint8)


# ------------------------------------------------------------------ formato "abertura crua + checagem"
SELOS = {                                    # selo de cada fala (o placar soma no fim)
    "FATO": (30, 160, 80), "VERDADE": (30, 160, 80), "TRUE": (30, 160, 80), "FACT": (30, 160, 80),
    "MEIA-VERDADE": (240, 170, 0), "HALF-TRUE": (240, 170, 0), "MISSING CONTEXT": (240, 170, 0),
    "OPINIÃO": (40, 110, 220), "OPINION": (40, 110, 220),
    "EXAGERO": (240, 110, 20), "EXAGGERATED": (240, 110, 20),
    "FALSO": VERMELHO, "MENTIRA": VERMELHO, "FALSE": VERMELHO,
}


def cor_selo(texto):
    return SELOS.get(texto.upper(), (60, 60, 60))


def vhs(arr, k, semente=0):
    """Imagem de fita voltando: linhas, faixas tremidas, cor separada. k = força (0-1)."""
    if k <= 0:
        return arr
    a = arr.astype(np.int16)
    h, w = a.shape[:2]
    r = random.Random(semente)
    desl = int(10 * k)
    if desl:
        a[:, :, 0] = np.roll(a[:, :, 0], desl, axis=1)
        a[:, :, 2] = np.roll(a[:, :, 2], -desl, axis=1)
    for _ in range(int(3 + 5 * k)):                     # faixas que escorregam pro lado
        y0 = r.randrange(0, h - 20)
        y1 = min(h, y0 + r.randrange(8, max(10, h // 10)))
        a[y0:y1] = np.roll(a[y0:y1], r.randrange(-int(60 * k) - 1, int(60 * k) + 1), axis=1)
    a[::4] = (a[::4] * (1 - 0.35 * k)).astype(np.int16)  # linhas de varredura
    cinza = a.mean(axis=2, keepdims=True)
    a = a * (1 - 0.3 * k) + cinza * 0.3 * k
    return np.clip(a, 0, 255).astype(np.uint8)


def icone_rebobina(tam=90):
    """Dois triângulos ◀◀ brancos com contorno (desenhado, não depende da fonte)."""
    img = Image.new("RGBA", (int(tam * 2.1), tam), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i in range(2):
        x = i * tam
        d.polygon([(x + tam, 4), (x + tam, tam - 4), (x + 6, tam // 2)], fill=BRANCO, outline=PRETO, width=5)
    return img


def holofote(arr, cx, cy, r, forca):
    """Escurece tudo fora de um círculo em volta de (cx, cy) (pixels). forca 0-1."""
    if forca <= 0:
        return arr
    h, w = arr.shape[:2]
    yy, xx = np.ogrid[:h, :w]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    m = np.clip((dist - r) / (r * 0.6), 0, 1)[..., None]
    return (arr * (1 - 0.62 * forca * m)).astype(np.uint8)


def nota_contexto(texto, fonte_txt, largura, titulo="CONTEXTO QUE FALTOU"):
    """Nota de contexto por cima do vídeo (o visual das notas da comunidade, sem marca de rede nenhuma):
    cartão escuro, ícone de pessoas, título, o fato e a fonte."""
    pad = int(largura * 0.05)
    ft, fx_, fs = fonte(int(largura * 0.05)), fonte(int(largura * 0.058)), fonte(int(largura * 0.034))
    linhas = quebra(texto, 28)
    alt_t = int(ft.size * 1.6)
    alt_ln = int(fx_.size * 1.3)
    alt_f = int(fs.size * 1.8) if fonte_txt else 0
    h = pad + alt_t + len(linhas) * alt_ln + alt_f + pad
    img = Image.new("RGBA", (largura, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, largura - 1, h - 1], radius=26, fill=(28, 31, 36, 242), outline=(90, 98, 110, 255), width=3)
    # ícone: duas cabecinhas
    ic = int(ft.size * 0.9)
    for i, cor in enumerate(((120, 180, 255), (90, 150, 230))):
        x = pad + i * int(ic * 0.55)
        d.ellipse([x, pad + 2, x + ic * 0.5, pad + 2 + ic * 0.5], fill=cor)
        d.pieslice([x - ic * 0.15, pad + ic * 0.55, x + ic * 0.65, pad + ic * 1.3], 180, 360, fill=cor)
    d.text((pad + int(ic * 1.35), pad), titulo.upper(), font=ft, fill=(140, 190, 255))
    y = pad + alt_t
    for ln in linhas:
        d.text((pad, y), ln, font=fx_, fill=(240, 240, 240))
        y += alt_ln
    if fonte_txt:
        d.text((pad, y + 8), fonte_txt, font=fs, fill=(150, 160, 175))
    return img


def selo(texto, tam=44):
    """Selo da fala (FATO, MEIA-VERDADE, OPINIÃO, EXAGERO, FALSO) na cor de cada um."""
    cor = cor_selo(texto)
    return pilula(texto, tam, fundo=cor, cor=PRETO if cor == (240, 170, 0) else BRANCO)


def medidor(nivel, prog, largura, rotulos=("VERDADE", "MEIA", "EXAGERO", "FALSO"), titulo="VEREDITO", resumo=""):
    """Veredito: régua colorida (verde -> vermelho) com o ponteiro andando até 'nivel' (0-1) e o placar embaixo."""
    pad = int(largura * 0.05)
    ft, fr, fs = fonte(int(largura * 0.06)), fonte(int(largura * 0.036)), fonte(int(largura * 0.036))
    barra_h = int(largura * 0.06)
    h = pad + int(ft.size * 1.5) + barra_h + int(fr.size * 2.4) + (int(fs.size * 1.8) if resumo else 0) + pad
    img = Image.new("RGBA", (largura, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, largura - 1, h - 1], radius=26, fill=BRANCO + (248,))
    tw = _tam_texto(d, titulo, ft)[0]
    d.text(((largura - tw) // 2, pad - 6), titulo, font=ft, fill=PRETO)
    y = pad + int(ft.size * 1.5)
    x0, x1 = pad, largura - pad
    cores = [(30, 160, 80), (240, 170, 0), (240, 110, 20), VERMELHO]
    seg = (x1 - x0) / len(cores)
    for i, c in enumerate(cores):
        d.rectangle([x0 + i * seg, y, x0 + (i + 1) * seg, y + barra_h], fill=c)
    for i, ro in enumerate(rotulos[:len(cores)]):
        rw = _tam_texto(d, ro, fr)[0]
        d.text((x0 + (i + 0.5) * seg - rw / 2, y + barra_h + 10), ro, font=fr, fill=PRETO)
    k = sai_rapido(prog)
    pos = x0 + (x1 - x0) * min(max(nivel, 0), 1) * k + math.sin(prog * 18) * 6 * (1 - k)
    d.polygon([(pos - 18, y - 22), (pos + 18, y - 22), (pos, y + barra_h * 0.6)], fill=PRETO)
    if resumo:
        rw = _tam_texto(d, resumo, fs)[0]
        d.text(((largura - rw) // 2, y + barra_h + int(fr.size * 2.4)), resumo, font=fs, fill=(70, 70, 70))
    return img


AZUL = (30, 110, 230)


def placar_aberto(pergunta, lados, prog, largura, titulo="E VOCÊ?", chamada="RESPONDE NOS COMENTÁRIOS", t=0.0):
    """Pergunta aberta pro público: a pergunta grande e dois lados (A x B) que piscam um de cada vez.
    Não tem ponteiro nem resposta: quem decide é quem assiste, e a discussão vai pros comentários."""
    pad = int(largura * 0.05)
    lados = [str(x).upper() for x in (list(lados) + ["SIM", "NÃO"])[:2]]
    ft, fc = fonte(int(largura * 0.045)), fonte(int(largura * 0.034))
    linhas = quebra(pergunta.upper(), 20) if pergunta else []
    fp = ajusta_fonte(linhas, largura - 2 * pad, int(largura * 0.085), 34) if linhas else ft
    fl = ajusta_fonte(lados, (largura - 3 * pad) // 2 - 30, int(largura * 0.07), 30)
    lin_h = int(fp.size * 1.15)
    caixa_h = int(fl.size * 2.0)
    h = pad + int(ft.size * 1.6) + lin_h * len(linhas) + 18 + caixa_h + int(fc.size * 2.2) + pad // 2
    img = Image.new("RGBA", (largura, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, largura - 1, h - 1], radius=26, fill=BRANCO + (248,))
    tw = _tam_texto(d, titulo, ft)[0]
    d.rounded_rectangle([(largura - tw) // 2 - 16, pad - 14, (largura + tw) // 2 + 16, pad + ft.size + 2],
                        radius=12, fill=AMARELO)
    d.text(((largura - tw) // 2, pad - 10), titulo, font=ft, fill=PRETO)
    y = pad + int(ft.size * 1.6)
    for ln in linhas:
        lw = _tam_texto(d, ln, fp)[0]
        d.text(((largura - lw) // 2, y), ln, font=fp, fill=PRETO)
        y += lin_h
    y += 18
    meio = largura // 2
    cw = (largura - 3 * pad) // 2
    vez = int(t / 0.5) % 2                    # pisca um lado de cada vez: nenhum ganha
    entra = sai_rapido(prog)
    for i, (lado, cor) in enumerate(zip(lados, (AZUL, VERMELHO))):
        x0 = pad if i == 0 else meio + pad // 2
        desl = int((1 - entra) * (-60 if i == 0 else 60))
        forte = 1.0 if vez == i else 0.78
        c = tuple(int(v * forte + 255 * (1 - forte) * 0.25) for v in cor)
        d.rounded_rectangle([x0 + desl, y, x0 + cw + desl, y + caixa_h], radius=18, fill=c)
        lw, lh, _, oy = _tam_texto(d, lado, fl)
        d.text((x0 + desl + (cw - lw) // 2, y + (caixa_h - lh) // 2 - oy), lado, font=fl, fill=BRANCO)
    r = int(caixa_h * 0.32)
    d.ellipse([meio - r, y + caixa_h // 2 - r, meio + r, y + caixa_h // 2 + r], fill=PRETO)
    vs = "x"
    vw, vh, _, oy = _tam_texto(d, vs, ft)
    d.text((meio - vw // 2, y + caixa_h // 2 - vh // 2 - oy), vs, font=ft, fill=BRANCO)
    y += caixa_h + int(fc.size * 0.6)
    cw2 = _tam_texto(d, chamada, fc)[0]
    d.text(((largura - cw2) // 2, y), chamada, font=fc, fill=(70, 70, 70))
    return img


# ------------------------------------------------------------------ sistema visual do layout bolinha
# Uma família só (Archivo Black nos títulos, Archivo ExtraBold no texto menor), cantos de 16 px,
# contorno escuro de 4 px em toda peça (separa de fundo claro), sombra curta embaixo.
CANTO = 16
CONTORNO = 4
ESCURO = (14, 16, 20)


def _sombra(img, desl=8, raio=10, forca=150):
    """Sombra curta e macia embaixo da peça (RGBA)."""
    a = img.getchannel("A")
    pad = desl + raio * 2
    base = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    som = Image.new("L", base.size, 0)
    som.paste(a.point(lambda v: forca if v > 10 else 0), (pad, pad + desl))
    som = som.filter(ImageFilter.GaussianBlur(raio))
    base.paste(Image.new("RGBA", base.size, (0, 0, 0, 255)), (0, 0), som)
    base.alpha_composite(img, (pad, pad))
    return base, pad


def _txt_meio(d, cx, cy, txt, f, cor, contorno=0, cor_contorno=PRETO):
    """Texto centrado na horizontal pela tinta e na vertical pela LINHA DE BASE (altura do H no meio de cy):
    linha com acento ou sem acento fica na mesma altura, e o respiro em cima e embaixo é igual."""
    x0, _, x1, _ = d.textbbox((0, 0), txt, font=f, anchor="ls", stroke_width=contorno)
    hb = d.textbbox((0, 0), "H", font=f, anchor="ls")
    alt_h = hb[3] - hb[1]
    d.text((cx - (x1 - x0) / 2 - x0, cy + alt_h / 2), txt, font=f, fill=cor, anchor="ls",
           stroke_width=contorno, stroke_fill=cor_contorno)


def _altura_maiusc(f):
    """Altura das maiúsculas com acento (É, Ã) e sem descendente: dá respiro igual em cima e embaixo."""
    d = ImageDraw.Draw(Image.new("L", (10, 10)))
    b1 = d.textbbox((0, 0), "ÉÃÇH", font=f)
    b2 = d.textbbox((0, 0), "H", font=f)
    return b2[3] - b1[1], b2[3] - b2[1]


def faixa_tv(etiqueta, linhas, largura, prog=1.0, tam_max=100, tam_min=48):
    """Faixa de telejornal genérica (nenhuma marca de emissora): etiqueta vermelha curta com letra branca
    e, embaixo, faixa branca opaca com a pergunta em preto grosso, 1 ou 2 linhas, respiro igual em cima e
    embaixo. Contorno escuro nas duas peças. A pergunta está inteira desde o 1º quadro; só a etiqueta entra
    deslizando (prog 0 -> 1). Volta (imagem RGBA, deslocamento da sombra)."""
    linhas = [l.upper() for l in linhas if l.strip()][:2]
    pad_x = 38
    tam = tam_max
    while tam > tam_min:
        f = fonte_cond(tam)
        tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
        if all(tmp.textbbox((0, 0), l, font=f)[2] - tmp.textbbox((0, 0), l, font=f)[0]
               <= largura - 2 * pad_x - 2 * CONTORNO - 12 for l in linhas):
            break
        tam -= 2
    f = fonte_cond(tam)
    alt_acento, alt_h = _altura_maiusc(f)
    passo = int(alt_acento * 1.32)
    resp = int(alt_acento * 0.55)                      # respiro igual em cima e embaixo
    h_faixa = 2 * resp + passo * (len(linhas) - 1) + alt_acento + 2 * CONTORNO
    fe = fonte(max(MIN_LETRA + 2, int(tam * 0.42)))
    ea, _ = _altura_maiusc(fe)
    et = (etiqueta or "").upper()
    tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
    ew = tmp.textbbox((0, 0), et, font=fe)[2] + 40 if et else 0
    eh = int(ea * 2.0) + 2 * CONTORNO if et else 0
    sobe = eh - 2 * CONTORNO - 6 if et else 0          # a etiqueta pousa em cima da faixa, encostando nela
    W, H = largura, sobe + h_faixa
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y0 = sobe
    d.rounded_rectangle([0, y0, W - 1, H - 1], radius=CANTO, fill=BRANCO + (255,), outline=ESCURO + (255,),
                        width=CONTORNO)
    # barrinha vermelha na esquerda da faixa: liga a etiqueta à faixa
    d.rounded_rectangle([CONTORNO, y0 + CONTORNO, CONTORNO + 9, H - 1 - CONTORNO], radius=4, fill=VERMELHO + (255,))
    cy = y0 + CONTORNO + resp + alt_acento - alt_h / 2
    for l in linhas:
        _txt_meio(d, W / 2 + 6, cy, l, f, PRETO)
        cy += passo
    if et:
        k = sai_rapido(min(max(prog, 0), 1))
        ex = int(-ew * (1 - k)) + 14
        etq = Image.new("RGBA", (ew, eh), (0, 0, 0, 0))
        de = ImageDraw.Draw(etq)
        de.rounded_rectangle([0, 0, ew - 1, eh - 1], radius=10, fill=VERMELHO + (255,), outline=ESCURO + (255,),
                             width=CONTORNO)
        _txt_meio(de, ew / 2, eh / 2, et, fe, BRANCO)
        if ex + ew > 0:
            img.alpha_composite(etq, (max(ex, 0), 0), (max(-ex, 0), 0))
    out, sp = _sombra(img)
    out.info["letra_min"] = min(fe.size, tam)
    return out, sp


def bolinha(rosto_rgb, diam, falando=0.0, entrada=1.0, t=0.0):
    """Sua gravação (já recortada, quadrada) numa bolinha com anel branco, contorno escuro e sombra.
    Quando é você falando, um anel amarelo fino acompanha a sua voz (falando 0..1). Nada é inventado:
    a imagem é a gravação como ela é, só recortada."""
    anel, borda = 8, CONTORNO
    extra = 9                                          # espaço do anel amarelo
    tot = diam + 2 * (anel + borda + extra)
    img = Image.new("RGBA", (tot, tot), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = tot / 2
    r_foto = diam / 2
    if falando > 0.02:
        ra = r_foto + anel + borda + 2 + 5 * min(falando, 1.0)
        d.ellipse([c - ra, c - ra, c + ra, c + ra], fill=AMARELO + (int(255 * min(1.0, 0.55 + falando)),))
    rb = r_foto + anel + borda
    d.ellipse([c - rb, c - rb, c + rb, c + rb], fill=ESCURO + (255,))
    rw = r_foto + anel
    d.ellipse([c - rw, c - rw, c + rw, c + rw], fill=BRANCO + (255,))
    foto = Image.fromarray(rosto_rgb).convert("RGB")
    if foto.size != (diam, diam):
        foto = foto.resize((diam, diam), Image.LANCZOS)
    m = Image.new("L", (diam * 3, diam * 3), 0)
    ImageDraw.Draw(m).ellipse([0, 0, diam * 3 - 1, diam * 3 - 1], fill=255)
    m = m.resize((diam, diam), Image.LANCZOS)
    img.paste(foto, (int(c - r_foto), int(c - r_foto)), m)
    sh, pad = _sombra(img, desl=6, raio=12, forca=120)
    e = sai_rapido(min(max(entrada, 0), 1))
    if e < 0.999:
        s = 0.88 + 0.12 * e
        sh = sh.resize((max(1, int(sh.width * s)), max(1, int(sh.height * s))), Image.BICUBIC)
    return sh


def pergunta_final(pergunta, lados, prog, largura, titulo="E VOCÊ?", chamada="RESPONDE NOS COMENTÁRIOS"):
    """Pergunta final sozinha na tela: etiqueta, a pergunta grande e, se houver, as DUAS respostas da própria
    pergunta como botões (nada de concordo/discordo solto). Sem placar, sem ponteiro, sem piscar."""
    pad = 34
    linhas = quebra_sentido(pergunta.upper(), 19) if pergunta else []
    fp = ajusta_fonte(linhas, largura - 2 * pad - 2 * CONTORNO, 70, 40)
    aa, ah = _altura_maiusc(fp)
    passo = int(aa * 1.3)
    lados = [str(x).upper() for x in (lados or [])][:2]
    fl = fonte_texto(38, 900) if lados else None
    if lados:
        fl = ajusta_fonte(lados, (largura - 3 * pad) // 2 - 36, 44, MIN_LETRA + 4)
    bh = int(fl.size * 2.1) if lados else 0
    fc = fonte_texto(MIN_LETRA + 4, 800)
    ft = fonte(MIN_LETRA + 4)
    ta, _ = _altura_maiusc(ft)
    eh = int(ta * 2.0) + 2 * CONTORNO
    topo = eh // 2
    h = topo + eh // 2 + 22 + passo * (len(linhas) - 1) + aa + 30 + (bh + 26 if lados else 0) + 44 + pad // 2
    img = Image.new("RGBA", (largura, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, topo, largura - 1, h - 1], radius=CANTO, fill=BRANCO + (255,), outline=ESCURO + (255,),
                        width=CONTORNO)
    # etiqueta em cima, no mesmo estilo da etiqueta da faixa
    tw = d.textbbox((0, 0), titulo, font=ft)[2] + 40
    ex = (largura - tw) // 2
    d.rounded_rectangle([ex, 0, ex + tw, eh], radius=10, fill=VERMELHO + (255,), outline=ESCURO + (255,), width=CONTORNO)
    _txt_meio(d, largura / 2, eh / 2, titulo, ft, BRANCO)
    cy = topo + eh // 2 + 22 + aa - ah / 2
    for ln in linhas:
        _txt_meio(d, largura / 2, cy, ln, fp, PRETO)
        cy += passo
    y = topo + eh // 2 + 22 + passo * (len(linhas) - 1) + aa + 30
    if lados:
        k = sai_rapido(min(max(prog, 0), 1))
        cw = (largura - 3 * pad) // 2
        for i, (lado, cor) in enumerate(zip(lados, (AZUL, VERMELHO))):
            x0 = pad if i == 0 else 2 * pad + cw
            desl = int((1 - k) * (-40 if i == 0 else 40))
            d.rounded_rectangle([x0 + desl, y, x0 + cw + desl, y + bh], radius=12, fill=cor + (255,),
                                outline=ESCURO + (255,), width=3)
            _txt_meio(d, x0 + desl + cw / 2, y + bh / 2, lado, fl, BRANCO)
        y += bh + 26
    _txt_meio(d, largura / 2, y + 14, chamada, fc, (70, 72, 78))
    out = _sombra(img)[0]
    out.info["letra_min"] = min([fp.size, fc.size, ft.size] + ([fl.size] if lados else []))
    return out


def legenda_fixa(palavras, atual, tam=74, t_palavra=1.0):
    """Legenda do layout bolinha: TAMANHO FIXO (nunca encolhe pra caber: quem quebra é o agrupamento),
    branca com contorno preto forte, a palavra falada em amarelo com um leve pulinho."""
    txt = [p.upper() for p in palavras]
    f = fonte(tam)
    contorno = max(7, tam // 9)
    tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
    esp = int(tmp.textbbox((0, 0), " ", font=f)[2] * 1.25) or tam // 3
    ws = [tmp.textbbox((0, 0), p, font=f, stroke_width=contorno) for p in txt]
    aa, ah = _altura_maiusc(f)
    W = sum(b[2] - b[0] for b in ws) + esp * (len(ws) - 1) + 2 * contorno + 20
    H = aa + 2 * contorno + 26
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = contorno + 10
    cy = contorno + 13 + aa - ah / 2
    for i, (p, b) in enumerate(zip(txt, ws)):
        w = b[2] - b[0]
        if i == atual:
            s = 1 + 0.06 * math.sin(min(t_palavra / 0.16, 1.0) * math.pi)
            fz = fonte(int(tam * s)) if s > 1.004 else f
            _txt_meio(d, x + w / 2, cy, p, fz, AMARELO, contorno, PRETO)
        else:
            _txt_meio(d, x + w / 2, cy, p, f, BRANCO, contorno, PRETO)
        x += w + esp
    return img


def largura_legenda(palavras, tam=74):
    f = fonte(tam)
    contorno = max(7, tam // 9)
    tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
    esp = int(tmp.textbbox((0, 0), " ", font=f)[2] * 1.25) or tam // 3
    ws = [tmp.textbbox((0, 0), p.upper(), font=f, stroke_width=contorno) for p in palavras]
    return sum(b[2] - b[0] for b in ws) + esp * (len(ws) - 1) + 2 * contorno + 20
