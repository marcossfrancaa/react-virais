"""Sons de impacto e trilha feitos em código (sem direito autoral de ninguém), mixagem e volume por plataforma.

- Cada efeito da tela tem o seu som: whoosh (troca), pop (texto entra), boom (congelou / carimbo),
  scratch (pausa o vídeo), tique (círculo), ding (cartão de fato), subida (antes do veredito),
  rebobina (abertura voltando), nota (nota de contexto), impacto (aproximação dramática no detalhe).
- Trilha de fundo baixinha que muda a cada vídeo (semente) ou uma música sua (Suno etc.) em "trilha".
- A trilha abaixa sozinha quando alguém fala (a sua voz e a do vídeo original ficam sempre por cima).
- Sai um áudio pra cada plataforma no volume dela (plataformas.py), com limitador e medido de novo.
"""
import json
import os
import subprocess

import numpy as np

from comum import SR

rng = np.random.default_rng(11)


def T(d):
    return np.arange(int(d * SR)) / SR


def env(n, a=0.005, r=0.1):
    e = np.ones(n)
    a, r = min(int(a * SR), n // 2), min(int(r * SR), n // 2)
    if a:
        e[:a] = np.linspace(0, 1, a)
    if r:
        e[-r:] *= np.linspace(1, 0, r) ** 2
    return e


def tom(f, d, forma="sin"):
    t = T(d)
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / SR if np.ndim(f) else 2 * np.pi * f * t
    if forma == "tri":
        return 2 / np.pi * np.arcsin(np.sin(ph))
    if forma == "quad":
        return np.sign(np.sin(ph)) * 0.5
    return np.sin(ph)


def ruido(d, corte=0.5):
    x = rng.standard_normal(int(d * SR))
    # passa-baixa de 1 polo (núcleo exponencial truncado)
    k = np.power(1 - corte, np.arange(max(2, int(6 / corte))))
    y = np.convolve(x, k * corte, mode="same")
    return y / (np.abs(y).max() + 1e-9)


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


# ------------------------------------------------------------------ efeitos
def whoosh():
    d = 0.45
    n = int(d * SR)
    return 0.6 * ruido(d, 0.55) * np.sin(np.linspace(0, np.pi, n)) ** 2


def pop():
    d = 0.11
    return 0.8 * tom(np.linspace(1100, 350, int(d * SR)), d) * env(int(d * SR), 0.002, 0.08)


def boom():
    d = 0.9
    f = 38 + 70 * np.exp(-T(d) * 18)
    x = tom(f, d) * np.exp(-T(d) * 4.5)
    x += 0.35 * ruido(d, 0.08) * np.exp(-T(d) * 14)
    return 0.95 * x * env(len(x), 0.002, 0.2)


def scratch():
    """Pausa do vídeo: 'disco arranhado' sintetizado (vai e volta rápido)."""
    d = 0.42
    t = T(d)
    f = 700 + 500 * np.sin(2 * np.pi * 3.2 * t) * np.exp(-t * 3)
    x = 0.5 * tom(f, d, "quad") + 0.5 * ruido(d, 0.7) * np.sin(2 * np.pi * 3.2 * t)
    return 0.55 * x * env(len(x), 0.003, 0.12)


def tique():
    d = 0.07
    return 0.5 * tom(2400, d) * np.exp(-T(d) * 60)


def ding():
    d = 1.0
    x = tom(hz(88), d) + 0.45 * tom(hz(95), d)
    return 0.45 * x * np.exp(-T(d) * 5)


def subida():
    d = 0.8
    f = np.linspace(200, 1400, int(d * SR))
    x = 0.4 * tom(f, d, "tri") + 0.3 * ruido(d, 0.5) * np.linspace(0, 1, int(d * SR))
    return 0.5 * x * env(len(x), 0.3, 0.05)


def rebobina():
    """Fita voltando (VHS): chiado que acelera e tom que desce em zigue-zague."""
    d = 0.75
    t = T(d)
    f = 1800 * np.exp(-t * 1.6) + 260 + 220 * np.sin(2 * np.pi * 14 * t)
    x = 0.35 * tom(f, d, "tri") + 0.45 * ruido(d, 0.85) * (0.5 + 0.5 * np.sin(2 * np.pi * 22 * t))
    return 0.5 * x * env(len(x), 0.01, 0.12)


def nota():
    """Nota de contexto entrando: dois toques curtos e limpos (notificação)."""
    d = 0.5
    t = T(d)
    a = tom(hz(84), d) * np.exp(-t * 18)
    b = np.concatenate([np.zeros(int(0.09 * SR)), (tom(hz(91), d) * np.exp(-t * 14))[:len(t) - int(0.09 * SR)]])
    return 0.4 * (a + b)


def impacto():
    """Aproximação dramática: estalo seco + grave curto (o zoom com som)."""
    d = 0.6
    t = T(d)
    x = 0.8 * tom(45 + 90 * np.exp(-t * 25), d) * np.exp(-t * 7) + 0.5 * ruido(d, 0.6) * np.exp(-t * 45)
    return 0.9 * x * env(len(x), 0.001, 0.15)


EFEITOS = dict(whoosh=whoosh, pop=pop, boom=boom, scratch=scratch, tique=tique, ding=ding, subida=subida,
               rebobina=rebobina, nota=nota, impacto=impacto)
_cache = {}


def efeito(nome):
    if nome not in _cache:
        _cache[nome] = EFEITOS[nome]().astype(np.float32)
    return _cache[nome]


# ------------------------------------------------------------------ trilha
PROGRESSOES = [
    [(0, 3, 7), (-4, 0, 3), (-9, -5, -2), (-2, 2, 5)],     # menor: i VI III VII (tensão, debate)
    [(-3, 0, 4), (-7, -3, 0), (0, 4, 7), (-5, -1, 2)],     # vi IV I V
    [(0, 3, 7), (-2, 2, 5), (-4, 0, 3), (-5, -1, 2)],      # i VII VI V
    [(0, 4, 7), (-5, -1, 2), (-3, 0, 4), (-7, -3, 0)],     # I V vi IV
]


def trilha(dur, semente):
    """Cama de fundo: pulso grave + acordes longos, mudando a cada vídeo pela semente."""
    r = np.random.default_rng(semente)
    tonica = 50 + int(r.integers(-4, 5))
    prog = PROGRESSOES[int(r.integers(len(PROGRESSOES)))]
    bpm = float(r.uniform(84, 102))
    bat = 60 / bpm
    out = np.zeros(int(dur * SR))
    n_bat = int(dur / bat) + 1
    for b in range(n_bat):
        ac = [tonica + g for g in prog[(b // 8) % 4]]
        s = int(b * bat * SR)
        if b % 8 == 0:
            L = bat * 8
            pad = sum(tom(hz(m + 12), L, "tri") for m in ac) / 3 * env(int(L * SR), 0.6, 1.2) * 0.22
            out[s:s + len(pad)] += pad[:max(0, len(out) - s)]
        k = tom(hz(ac[0] - 12), bat * 0.6) * np.exp(-T(bat * 0.6) * 7) * (0.55 if b % 2 == 0 else 0.3)
        out[s:s + len(k)] += k[:max(0, len(out) - s)]
        if b % 2 == 1:
            hh = ruido(0.05, 0.9) * np.exp(-T(0.05) * 70) * 0.08
            out[s:s + len(hh)] += hh[:max(0, len(out) - s)]
    f = int(0.5 * SR)
    out[:f] *= np.linspace(0, 1, f)
    out[-f:] *= np.linspace(1, 0, f)
    return out.astype(np.float32)


def musica_externa(arq, dur):
    b = subprocess.run(["ffmpeg", "-loglevel", "error", "-stream_loop", "-1", "-i", arq, "-t", f"{dur:.3f}",
                        "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    m = np.frombuffer(b, np.float32)
    out = np.zeros(int(dur * SR), np.float32)
    out[:min(len(out), len(m))] = m[:len(out)]
    return out


# ------------------------------------------------------------------ mix
def db(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9) if len(x) else -99


def mix(dur, falas, original, sfx, trilha_mono, trilha_db=-24.0, original_db=-3.0):
    """falas / original: listas de (início_s, array (n,2)); sfx: lista de (t, nome); trilha_mono: array ou None.
    Volta (mix estéreo, máscara de fala) — a trilha abaixa 12 dB onde alguém fala."""
    n = int(round(dur * SR))
    V = np.zeros((n, 2), np.float32)
    O = np.zeros((n, 2), np.float32)
    for t, x in falas:
        a = int(t * SR)
        V[a:a + len(x)] += x[:max(0, n - a)]
    for t, x in original:
        a = int(t * SR)
        O[a:a + len(x)] += x[:max(0, n - a)]
    # sua voz como referência: leva a -18 dBFS RMS na parte falada; o original fica original_db abaixo dela
    def nivel(sig, alvo):
        ativo = np.abs(sig).max(axis=1) > 10 ** (-45 / 20)
        if ativo.sum() < SR * 0.2:
            return sig
        g = 10 ** ((alvo - db(sig[ativo])) / 20)
        return sig * g
    V = nivel(V, -18.0)
    O = nivel(O, -18.0 + original_db)
    fala = (np.abs(V).max(axis=1) + np.abs(O).max(axis=1)) > 10 ** (-40 / 20)
    # máscara suavizada (300 ms) pra trilha abaixar sem pular
    k = int(0.3 * SR)
    m = np.convolve(fala.astype(np.float32), np.ones(k) / k, mode="same")
    S = np.zeros((n, 2), np.float32)
    for t, nome in sfx:
        x = efeito(nome)
        a = int(t * SR)
        if a >= n:
            continue
        S[a:a + len(x), 0] += x[:n - a] * 0.5
        S[a:a + len(x), 1] += x[:n - a] * 0.5
    total = V + O + S
    if trilha_mono is not None:
        tr = trilha_mono[:n]
        tr = np.pad(tr, (0, n - len(tr)))
        g_base = 10 ** ((trilha_db - db(tr)) / 20) if db(tr) > -90 else 0
        ganho = g_base * (1 - 0.75 * np.clip(m, 0, 1))         # -12 dB quando fala
        total += (tr * ganho)[:, None].astype(np.float32)
    return total, fala


def salva_wav(arq, x):
    import wave
    y = np.clip(x, -1, 1)
    with wave.open(arq, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((y * 32767).astype(np.int16).tobytes())


def mede_lufs(arq):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", arq, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(json.loads(e[e.rindex("{"):e.rindex("}") + 1])["input_i"])


def nivela(bruto, saida, alvo, pico=-1.0):
    """Leva o volume ao alvo de verdade: ganho + limitador, mede de novo e corrige."""
    ganho = alvo - mede_lufs(bruto)
    lim = 10 ** ((pico - 0.3) / 20)
    L = None
    for _ in range(5):
        filtro = f"volume={ganho:.2f}dB,alimiter=limit={lim:.3f}:attack=3:release=60:level=false"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", bruto, "-af", filtro, "-ar", str(SR), "-ac", "2",
                        saida], check=True)
        L = mede_lufs(saida)
        if abs(L - alvo) <= 0.3:
            break
        ganho += alvo - L
    return L


if __name__ == "__main__":
    os.makedirs("sons_teste", exist_ok=True)
    for k in EFEITOS:
        salva_wav(f"sons_teste/{k}.wav", np.repeat(efeito(k)[:, None], 2, axis=1))
    print("efeitos em sons_teste/")
