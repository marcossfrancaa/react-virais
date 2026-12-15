#!/usr/bin/env python3
"""Confere o vídeo pronto contra as regras da skill ANTES de postar. Não posta nada.

Uso: python tools/medir.py projetos/meu-react      (TELA=horizontal pra conferir o deitado)

Confere: duração, quanto do vídeo é você falando (monetização), maior trecho seguido do original,
ritmo (algo muda a cada poucos segundos), imagem parada, capa no 1º quadro, loop, volume de cada
plataforma e texto dentro da zona segura. Sai com erro (código 1) se alguma regra obrigatória falhar.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import projeto  # noqa: E402
from sons import mede_lufs  # noqa: E402
import plataformas  # noqa: E402

OK, AVISO, FALHA = "ok", "aviso", "FALHA"


def cinza_pequeno(arq, w=72, h=128):
    cmd = ["ffmpeg", "-loglevel", "error", "-i", arq, "-vf", f"fps=10,scale={w}:{h}", "-f", "rawvideo",
           "-pix_fmt", "gray", "-"]
    b = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, h, w).astype(np.float32)


def quadro_ponta(arq, w, h, fim=False):
    """O 1º quadro de verdade (ou o último, com fim=True). O filtro fps não serve pra isso:
    o 1º quadro dele pode não ser o 1º do arquivo, e aí o loop dava diferença falsa."""
    ent = (["-sseof", "-0.3"] if fim else []) + ["-i", arq]
    b = subprocess.run(["ffmpeg", "-loglevel", "error"] + ent + ["-vf", f"scale={w}:{h}", "-pix_fmt", "gray"]
                       + ([] if fim else ["-frames:v", "1"]) + ["-f", "rawvideo", "-"],
                       capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, h, w)[-1].astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pasta")
    a = ap.parse_args()
    cfg, raiz = projeto(a.pasta)
    tela = cfg["tela"]
    reg_arq = os.path.join(raiz, "render", "eventos.json")
    if not os.path.exists(reg_arq):
        sys.exit("Rode antes: python tools/render.py " + a.pasta)
    reg = json.load(open(reg_arq, encoding="utf-8"))
    if reg["tela"] != tela:
        sys.exit(f"O último render foi {reg['tela']}. Rode o render de novo ou use TELA={reg['tela']}")
    res = []

    def r(nivel, regra, detalhe):
        res.append((nivel, regra, detalhe))

    # ---- duração
    d = reg["duracao"]
    if d < 15 or d > 180:
        r(FALHA, "duração", f"{d:.1f}s (Shorts aceita até 3 min; abaixo de 15 s não dá tempo de comentar)")
    elif tela == "vertical" and not 50 <= d <= 70:
        r(AVISO, "duração", f"{d:.1f}s. O padrão é perto de 1 min (50 a 70 s) quando o assunto rende")
    else:
        r(OK, "duração", f"{d:.1f}s")

    # ---- monetização: sua voz, trecho do original
    eu = sum(b["dur"] for b in reg["blocos"] if b["tipo"] == "eu")
    orig = [b["dur"] for b in reg["blocos"] if b["tipo"] in ("clipe", "abertura")]
    pc = eu / d * 100
    if pc < 20:
        r(FALHA, "sua voz", f"{pc:.0f}% do vídeo. Mínimo 20% (meta 25% ou mais): react sem comentário é conteúdo reutilizado")
    elif pc < 25:
        r(AVISO, "sua voz", f"{pc:.0f}% do vídeo. Meta: 25% ou mais")
    else:
        r(OK, "sua voz", f"{pc:.0f}% do vídeo é você comentando")
    maior = max(orig or [0])
    if maior > 20:
        r(FALHA, "trecho do original", f"{maior:.1f}s seguidos. Corte em pedaços de até 15 s com você no meio")
    elif maior > 15:
        r(AVISO, "trecho do original", f"{maior:.1f}s seguidos. Ideal: até 15 s")
    else:
        r(OK, "trecho do original", f"maior trecho seguido {maior:.1f}s")
    po = sum(orig) / d * 100
    r(FALHA if po > 75 else OK, "original no total", f"{po:.0f}% do vídeo (máximo 75%)")
    if len([b for b in reg["blocos"] if b["tipo"] == "eu"]) < 2:
        r(FALHA, "comentários", "só 1 comentário seu. Entre pelo menos 2 vezes no meio do vídeo")

    for av in reg.get("avisos", []):
        r(AVISO, "montagem", av)

    # ---- formato abertura crua + checagem
    ab = sum(b["dur"] for b in reg["blocos"] if b["tipo"] == "abertura")
    if ab:
        if ab > 5:
            r(FALHA, "abertura crua", f"{ab:.1f}s. Máximo 5 s (ideal até 3 s): só o auge da polêmica")
        elif ab > 3:
            r(AVISO, "abertura crua", f"{ab:.1f}s. Ideal até 3 s")
        else:
            r(OK, "abertura crua", f"{ab:.1f}s, depois congela e rebobina")
    fun = [f for f in reg.get("funcoes", []) if f]
    n_eu = len([b for b in reg["blocos"] if b["tipo"] == "eu"])
    if n_eu >= 3:
        if len(set(fun)) < 3:
            r(AVISO, "falas variadas", f"{len(set(fun))} função(ões) diferentes nas suas falas ({', '.join(sorted(set(fun))) or 'nenhuma marcada'}). "
              "Use pelo menos 3 (contexto, concordo_viro, dado, contraponto, pergunta, previsao, veredito)")
        else:
            r(OK, "falas variadas", f"{len(set(fun))} funções: {', '.join(sorted(set(fun)))}")
    sem_fonte = [c for c in reg.get("checagens", []) if not c["fonte"]]
    if sem_fonte:
        r(FALHA, "fonte das checagens", f"{len(sem_fonte)} nota(s)/cartão(ões) sem \"fonte\" (ex.: {sem_fonte[0]['t']}s). "
          "Fato na tela sem fonte não entra")
    elif reg.get("checagens"):
        r(OK, "fonte das checagens", f"{len(reg['checagens'])} com fonte")

    # ---- ritmo: eventos visuais
    ev = [t for t, k in reg["eventos"] if k != "legenda"]
    pior = 99
    for ini in np.arange(0, max(d - 10, 0.01), 1.0):
        n = sum(1 for t in ev if ini <= t < ini + 10)
        pior = min(pior, n)
    r(OK if pior >= 2 else AVISO, "ritmo", f"no pior trecho de 10 s acontecem {pior} coisas novas (corte, pausa, zoom, círculo...)."
      + ("" if pior >= 2 else " Coloque um zoom, círculo ou cartão ali"))

    # ---- imagem parada, capa, loop (no arquivo de vídeo)
    saidas = [os.path.join(raiz, s) for s in reg["saidas"]]
    v = saidas[0]
    pw, ph = (128, 72) if tela == "horizontal" else (72, 128)   # na proporção do vídeo
    g = cinza_pequeno(v, pw, ph)
    dif = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))
    parado, maior_parado = 0, 0
    for x in dif:
        parado = parado + 1 if x < 0.6 else 0
        maior_parado = max(maior_parado, parado)
    sp = maior_parado / 10
    r(FALHA if sp > 2.5 else OK, "imagem parada", f"maior trecho sem mudar nada: {sp:.1f}s (máximo 2,5 s)")
    laco = np.abs(quadro_ponta(v, pw, ph) - quadro_ponta(v, pw, ph, fim=True)).mean()
    r(OK if laco < 12 else AVISO, "loop", f"diferença entre o último e o primeiro quadro: {laco:.1f}"
      + ("" if laco < 12 else " (o fim não emenda no começo)"))
    capa = [c for c in reg["capas"] if "capa" in c]
    r(OK if capa and reg.get("capa") else FALHA, "capa no 1º quadro",
      f"{capa[0]} com a frase \"{reg.get('capa', '')}\"" if capa and reg.get("capa") else "falta \"capa\" no react.json")
    if tela == "horizontal":
        th = os.path.join(raiz, "render", "thumb.jpg")
        ok = os.path.exists(th) and os.path.getsize(th) < 2 * 1024 * 1024
        r(OK if ok else FALHA, "thumbnail 16:9", "render/thumb.jpg 1280x720" if ok else "faltou a thumb.jpg")

    # ---- volume
    for s in saidas:
        p = os.path.basename(s).split("_")[1].split(".")[0]
        alvo = plataformas.PLATAFORMAS[p]["lufs"]
        L = mede_lufs(s)
        r(OK if abs(L - alvo) <= 1 else FALHA, f"volume {p}", f"{L:.1f} LUFS (alvo {alvo:.0f})")

    # ---- qualidade master
    ruins_m = [f"{os.path.basename(s)}: {p}" for s in saidas for p in plataformas.confere_master(s)]
    r(FALHA if ruins_m else OK, "qualidade master", "; ".join(ruins_m) + " (renderize de novo sem FPS=30)" if ruins_m
      else "1080x1920/1920x1080 a 60 quadros por segundo, H.264")

    # ---- metadados
    sujos = []
    arqs = saidas + [os.path.join(raiz, c) if not os.path.isabs(c) else c for c in reg["capas"]]
    for arq in arqs:
        if os.path.exists(arq):
            sobra = plataformas.confere_limpo(arq)
            if sobra:
                sujos.append(f"{os.path.basename(arq)}: {', '.join(sobra)}")
    r(FALHA if sujos else OK, "metadados limpos", ("; ".join(sujos) + " (rode tools/limpa.py nesses arquivos)") if sujos
      else "vídeos e capas sem nome de programa, data ou EXIF")

    # ---- zona segura
    x0, y0, x1, y1 = reg["seguro"]
    fora = []
    for k, t, (a0, b0, a1, b1) in reg["textos"]:
        if k == "caixa":                     # a caixa de jornal pode ir de lado a lado; só não entra no topo/rodapé
            if b0 < y0 - 40 or b1 > y1 + 40:
                fora.append((k, t))
        elif a0 < x0 - 5 or a1 > x1 + 5 or b0 < y0 - 5 or b1 > y1 + 5:
            fora.append((k, t))
    if fora:
        tipos = sorted({k for k, _ in fora})
        r(FALHA, "zona segura", f"{len(fora)} quadros com texto fora ({', '.join(tipos)}; ex.: {fora[0][1]}s)")
    else:
        r(OK, "zona segura", "todo texto longe dos botões e da descrição do app")

    # ---- variação (repetitivo)
    hist = os.path.join(os.path.dirname(raiz), "_historico.json")
    if os.path.exists(hist):
        h = json.load(open(hist, encoding="utf-8"))
        iguais = [x for x in h[-10:] if x.get("projeto") != os.path.basename(raiz) and (x.get("caixa") == reg["caixa"] or x.get("titulo") == cfg.get("titulo"))]
        r(AVISO if iguais else OK, "variação", "título ou caixa igual a um dos últimos 10 vídeos" if iguais
          else "diferente dos últimos 10 vídeos")

    print(f"\nConferência: {os.path.basename(raiz)} ({tela})\n")
    for nivel, regra, det in res:
        print(f"  [{nivel:5}] {regra}: {det}")
    falhas = [x for x in res if x[0] == FALHA]
    print(f"\n{len(falhas)} falha(s), {len([x for x in res if x[0] == AVISO])} aviso(s).")
    if not falhas:
        try:
            h = json.load(open(hist, encoding="utf-8")) if os.path.exists(hist) else []
            if not h or h[-1].get("projeto") != os.path.basename(raiz):
                h.append({"projeto": os.path.basename(raiz), "titulo": cfg.get("titulo"), "caixa": reg["caixa"],
                          "nicho": cfg.get("nicho")})
                json.dump(h[-50:], open(hist, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        except OSError:
            pass
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
