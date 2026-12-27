"""Coisas usadas por todas as ferramentas: projeto, .env, ffmpeg, fontes, formato da tela."""
import json
import os
import subprocess
import sys

import numpy as np

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = int(os.environ.get("FPS", "60"))   # 60 quadros: melhor qualidade pro YouTube aprovar e monetizar. FPS=30 só pra rascunho
SR = 48000

# Tela de cada formato e as zonas que o app cobre (o texto nunca entra nelas).
FORMATOS = {
    # em pé (TikTok, Shorts, Reels): direita = botões; embaixo = nome, legenda do post, carrinho; topo = abas
    "vertical": {"W": 1080, "H": 1920,
                 "seguro": (120, 240, 900, 1420)},    # x0, y0, x1, y1 onde texto pode ficar (igual às outras skills: TikTok + Shorts)
    # deitado (vídeo normal do YouTube): só uma margem de 5% em volta
    "horizontal": {"W": 1920, "H": 1080,
                   "seguro": (96, 54, 1824, 1026)},
}


def projeto(pasta):
    """Lê <pasta>/react.json e devolve (cfg, raiz)."""
    raiz = os.path.abspath(pasta)
    arq = os.path.join(raiz, "react.json")
    if not os.path.exists(arq):
        sys.exit(f"Não achei {arq}. Copie a pasta exemplo/ e preencha o react.json.")
    cfg = json.load(open(arq, encoding="utf-8"))
    tela = os.environ.get("TELA") or cfg.get("tela", "vertical")
    if tela not in FORMATOS:
        sys.exit('"tela" tem que ser "vertical" ou "horizontal"')
    cfg["tela"] = tela
    return cfg, raiz


def carregar_env(*pastas):
    for pasta in list(pastas) + [SKILL]:
        c = os.path.join(pasta, ".env")
        if os.path.exists(c):
            for ln in open(c, encoding="utf-8"):
                ln = ln.strip()
                if ln and not ln.startswith("#") and "=" in ln:
                    k, v = ln.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"'))


def caminho(raiz, p):
    return p if os.path.isabs(p) else os.path.join(raiz, p)


def duracao(arq):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", arq],
                       capture_output=True, text=True, check=True).stdout
    return float(json.loads(o)["format"]["duration"])


def tamanho(arq):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:stream_side_data=rotation", "-of", "json", arq],
                       capture_output=True, text=True, check=True).stdout
    s = json.loads(o)["streams"][0]
    w, h = s["width"], s["height"]
    rot = 0
    for sd in s.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    return (h, w) if abs(rot) == 90 else (w, h)


def tem_audio(arq):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                        "-of", "csv=p=0", arq], capture_output=True, text=True).stdout
    return bool(o.strip())


def audio(arq, ini=0.0, dur=None):
    """Trecho do áudio como float32 estéreo 48 kHz (n, 2). Sem áudio: silêncio."""
    n = int(round((dur or 0) * SR))
    if not tem_audio(arq):
        return np.zeros((n, 2), np.float32)
    cmd = ["ffmpeg", "-loglevel", "error", "-ss", f"{ini:.3f}"]
    if dur:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-i", arq, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
    if dur:
        x = x[:n] if len(x) >= n else np.vstack([x, np.zeros((n - len(x), 2), np.float32)])
    return x.copy()


# recorte fixo por arquivo (x0, y0, lado): usado na bolinha, sai da medida do rosto (tools/rosto.py)
RECORTE = {}


def quadros(arq, ini, dur, W, H, cx=0.5, cy=0.5):
    """Gera quadros RGB (H, W, 3) do trecho, já cobrindo W x H (sem barra preta), cortado em (cx, cy).
    Se o arquivo tem recorte fixo (RECORTE), corta ele antes, sem preencher nada."""
    rc = RECORTE.get(arq)
    pre = f"crop={rc[2]}:{rc[2]}:{rc[0]}:{rc[1]}," if rc else ""
    vf = pre + (f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,"
          f"crop={W}:{H}:'min(max(iw*{cx}-{W}/2,0),iw-{W})':'min(max(ih*{cy}-{H}/2,0),ih-{H})',setsar=1")
    cmd = ["ffmpeg", "-loglevel", "error", "-ss", f"{ini:.3f}", "-t", f"{dur:.3f}", "-i", arq,
           "-vf", vf, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    tam = W * H * 3
    ultimo = None
    try:
        while True:
            b = p.stdout.read(tam)
            if len(b) < tam:
                break
            ultimo = np.frombuffer(b, np.uint8).reshape(H, W, 3)
            yield ultimo
    finally:
        if p.poll() is None:
            p.kill()
        p.stdout.close()
        p.wait()


def um_quadro(arq, t, W, H, cx=0.5, cy=0.5):
    for q in quadros(arq, max(0.0, t), 0.2, W, H, cx, cy):
        return q.copy()
    for q in quadros(arq, max(0.0, t - 0.5), 0.5, W, H, cx, cy):   # fim do arquivo
        ult = q
    return ult.copy()


# ------------------------------------------------------------------ fontes
_FONTES_GROSSAS = [
    # Windows
    "C:/Windows/Fonts/ariblk.ttf", "C:/Windows/Fonts/arialbd.ttf",
    # Mac
    "/System/Library/Fonts/Supplemental/Arial Black.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Black.ttf", "/System/Library/Fonts/Helvetica.ttc",
    # Linux
    "/usr/share/fonts/truetype/msttcorefonts/Arial_Black.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
_cache = {}


# fontes da skill (licença livre, OFL, em fontes/): títulos, legenda e etiquetas em Archivo Black;
# texto menor (fato do cartão, fonte, chamada) em Archivo ExtraBold. Acentos do português completos.
_PASTA_FONTES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fontes")
FONTE_TITULO = os.path.join(_PASTA_FONTES, "ArchivoBlack-Regular.ttf")
FONTE_TEXTO = os.path.join(_PASTA_FONTES, "Archivo-VF.ttf")


def fonte_texto(tam, peso=800):
    """Archivo (variável) no peso pedido, pra texto menor. Sem o arquivo, cai na fonte grossa."""
    from PIL import ImageFont
    chave = ("texto", tam, peso)
    if chave not in _cache:
        if os.path.exists(FONTE_TEXTO):
            f = ImageFont.truetype(FONTE_TEXTO, tam)
            try:
                f.set_variation_by_axes([peso, 100])
            except Exception:
                pass
            _cache[chave] = f
        else:
            _cache[chave] = fonte(tam)
    return _cache[chave]


def fonte_cond(tam, peso=900, largura=78):
    """Archivo condensada (variável): título grande que cabe na largura do celular."""
    from PIL import ImageFont
    chave = ("cond", tam, peso, largura)
    if chave not in _cache:
        if os.path.exists(FONTE_TEXTO):
            f = ImageFont.truetype(FONTE_TEXTO, tam)
            try:
                f.set_variation_by_axes([peso, largura])
            except Exception:
                pass
            _cache[chave] = f
        else:
            _cache[chave] = fonte(tam)
    return _cache[chave]


def fonte(tam, arquivo=None):
    from PIL import ImageFont
    chave = (tam, arquivo)
    if chave not in _cache:
        for f in ([arquivo] if arquivo else []) + [os.environ.get("REACT_FONTE"), FONTE_TITULO] + _FONTES_GROSSAS:
            if f and os.path.exists(f):
                _cache[chave] = ImageFont.truetype(f, tam)
                break
        else:
            _cache[chave] = ImageFont.load_default(tam)
    return _cache[chave]
