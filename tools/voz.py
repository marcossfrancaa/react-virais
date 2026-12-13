#!/usr/bin/env python3
"""Voz GERADA pros blocos do roteiro que têm "texto" e não têm "eu" (quando a pessoa não gravou).

O padrão da skill é a gravação DELE. Voz gerada (mesmo clonada) = marcar "conteúdo alterado ou sintético"
ao postar, e ainda conta como comentário só se o texto acrescenta algo de verdade.

Uso: python tools/voz.py projetos/meu-react            (ElevenLabs se tiver chave no .env; senão Kokoro grátis)
     VOZ_MOTOR=kokoro python tools/voz.py projetos/meu-react
Saída: projetos/meu-react/voz/fala_XX.wav (XX = posição no roteiro). Chave e ID de voz só no .env.
"""
import json
import os
import subprocess
import sys
import urllib.request

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import SKILL, SR, carregar_env, projeto  # noqa: E402

KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"


def eleven(texto, saida):
    chave = os.environ["ELEVENLABS_API_KEY"]
    voz = os.environ.get("ELEVENLABS_VOICE_ID") or sys.exit("Falta ELEVENLABS_VOICE_ID no .env")
    corpo = json.dumps({"text": texto, "model_id": os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2")}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voz}?output_format=mp3_44100_128",
                                 data=corpo, headers={"xi-api-key": chave, "Content-Type": "application/json"})
    mp3 = saida[:-4] + ".mp3"
    with urllib.request.urlopen(req, timeout=120) as r, open(mp3, "wb") as f:
        f.write(r.read())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", str(SR), "-ac", "2", saida], check=True)
    os.remove(mp3)


_k = None

# Kokoro: o idioma da leitura segue o do roteiro ("lingua" no falas.json). Antes ficava
# fixo em pt-br e um roteiro em inglês saía com pronúncia de português.
KOKORO_IDIOMAS = {"pt": "pt-br", "en": "en-us", "es": "es", "fr": "fr-fr", "it": "it",
                  "hi": "hi", "ja": "ja", "zh": "cmn"}
KOKORO_PREFIXO = {"p": "pt-br", "a": "en-us", "b": "en-gb", "e": "es", "f": "fr-fr", "i": "it",
                  "h": "hi", "j": "ja", "z": "cmn"}            # pm_alex = português, am_adam = inglês...


_avisou = set()


def kokoro_idioma(lingua, voz):
    """Idioma da Kokoro pra uma fala: o do roteiro; sem isso, o da voz escolhida."""
    lg = (lingua or "").lower().replace("_", "-")
    if lg in set(KOKORO_IDIOMAS.values()) | set(KOKORO_PREFIXO.values()):
        return lg
    lg = KOKORO_IDIOMAS.get(lg.split("-")[0])
    pela_voz = KOKORO_PREFIXO.get((voz or "p")[0])
    if lg and pela_voz and lg[:2] != pela_voz[:2] and voz not in _avisou:
        _avisou.add(voz)
        print(f"AVISO: a voz {voz} é de outro idioma ({pela_voz}) e o roteiro é {lg}; "
              f"troque por uma voz do idioma (ex.: am_adam/af_heart em inglês, pm_alex em português).")
    return lg or pela_voz or "pt-br"


def kokoro(texto, saida, voz="pm_alex", lingua="pt"):
    global _k
    if _k is None:
        from kokoro_onnx import Kokoro
        pasta = os.environ.get("KOKORO_MODELOS") or os.path.join(SKILL, "modelos")
        os.makedirs(pasta, exist_ok=True)
        for arq in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
            if not os.path.exists(os.path.join(pasta, arq)):
                print("baixando", arq)
                urllib.request.urlretrieve(KOKORO_URL + arq, os.path.join(pasta, arq))
        _k = Kokoro(os.path.join(pasta, "kokoro-v1.0.onnx"), os.path.join(pasta, "voices-v1.0.bin"))
    x, sr = _k.create(texto, voice=voz, speed=1.05, lang=kokoro_idioma(lingua, voz))
    import soundfile as sf
    tmp = saida[:-4] + "_k.wav"
    sf.write(tmp, np.asarray(x, np.float32), sr)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-ar", str(SR), "-ac", "2", saida], check=True)
    os.remove(tmp)


def main():
    cfg, raiz = projeto(sys.argv[1] if len(sys.argv) > 1 else ".")
    carregar_env(raiz)
    motor = os.environ.get("VOZ_MOTOR") or ("eleven" if os.environ.get("ELEVENLABS_API_KEY") else "kokoro")
    os.makedirs(os.path.join(raiz, "voz"), exist_ok=True)
    feitos = 0
    for i, it in enumerate(cfg["roteiro"]):
        if "eu" in it or "clipe" in it or not it.get("texto"):
            continue
        saida = os.path.join(raiz, "voz", f"fala_{i:02d}.wav")
        if motor == "eleven":
            eleven(it["texto"], saida)
        else:
            kokoro(it["texto"], saida, cfg.get("voz_kokoro", "pm_alex"), cfg.get("idioma", "pt"))
        feitos += 1
        print("ok", os.path.relpath(saida, raiz))
    print(f"{feitos} fala(s) com {motor}. LEMBRE: marcar conteúdo alterado ou sintético ao postar.")


if __name__ == "__main__":
    main()
