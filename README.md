# react-virais

Skill do Claude pra montar react com a sua voz comentando, animações em Python
no estilo dos reacts dos EUA e conferência de monetização. Leia o `SKILL.md`.

## Instalar (uma vez)
1. Python 3.10+ e FFmpeg no PATH.
2. `pip install -r requirements.txt`
3. Copie `.env.exemplo` para `.env` só se for usar voz gerada ou a API do YouTube.

## Usar
```
copie exemplo/ para projetos/meu-react/ e ponha original.mp4 e eu.mp4 em projetos/meu-react/entrada/
python tools/trechos.py projetos/meu-react
(edite projetos/meu-react/react.json)
python tools/render.py projetos/meu-react
TELA=horizontal python tools/render.py projetos/meu-react
python tools/medir.py projetos/meu-react
```
Saída em `projetos/meu-react/render/`: um vídeo por plataforma (volume certo de cada uma), capa e thumb.

A skill não posta nada. Nunca coloque chave, ID de voz ou senha fora do `.env`.

## Atualizar
`python atualizar.py` (repositório privado: precisa estar logado no gh ou ter GITHUB_TOKEN).
