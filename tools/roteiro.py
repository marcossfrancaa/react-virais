#!/usr/bin/env python3
"""Roteiro de gravação: lista as suas falas do react.json na ordem, com a função de cada uma e o tempo
estimado (~2,5 palavras por segundo). Grave nessa ordem, numa tomada só, com pausa de 1 s entre as falas.

Uso: python tools/roteiro.py pasta-do-projeto
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import projeto  # noqa: E402

NOMES = {"contexto": "contexto que faltou", "concordo_viro": "concordo e viro", "dado": "o dado que muda tudo",
         "contraponto": "o outro lado", "pergunta": "pergunta que divide", "previsao": "o que vai acontecer",
         "veredito": "veredito"}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cfg, _ = projeto(sys.argv[1])
    n, total, faltam = 0, 0.0, []
    print(f"ROTEIRO: {cfg.get('titulo', '')}\n")
    for i, it in enumerate(cfg["roteiro"]):
        if "clipe" in it:
            print(f"   [original {it['clipe'][0]:.1f}s a {it['clipe'][1]:.1f}s]")
            continue
        n += 1
        txt = it.get("texto", "").strip()
        seg = len(txt.split()) / 2.5
        total += seg
        fun = NOMES.get(it.get("funcao", ""), it.get("funcao", "") or "sem função")
        extra = []
        if it.get("selo"):
            extra.append(f"selo {it['selo']}")
        if it.get("nota"):
            extra.append("nota de contexto")
        if it.get("veredito"):
            extra.append("veredito")
        print(f"{n}. ({fun}{', ' + ', '.join(extra) if extra else ''}) ~{seg:.0f}s")
        print(f"   {txt or '(falta o texto da fala)'}\n")
        if not txt:
            faltam.append(n)
        if seg > 9:
            print("   ⚠ fala longa: corte pra caber em até 8 s\n")
    print(f"{n} falas, uns {total:.0f}s de você falando.")
    if faltam:
        print(f"Falas sem texto: {faltam}")


if __name__ == "__main__":
    main()
