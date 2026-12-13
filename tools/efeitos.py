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

from comum import fonte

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
