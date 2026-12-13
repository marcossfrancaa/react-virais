#!/usr/bin/env python3
"""Confere se esta skill é a versão mais nova do GitHub (rode ANTES de fazer cada vídeo).

A skill é atualizada sempre. Este script compara o arquivo VERSAO daqui com o do
GitHub e, se tiver versão nova, mostra o que mudou (CHANGELOG.md).

Uso: python atualizar.py              só confere e avisa
     python atualizar.py --atualiza   se tiver versão nova, atualiza:
                                       - pasta clonada com git: git pull
                                       - pasta baixada em zip: baixa o zip novo por cima
Nunca apaga nem troca: .env, aprendizados/ (o que a skill já aprendeu do seu canal)
e projetos/ (seus vídeos).
Repositório privado: precisa estar logado no git/gh, ou ter GITHUB_TOKEN no ambiente.
Sem internet: avisa e segue com a versão que tem.
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

REPO = "marcossfrancaa/react-virais"
RAMO = "main"
AQUI = os.path.dirname(os.path.abspath(__file__))
PROTEGE = (".env", "aprendizados/", "projetos/")      # nunca sobrescreve (o _modelo.md de aprendizados pode)


def num(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "0"))


def local():
    p = os.path.join(AQUI, "VERSAO")
    return open(p, encoding="utf-8").read().strip() if os.path.exists(p) else "0"


def _token():
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if t:
        return t
    if shutil.which("gh"):
        r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    return None


def _baixa(url, bruto=True):
    req = urllib.request.Request(url, headers={"User-Agent": "skill-atualizar"})
    tok = _token()
    if tok and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {tok}")
    if bruto and "api.github.com" in url:
        req.add_header("Accept", "application/vnd.github.raw")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def eh_git():
    return os.path.isdir(os.path.join(AQUI, ".git")) and shutil.which("git")


def remoto(arq):
    """Conteúdo de um arquivo na versão do GitHub (git fetch, raw, ou API com token)."""
    if eh_git():
        subprocess.run(["git", "-C", AQUI, "fetch", "--quiet", "origin", RAMO], capture_output=True)
        r = subprocess.run(["git", "-C", AQUI, "show", f"origin/{RAMO}:{arq}"], capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout
    for url in (f"https://raw.githubusercontent.com/{REPO}/{RAMO}/{arq}",
                f"https://api.github.com/repos/{REPO}/contents/{arq}?ref={RAMO}"):
        try:
            return _baixa(url).decode("utf-8")
        except Exception:
            continue
    return None


def novidades(changelog, de):
    """Trechos do CHANGELOG mais novos que a versão `de`."""
    out, dentro = [], False
    for linha in (changelog or "").splitlines():
        m = re.match(r"##\s+(\S+)", linha)
        if m:
            dentro = num(m.group(1)) > num(de)
        if dentro:
            out.append(linha)
    return "\n".join(out).strip()


def protegido(rel):
    rel = rel.replace("\\", "/")
    if rel == "aprendizados/_modelo.md":
        return False
    return any(rel == p or rel.startswith(p) for p in PROTEGE)


def atualiza_zip():
    try:
        dados = _baixa(f"https://codeload.github.com/{REPO}/zip/refs/heads/{RAMO}", bruto=False)
    except Exception:
        dados = _baixa(f"https://api.github.com/repos/{REPO}/zipball/{RAMO}", bruto=False)
    z = zipfile.ZipFile(io.BytesIO(dados))
    n = 0
    for info in z.infolist():
        partes = info.filename.split("/", 1)
        if len(partes) < 2 or not partes[1] or info.is_dir():
            continue
        rel = partes[1]
        destino = os.path.join(AQUI, rel)
        if protegido(rel) and os.path.exists(destino):
            continue
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with open(destino, "wb") as f:
            f.write(z.read(info))
        n += 1
    return n


def main():
    atualizar = "--atualiza" in sys.argv
    v_local = local()
    v_remota = (remoto("VERSAO") or "").strip()
    if not v_remota:
        print(f"Versão daqui: {v_local}. Não consegui olhar o GitHub (sem internet ou sem acesso). "
              "Siga com esta versão e avise a pessoa.")
        return 0
    if num(v_remota) <= num(v_local):
        print(f"Skill atualizada (versão {v_local}). Pode seguir.")
        return 0
    print(f"TEM VERSÃO NOVA: {v_remota} (aqui está a {v_local}).")
    mud = novidades(remoto("CHANGELOG.md"), v_local)
    if mud:
        print("\nO que mudou:\n" + mud + "\n")
    if not atualizar:
        print("Rode: python atualizar.py --atualiza   (e depois LEIA o SKILL.md de novo)")
        return 2
    try:
        if eh_git():
            r = subprocess.run(["git", "-C", AQUI, "pull", "--ff-only", "origin", RAMO], capture_output=True, text=True)
            if r.returncode != 0:
                print("git pull não conseguiu (tem arquivo mexido aqui?):\n" + r.stderr.strip() +
                      f"\nSiga com a versão daqui ({v_local}) e avise; depois guarde as mudanças (git stash) e rode de novo.")
                return 0
        else:
            n = atualiza_zip()
            print(f"{n} arquivos atualizados (seu .env, aprendizados/ e projetos/ ficaram como estavam).")
    except (OSError, PermissionError) as e:
        print(f"Não deu pra gravar aqui ({e}). Siga com a versão daqui ({v_local}) e avise: "
              f"a nova está em https://github.com/{REPO} (troque a pasta da skill, guardando .env e aprendizados/).")
        return 0
    except Exception as e:
        print(f"Não consegui baixar ({e}). Siga com a versão daqui ({v_local}) e avise; a nova está em https://github.com/{REPO}.")
        return 0
    print(f"Atualizada pra {local()}. LEIA o SKILL.md de novo antes de continuar: as regras podem ter mudado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
