#!/usr/bin/env python3
"""Confere, antes de postar, se o arquivo é o MASTER (melhor qualidade) e está sem metadados.
Master = 1080x1920 em pé ou 1920x1080 deitado, 60 quadros por segundo, H.264, como o render.py entregou.
Nunca poste versão reduzida ou comprimida pra caber em limite de envio: se a ferramenta não aceitar o
master, quem escolhe o arquivo é a pessoa.

Uso: python tools/confere_envio.py render/video_youtube.mp4
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plataformas  # noqa: E402

ruim = 0
for arq in sys.argv[1:]:
    probs = plataformas.confere_master(arq) + [f"metadado sobrando: {m}" for m in plataformas.confere_limpo(arq)]
    if probs:
        ruim += 1
        print(f"NÃO POSTE  {arq}")
        for p in probs:
            print(f"           - {p}")
    else:
        print(f"PODE POSTAR  {arq}")
sys.exit(1 if ruim else 0)
