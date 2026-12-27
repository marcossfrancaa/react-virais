"""Tempo de cada palavra pra legenda (1 a 3 palavras por vez).

1) faster-whisper no seu PC (pip install faster-whisper; baixa o modelo na 1ª vez), com tempo por palavra.
   Modelo: REACT_WHISPER no .env (padrão "small"). Confira nomes próprios e corrija em "texto" se errar.
2) Sem whisper: usa o "texto" que você escreveu no react.json e espalha as palavras onde tem voz no áudio.
"""
import os
import re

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
    # áudio direto em 16 kHz (sem arquivo): não depende da versão do pacote "av" que o whisper usa pra ler wav
    mono = x.mean(axis=1).astype(np.float32)
    n16 = int(len(mono) * 16000 / SR)
    a16 = np.interp(np.linspace(0, len(mono) - 1, n16), np.arange(len(mono)), mono).astype(np.float32) if n16 else mono
    try:
        segs, _ = m.transcribe(a16, language=idioma, word_timestamps=True, vad_filter=True)
        return [(w.word.strip(), w.start, w.end) for s in segs for w in (s.words or []) if w.word.strip()]
    except Exception as e:
        print(f"  (whisper falhou: {type(e).__name__}; uso o texto do react.json)")
        return None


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


# palavras que não fecham um grupo: deixam a ideia pela metade ("ISSO É", "QUEM TRABALHA SEIS")
FRACAS = {
    "pt": {"a", "o", "as", "os", "e", "é", "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas", "um",
           "uma", "que", "se", "pra", "para", "por", "com", "sem", "ao", "à", "mas", "ou", "nem", "não", "seu",
           "sua", "meu", "minha", "eu", "ele", "ela", "isso", "esse", "essa", "quem", "como", "mais", "muito",
           "tão", "só", "já", "lhe", "te", "me", "nunca", "sempre", "quando", "onde", "porque", "apenas", "cada"},
    "es": {"el", "la", "los", "las", "y", "de", "del", "en", "un", "una", "que", "se", "para", "por", "con", "sin",
           "al", "pero", "o", "ni", "no", "su", "mi", "yo", "él", "ella", "quien", "como", "más", "muy", "ya"},
    "en": {"a", "an", "the", "and", "of", "to", "in", "on", "at", "for", "with", "but", "or", "nor", "not", "is",
           "are", "my", "your", "his", "her", "i", "he", "she", "it", "that", "who", "so", "very", "just", "if"},
}


UNIDADES = {"mil", "milhão", "milhões", "bilhão", "bilhões", "reais", "dólares", "anos", "dias", "horas", "meses",
            "vezes", "por", "porcento", "thousand", "million", "billion", "years", "days", "hours", "mil.", "%"}


def _limpa(w):
    return re.sub(r"[^\w]", "", w.lower())


def corrige_pelo_texto(palavras, texto):
    """A legenda vem do whisper (tempo de cada palavra), mas a GRAFIA vem do "texto" que você escreveu:
    onde o whisper ouviu errado ("foge" no lugar de "folga", "pra" no lugar de "para"), vale o texto.
    Volta (palavras corrigidas, lista de trocas pra conferir)."""
    import difflib
    ref = [p for p in texto.split() if any(c.isalnum() for c in p)]
    if not ref or not palavras:
        return palavras, []
    a = [_limpa(p) for p, _, _ in palavras]
    b = [_limpa(p) for p in ref]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    out, trocas = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                p, t0, t1 = palavras[i1 + k]
                out.append((ref[j1 + k], t0, t1))
        elif op in ("replace", "delete", "insert"):
            seg = palavras[i1:i2]
            novas = ref[j1:j2]
            if not seg:                       # palavra do texto que o whisper não ouviu: encaixa no vizinho
                if out:
                    p, t0, t1 = out[-1]
                    for n in novas:
                        out.append((n, t1, t1 + 0.12))
                        trocas.append(("(faltou)", n))
                continue
            if not novas:                     # palavra a mais do whisper (hesitação): sai da legenda
                trocas += [(p, "(tirei)") for p, _, _ in seg]
                continue
            t0, t1 = seg[0][1], seg[-1][2]
            tot = sum(len(n) + 2 for n in novas)
            acc = t0
            for n in novas:
                d = (t1 - t0) * (len(n) + 2) / tot
                out.append((n, acc, acc + d))
                acc += d
            trocas.append((" ".join(p for p, _, _ in seg), " ".join(novas)))
    return out, trocas


def grupos(palavras, max_pal=3, max_letras=16, cabe=None, idioma="pt"):
    """Junta em blocos de 1 a 3 palavras que CABEM na largura no tamanho fixo (cabe(lista) -> bool) e
    quebram por sentido. Pontuação sempre fecha o bloco. Entre as divisões possíveis, escolhe a de menor
    custo: bloco que termina em palavra fraca ("de", "que", "é"...) custa caro, bloco de 1 palavra sem
    pontuação custa um pouco, e cada bloco a mais custa pouco. Volta [(lista_palavras, [(t0,t1)...])]."""
    fracas = FRACAS.get(idioma, FRACAS["pt"])
    ok = cabe or (lambda ws: sum(len(w) for w in ws) + len(ws) - 1 <= max_letras + 2)
    # frases: pedaços que terminam em pontuação (nunca juntam com o próximo)
    frases, atual = [], []
    for p, t0, t1 in palavras:
        limpo = p.strip()
        fecha = bool(re.search(r"[.!?…]$", limpo))
        atual.append((limpo if fecha else limpo.rstrip(",;:"), t0, t1, bool(re.search(r"[,;:.!?…]$", limpo))))
        if fecha:
            frases.append(atual)
            atual = []
    if atual:
        frases.append(atual)
    out = []
    for fr in frases:
        n = len(fr)
        melhor = [0.0] + [float("inf")] * n
        corte = [0] * (n + 1)
        for j in range(1, n + 1):
            for i in range(max(0, j - max_pal), j):
                g = fr[i:j]
                ws = [w for w, _, _, _ in g]
                if len(ws) > 1 and not ok(ws):
                    continue
                if any(x[3] for x in g[:-1]):          # vírgula no meio: o bloco fecha nela
                    continue
                c = 0.5
                ult = g[-1]
                if not ult[3] and j < n and _limpa(ult[0]) in fracas:
                    c += 3.0
                if len(g) == 1 and not ult[3] and j < n:
                    c += 1.2
                if j < n and re.search(r"\d", ult[0]) and _limpa(fr[j][0]) in UNIDADES:
                    c += 3.0                           # "428 | mil" não se separa
                if melhor[i] + c < melhor[j]:
                    melhor[j] = melhor[i] + c
                    corte[j] = i
        js, j = [], n
        while j > 0:
            js.append((corte[j], j))
            j = corte[j]
        for i, j in reversed(js):
            out.append(fr[i:j])
    return [([w for w, _, _, _ in g], [(a, b) for _, a, b, _ in g]) for g in out if g]
