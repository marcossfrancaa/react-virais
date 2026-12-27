---
name: react-virais
description: Monta react de Shorts/TikTok/Reels (e vídeo deitado do YouTube) com a VOZ do dono do canal comentando por cima de um vídeo, animações em Python no estilo dos reacts dos EUA (pausa com congelado, círculo, zoom, cartão de checagem, carimbo, legenda palavra por palavra, sons), capa no 1º quadro, loop, volume de cada plataforma e conferência de monetização antes de postar. Use quando a pessoa mandar um vídeo pra reagir, pedir react, corte comentado ou análise do canal de react.
---

# react-virais

Skill de react comentado. Versão no arquivo `VERSAO`.

## 0. Antes de tudo: versão
Rode `python atualizar.py --checar`. Se tiver versão nova, avise a pessoa e rode `python atualizar.py`
(guarda `.env`, `aprendizados/` e `projetos/`). Sem internet ou com qualquer erro na atualização: **não trave e não vá conferir na mão**; avise numa linha e siga com a versão que tem.

## 1. Regra principal: monetização (vale mais que qualquer outra)
O YouTube só paga react quando o vídeo tem **comentário de verdade** em cima do original. Conteúdo que
"ganha visualização com reação sem voz", trecho longo sem nada seu ou vídeo repetido de molde é
**conteúdo reutilizado / repetitivo** e trava a monetização do canal inteiro (ver `referencias/monetizacao-react.md`).

Toda montagem segue:
- **Sua voz comentando em pelo menos 20% do vídeo** (meta 25 a 40%). O `medir.py` reprova abaixo de 20%.
- **Original em pedaços de até 15 s**, nunca mais de 20 s seguidos, e no máximo 75% do vídeo.
- **Pelo menos 2 entradas suas**, cada uma acrescentando algo: opinião, versículo, dado, pergunta, contraponto.
  Não vale só "olha isso" / "nossa".
- A voz é a **sua gravação** (o padrão). Na postagem, a pergunta de conteúdo alterado ou sintético fica em **Não**;
  **Sim** só quando o vídeo parece real: voz clonada de pessoa real (`tools/voz.py` com clone), avatar realista ou pessoa
  real dizendo o que não disse (seção 7).
- Evite trecho de TV, novela, show e jogo (Content ID bloqueia ou dá o dinheiro pro dono).
- Nada de postar: a skill entrega os arquivos e o texto. **Quem posta é o dono do canal.**
- **YouTube (desde out. 2026):** Shorts que só sobem ou juntam trechos de outros sem mudança de verdade alcançam menos gente.
  Comentário, análise e história contam como transformação: cada fala sua precisa acrescentar algo que o original não tem.
- **Kwai:** original é o vídeo gravado e produzido por quem posta, com a pessoa aparecendo. Material da internet não conta
  como original. Pro Kwai, você fica na tela quase o tempo todo (use `por_cima` nas falas e trechos curtos do original).

## 2. O que a pessoa manda
1. O vídeo original (`principal`).
2. A gravação dele comentando (`eu`), de preferência em pé, rosto inteiro, com alguns segundos calado no começo
   (vira a reação dele ouvindo, em loop e sem som).
3. Se não mandar a gravação, monte o roteiro e entregue o texto pra ele gravar; não invente a voz dele.

## 3. Passo a passo
**Objetivo nº 1 de todo react: o público se dividir em dois lados e discutir nos comentários** (`referencias/comentarios.md`).
Vídeo morno, que todo mundo concorda, não entra. Vídeo que parece velho também não.

00. **Os virais do próprio perfil (antes de tudo):** quem usa a skill informa o perfil do TikTok e o canal do YouTube.
   Liste os últimos 30 a 50 vídeos de cada um com views e comentários (vidIQ: vídeos do perfil do TikTok e do canal;
   ou `python tools/metricas.py --canal`; ou prints/CSV que a pessoa mandar). **Viral** = 3 vezes ou mais a mediana de
   views do perfil; **fraco** = abaixo da mediana. Compare os virais com os fracos em: tema, os dois lados da briga,
   gancho do 1º segundo, duração, onde entra a pergunta, e comentários por mil views. O que se repete nos virais é a
   receita: anote em `aprendizados/virais-<perfil>.md` e o próximo react repete essa estrutura com outro original
   (o que viralizou num lugar costuma viralizar no outro). Diga em `escolha.modelo` qual viral do perfil está sendo
   repetido; o `medir.py` avisa sem. Perfil novo, sem viral ainda: use os virais de fora (passo 0.1) e diga isso.
0. **Escolha do original:** só vídeo polêmico e viral, que divide o público em dois lados, com tema
   atemporal ou recente; nada datado (campanha que já passou, polêmica que esfriou). Preencha `escolha` no `react.json`
   (lados, viral, publicado, atemporal): o `medir.py` reprova sem os dois lados, com `datado` ou com original de mais
   de 12 meses que não é atemporal. Detalhes na seção 1 de `referencias/comentarios.md`.
0.1. **Pesquisa antes de montar (todo vídeo):** veja `referencias/pesquisa-outliers.md`. Ache 3 a 5 reacts que bombaram no subnicho do canal nos últimos 3 meses, **só de quem reage sem ser famoso** (react de famoso viraliza pela pessoa, não pelo tema), e confira que o vídeo original escolhido também chama atenção sozinho. Leia a transcrição do melhor (vidIQ ou "Mostrar transcrição" no YouTube) pra ver em que segundo quem reage entra e quanto tempo o original corre sem pausa. Copie esse **ritmo**, nunca as falas.
0.5. **Dossiê e falas antes de gravar (todo vídeo):** siga `referencias/falas-inteligentes.md`. Pesquise quem é a pessoa,
   o contexto, o que foi cortado, o que os comentários discutem e os dados oficiais. Anote cada fato com fonte e data em
   `dossie.md` (modelo em `exemplo/dossie.md`). Escreva as falas no `texto` de cada bloco `eu`, cada uma com uma `funcao`
   diferente, e rode `python tools/roteiro.py projetos/<nome>`: sai o roteiro pra gravar na ordem.
1. Copie `exemplo/` pra `projetos/<nome>/` e ponha os vídeos em `projetos/<nome>/entrada/` (`original.mp4` e `eu.mp4`).
2. `python tools/trechos.py projetos/<nome>`: mostra onde ele fala e onde fica calado (sugere o `reacao`)
   e as frases do original.
3. Escreva o `react.json` (seção 4). Escolha a `abertura`: o auge da polêmica, até 3 s, que abre o vídeo sozinho.
   Alterne `clipe` e `eu`. Ele entra **logo depois da frase polêmica** (o original congela ali).
4. `python tools/render.py projetos/<nome>` (em pé; sai o master 1080x1920 a 60 quadros por segundo) e, se for também pro YouTube normal,
   `TELA=horizontal python tools/render.py projetos/<nome>`.
5. `python tools/medir.py projetos/<nome>` (e `TELA=horizontal ...`). Arrume toda FALHA e rode de novo.
   **Metadados limpos (passo fixo, antes de entregar qualquer vídeo):** o `render.py` já entrega vídeos e capa sem nome de programa,
   data, codificador ou EXIF (ffmpeg com `-map_metadata -1 -fflags +bitexact -flags:v +bitexact -flags:a +bitexact`), e o `medir.py`
   confere com ffprobe na meta "metadados limpos". Arquivo que saiu de outro jeito (editado, cortado, convertido) passa por
   `python tools/limpa.py arquivo1 arquivo2...` antes de entregar.
6. Olhe 6 quadros (início, cada pausa, fim) antes de entregar.
7. Entregue: os vídeos, a capa, e **num único bloco de código** título + até 5 hashtags (seção 7).

## 4. react.json
```json
{
  "titulo": "Dar 10% é obrigação ou escolha?",
  "nicho": "fé",
  "idioma": "pt",
  "tela": "vertical",
  "plataformas": ["tiktok", "youtube", "instagram"],
  "principal": "entrada/original.mp4",
  "principal_tem_legenda": false,
  "eu": "entrada/eu.mp4",
  "reacao": [0.5, 3.5],
  "olhar": "esquerda",
  "enquadra": {"principal": [0.5, 0.45], "eu": [0.5, 0.4]},
  "esconder": [{"x": 0.80, "y": 0.04, "w": 0.17, "h": 0.08}],
  "capa": "Dízimo é obrigação?",
  "caixa": ["PASTOR DISSE QUE", "QUEM NÃO DÁ 10%", "ROUBA DEUS?"],
  "trilha": {"semente": 4, "volume_db": -26},
  "roteiro": [
    {"clipe": [12.0, 22.5], "zoom": [4.2]},
    {"eu": [4.0, 11.0], "risca": [[[0.30, 0.82], [0.70, 0.82]]], "texto": "opcional: o que você fala, pra legenda sem whisper",
     "circulo": [0.55, 0.40], "rotulo": "OLHA ISSO", "ponto": "1/3"},
    {"clipe": [22.5, 31.0]},
    {"eu": [11.0, 19.5], "cartao": {"titulo": "MALAQUIAS 3:10", "texto": "Tragam o dízimo todo ao depósito do templo.", "fonte": "Bíblia", "em": 0.8}},
    {"clipe": [40.0, 49.0]},
    {"eu": [19.5, 27.0], "carimbo": "ESCOLHA", "punch": [1.2]}
  ]
}
```
- `idioma` = idioma do vídeo ("pt", "en", "es"...): a legenda, a voz grátis (Kokoro, com `"voz_kokoro"` se quiser outra; em inglês `am_adam`, `af_heart`) e o `seo.py` (que pesquisa no país do idioma) seguem ele.
- `clipe: [ini, fim]` = trecho do original (segundos do arquivo). `zoom` = punch-in nesses segundos do bloco.
- `eu: [ini, fim]` = trecho da sua gravação. Enquanto você fala o original fica **congelado** (cor lavada,
  aproximando devagar, selo PAUSEI) e sua tela cresce.
- Efeitos do seu bloco (use 1 ou 2 por bloco, variando): `circulo` (ponto no original, 0 a 1) + `rotulo`;
  `risca` (lista de traços `[[x0, y0], [x1, y1]]` no original, 0 a 1: risca ou sublinha à mão, um depois do outro);
  `cartao` (checagem: título, texto até ~70 letras, fonte); `carimbo` (1 palavra, entra com tremida e
  estrondo); `ponto` ("1/3", "2/3"...); `punch` (zoom rápido em você).
- `esconder`: logo, @ ou marca d'água do original (frações do vídeo original). Fica borrado. **Com `abertura`, sempre
  confira:** na abertura aparece o vídeo inteiro (sem o corte do painel), então logo ou @ no canto aparece ali. O render
  avisa quando tem abertura sem `esconder`.
- `principal_tem_legenda: true` quando o original já tem legenda gravada: aí só as suas falas ganham legenda, com um
  fundo escuro atrás pra não misturar com a legenda dele.
- `legenda_original`: a faixa da legenda gravada do original (frações, igual `esconder`). Ela fica borrada só enquanto
  você fala, pra não brigar com a sua legenda; nos trechos do original continua normal. **Original deitado (podcast,
  entrevista) com legenda gravada:** o corte em pé corta as laterais da legenda dele ("No fundo a gente sa..."). Nesse
  caso esconda a faixa (`esconder`) e use `principal_tem_legenda: false`, aí a skill legenda tudo; ou marque
  `legenda_original`. O render avisa.
- `abertura_zoom`: quando o original tem outro formato (deitado num vídeo em pé), a abertura aproxima pra não virar uma
  faixa pequena no meio da tela. Padrão 1.6 (corta as laterais em volta de `enquadra.principal`); 1 mostra o quadro inteiro.
- Legenda e cartões: quando um cartão (`nota`, `cartao`, `veredito`) ocupa o lugar da legenda, ela sobe ou desce pra
  caber. Se não couber, some, e o render avisa quando passa de 3 s seguidos (encurte o cartão com `ate`).
- `trilha`: trilha original gerada pela própria skill (sem direito autoral; troque a `semente` a cada vídeo),
  `{"arquivo": "entrada/musica.mp3"}` pra música sua, ou `false` sem trilha. Ela abaixa sozinha quando alguém fala.
- `original_db`: o original fica 3 dB abaixo da sua voz (padrão -3).

**Formato abertura crua + checagem** (opcional, o padrão recomendado):
```json
"abertura": [[41.0, 43.5]],
"rotulo_pausa": ["PERAÍ", "VOLTA ISSO", "ESPERA AÍ"],
"roteiro": [
  {"clipe": [0.0, 9.0]},
  {"eu": [4.0, 10.0], "funcao": "contexto", "replay": 1.5, "foco": [0.52, 0.38],
   "nota": {"texto": "O vídeo foi cortado antes da resposta.", "fonte": "Live completa, 12/03"}, "selo": "MEIA-VERDADE"},
  {"clipe": [9.0, 18.0]},
  {"eu": [10.0, 16.0], "funcao": "concordo_viro", "por_cima": true, "velocidade": 0.5, "selo": "EXAGERO"},
  {"clipe": [18.0, 26.0]},
  {"eu": [16.0, 23.0], "funcao": "pergunta", "veredito": {"nivel": 0.7}}
]
```
- `abertura`: lista de trechos `[ini, fim]` do original (total até 3 s; o `medir.py` avisa acima de 3 e reprova acima de 5).
  Tela cheia, som do original, **sem você e sem nada escrito**. Congela no auge, a fita rebobina (som de fita) e aí
  entra a sua faixa com a caixa. A capa (`render/capa.png`) é o 1º quadro depois da rebobinada.
- `replay` (segundos, até 2): antes de congelar, repete esse final em câmera lenta (0,5x), mudo, com o selo REPLAY.
- `foco: [x, y]` (0 a 1 no original) + `foco_em` (segundos no bloco, opcional) + `foco_zoom` (padrão 1,5): aproximação
  dramática no ponto com tremida e som de impacto; o resto escurece (holofote). Riscos e círculo acompanham o zoom.
- `por_cima: true` + `velocidade` (padrão 0,5): o original não congela; segue mudo e devagar enquanto você fala,
  e sua tela fica menor. Use no meio, pra não parecer tudo igual.
- `rotulo_pausa`: texto ou lista pro selo da pausa (muda a cada pausa). Sem ele, a skill varia sozinha
  (PAUSEI, PERAÍ, VOLTA ISSO, ESPERA AÍ...). Num bloco, `"rotulo_pausa": "..."` fixa só aquele.
- `nota: {texto, fonte, em, ate}`: nota de contexto escura por cima do original (o fato que faltou). **Sem `fonte` o
  `medir.py` reprova.** Nenhuma marca de rede social no desenho.
- `selo`: FATO, MEIA-VERDADE, OPINIÃO, EXAGERO ou FALSO (ou TRUE, HALF-TRUE, OPINION, EXAGGERATED, FALSE). Aparece
  no canto da sua tela perto do fim da fala (`selo_em` muda) e soma no placar.
- `veredito` fechado (`"modo": "fechado"`, `nivel`, `texto`, `em`): régua VERDADE → FALSO com o ponteiro andando até
  `nivel` (0 a 1) e o placar dos selos embaixo. Só se o dono pedir: dá a resposta e mata o comentário.
- `veredito` **abre por padrão**: vira a placa "E VOCÊ?" com a pergunta e dois lados que piscam (`{"pergunta": "...",
  "lados": ["OBRIGAÇÃO", "ESCOLHA"]}`; sem `lados`, usa os dois primeiros selos ou CONCORDO x DISCORDO). Não dá
  resposta: quem decide é quem assiste. A régua com ponteiro só com `"modo": "fechado"` (o `medir.py` avisa que fecha a discussão).
- `pergunta` (num bloco `eu`): a mesma placa no meio do vídeo (`{"texto": "...", "lados": [...], "em": s, "ate": s}`).
  O `medir.py` reprova vídeo sem pergunta aberta e avisa sem uma no fim ou sem uma no meio (vídeo de mais de 35 s).
- `escolha: {lados, viral, publicado, atemporal, datado}`: por que esse original (seção 3, passo 0).
- `comentario_fixado`: a primeira provocação, pra fixar assim que postar (o `roteiro.py` imprime; o `medir.py` avisa sem).
- Nenhum texto pode ter voto por curtida ("curte se...") nem prêmio por comentário: o `medir.py` reprova (isca proibida).
- `funcao` de cada fala: `contexto`, `concordo_viro`, `dado`, `contraponto`, `pergunta`, `previsao`, `veredito`,
  `provoca` (a última: pergunta curta pra quem assiste, que se responde com um lado).
  Com 3 falas ou mais, o `medir.py` avisa se tiver menos de 3 funções diferentes.
- Fala com `nota`, `cartao` ou `veredito` deixa a sua tela um pouco menor pra caber o cartão sem tampar o seu rosto.

## 5. Como fica a tela (padrão da skill)
**Em pé 1080x1920:**
- Você em cima, grande (uns 40% da tela quando o original roda, 55% quando você fala), rosto inteiro.
- Original embaixo, sempre cobrindo (nunca barra preta).
- **Caixa de jornal branca** no meio da divisão: 2 a 3 linhas, letra preta grossa em caixa alta, a
  última linha com marca-texto amarelo (#FFD400) que passa na hora que ela entra, borda de papel rasgado,
  sombra leve, ~92% da largura, letra enorme (até 16 letras por linha).
- **Capa = 1º quadro**: a frase da `capa` em caixa grande nos primeiros 1,6 s (é o que aparece no feed e no perfil).
- Legenda palavra por palavra (2 a 3 palavras, a palavra falada em amarelo com pulinho), branca com contorno
  preto, entre x 120 e 900, entre y 240 e 1420 (topo, direita e rodapé são do app; a mesma zona das outras skills). Quando entra um cartão (dado, nota, pergunta, veredito), a caixa encolhe pra cima e o cartão cabe inteiro acima de 1420.
- Não legende o original se ele já tem legenda.
- Logo e @ de outros escondidos.
- O fim emenda no primeiro quadro (loop).

**Em pé com bolinha (`"layout": "bolinha"`), o original em tela cheia e você numa bolinha:**
Tudo aqui é medido pelo programa (`tools/rosto.py` + `tools/bolinha.py`), não chutado. Precisa do
`pip install opencv-python-headless` (o modelo de rosto, 230 KB, baixa sozinho na 1ª vez).
- **Bolinha de tamanho fixo** (260 px). O recorte sai do seu rosto medido na gravação inteira (todos os
  trechos usados, porque você se mexe): cabeça inteira, folga em cima, um pouco de ombro, centralizado, e
  **parado o vídeo todo**. A gravação entra como é: nada de lateral borrada ou preenchida, zoom mexendo,
  filtro ou mudança no rosto. Se você está perto da borda da gravação, o recorte encosta na borda e o render
  avisa (não inventa fundo). Anel branco com contorno escuro e sombra; quando é você falando, um anel
  amarelo fino acompanha a sua voz. Aparece desde o 1º quadro.
- **Lugar calculado**: o programa acha os rostos do original no vídeo todo e põe a bolinha num canto livre,
  fora de rosto, da faixa, da legenda e das áreas do app (abas em cima, botões da direita, nome e descrição
  embaixo, TikTok e Shorts juntos). Fica no mesmo lugar o vídeo todo. Não coube: tenta o outro lado, abre
  uma linha embaixo da faixa (o original desce) e reenquadra o original; se ainda assim não couber, **para e
  diz o motivo** em vez de soltar vídeo errado.
- **Faixa de cima**: etiqueta vermelha curta com letra branca (`"etiqueta"`, padrão POLÊMICA; troque pelo
  tema: DEBATE, VOCÊ DECIDE, ATENÇÃO...) e faixa branca opaca com a pergunta em preto grosso, 1 ou 2 linhas,
  respiro igual em cima e embaixo, contorno escuro nas duas peças. A pergunta está inteira desde o 1º quadro
  (só a etiqueta entra deslizando). Nunca nome, cor ou logo de emissora. O original desce o necessário pra
  faixa nunca cortar testa.
- **Tela cheia, sem parte preta**: o original preenche 1080x1920 do 1º ao último quadro. Na ordem: zoom
  leve (até 18%) e reposiciona pelo rosto; se ainda sobrar em cima, o topo é estendido com o fundo do
  próprio vídeo (espelhado, desfocado, emenda suave); a faixa sobe até o limite da zona segura. Barra lisa
  (preta ou de qualquer cor) é FALHA no `medir.py`. Isso não vale pra sua gravação na bolinha, que entra
  como é.
- **Faixa grande**: letra da etiqueta e da pergunta na maior que couber na largura da zona segura (fonte
  condensada), pergunta inteira desde o 1º quadro.
- **Cartão no lugar da faixa**: se o cartão não cabe sem tampar rosto, ele entra largo e baixo no lugar da
  faixa (a faixa sai e volta), com o fato em até 3 linhas e a fonte embaixo.
- **Letra mínima**: nenhum texto na tela abaixo de 34 px (num quadro 1080x1920); o fato do cartão, no mínimo
  42 px. O cartão nunca encolhe abaixo disso: se não couber, o `medir.py` dá FALHA e você corta palavras
  (o fato em uma frase curta, ex.: "6 dias de trabalho, 1 de folga e até 44 horas por semana.").
- **Abertura**: no layout bolinha, a abertura é o auge do original já com a faixa e a bolinha (sem tela crua
  e sem rebobinar). O que o original fala na abertura vai em `"abertura_texto"`, pra legenda sair com a
  grafia certa; nos clipes, o mesmo com `"texto"`.
- **Nada em cima de rosto**: cartão, nota, selo e pergunta entram só na área sem rosto *daquele trecho*;
  a legenda nunca passa nos olhos ou na boca. Bloco sem lugar pra cartão: o render para e diz qual.
- **Legenda de tamanho fixo** (nunca encolhe): quem quebra é o agrupamento, por sentido (pontuação fecha o
  bloco, não termina em "de", "que", "é"..., "428 mil" não se separa). Branca com contorno preto forte, a
  palavra falada em amarelo. O whisper dá o tempo; a **grafia vem do seu `texto`** (onde o whisper ouviu
  errado, vale o texto). O texto inteiro sai em `render/legenda.txt` pra conferir antes de postar.
- **Fechamento**: a última pergunta (`pergunta` no último bloco seu) fica **sozinha**: o original escurece,
  somem faixa, legenda, selo, carimbo e pausa, e você fica na bolinha. Ela é a sua última fala, no molde
  "E você, faria X ou deixaria como está?", quebrada por sentido (nunca uma palavra sozinha na linha). Botões só se forem as duas respostas da própria pergunta
  (`"lados": ["FARIA", "DEIXARIA"]`); nada de concordo/discordo solto. Nada de fala sua depois dela.
- Saídas extras: `render/conferencia_bolinha.jpg` (quadros com os botões e textos do app desenhados por
  cima, os rostos medidos e a bolinha: olhe antes de entregar) e os avisos do render.
- Sem rosto detectado (ou sem OpenCV): informe na mão. `"bolinha": {"eu": [cx, cy, lado]}` (0 a 1, lado =
  fração da altura da gravação) e `"rostos_original": [[x, y, w, h], ...]` (0 a 1). Também dá pra fixar o
  lugar: `"bolinha": {"lugar": [x, y]}` (centro em px) ou `"lado": "esquerda"`. O programa confere igual.
- Exemplo completo: `exemplo/react-bolinha.json`.

**Deitado 1920x1080 (vídeo normal do YouTube):**
- O original ocupa a **tela toda**.
- Você **pequeno num canto** (moldura branca arredondada com sombra), sempre do lado em que seu olhar aponta
  pro vídeo ou pra pessoa: na gravação você olha pra esquerda → fica no canto direito; olha pra direita →
  canto esquerdo. `"olhar": "esquerda"|"direita"` e `"altura_canto": "baixo"|"cima"` no react.json, ou
  direto `"canto": "baixo-direita"` (cima-esquerda etc.). Olhe um quadro da gravação antes de escolher.
- Quando você comenta, o original pausa, sua tela cresce um pouco e entram as marcações (riscos, círculo,
  cartão, carimbo).
- No lugar da caixa de jornal, uma **tarja fina de telejornal embaixo, de ponta a ponta** (~13% da altura):
  etiqueta vermelha (`"tarja_rotulo"`, padrão REACT), a frase em preto no papel branco com marca-texto
  amarelo (no começo a `capa`, depois a pergunta, que é a última linha da `caixa` ou `"tarja_texto"`) e,
  embaixo, um letreiro escuro passando com o resto da caixa (`"tarja_contexto": false` tira). Nunca logo
  nem nome de emissora. A caixa grande do meio é só do vídeo em pé: no deitado ela tampava o vídeo.
- Você fica logo acima da tarja; a legenda fica a 72% da altura, fora do seu canto.
- `render/thumb.jpg` 1280x720 sai do 1º quadro.

## 6. Efeitos (o que os reacts dos EUA usam, em Python)
Detalhes e fontes em `referencias/efeitos-eua.md`. Tudo é desenhado quadro a quadro com Pillow + numpy;
os sons são sintetizados (sem banco de som, sem direito autoral).
| Efeito | Quando | Som |
|---|---|---|
| Pausa (congela + PAUSEI + flash) | toda vez que você entra | scratch |
| Troca animada do tamanho das telas | todo corte | whoosh |
| Círculo à mão + seta + rótulo | apontar um detalhe | boom + tique |
| Risco / sublinhado à mão | riscar o que está errado, sublinhar a frase | tique |
| Zoom rápido (punch-in) | frase forte do original | whoosh |
| Cartão de checagem | versículo, dado, fonte | ding |
| Carimbo | veredito de 1 palavra | subida + boom |
| Contador 1/3, 2/3 | lista de pontos (segura até o fim) | pop |
| Legenda palavra por palavra | sempre | - |
| Abertura crua (tela cheia, sem texto) + congela + fita rebobinando | início do vídeo | boom + rebobina |
| Rótulo da pausa que muda (PERAÍ, VOLTA ISSO...) | cada pausa | scratch |
| Replay em câmera lenta (0,5x) | antes de congelar no detalhe | rebobina |
| Foco dramático + holofote | o detalhe que muda tudo (mantém a aproximação com som) | whoosh + impacto |
| Original rodando mudo por baixo da sua voz | falas do meio (`por_cima`) | - |
| Nota de contexto com fonte | o fato que faltou | nota |
| Selo da fala (FATO, EXAGERO...) | fim de cada fala | pop |
| Veredito com placar | última fala | subida + boom |
Varie: não use o mesmo efeito em todos os blocos nem a mesma ordem em todo vídeo.

## 7. Título, descrição e entrega
- Título começa pela **pergunta polêmica**, não pelo nome de quem fala (ex.: "Dar R$ 3 mil de dízimo é roubar Deus?").
- **Título e capa modelados dos virais:** pegue os títulos e as capas dos reacts que bombaram no subnicho, veja a emoção e o molde que fazem clicar e escreva o nosso com o mesmo sentido e gatilho, com palavras nossas; nunca cópia (`referencias/postagem-seo.md`, seção 2).
  Até ~60 letras.
- O nicho que funciona sai das métricas do próprio canal (`aprendizados/`), não de palpite.
- `python tools/seo.py` ajuda com palavras-chave (ver `referencias/postagem-seo.md`).
- Entrega: título + até 5 hashtags **num único bloco de código** (no YouTube: 1 ou 2 fixas do nicho + 1 que muda a cada vídeo; descrição com CTA de inscrição e link da playlist). Hashtags específicas do formato (nada de #shorts, #funny, #viral); título = gancho + o termo que as pessoas buscam; tags só do que está no vídeo. Nunca pedir like nem "comenta aí" solto: a pergunta tem que ser de verdade e dividir em dois lados (nunca voto por curtida nem prêmio, `referencias/comentarios.md`).
- Pergunta "conteúdo alterado ou sintético": **Não** por padrão. **Sim** só quando o vídeo parece real: voz clonada de pessoa real, cena ou avatar realista, ou pessoa real dizendo ou fazendo o que não disse nem fez. Sua gravação de verdade e o trecho original sem alteração são Não. É o critério do YouTube. Diga na entrega qual dos dois marcar.
- **Sempre o arquivo master** (regra de monetização): suba o vídeo do `render/` como saiu, 1080x1920 em pé ou 1920x1080 deitado, a 60 quadros por segundo. Nunca suba versão comprimida, reduzida ou convertida pra caber em limite de envio de alguma ferramenta. Antes de postar, rode `python tools/confere_envio.py <arquivo>` (confere com ffprobe resolução, quadros e metadados) e só suba com "PODE POSTAR". Se a ferramenta de envio não aceitar o master, pare e diga: quem escolhe o arquivo é a pessoa.
- No YouTube, visibilidade **Pública** (nunca "Não listado": não entra no feed e não viraliza).
- **Depois de postar**: entregue o primeiro comentário pronto (o `comentario_fixado`: a provocação mais afiada que a do vídeo, no idioma do canal, diferente a cada vídeo) num bloco só, e o checklist pro dono fazer: comentar com a conta do canal, fixar o comentário, curtir o comentário, curtir o vídeo, pôr o vídeo na playlist do tema (a skill diz qual, ou entrega nome e descrição de uma nova se o tema não tiver) e responder os primeiros comentários (`referencias/postagem-seo.md`, seção 9).
- Canal novo ou mudando de nicho: primeiro escolha e valide o **subnicho** (seção 0 de `referencias/canal-youtube.md`); depois siga a **revisão do canal** no fim de `referencias/canal-youtube.md` e entregue o que falta pronto pra copiar, dizendo onde colar. Arte do canal no mesmo estilo dos vídeos, capa com título e personagens só na faixa central, e-mail só de parcerias, palavras-chave do autocompletar do YouTube, "Desativar anúncios com base em interesses" desmarcado, dublagem automática ligada.

## 8. Volume
Cada plataforma recebe seu arquivo no volume dela (TikTok -11, YouTube -14, Instagram e Facebook -13,
Kwai -11 LUFS, pico -1). Está em `tools/plataformas.py`.

## 9. Variação (contra conteúdo repetitivo)
- No máximo 1 a 2 reacts por dia; não poste 5 a 8 do mesmo molde.
- Troque a `semente` da trilha, os efeitos usados, a ordem e a frase da caixa a cada vídeo.
- `medir.py` avisa se título ou caixa repetem um dos últimos 10 (`projetos/_historico.json`).
- Grave você de vez em quando em outro lugar/luz/roupa.

## 10. Análise do canal (vídeos com 48 h ou mais)
**Sem acesso ao Studio e sem prints/CSV no pedido, ou se o pedido é um teste: não pare pra perguntar.** Diga numa linha que este vai sem a análise das métricas (e que pode mandar os prints dos vídeos com mais de 48 h quando quiser) e siga.
Só tire conclusão de vídeo com 48 h ou mais. `python tools/metricas.py --canal --nicho fé`
(painel dos vídeos com 48 h+), ou por vídeo `python tools/metricas.py --csv retencao.csv --projeto projetos/<nome>`. Leia `referencias/metricas.md` e o que já foi aprendido em `aprendizados/`.
O que medir: % que continuou assistindo (meta 70%+), visualizações do feed, inscritos ganhos.
**Duração média do perfil decide onde entra a pergunta do meio** (e um convite pra seguir, se houver): um pouco antes da duração média, num trecho em que a curva está reta, logo depois de uma cena forte; o `metricas.py` sugere o segundo. Convite pra seguir sempre prometendo o que vem (o próximo react do assunto), nunca "ajuda o canal". Veja `referencias/cta-inscricao.md`.
**Quando um react pega, siga a onda:** os próximos 3 a 5 no mesmo assunto (outro vídeo original, outra opinião), enquanto ele ainda sobe; um vídeo que pega puxa os anteriores do canal junto. **Não julgue o canal antes de uns 30 reacts no subnicho** (ou uns 3 meses): até lá, olhe a retenção de cada vídeo, não o total de views, e não troque de nicho.
Se a retenção é boa e o feed parou de mostrar, o problema é distribuição (variar formato e ritmo de postagem),
não qualidade. Guarde o que aprendeu em `aprendizados/` (modelo em `aprendizados/_modelo.md`).

## 11. Segurança
- Nunca coloque chave de API, ID de voz, e-mail ou senha no repositório. Chaves só no `.env` (que não sobe).
- Nunca poste, edite ou apague nada nos canais. A skill só gera arquivos.
- Estúdio do YouTube só pra ler números.
