#!/usr/bin/env python3
"""Tira os metadados de vídeos e imagens antes de entregar (nome do programa, data, EXIF...).
O render.py já entrega limpo; use isto em qualquer outro arquivo antes de mandar ou postar.

Uso: python tools/limpa.py render/*.mp4 render/*.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plataformas  # noqa: E402

for arq in sys.argv[1:]:
    if arq.lower().endswith((".png", ".jpg", ".jpeg")):
        plataformas.limpa_imagem(arq)
    else:
        plataformas.limpa_video(arq)
    sobra = plataformas.confere_limpo(arq)
    print(("OK      " if not sobra else "SOBROU  ") + arq + ("" if not sobra else f"  {sobra}"))
