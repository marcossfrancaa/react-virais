# Métricas: 48 h depois de postar

## Antes de cada vídeo novo (obrigatório)
Antes de escrever o próximo vídeo, a skill olha **todos os vídeos do canal postados há mais de 48 h** e faz o próximo melhor pra aquele nicho e aquele público (SKILL.md, Passo 0,5).
- **Logada no canal**: abre a análise de cada vídeo e lê os gráficos (retenção, assistiram x deslizaram, duração média, taxa de cliques da capa, de onde veio o público, comentários).
- **Pela API**: `python exemplo/oracao/tools/metricas.py --canal` mostra o painel de todos (views, duração média, % assistido, curtidas, comentários, compartilhamentos, inscritos), aponta o melhor e o pior e anota em `aprendizados/<nicho>.md`. `--dias 60` olha mais pra trás.
- **Sem acesso**: pede os prints (ou o CSV) desses vídeos à pessoa.
- **Nenhum vídeo com 48 h ainda**: diz isso numa linha e segue.
A taxa de cliques da capa e o "assistiram x deslizaram" não vêm pela API: leia no Studio ou peça o print.

## O que olhar (metas de cada vídeo)
1. **Assistiram x deslizaram** (YouTube: "Continuaram assistindo"): meta acima de 80%. Baixo = primeiro quadro ou primeira frase fraca.
2. **Duração média**: meta perto de 97% do vídeo (com o loop, pode passar de 100%). Baixa = veja na curva o segundo em que cai.
3. **Curva de retenção**: cada queda forte aponta uma fala e uma cena. O metricas.py faz essa ligação.
4. **Ações** (curtidas, comentários com a palavra do CTA, compartilhamentos): se 1 e 2 estão bons e não cresce, o CTA está fraco.
5. **Duração média do canal x ponto do convite**: o convite de inscrição (e a pergunta do meio) entra um pouco antes da duração média, num trecho sem queda; o `metricas.py` sugere o segundo. Compare os inscritos ganhos a cada 1.000 views antes e depois de mudar. Veja `cta-inscricao.md`.

## Como passar os números pra skill
- **Print** (mais fácil): YouTube Studio > Conteúdo > o vídeo > Análises > Público (curva de retenção e "assistiram x deslizaram"). No TikTok: o vídeo > Mais > Análise. Mande o print pro Claude; ele preenche um metricas.json e roda `python tools/metricas.py --json metricas.json`.
- **CSV**: no YouTube Studio > Análises > Modo avançado, exporte a retenção do público. `python tools/metricas.py --csv arquivo.csv --views 12000`.
- **API (automático, opcional)**:
  1. Em https://console.cloud.google.com crie um projeto, ative "YouTube Analytics API" e "YouTube Data API v3" (a segunda lista os vídeos do canal pro painel).
  2. Tela de consentimento OAuth: tipo Externo, adicione seu e-mail como usuário de teste.
  3. Credenciais > Criar ID do cliente OAuth > App para computador. Baixe o JSON e salve como `credenciais/client_secret.json` na pasta da skill.
  4. `pip install google-api-python-client google-auth-oauthlib` e rode `python tools/metricas.py --api ID_DO_VIDEO`. Na primeira vez abre o navegador pra você autorizar (só leitura). O painel do canal: `python exemplo/oracao/tools/metricas.py --canal`.
  A pasta `credenciais/` está no .gitignore: nunca sobe pro GitHub.

## O que a skill faz com isso
Escreve em `aprendizados/<nicho>.md` os números e as regras novas (ex.: "gancho mais curto", "mais eventos aos 20 s"). Antes de escrever o próximo roteiro do nicho, a skill lê esse arquivo e aplica. Quando um vídeo do canal estourar, ele vira o novo outlier: repita a estrutura dele com outra situação.
