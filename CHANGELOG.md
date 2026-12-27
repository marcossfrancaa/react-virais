# Mudanças

## 2026.12.27.3
- **Letra mínima no celular**: `medir.py` dá FALHA se qualquer texto na tela (faixa, legenda, cartão, pergunta final) ficar abaixo de 34 px num quadro 1080x1920. O render anota a menor letra de cada peça em `eventos.json`.
- **Cartão do meio maior**: o fato do cartão largo vai de 54 a 42 px, em até 3 linhas sem quebra feia (linha acabando em "de" só em último caso), e a fonte em 34 px; a sombra não conta na altura. Se não couber com a letra mínima, corte palavras.
- Pergunta final: etiqueta, botões e "responde nos comentários" maiores.

## 2026.12.27.2
Correções no layout bolinha achadas olhando os quadros no tamanho do celular.
- **Tela cheia, sem parte preta**: o original cobre 1080x1920 do primeiro ao último quadro (zoom leve pelo rosto, depois o topo estendido com o fundo do próprio vídeo, emenda suave). Nunca barra lisa.
- `medir.py`: "tela cheia" reprova barra lisa (preta ou de qualquer cor) em qualquer quadro antes da pergunta final.
- **Faixa maior**: etiqueta e pergunta na maior letra que cabe na zona segura, com fonte condensada; a faixa está inteira já no 1º quadro (é a capa).
- **Cartão no lugar da faixa** quando não há espaço sem tampar rosto: cartão largo e baixo, fato em 2 linhas medidas pela largura, fonte embaixo; a faixa sai e não volta piscando antes do fechamento.
- **Pergunta final quebrada por sentido**: nunca uma palavra sozinha na linha, prefere quebrar antes de "ou" e depois de vírgula.
- `"abertura_texto"` (e `"texto"` nos clipes): a fala do original entra com a grafia certa na legenda.
- Bolinha um pouco mais fechada no rosto (cabeça inteira, menos sobra).

## 2026.12.27.1
Layout novo em pé: **original em tela cheia e você numa bolinha** (`"layout": "bolinha"`), com tudo medido pelo programa.
- **Rosto achado no vídeo** (`tools/rosto.py`, detector de rosto do OpenCV, grátis e no PC): o recorte da bolinha sai do seu rosto medido na gravação inteira (cabeça inteira, folga em cima, um pouco de ombro, centralizado) e fica parado. A gravação entra como é, sem fundo inventado.
- **Bolinha de tamanho fixo num canto livre** (`tools/bolinha.py`): fora dos rostos do original, da faixa, da legenda e das áreas do TikTok e do Shorts; o mesmo lugar o vídeo todo. Não coube: outro lado, linha própria embaixo da faixa, reenquadra; se ainda não der, o render para e diz o motivo.
- **Faixa de telejornal genérica**: etiqueta vermelha (`"etiqueta"`) e faixa branca opaca com a pergunta, contorno escuro, respiro igual, pergunta inteira desde o 1º quadro; o original desce pra faixa nunca cortar testa.
- **Nada em cima de rosto**: cartão, nota, selo e pergunta só na área sem rosto de cada trecho; legenda nunca nos olhos ou na boca.
- **Fechamento**: a pergunta final fica sozinha (original escurece, some o resto), com você na bolinha; botões só com as duas respostas da própria pergunta; nada depois dela.
- **Legenda de tamanho fixo** com quebra por sentido; a grafia vem do seu `texto` (corrige o que o whisper ouviu errado); `render/legenda.txt` pra conferir.
- **Sistema visual único**: fonte Archivo Black / Archivo (licença livre, em `fontes/`), cantos, contorno e sombra iguais em faixa, etiqueta, legenda, bolinha e pergunta.
- `render/conferencia_bolinha.jpg`: quadros com os botões e textos do app por cima.
- `medir.py`: bolinha no lugar, rosto na bolinha (30% a 62%), nada em cima de rosto, nada depois da pergunta final, respostas da pergunta final (reprova concordo/discordo e selos como botão), pergunta com dois lados, legenda conferida.
- Correção: o whisper falhava com versões novas do pacote `av`; agora recebe o áudio direto.
- Pergunta aberta sem `lados` não inventa mais CONCORDO/DISCORDO nem usa selos como botões.

## 2026.12.22.1
- **Pergunta do meio e convite no ponto certo** (novo `referencias/cta-inscricao.md`): com métricas, a pergunta do meio (e um convite pra seguir, se houver) entra um pouco antes da duração média do perfil, num trecho sem queda. Convite sempre prometendo o que vem, nunca "ajuda o canal".
- `medir.py`: aviso novo "convite com promessa".
- `metricas.py`: sugere o segundo do convite a partir da duração média e da curva.

## 2026.12.15.6
Correção achada num react real: os cartões (nota de contexto, dado, veredito) desciam até y 1555, embaixo da descrição do TikTok.
- **Zona segura igual às outras skills:** em pé, texto só entre x 120 e 900 e y 240 e 1420 (antes ia até 1570). O medir.py confere com a zona nova.
- **Caixa encolhe pro cartão:** enquanto um cartão está na tela, a caixa de jornal encolhe 35% pra cima (o topo fica parado) e volta depois, então o cartão cabe inteiro sem ficar miúdo.
- Legenda, cartões, nota e pergunta com 760 de largura, no meio da zona segura; a legenda nunca desce abaixo de 1420.

## 2026.12.15.5
O objetivo nº 1 do react passa a ser o público se dividir e discutir nos comentários (`referencias/comentarios.md`).
- **Virais do próprio perfil (passo 00):** antes de montar, lê os vídeos do perfil no TikTok e no YouTube, separa os virais (3x a mediana) dos fracos e repete a receita dos virais. `escolha.modelo` diz qual está sendo repetido.
- **Escolha do original:** só vídeo polêmico e viral, que divide em dois lados, com tema atemporal ou recente. Nova chave `escolha` (lados, viral, publicado, atemporal, datado); o medir.py reprova sem os dois lados, com assunto datado ou original de mais de 12 meses que não é atemporal.
- **Veredito aberto por padrão:** vira a placa "E VOCÊ?" com a pergunta e dois lados que piscam, sem resposta. A régua com ponteiro só com `"modo": "fechado"` (o medir.py avisa que fecha a discussão).
- **Pergunta no meio:** nova chave `pergunta` num comentário, a mesma placa entre 30% e 70% do vídeo.
- **Última fala que provoca:** função `provoca`; o roteiro.py avisa quando a última fala não tem pergunta.
- **Comentário fixado:** nova chave `comentario_fixado`, impressa no roteiro.py.
- **Isca proibida:** o medir.py reprova voto por curtida ("curte se...") e prêmio ou sorteio por interação.
- Selo da pausa some enquanto a placa da pergunta aparece.

## 2026.12.15.4
Correções achadas num react real gravado com a 2026.12.15.3 (original de podcast deitado, com legenda gravada):
- **Abertura com original deitado:** aparecia como uma faixa pequena no meio da tela escura. Agora aproxima (`abertura_zoom`, padrão 1.6) e corta as laterais em volta do rosto.
- **Logo na abertura:** a abertura mostra o vídeo inteiro, então o logo do canto aparecia mesmo com o painel escondendo. O render e o medir.py avisam quando tem abertura sem `esconder`.
- **Legenda em cima de legenda:** com `principal_tem_legenda`, a sua legenda ganha fundo escuro, e a nova chave `legenda_original` borra a legenda gravada do original só enquanto você fala.
- **Legenda sumindo atrás de cartão:** antes ela sumia durante toda a nota ou checagem. Agora desvia pra cima ou pra baixo do cartão; se não couber, o render avisa quando passa de 3 s.
- **Legenda do original cortada nas laterais:** aviso quando o original é deitado com legenda gravada, com a saída (esconder a faixa e legendar tudo, ou `legenda_original`).

## 2026.12.15.3
- **Formato abertura crua + checagem:** o vídeo abre com o auge da polêmica em tela cheia, sem você e sem texto (`abertura`, até 3 s). Congela, a fita rebobina com som e aí entra a sua faixa com a caixa. A capa passa a ser o 1º quadro depois da rebobinada.
- **Pausas melhores:** rótulo da pausa que muda (PERAÍ, VOLTA ISSO...), `replay` em câmera lenta antes de congelar, `foco` com aproximação dramática, tremida, holofote e som de impacto (riscos e círculo acompanham o zoom), e `por_cima` (o original segue mudo e devagar enquanto você fala).
- **Checagem na tela:** `nota` de contexto com fonte, `selo` em cada fala (FATO, MEIA-VERDADE, OPINIÃO, EXAGERO, FALSO) e `veredito` com régua e placar no fim. Sons novos: rebobina, nota, impacto.
- **Falas inteligentes:** dossiê com fonte e data antes de escrever as falas (`referencias/falas-inteligentes.md`, `exemplo/dossie.md`), `funcao` em cada fala e `tools/roteiro.py`, que imprime o roteiro pra gravar.
- **medir.py:** confere a abertura (aviso acima de 3 s, falha acima de 5 s, conta como original), avisa com menos de 3 funções diferentes nas falas e reprova nota ou cartão sem fonte.
- **Monetização:** regra do YouTube de out. 2026 (reupload sem mudança alcança menos) e do Kwai (original é gravado por quem posta, aparecendo) na seção 1.
- **Correção:** legenda com palavra comprida passava da zona segura; agora encolhe pra caber.

## 2026.12.15.2
- **Título e capa modelados dos virais:** antes de escrever o título, pegar os títulos e as capas dos virais da pesquisa, anotar a emoção e o molde que fazem clicar e escrever o nosso com o mesmo sentido e gatilho, com palavras nossas. Nunca cópia: nem o título com uma palavra trocada, nem 4 palavras seguidas iguais, nem a mesma capa. IA pode gerar versões a partir do molde, nunca "reescreva este título". Em `referencias/postagem-seo.md` (seção 2) e na seção 7: a nossa pergunta polêmica com o mesmo gatilho da pergunta que bombou.

## 2026.12.15.1
- **Pesquisa antes de montar (todo vídeo):** passo 0 novo na seção 3: 3 a 5 reacts que bombaram no subnicho nos últimos 3 meses, e o vídeo original tem que chamar atenção sozinho.
- **Outlier só de quem reage sem ser famoso:** react de famoso viraliza pela pessoa, não pelo tema, e não conta como prova. Em `pesquisa-outliers.md`.
- **Transcrição do vencedor:** ler a transcrição do melhor react pra ver quando quem reage entra e quanto o original corre entre pausas; copiar o ritmo no `react.json`, nunca as falas.
- **Subnicho validado antes do canal:** seção 0 nova em `canal-youtube.md` (pelo menos 3 reacts de gente não famosa com 1 milhão de views ou mais no último ano).
- **Meta de 30 vídeos e seguir a onda:** não julgar nem trocar de nicho antes de uns 30 reacts; quando um pega, os próximos 3 a 5 no mesmo assunto. Na seção 10 e em `canal-youtube.md`.

## 2026.12.13.8
- **Conferência do loop corrigida:** o `medir.py` comparava o último quadro com um "primeiro quadro" tirado do filtro de 10 quadros por segundo, que nem sempre é o primeiro do arquivo, e no vídeo deitado ainda espremia a imagem em pé. O loop dava diferença falsa (ex.: 14,8 num vídeo que emenda certinho, quando a diferença real era 0,5). Agora pega o primeiro e o último quadro reais, na proporção do vídeo.

## 2026.12.13.7
- Repositório aberto ao público: a skill ficou genérica, sem dados de um canal específico. Os números e aprendizados de cada canal ficam em `aprendizados/` (fora do GitHub), não no repositório.

## 2026.12.13.6
- **Sempre o master na postagem** (regra de monetização): suba o vídeo do `render/` como saiu, 1080x1920 ou 1920x1080 a 60 quadros por segundo; nunca versão comprimida ou reduzida pra caber em limite de envio. Novo `confere_envio.py` confere com ffprobe resolução, quadros e metadados antes de postar ("PODE POSTAR" ou "NÃO POSTE"), e o `medir.py` ganhou a meta "qualidade master". Se a ferramenta de envio não aceitar o master, quem escolhe o arquivo é a pessoa.
- **60 quadros por segundo**: o react passa a sair em 60 fps (antes 30), no padrão das outras skills. `FPS=30` na frente só pra rascunho.

## 2026.12.13.5
- **Metadados limpos (passo fixo):** o `render.py` entrega todo vídeo e a capa/thumb sem nome de programa, data, codificador ou EXIF (`-map_metadata -1 -fflags +bitexact -flags:v +bitexact -flags:a +bitexact`, e o vídeo principal passa por uma limpeza no fim). Novo `limpa.py` pra limpar qualquer arquivo que saiu de outro jeito, e o `medir.py` ganhou a meta "metadados limpos" (confere com ffprobe).
- **Pergunta de conteúdo alterado/sintético ao postar:** fica em **Não** por padrão; **Sim** só quando o vídeo parece real (voz clonada de pessoa real, cena realista, pessoa real dizendo o que não disse), como diz o YouTube. Sua gravação de verdade e o trecho original sem alteração são Não.

## 2026.12.13.4
- Voz grátis (Kokoro) no idioma do vídeo: `"idioma"` no react.json (`"pt"`, `"en"`...) e, se quiser, `"voz_kokoro"`. Antes era sempre português.
- Busca de palavras-chave (`seo.py`): pesquisa no idioma e no país do react.json (inglês = EUA). Se a busca for bloqueada, avisa em vez de voltar vazia calada.
- Nada trava: sem acesso ao Studio e sem prints (ou num teste), a análise de 48 h é pulada com um aviso de uma linha, sem parar pra perguntar; se a atualização falhar ou não tiver internet, avisa e segue com a versão daqui.
- Legenda: espaço entre palavras um pouco maior, pra palavra falada (que cresce) não encostar na vizinha.
- Loop: o áudio de cada plataforma não corta mais o fim do vídeo (completa com silêncio).
- Depois de postar: pôr o vídeo na playlist do tema (no YouTube não é automático); a skill diz qual ou entrega nome e descrição de uma nova.
- Postagem: título = gancho + o termo que as pessoas buscam; hashtags específicas do formato (nada de #shorts, #funny, #viral); tags só do que está no vídeo; responder sempre a pergunta de conteúdo alterado/IA.

## 2026.12.13.3
- Canal do YouTube: arte do canal (foto, capa, marca d'água) no mesmo estilo dos vídeos; descrição, palavras-chave e tags falando do estilo real (tag que não bate conta como spam).
- Capa do canal: título e personagens só na faixa central, nada de texto pequeno. E-mail de contato só o de parcerias, nunca o pessoal.
- Palavras-chave do canal conferidas no autocompletar da busca do YouTube, trocando as que quase ninguém busca.
- Configurações: "Desativar anúncios com base em interesses" desmarcado (marcado derruba a receita); dublagem automática, clipes e melhoria de vídeo e áudio ligados; verificação por SMS; marcação de produtos só depois da monetização.
- Hashtags no YouTube: 1 ou 2 fixas do nicho + 1 que muda a cada vídeo. Descrição com CTA de inscrição e link da playlist.

## 2026.12.13.2
- Depois de postar: a skill entrega o primeiro comentário pronto (a pergunta do vídeo, nunca repetida) e o checklist pro dono:
  comentar, fixar, curtir o comentário, curtir o vídeo, responder os primeiros.
- YouTube: visibilidade sempre Pública (nunca "Não listado"), também nos padrões de envio.
- Revisão do canal (checklist em `referencias/canal-youtube.md`), entregue pronta pra copiar com onde colar.

## 2026.12.13.1
- Primeira versão. Junta a skill reaction-video-editor (layout, caixa de jornal, legenda, esconder logo)
  com as ferramentas da shorts-virais (capa no 1º quadro, volume por plataforma, SEO, métricas, atualização).
- Regra principal de monetização: sua voz comentando em 20%+ do vídeo, original em pedaços de até 15 s.
- Motor de animação em Python (render.py): pausa com congelado, círculo, risco, zoom, cartão, carimbo,
  contador, legenda palavra por palavra, sons e trilha gerados, loop. Em pé: você em cima e o original
  embaixo. Deitado: original na tela toda e você pequeno no canto, olhando pro vídeo.
- medir.py confere tudo antes de postar.
