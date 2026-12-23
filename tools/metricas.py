#!/usr/bin/env python3
"""Lê as métricas de um vídeo postado e escreve em aprendizados/<nicho>.md o que mudar no próximo.

Três jeitos de dar os números (o mais fácil primeiro):
  1) PRINT: a pessoa manda o print da retenção (YouTube Studio > vídeo > Análises > Público,
     ou TikTok > vídeo > Análise). O Claude lê o print e preenche metricas.json assim:
        {"video": "titulo", "plataforma": "youtube", "views": 12000,
         "assistiram_pct": 78, "duracao_media_s": 36.5,
         "retencao": [[0, 100], [3, 92], [10, 85], [20, 80], [30, 74], [40, 70]]}
     (retencao = pares [segundo, % que ainda assiste]; assistiram_pct = "assistiram" x "deslizaram")
     python tools/metricas.py --json metricas.json
  2) CSV exportado do YouTube Studio (retenção do público): python tools/metricas.py --csv arquivo.csv --views 12000
  3) API (opcional, automático): python tools/metricas.py --api ID_DO_VIDEO
     Precisa de credenciais OAuth da própria pessoa (referencias/metricas.md). Ficam em
     credenciais/ no PC dela e NUNCA sobem pro GitHub.
  4) PAINEL DO CANAL (antes de cada vídeo novo): python tools/metricas.py --canal --nicho oracao
     Lista os vídeos postados há mais de 48 h (até --dias atrás), com views, duração média,
     curtidas, comentários, compartilhamentos e inscritos ganhos; mostra o melhor e o pior
     e anota no aprendizados/<nicho>.md. Não precisa rodar de dentro de um projeto.

Com --projeto projetos/<nome>, a análise liga cada queda da curva ao que estava na tela naquele segundo
(trecho do original ou você comentando, e o efeito), lido de render/eventos.json.
Só tire conclusão de vídeo postado há 48 h ou mais.
"""
import argparse
import csv
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAIZ = SKILL          # credenciais/ ficam na pasta da skill (nunca sobem pro GitHub)


ESCOPOS = ["https://www.googleapis.com/auth/yt-analytics.readonly",
           "https://www.googleapis.com/auth/youtube.readonly"]


def credenciais():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        sys.exit("Instale: pip install google-api-python-client google-auth-oauthlib")
    pasta = os.path.join(SKILL, "credenciais")
    seg, tok = os.path.join(pasta, "client_secret.json"), os.path.join(pasta, "token.json")
    cred = None
    if os.path.exists(tok):
        cred = Credentials.from_authorized_user_file(tok)
        if not set(ESCOPOS) <= set(cred.scopes or []):
            cred = None                     # token antigo sem a permissão de listar vídeos: autoriza de novo
        elif not cred.valid and cred.refresh_token:
            try:
                cred.refresh(Request())
            except Exception:
                cred = None
    if not cred or not cred.valid:
        if not os.path.exists(seg):
            sys.exit(f"Coloque o client_secret.json da SUA conta em {pasta} (veja referencias/metricas.md).")
        cred = InstalledAppFlow.from_client_secrets_file(seg, ESCOPOS).run_local_server(port=0)
    os.makedirs(pasta, exist_ok=True)
    open(tok, "w").write(cred.to_json())
    return cred


def da_api(video_id):
    from googleapiclient.discovery import build
    cred = credenciais()
    yt = build("youtubeAnalytics", "v2", credentials=cred)
    hoje = date.today().isoformat()
    base = yt.reports().query(ids="channel==MINE", startDate="2020-01-01", endDate=hoje, filters=f"video=={video_id}",
                              metrics="views,averageViewDuration,averageViewPercentage").execute()
    views, avd, avp = (base.get("rows") or [[0, 0, 0]])[0]
    ret = yt.reports().query(ids="channel==MINE", startDate="2020-01-01", endDate=hoje,
                             filters=f"video=={video_id};audienceType==ORGANIC", dimensions="elapsedVideoTimeRatio",
                             metrics="audienceWatchRatio").execute()
    return {"video": video_id, "plataforma": "youtube", "views": views, "duracao_media_s": avd,
            "duracao_media_pct": avp, "retencao_ratio": [[r[0], r[1] * 100] for r in ret.get("rows", [])]}


def do_canal(dias):
    """Vídeos do canal postados há mais de 48 h (e há menos de `dias`), com os números de cada um."""
    from googleapiclient.discovery import build
    cred = credenciais()
    dados = build("youtube", "v3", credentials=cred)
    analise = build("youtubeAnalytics", "v2", credentials=cred)
    agora = datetime.now(timezone.utc)
    canal = dados.channels().list(part="contentDetails,snippet", mine=True).execute()["items"][0]
    uploads = canal["contentDetails"]["relatedPlaylists"]["uploads"]
    videos, pagina = [], None
    while True:
        r = dados.playlistItems().list(part="contentDetails,snippet", playlistId=uploads, maxResults=50,
                                       pageToken=pagina).execute()
        for it in r.get("items", []):
            quando = datetime.fromisoformat(it["contentDetails"]["videoPublishedAt"].replace("Z", "+00:00"))
            horas = (agora - quando).total_seconds() / 3600
            if 48 <= horas <= dias * 24:
                videos.append({"id": it["contentDetails"]["videoId"], "titulo": it["snippet"]["title"],
                               "postado": quando.date().isoformat(), "horas": horas})
        pagina = r.get("nextPageToken")
        velho = r.get("items") and (agora - datetime.fromisoformat(
            r["items"][-1]["contentDetails"]["videoPublishedAt"].replace("Z", "+00:00"))).days > dias
        if not pagina or velho:
            break
    metricas = "views,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained"
    for v in videos:
        rows = analise.reports().query(ids="channel==MINE", startDate=v["postado"], endDate=agora.date().isoformat(),
                                       filters=f"video=={v['id']}", metrics=metricas).execute().get("rows") or [[0] * 7]
        for k, x in zip(metricas.split(","), rows[0]):
            v[k] = x
    return canal["snippet"]["title"], videos


def painel(dias, nicho):
    nome, videos = do_canal(dias)
    if not videos:
        print(f"{nome}: nenhum vídeo postado entre 48 h e {dias} dias atrás. Siga sem painel (diga isso à pessoa).")
        return
    for v in videos:
        v["nota"] = (v["averageViewPercentage"] or 0) + 2 * 100 * (v["shares"] + v["comments"]) / max(v["views"], 1)
    videos.sort(key=lambda v: v["nota"], reverse=True)
    print(f"{nome}: {len(videos)} vídeo(s) postados há mais de 48 h (até {dias} dias)")
    print("views | duração média | % assistido | curt. | coment. | compart. | inscritos | título")
    for v in videos:
        print(f"{v['views']} | {v['averageViewDuration']:.0f}s | {v['averageViewPercentage']:.0f}% | {v['likes']} | "
              f"{v['comments']} | {v['shares']} | {v['subscribersGained']} | {v['titulo']}")
    melhor, pior = videos[0], videos[-1]
    print(f"Melhor: {melhor['titulo']} (repita a estrutura dele com outra situação)")
    if len(videos) > 1:
        print(f"Pior: {pior['titulo']} (não repita gancho, capa e tema dele)")
    print("Pra ver onde a curva cai: rode --api ID_DO_VIDEO de dentro da pasta do vídeo.")
    print("A taxa de cliques da capa (CTR) e 'assistiram x deslizaram' não vêm pela API: peça o print do Studio.")
    arq = os.path.join(SKILL, "aprendizados", f"{nicho}.md")
    if not os.path.exists(arq):
        modelo = open(os.path.join(SKILL, "aprendizados", "_modelo.md"), encoding="utf-8").read()
        open(arq, "w", encoding="utf-8").write(modelo.replace("<nicho>", nicho))
    txt = open(arq, encoding="utf-8").read().rstrip("\n")
    if "## Painel do canal" not in txt:
        txt += "\n\n## Painel do canal (antes de cada vídeo)"
    txt += (f"\n- {date.today().isoformat()}: {len(videos)} vídeos (48 h+). Melhor: {melhor['titulo']} "
            f"({melhor['averageViewPercentage']:.0f}% assistido, {melhor['views']} views)."
            + (f" Pior: {pior['titulo']} ({pior['averageViewPercentage']:.0f}%)." if len(videos) > 1 else "") + "\n")
    open(arq, "w", encoding="utf-8").write(txt)
    print(arq)


def do_csv(caminho):
    with open(caminho, encoding="utf-8-sig") as f:
        linhas = [l for l in csv.reader(f) if l]
    pontos = []
    for l in linhas[1:]:
        nums = []
        for c in l:
            try:
                nums.append(float(c.replace("%", "").replace(",", ".")))
            except ValueError:
                pass
        if len(nums) >= 2:
            pontos.append(nums[:2])
    pos_pct = max(p[0] for p in pontos) <= 1.0 or "%" in linhas[0][0] or "ratio" in linhas[0][0].lower()
    return {"video": os.path.basename(caminho), "plataforma": "youtube",
            ("retencao_ratio" if pos_pct else "retencao"): pontos}



def ponto_convite(ret, avd, dur):
    """Onde pôr o convite de inscrição: um pouco antes da duração média, num trecho da curva sem queda
    (enquanto a maior parte do público ainda está assistindo). Veja referencias/cta-inscricao.md."""
    if not avd or not dur:
        return None
    alvo = 0.9 * avd
    trechos = []
    for (t0, r0), (t1, r1) in zip(ret, ret[1:]):
        if t1 > t0 and 0.15 * dur <= t0 <= avd:
            trechos.append(((r0 - r1) / (t1 - t0), t0))
    if trechos:
        vel = sorted(v for v, _ in trechos)
        calmo = [t for v, t in trechos if v <= vel[len(vel) // 2]] or [t for _, t in trechos]
        return min(calmo, key=lambda t: abs(t - alvo))
    return max(0.15 * dur, alvo)

def analisa(m, nicho, projeto=None):
    reg = {}
    if projeto and os.path.exists(os.path.join(projeto, "render", "eventos.json")):
        reg = json.load(open(os.path.join(projeto, "render", "eventos.json"), encoding="utf-8"))
    dur = reg.get("duracao") or m.get("duracao_s") or 60.0
    if "retencao_ratio" in m:
        k = 1.0 if max(p[0] for p in m["retencao_ratio"]) <= 1.0 else 0.01
        m["retencao"] = [[p[0] * k * dur, p[1]] for p in m["retencao_ratio"]]
    ret = sorted(m.get("retencao", []))
    quedas = []
    for (t0, r0), (t1, r1) in zip(ret, ret[1:]):
        if t1 > t0:
            quedas.append(((r0 - r1) / (t1 - t0), t0, t1, r0 - r1))
    quedas.sort(reverse=True)

    def onde(t):
        b = next((x for x in reg.get("blocos", []) if x["t0"] <= t < x["t0"] + x["dur"]), None)
        if not b:
            return "(sem registro)", "?"
        ev = [k for te, k in reg.get("eventos", []) if abs(te - t) < 1.5 and k != "legenda"]
        quem = "você comentando" if b["tipo"] == "eu" else "trecho do original"
        return quem, ", ".join(ev) or "sem efeito"

    regras, achados = [], []
    for vel, t0, t1, perda in quedas[:3]:
        txt, cena = onde((t0 + t1) / 2)
        achados.append(f"{t0:.0f}-{t1:.0f}s perdeu {perda:.0f} pontos: {txt} ({cena})")
        if t1 <= 3:
            regras.append("gancho: a imagem dos 2 primeiros segundos tem que mostrar a situação; pergunta mais curta e mais estranha")
        elif txt == "trecho do original":
            regras.append(f"original de {t0:.0f}s: entrar comentando antes, ou cortar esse trecho do original")
        elif txt == "você comentando" and cena == "sem efeito":
            regras.append(f"seu comentário em {t0:.0f}s: mais curto, ou com círculo/cartão/carimbo")
        elif t0 > dur * 0.8:
            regras.append("final: chegar mais rápido na virada; CTA logo depois")
        else:
            regras.append(f"meio ({t0:.0f}s): mais coisa acontecendo (zoom, círculo, corte) ou encurtar")
    avd = m.get("duracao_media_s")
    pct = m.get("duracao_media_pct") or (avd / dur * 100 if avd else None)
    avd = avd or (pct * dur / 100 if pct else None)
    if pct and pct >= 95:
        regras.append(f"duração média {pct:.0f}%: estrutura funcionando, manter e testar só o gancho")
    elif pct and pct < 70:
        regras.append(f"duração média {pct:.0f}%: a pessoa sai antes do fim; cortar a parte onde a curva cai e trocar por algo mais forte ")
    pc = ponto_convite(ret, avd, dur)
    if pc is not None:
        if pct and pct >= 90:
            regras.append(f"convite de inscrição: a média ({pct:.0f}%) chega perto do fim, então o convite do fim já está no pico; mantenha, com promessa do que vem")
        else:
            regras.append(f"convite de inscrição por volta de {pc:.0f} s (antes da duração média de {avd or pct * dur / 100:.0f} s, num trecho sem queda), dizendo o que a pessoa ganha nos próximos vídeos")
    sw = m.get("assistiram_pct")
    if sw is not None and sw < 70:
        regras.append(f"só {sw:.0f}% assistiram (o resto deslizou): trocar o primeiro quadro e a primeira frase")
    return achados, regras, pct


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--json")
    g.add_argument("--csv")
    g.add_argument("--api")
    g.add_argument("--canal", action="store_true", help="painel dos vídeos postados há mais de 48 h")
    ap.add_argument("--dias", type=int, default=28, help="com --canal: até quantos dias atrás")
    ap.add_argument("--views", type=int)
    ap.add_argument("--nicho")
    ap.add_argument("--projeto", help="pasta do projeto (lê react.json e render/eventos.json)")
    a = ap.parse_args()
    cfg = {}
    if a.projeto and os.path.exists(os.path.join(a.projeto, "react.json")):
        cfg = json.load(open(os.path.join(a.projeto, "react.json"), encoding="utf-8"))
    if a.canal:
        return painel(a.dias, a.nicho or cfg.get("nicho", "react"))
    m = json.load(open(a.json, encoding="utf-8")) if a.json else (do_csv(a.csv) if a.csv else da_api(a.api))
    if a.views:
        m["views"] = a.views
    falas = cfg
    nicho = a.nicho or cfg.get("nicho", "react")
    achados, regras, pct = analisa(m, nicho, a.projeto)
    arq = os.path.join(SKILL, "aprendizados", f"{nicho}.md")
    if not os.path.exists(arq):
        modelo = open(os.path.join(SKILL, "aprendizados", "_modelo.md"), encoding="utf-8").read()
        open(arq, "w", encoding="utf-8").write(modelo.replace("<nicho>", nicho))
    txt = open(arq, encoding="utf-8").read()
    linha = (f"| {date.today().isoformat()} | {m.get('video', falas.get('titulo', ''))} | {m.get('views', '?')} | "
             f"{m.get('assistiram_pct', '?')} | {f'{pct:.0f}%' if pct else '?'} | "
             f"{achados[0].split(' perdeu')[0] if achados else '-'} | {achados[0].split(': ', 1)[1] if achados else '-'} |")
    txt = txt.replace("|---|---|---|---|---|---|---|\n", "|---|---|---|---|---|---|---|\n" + linha + "\n", 1)
    painel_txt = ""
    if "\n## Painel do canal" in txt:                 # regras ficam acima do painel
        txt, painel_txt = txt.split("\n## Painel do canal", 1)
        painel_txt = "\n## Painel do canal" + painel_txt
    for r in regras:
        if r not in txt:
            txt = txt.rstrip("\n") + f"\n- {r} (visto em {m.get('video', 'vídeo')})\n"
    txt += painel_txt
    open(arq, "w", encoding="utf-8").write(txt)
    print("Maiores quedas:")
    for x in achados:
        print("  -", x)
    print("O que mudar no próximo:")
    for r in regras:
        print("  -", r)
    print(arq)


if __name__ == "__main__":
    main()
