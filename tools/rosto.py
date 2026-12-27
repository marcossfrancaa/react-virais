"""Acha rostos no vídeo (detector YuNet do OpenCV, roda no PC, grátis).

Usado no layout "bolinha":
- na SUA gravação: o recorte da bolinha sai do tamanho e da posição do seu rosto, medidos ao longo
  de todos os trechos usados (você se mexe), e fica parado o vídeo todo;
- no ORIGINAL: os rostos do convidado no vídeo todo, pra bolinha, cartões e faixa nunca ficarem em cima.

Precisa de: pip install opencv-python-headless. O modelo (230 KB) baixa sozinho na 1ª vez pra pasta rosto/.
Sem OpenCV ou sem internet: informe na mão no react.json ("bolinha": {"eu": [cx, cy, lado]} e
"rostos_original": [[x, y, w, h], ...], tudo de 0 a 1). Ver SKILL.md, layout bolinha.
"""
import os
import subprocess
import urllib.request

import numpy as np

URL_MODELO = ("https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
              "face_detection_yunet/face_detection_yunet_2023mar.onnx")
PASTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rosto")
MODELO = os.path.join(PASTA, "face_detection_yunet_2023mar.onnx")
_det = [None]


class SemDetector(Exception):
    pass


def _detector():
    if _det[0] is None:
        try:
            import cv2
        except ImportError:
            raise SemDetector("falta o OpenCV (pip install opencv-python-headless)")
        if not os.path.exists(MODELO) or os.path.getsize(MODELO) < 100_000:
            os.makedirs(PASTA, exist_ok=True)
            try:
                urllib.request.urlretrieve(URL_MODELO, MODELO + ".tmp")
                os.replace(MODELO + ".tmp", MODELO)
            except Exception as e:
                raise SemDetector(f"não deu pra baixar o modelo de rosto ({type(e).__name__})")
        _det[0] = cv2.FaceDetectorYN.create(MODELO, "", (320, 320), 0.6, 0.3, 50)
    return _det[0]


def _quadro(arq, t, largura=640):
    """Um quadro (RGB) em até 640 de largura, pra detectar rápido."""
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", arq, "-frames:v", "1",
           "-vf", f"scale='min({largura},iw)':-2", "-f", "image2pipe", "-vcodec", "png", "-"]
    png = subprocess.run(cmd, capture_output=True).stdout
    if not png:
        return None
    import cv2
    return cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)


def rostos(arq, tempos, nota_min=0.6):
    """Pra cada tempo: lista de rostos (x, y, w, h, nota) de 0 a 1 no quadro do arquivo."""
    d = _detector()
    out = []
    for t in tempos:
        fr = _quadro(arq, t)
        if fr is None:
            out.append([])
            continue
        h, w = fr.shape[:2]
        d.setInputSize((w, h))
        _, fs = d.detect(fr)
        lista = []
        for f in (fs if fs is not None else []):
            if float(f[14]) >= nota_min:
                lista.append((f[0] / w, f[1] / h, f[2] / w, f[3] / h, float(f[14])))
        out.append(lista)
    return out


def tempos_de(trechos, passo=0.5, maximo=80):
    """Tempos espalhados nos trechos [(ini, fim)], no máximo `maximo` no total."""
    tot = sum(max(b - a, 0) for a, b in trechos) or 1
    passo = max(passo, tot / maximo)
    ts = []
    for a, b in trechos:
        t = a + min(0.2, (b - a) / 2)
        while t < b:
            ts.append(t)
            t += passo
    return ts


def recorte_bolinha(arq, trechos, w0, h0, folga=1.85):
    """Recorte QUADRADO e FIXO da sua gravação pra bolinha: cabeça inteira, folga em cima e um pouco de ombro,
    centralizado. Volta (x0, y0, lado) em pixels da gravação, a nota do rosto e avisos.
    Nunca inventa fundo: se o rosto está perto da borda, o recorte encosta na borda e avisa."""
    det = rostos(arq, tempos_de(trechos))
    maiores = [max(l, key=lambda r: r[2] * r[3]) for l in det if l]
    avisos = []
    if len(maiores) < max(3, len(det) // 4):
        raise SemDetector(f"achei seu rosto em só {len(maiores)} de {len(det)} quadros da gravação")
    px = np.array([[r[0] * w0, r[1] * h0, r[2] * w0, r[3] * h0] for r in maiores])
    cx, cy = px[:, 0] + px[:, 2] / 2, px[:, 1] + px[:, 3] / 2
    fh = float(np.median(px[:, 3]))
    mx, my = float(np.median(cx)), float(np.median(cy))
    # quanto você se mexe (10% a 90%): o recorte cresce pra cabeça não sair dele
    dx = float(np.percentile(cx, 90) - np.percentile(cx, 10))
    dyy = float(np.percentile(cy, 90) - np.percentile(cy, 10))
    lado = min(max(fh * folga, fh * folga * 0.8 + max(dx, dyy)), fh * folga * 1.12)
    if lado > min(w0, h0):
        lado = float(min(w0, h0))
        avisos.append("seu rosto está muito perto da câmera ou você se mexe muito: a bolinha usa a gravação "
                      "inteira na menor medida e a cabeça pode encostar na borda")
    # cabeça: o detector pega das sobrancelhas ao queixo; o cabelo sobe ~0,45 do rosto.
    # topo do recorte = 9% de folga acima do topo da cabeça (cabeça ~70% da bolinha, um pouco de ombro)
    topo_cabeca = my - fh * 0.5 - fh * 0.45
    y0 = topo_cabeca - lado * 0.09 - dyy / 2
    x0 = mx - lado / 2
    x0c = min(max(x0, 0), w0 - lado)
    y0c = min(max(y0, 0), h0 - lado)
    if abs(x0c - x0) > lado * 0.06 or abs(y0c - y0) > lado * 0.06:
        avisos.append("você está perto da borda da gravação: o recorte da bolinha encostou na borda e o rosto "
                      "não fica bem no meio (grave mais no centro da câmera)")
    if lado < 220:
        avisos.append(f"seu rosto ocupa pouco da gravação (recorte de {int(lado)} px): a bolinha fica menos nítida; "
                      "grave mais perto da câmera ou com resolução maior")
    nota = {"rosto_frac": round(fh / lado, 3), "achou": f"{len(maiores)}/{len(det)}",
            "centro_x_frac": round((mx - x0c) / lado, 3), "topo_cabeca_frac": round((topo_cabeca - y0c) / lado, 3)}
    return (int(round(x0c)), int(round(y0c)), int(round(lado))), nota, avisos


def rostos_no_original(arq, trechos, com_tempo=False):
    """Todos os rostos do original nos trechos usados, de 0 a 1 no quadro do original.
    com_tempo=True: [(t, rosto)] pra saber onde está o rosto em cada bloco."""
    ts = tempos_de(trechos, passo=0.5, maximo=120)
    det = rostos(arq, ts, nota_min=0.7)
    if com_tempo:
        return [(t, r) for t, l in zip(ts, det) for r in l]
    return [r for l in det for r in l]
