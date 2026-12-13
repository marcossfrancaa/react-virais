#!/usr/bin/env python3
"""Acha onde você fala e onde fica calado na sua gravação (e no vídeo original), pra montar o roteiro.

Uso: python tools/trechos.py projetos/meu-react            (lê "eu" e "principal" do react.json)
     python tools/trechos.py --arquivo minha_gravacao.mp4

Mostra: falas (início-fim) e o melhor trecho calado pra usar como "reacao" (você ouvindo, em loop, sem som).
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import SR, audio, caminho, projeto  # noqa: E402


def falas(arq, limiar_db=None, min_fala=0.35, min_pausa=0.45):
    x = audio(arq).mean(axis=1)
    j = int(0.02 * SR)
    n = len(x) // j
    e = 20 * np.log10(np.sqrt(np.mean(x[:n * j].reshape(n, j) ** 2, axis=1)) + 1e-9)
    if limiar_db is None:
        piso, topo = np.percentile(e, 10), np.percentile(e, 95)
        limiar_db = max(piso + 0.35 * (topo - piso), -50)
    ativo = e > limiar_db
    seg, ini = [], None
    for i, a in enumerate(ativo):
        if a and ini is None:
            ini = i
        if not a and ini is not None:
            seg.append([ini * 0.02, i * 0.02])
            ini = None
    if ini is not None:
        seg.append([ini * 0.02, n * 0.02])
    junto = []
    for s in seg:                                   # junta pausas curtas (respiração)
        if junto and s[0] - junto[-1][1] < min_pausa:
            junto[-1][1] = s[1]
        else:
            junto.append(s)
    return [s for s in junto if s[1] - s[0] >= min_fala], n * 0.02


def calados(seg, total, minimo=1.2):
    out, t = [], 0.0
    for a, b in seg:
        if a - t >= minimo:
            out.append([t + 0.15, a - 0.15])
        t = b
    if total - t >= minimo:
        out.append([t + 0.15, total - 0.15])
    return out


def mostra(nome, arq):
    seg, total = falas(arq)
    print(f"\n{nome}: {os.path.basename(arq)} ({total:.1f}s)")
    print("  falas:", ", ".join(f"[{a:.2f}, {b:.2f}]" for a, b in seg) or "nenhuma")
    cal = calados(seg, total)
    if cal:
        m = max(cal, key=lambda c: c[1] - c[0])
        print("  calado:", ", ".join(f"[{a:.2f}, {b:.2f}]" for a, b in cal))
        print(f'  sugestão de "reacao": [{m[0]:.2f}, {min(m[1], m[0] + 4):.2f}]')
    return seg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pasta", nargs="?")
    ap.add_argument("--arquivo")
    a = ap.parse_args()
    if a.arquivo:
        mostra("arquivo", a.arquivo)
        return
    cfg, raiz = projeto(a.pasta)
    if cfg.get("eu"):
        mostra("você", caminho(raiz, cfg["eu"]))
    mostra("original", caminho(raiz, cfg["principal"]))


if __name__ == "__main__":
    main()
