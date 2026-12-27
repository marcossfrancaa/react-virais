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
import re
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

    # ---- feito pra comentar (o objetivo nº 1: o público se dividir e discutir nos comentários)
    import re
    from datetime import date
    pergs = reg.get("perguntas", [])
    eus = [b for b in reg["blocos"] if b["tipo"] == "eu"]
    fim_pergunta = any(p["t"] >= d * 0.75 for p in pergs)
    if not pergs:
        r(FALHA, "pergunta pro público", "nenhuma pergunta aberta na tela. Feche com \"veredito\" (vira \"E VOCÊ?\" com dois lados) "
          "ou \"pergunta\" no último comentário: quem decide é quem assiste")
    elif not fim_pergunta:
        r(AVISO, "pergunta pro público", "a pergunta aparece cedo. Deixe uma no fim também, que é quando a pessoa decide comentar")
    else:
        r(OK, "pergunta pro público", f"{len(pergs)} pergunta(s) aberta(s): " + "; ".join(" x ".join(p['lados']) for p in pergs))
    if len(pergs) == 1 and d > 35:
        r(AVISO, "pergunta no meio", "só uma pergunta. Ponha outra entre 30% e 70% do vídeo (\"pergunta\" num comentário do meio)")
    if reg.get("vereditos_fechados"):
        r(AVISO, "veredito fechado", "o veredito com ponteiro dá a resposta e encerra a discussão. Use o padrão aberto (sem \"modo\": \"fechado\")")
    if not reg.get("comentario_fixado"):
        r(AVISO, "comentário fixado", "falta \"comentario_fixado\": a primeira provocação que você fixa assim que posta")
    isca = re.compile(r"\b(curt[ea]|curtir|d[aá] (o |um )?like|deixa (o |seu )?like|like|cora[cç][aã]o|compartilh[ae]) (se|pra|para quem)\b|"
                      r"\b(sorteio|sortear|concorr|pr[eê]mio|ganh(a|ar|e) (um|uma|o|a)|giveaway|like if|like for|share if|comment to win)\b",
                      re.I)
    achou = [t for t in reg.get("textos_tela", []) if isca.search(t)]
    if achou:
        r(FALHA, "isca proibida", f"\"{achou[0][:60]}\": voto por curtida ou prêmio por comentário derruba o alcance "
          "(TikTok tira do Para Você, YouTube trata como spam). Pergunte de verdade, sem troca")
    else:
        r(OK, "isca proibida", "nenhum \"curte se...\", sorteio ou prêmio por comentário")
    # convite de inscrição: promete o que vem, nunca pede ajuda (referencias/cta-inscricao.md)
    mendiga = re.compile(r"\b(ajud[ae]r? o canal|apoi[ae]r? o canal|ajuda a gente|help (the|my|our) channel|"
                         r"support (the|my|our) channel|help (us|me) grow|ayuda al canal|apoya (el|al) canal)\b", re.I)
    falas_eu = [b.get("texto", "") for b in reg["blocos"] if b["tipo"] == "eu"]
    ajuda = [t for t in reg.get("textos_tela", []) + falas_eu if t and mendiga.search(t)]
    if ajuda:
        r(AVISO, "convite com promessa", f"\"{ajuda[0][:60]}\": pede ajuda em vez de prometer. Diga o que a pessoa "
          "ganha seguindo (o próximo react do assunto, toda semana um caso novo...)")
    else:
        r(OK, "convite com promessa", "nenhum \"ajuda o canal\"")
    esc = reg.get("escolha") or {}
    if not esc:
        r(FALHA, "escolha do original", "falta \"escolha\" no react.json (lados, viral, publicado, atemporal). "
          "Só entra vídeo polêmico que divide o público em dois lados")
    else:
        lados = esc.get("lados") or []
        if len(lados) < 2:
            r(FALHA, "escolha do original", "escreva os dois lados que vão brigar nos comentários (\"lados\"). Vídeo morno não entra")
        else:
            r(OK, "escolha do original", f"divide em: {lados[0]} x {lados[1]}" + (f" ({esc['viral']})" if esc.get("viral") else ""))
        if not esc.get("modelo"):
            r(AVISO, "modelo do perfil", "falta \"escolha.modelo\": qual vídeo que já viralizou no seu perfil este repete "
              "(tema, briga, gancho, duração). Perfil novo: diga que usou os virais de fora")
        else:
            r(OK, "modelo do perfil", str(esc["modelo"])[:80])
        if esc.get("datado"):
            r(FALHA, "assunto vivo", f"marcado como datado ({esc['datado']}): assunto que já passou não entra")
        pub = esc.get("publicado")
        if pub:
            try:
                dias = (date.today() - date.fromisoformat(str(pub)[:10])).days
            except ValueError:
                dias = None
            if dias is None:
                r(AVISO, "assunto vivo", f"data \"{pub}\" ilegível (use AAAA-MM-DD)")
            elif dias > 365 and not esc.get("atemporal"):
                r(FALHA, "assunto vivo", f"original de {dias // 30} meses atrás e não marcado como atemporal. "
                  "Só entra se o tema ainda é discutido hoje e nada na tela entrega a data")
            elif dias > 120 and not esc.get("atemporal"):
                r(AVISO, "assunto vivo", f"original de {dias // 30} meses: confira se o assunto ainda rende hoje")
            else:
                r(OK, "assunto vivo", f"{dias} dias" + (" (atemporal)" if esc.get("atemporal") else ""))
        else:
            r(AVISO, "assunto vivo", "falta \"publicado\" (data do original). Sem data não dá pra saber se parece velho")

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

    # ---- layout bolinha: medido, não chutado
    bol = reg.get("bolinha")
    if bol:
        bx = bol["box"]
        cx, cy, rr = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2, (bx[2] - bx[0]) / 2

        def bate_c(b_):
            nx, ny = min(max(cx, b_[0]), b_[2]), min(max(cy, b_[1]), b_[3])
            return (nx - cx) ** 2 + (ny - cy) ** 2 < rr * rr
        ruim = [n for n, u in bol["ui"] if bate_c(u)] + (["rosto do original"] if any(bate_c(f) for f in bol["rostos"]) else [])
        r(FALHA if ruim else OK, "bolinha no lugar", ("encosta em: " + ", ".join(ruim)) if ruim else
          f"canto livre fixo {bx}, fora de rosto, faixa, legenda e botões do app")
        nt = bol.get("nota") or {}
        fr = nt.get("rosto_frac")
        if fr is not None:
            r(OK if 0.30 <= fr <= 0.62 else AVISO, "rosto na bolinha",
              f"rosto ocupa {fr:.0%} da bolinha" + ("" if 0.30 <= fr <= 0.62 else " (o certo é 30% a 62%: cabeça inteira, nem longe nem cortada)"))
        for av in bol.get("avisos", []):
            r(AVISO, "bolinha", av)
        tfin = (reg.get("final") or {}).get("t")

        def bate(a_, b_):
            return not (a_[2] <= b_[0] or b_[2] <= a_[0] or a_[3] <= b_[1] or b_[3] <= a_[1])
        def rostos_em(t, tipo):
            # legenda: olhos e boca (o "núcleo"); cartão, nota, selo: o rosto inteiro com testa
            chave = "nucleo_bloco" if tipo == "legenda" else "rostos_bloco"
            for i, b_ in enumerate(reg["blocos"]):
                if b_["t0"] <= t < b_["t0"] + b_["dur"] and bol.get(chave):
                    return bol[chave][i]
            return bol["rostos"]
        em_rosto = sorted({k for k, t, b_ in reg["textos"] if k in ("legenda", "cartao", "nota", "pergunta", "selo", "pausa",
                                                                       "replay", "carimbo")
                           and not (tfin is not None and t >= tfin - 0.1) and any(bate(b_, f) for f in rostos_em(t, k))})
        r(FALHA if em_rosto else OK, "nada em cima de rosto",
          ("cobre rosto: " + ", ".join(em_rosto)) if em_rosto else "faixa, legenda e cartões fora dos rostos medidos")
    # ---- fechamento: pergunta falada com as duas respostas, sozinha, e nada depois
    fin = reg.get("final") or {}
    if fin.get("bloco") is not None:
        k_f = fin["bloco"]
        depois = [i for i, b_ in enumerate(reg["blocos"]) if i > k_f and b_["tipo"] == "eu"]
        r(FALHA if depois else OK, "nada depois da pergunta final",
          "tem fala sua depois da pergunta (não entregue o veredito: termine na pergunta)" if depois else
          "o vídeo termina na pergunta")
        pf = (reg.get("perguntas") or [{}])[-1] if reg.get("perguntas") else {}
        lados = [str(x).upper() for x in (pf.get("lados") or [])]
        genericos = {"CONCORDO", "DISCORDO", "SIM", "NÃO", "AGREE", "DISAGREE", "FATO", "EXAGERO", "FALSO", "VERDADE",
                     "DE ACUERDO", "EN CONTRA", "MEIA-VERDADE", "OPINIÃO"}
        if lados and (len(lados) != 2 or any(l in genericos for l in lados)):
            r(FALHA, "respostas da pergunta final", f"{' x '.join(lados)}: os botões têm que ser as duas respostas da "
              "própria pergunta (ex.: \"faria\" x \"deixaria\"), nunca concordo/discordo nem selo")
        else:
            r(OK, "respostas da pergunta final", " x ".join(lados) if lados else "sem botões (só a pergunta)")
        txt = (pf.get("texto") or "").lower()
        r(OK if re.search(r"\b(ou|or|o)\b", txt) else AVISO, "pergunta com dois lados",
          "pergunta põe os dois lados pra escolher" if re.search(r"\b(ou|or|o)\b", txt) else
          "a pergunta final não tem \"ou\": use o molde \"E você, faria X ou deixaria como está?\"")
    trocas = reg.get("legenda_trocas") or []
    r(AVISO if trocas else OK, "legenda conferida", (f"{len(trocas)} palavra(s) do whisper trocadas pelo seu texto; "
      "confira render/legenda.txt") if trocas else "texto da legenda em render/legenda.txt")

    # ---- letra mínima: todo texto na tela legível no celular (px num quadro 1080x1920)
    letras = reg.get("letras") or {}
    if letras:
        MIN_LETRA = 34
        peq = {k: v for k, v in letras.items() if v < MIN_LETRA}
        r(FALHA if peq else OK, "letra mínima",
          ("; ".join(f"{k}: {v:.0f}px" for k, v in peq.items()) + f" (mínimo {MIN_LETRA}px): corte palavras do texto "
           "pra caber com letra maior") if peq else
          f"todo texto com {MIN_LETRA}px ou mais (menor: {min(letras, key=letras.get)}, {min(letras.values()):.0f}px)")

    # ---- tela cheia: nada de barra lisa (preta ou de uma cor só) sobrando em cima, embaixo ou dos lados
    def barra_lisa(arq, n=10):
        dur_ = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arq],
                                    capture_output=True, text=True).stdout.strip() or 0)
        piores = []
        t_fim = (reg.get("final") or {}).get("t")
        for i in range(n):
            t = dur_ * (i + 0.5) / n
            if t_fim is not None and (reg.get("bolinha") and t >= t_fim - 0.1):
                continue                     # fechamento: o original escurece de propósito atrás da pergunta
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", arq, "-frames:v", "1", "-vf",
                                  "scale=270:-2,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
            if not raw:
                continue
            a_ = np.frombuffer(raw, np.uint8)
            w_ = 270
            h_ = len(a_) // w_
            img = a_[:h_ * w_].reshape(h_, w_).astype(np.float32)
            for eixo, nome in ((1, "linhas"), (0, "colunas")):
                lisa = (img.std(axis=eixo) < 2.2)
                run = mx = 0
                for v in lisa:
                    run = run + 1 if v else 0
                    mx = max(mx, run)
                tam = mx / (h_ if eixo == 1 else w_)
                if tam > 0.03:
                    piores.append((round(t, 1), nome, round(tam * 100)))
        return piores
    lisas = []
    for s_ in saidas[:1]:
        lisas = barra_lisa(s_)
    r(FALHA if lisas else OK, "tela cheia", (f"barra lisa no vídeo (ex.: {lisas[0][0]}s, {lisas[0][2]}% da tela em "
      f"{lisas[0][1]}): o original tem que cobrir a tela toda") if lisas else "o original cobre a tela toda, sem barra lisa")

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
