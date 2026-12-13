#!/usr/bin/env python3
"""Acha Shorts que estouraram num nicho (outliers): views muito acima dos inscritos do canal.

Precisa de YOUTUBE_API_KEY no .env (grátis no Google Cloud: ative "YouTube Data API v3"
e crie uma chave de API). Sem chave, faça a pesquisa na mão (referencias/pesquisa-outliers.md).

Uso: python tools/outliers.py "prayer before phone" --pais US --idioma en --dias 90
     python tools/outliers.py "oração da manhã" --pais BR --idioma pt
Saída: tabela na tela + pesquisa/<termo>.md (views, inscritos, razão, link)
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.dirname(os.path.dirname(RAIZ))
API = "https://www.googleapis.com/youtube/v3/"


def carregar_env():
    for pasta in (RAIZ, SKILL):
        c = os.path.join(pasta, ".env")
        if os.path.exists(c):
            for ln in open(c, encoding="utf-8"):
                ln = ln.strip()
                if ln and not ln.startswith("#") and "=" in ln:
                    k, v = ln.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"'))


def get(rota, **p):
    p["key"] = os.environ["YOUTUBE_API_KEY"]
    with urllib.request.urlopen(API + rota + "?" + urllib.parse.urlencode(p), timeout=30) as r:
        return json.load(r)


def segundos(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    h, mi, s = (int(x or 0) for x in m.groups()) if m else (0, 0, 0)
    return h * 3600 + mi * 60 + s


def main():
    carregar_env()
    if not os.environ.get("YOUTUBE_API_KEY"):
        sys.exit("Falta YOUTUBE_API_KEY no .env. Sem ela, pesquise na mão (referencias/pesquisa-outliers.md).")
    ap = argparse.ArgumentParser()
    ap.add_argument("termo")
    ap.add_argument("--pais", default="US")
    ap.add_argument("--idioma", default="en")
    ap.add_argument("--dias", type=int, default=90)
    ap.add_argument("--min_razao", type=float, default=5.0)
    a = ap.parse_args()
    desde = (datetime.now(timezone.utc) - timedelta(days=a.dias)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = []
    tok = None
    for _ in range(2):   # até 100 vídeos
        r = get("search", part="id", q=a.termo, type="video", videoDuration="short", order="viewCount",
                regionCode=a.pais, relevanceLanguage=a.idioma, publishedAfter=desde, maxResults=50,
                **({"pageToken": tok} if tok else {}))
        ids += [i["id"]["videoId"] for i in r.get("items", [])]
        tok = r.get("nextPageToken")
        if not tok:
            break
    vids = []
    for i in range(0, len(ids), 50):
        vids += get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50]))["items"]
    canais = {}
    cids = list({v["snippet"]["channelId"] for v in vids})
    for i in range(0, len(cids), 50):
        for c in get("channels", part="statistics", id=",".join(cids[i:i + 50]))["items"]:
            canais[c["id"]] = int(c["statistics"].get("subscriberCount", 0) or 0)
    linhas = []
    for v in vids:
        views = int(v["statistics"].get("viewCount", 0))
        subs = max(1, canais.get(v["snippet"]["channelId"], 0))
        dur = segundos(v["contentDetails"].get("duration"))
        if dur > 180:
            continue
        linhas.append((views / subs, views, subs, dur, v["snippet"]["title"], v["snippet"]["channelTitle"],
                       "https://youtube.com/shorts/" + v["id"]))
    linhas.sort(reverse=True)
    bons = [l for l in linhas if l[0] >= a.min_razao][:15] or linhas[:10]
    os.makedirs(os.path.join(SKILL, "pesquisa"), exist_ok=True)
    nome = re.sub(r"[^a-z0-9]+", "-", a.termo.lower()).strip("-")
    saida = os.path.join(SKILL, "pesquisa", f"{nome}-{a.pais}.md")
    with open(saida, "w", encoding="utf-8") as f:
        f.write(f"# Outliers: {a.termo} ({a.pais}, últimos {a.dias} dias)\n\n")
        f.write("| razão | views | inscritos | s | título | canal | link |\n|---|---|---|---|---|---|---|\n")
        for raz, vw, sb, d, t, c, u in bons:
            f.write(f"| {raz:.0f}x | {vw:,} | {sb:,} | {d} | {t} | {c} | {u} |\n")
        f.write("\nPróximo passo: abrir os 3 primeiros e anotar só a ESTRUTURA (gancho 0-2 s, marcos, virada, final, CTA).\n")
    for raz, vw, sb, d, t, c, u in bons:
        print(f"{raz:7.0f}x  {vw:>12,} views  {sb:>10,} insc  {d:>3}s  {t[:60]}  {u}")
    print(saida)


if __name__ == "__main__":
    main()
