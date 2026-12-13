"""Tempo de cada palavra pra legenda (1 a 3 palavras por vez).

1) faster-whisper no seu PC (pip install faster-whisper; baixa o modelo na 1ª vez), com tempo por palavra.
   Modelo: REACT_WHISPER no .env (padrão "small"). Confira nomes próprios e corrija em "texto" se errar.
2) Sem whisper: usa o "texto" que você escreveu no react.json e espalha as palavras onde tem voz no áudio.
"""
import os
import re
import tempfile

import numpy as np

from comum import SR

_modelo = None


def _whisper():
    global _modelo
    if _modelo is None:
        from faster_whisper import WhisperModel
        _modelo = WhisperModel(os.environ.get("REACT_WHISPER", "small"), device="cpu", compute_type="int8")
    return _modelo


def transcreve(x, idioma="pt"):
    """x: float32 (n, 2). Volta [(palavra, t0, t1)] ou None se não der pra usar o whisper."""
    try:
        m = _whisper()
    except Exception as e:                       # sem pacote ou sem baixar o modelo
        print(f"  (whisper indisponível: {type(e).__name__}; uso o texto do react.json)")
        return None
    import soundfile as sf
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        sf.write(f.name, x.mean(axis=1), SR)
        segs, _ = m.transcribe(f.name, language=idioma, word_timestamps=True, vad_filter=True)
        out = [(w.word.strip(), w.start, w.end) for s in segs for w in (s.words or []) if w.word.strip()]
    os.unlink(f.name)
    return out


def estimadas(texto, x):
    """Espalha as palavras do texto pelos trechos com voz, proporcional ao tamanho de cada palavra."""
    pal = [p for p in texto.split() if any(c.isalnum() for c in p)]
    if not pal:
        return []
    mono = np.abs(x).mean(axis=1)
    jan = int(0.02 * SR)
    n = len(mono) // jan
    if n == 0:
        return []
    e = mono[:n * jan].reshape(n, jan).mean(axis=1)
    lim = max(e.max() * 0.08, 1e-4)
    voz = e > lim
    tempos = np.flatnonzero(voz) * 0.02
    if len(tempos) < 5:
        tempos = np.arange(n) * 0.02
    pesos = np.array([len(re.sub(r"\W", "", p)) + 2 for p in pal], float)
    cum = np.concatenate([[0], np.cumsum(pesos)]) / pesos.sum()
    idx = (cum * (len(tempos) - 1)).astype(int)
    out = []
    for i, p in enumerate(pal):
        t0, t1 = tempos[idx[i]], tempos[max(idx[i], idx[i + 1] - 1)] + 0.02
        out.append((p, float(t0), float(max(t1, t0 + 0.12))))
    return out


def grupos(palavras, max_pal=3, max_letras=16):
    """Junta em blocos de 1 a 3 palavras; quebra em pontuação. Volta [(lista_palavras, [(t0,t1)...])]."""
    out, atual = [], []
    for p, t0, t1 in palavras:
        limpo = p.strip()
        letras = sum(len(w) for w, _, _ in atual) + len(limpo)
        if atual and (len(atual) >= max_pal or letras > max_letras):
            out.append(atual)
            atual = []
        atual.append((limpo.strip(",;:"), t0, t1))
        if re.search(r"[.!?…]$", limpo):
            out.append(atual)
            atual = []
    if atual:
        out.append(atual)
    return [([w for w, _, _ in g], [(a, b) for _, a, b in g]) for g in out]
