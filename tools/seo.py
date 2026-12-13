#!/usr/bin/env python3
"""Pesquisa de SEO pra postar: o que as pessoas DIGITAM na busca e quais tags os vídeos
que estão bombando usam. Rode a cada vídeo, antes de escrever título, descrição e tags.

1. Sugestões da busca do YouTube (autocompletar): grátis, sem chave. São as buscas reais.
2. Com YOUTUBE_API_KEY no .env: pega os vídeos mais vistos do termo nos últimos N dias
   e conta as tags, hashtags e palavras dos títulos deles (pesadas pelas views).

Uso: python tools/seo.py "oração da manhã" --pais BR --idioma pt
     python tools/seo.py "morning prayer" --pais US --idioma en --dias 30
Saída: na tela + pesquisa/seo-<termo>.md (na pasta onde rodou)
"""
import argparse
import json
import math
import os
import re
import string
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

API = "https://www.googleapis.com/youtube/v3/"
SUGERE = "https://suggestqueries.google.com/complete/search"
AQUI = os.path.dirname(os.path.abspath(__file__))
VAZIAS = set("a o e de da do das dos em no na nos nas um uma pra para por com que se the of to and in on for a is my your you me".split())


def carregar_env():
    pastas, p = [os.getcwd()], AQUI
    for _ in range(4):
        p = os.path.dirname(p)
        pastas.append(p)
    for pasta in pastas:
        c = os.path.join(pasta, ".env")
        if os.path.exists(c):
            for ln in open(c, encoding="utf-8"):
                ln = ln.strip()
                if ln and not ln.startswith("#") and "=" in ln:
                    k, v = ln.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"'))


def _json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode(r.headers.get_content_charset() or "utf-8", "replace"))


PAIS_DO_IDIOMA = {"pt": "BR", "en": "US", "es": "MX", "fr": "FR", "it": "IT", "de": "DE", "hi": "IN", "ja": "JP"}


def padrao_do_projeto():
    """Idioma e país do canal: o do roteiro (falas.json ou react.json da pasta onde rodou).
    Canal em inglês pesquisa em inglês nos EUA, não no Brasil em português."""
    for nome in ("falas.json", "react.json"):
        arq = os.path.join(os.getcwd(), nome)
        if os.path.exists(arq):
            try:
                cfg = json.load(open(arq, encoding="utf-8"))
            except ValueError:
                continue
            lg = (cfg.get("lingua") or cfg.get("idioma") or "").split("-")[0].split("_")[0].lower()
            if lg:
                return lg, (cfg.get("pais") or PAIS_DO_IDIOMA.get(lg, "US")).upper()
    return None, None


def sugestoes(termo, idioma, pais):
    """Autocompletar do YouTube: o termo sozinho e o termo + cada letra.
    Se a busca for bloqueada ou não responder, AVISA (não devolve lista vazia calada)."""
    vistos, falhas, erro = [], 0, None
    extras = [""] + [f" {c}" for c in string.ascii_lowercase if c not in "kwxyz"]
    for extra in extras:
        q = urllib.parse.urlencode({"client": "firefox", "ds": "yt", "hl": idioma, "gl": pais, "q": termo + extra})
        try:
            for s in _json(f"{SUGERE}?{q}")[1]:
                if s not in vistos:
                    vistos.append(s)
        except Exception as e:
            falhas += 1
            erro = e
    if falhas:
        print(f"AVISO: {falhas} de {len(extras)} buscas do autocompletar falharam ({erro}). "
              + ("A busca foi bloqueada daqui: pesquise as palavras-chave na web ou abrindo a busca do YouTube."
                 if falhas == len(extras) else "A lista pode estar incompleta."))
    elif not vistos:
        print("AVISO: o autocompletar não sugeriu nada pra esse termo. Tente um termo mais curto ou pesquise na web.")
    return vistos


def get(rota, **p):
    p["key"] = os.environ["YOUTUBE_API_KEY"]
    return _json(API + rota + "?" + urllib.parse.urlencode(p))


def tags_virais(termo, idioma, pais, dias):
    desde = (datetime.now(timezone.utc) - timedelta(days=dias)).strftime("%Y-%m-%dT%H:%M:%SZ")
    busca = get("search", part="id", q=termo, type="video", order="viewCount", maxResults=50,
                publishedAfter=desde, regionCode=pais, relevanceLanguage=idioma)
    ids = [i["id"]["videoId"] for i in busca.get("items", [])]
    if not ids:
        return [], Counter(), Counter(), Counter()
    vids = get("videos", part="snippet,statistics", id=",".join(ids)).get("items", [])
    tags, hashtags, palavras, top = Counter(), Counter(), Counter(), []
    for v in vids:
        sn, st = v["snippet"], v.get("statistics", {})
        views = int(st.get("viewCount", 0))
        peso = math.log10(views + 10)
        for t in sn.get("tags", []):
            tags[t.lower()] += peso
        texto = sn.get("title", "") + " " + sn.get("description", "")
        for h in set(re.findall(r"#(\w+)", texto)):
            hashtags["#" + h.lower()] += peso
        for w in re.findall(r"\w+", sn.get("title", "").lower()):
            if len(w) > 2 and w not in VAZIAS:
                palavras[w] += peso
        top.append((views, sn.get("title", ""), v["id"]))
    top.sort(reverse=True)
    return top[:10], tags, hashtags, palavras


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("termo")
    ap.add_argument("--pais", default=None, help="sem isso: o do roteiro (en = US, pt = BR...)")
    ap.add_argument("--idioma", default=None, help="sem isso: a \"lingua\" do falas.json (ou \"idioma\" do react.json)")
    ap.add_argument("--dias", type=int, default=60)
    a = ap.parse_args()
    lg, pais = padrao_do_projeto()
    a.idioma = a.idioma or lg or "pt"
    a.pais = (a.pais or pais or PAIS_DO_IDIOMA.get(a.idioma, "US")).upper()
    print(f"Pesquisando em {a.idioma}, país {a.pais}"
          + ("" if lg else " (não achei o idioma do roteiro aqui: passe --idioma e --pais se o canal for de outro)"))
    carregar_env()
    linhas = [f"# SEO: {a.termo} ({a.pais}, {a.idioma})", ""]
    sug = sugestoes(a.termo, a.idioma, a.pais)
    linhas += ["## O que as pessoas digitam (autocompletar do YouTube)", ""] + [f"- {s}" for s in sug[:40]] + [""]
    if os.environ.get("YOUTUBE_API_KEY"):
        try:
            top, tags, hashtags, palavras = tags_virais(a.termo, a.idioma, a.pais, a.dias)
            linhas += [f"## Mais vistos dos últimos {a.dias} dias", ""]
            linhas += [f"- {v:,} views: {t} (https://youtu.be/{i})".replace(",", ".") for v, t, i in top] + [""]
            linhas += ["## Tags que eles usam (mais fortes primeiro)", "", ", ".join(t for t, _ in tags.most_common(30)), ""]
            linhas += ["## Hashtags que eles usam", "", " ".join(h for h, _ in hashtags.most_common(15)), ""]
            linhas += ["## Palavras que mais aparecem nos títulos", "", ", ".join(w for w, _ in palavras.most_common(20)), ""]
        except Exception as e:
            linhas += [f"(API do YouTube falhou: {e}. Pesquise as tags na web, veja referencias/postagem-seo.md)", ""]
    else:
        linhas += ["(Sem YOUTUBE_API_KEY: as tags dos vídeos que bombam ficam de fora. "
                   "Pesquise na web, veja referencias/postagem-seo.md)", ""]
    texto = "\n".join(linhas)
    print(texto)
    os.makedirs("pesquisa", exist_ok=True)
    nome = re.sub(r"[^\w-]+", "-", a.termo.lower()).strip("-")
    saida = os.path.join("pesquisa", f"seo-{nome}.md")
    open(saida, "w", encoding="utf-8").write(texto)
    print(f"\nsalvo em {saida}")


if __name__ == "__main__":
    main()
