# Postagem com SEO: título, descrição, tags e hashtags (todo vídeo)

Faça isto **a cada vídeo**, antes de entregar. Nada de título, tag ou hashtag repetido de vídeo anterior.

## 1. Pesquisa (5 minutos)
- Rode `python exemplo/oracao/tools/seo.py "termo principal" --pais BR --idioma pt` (e de novo no idioma/país de cada público, ex.: `--pais US --idioma en`).
  - Mostra o que as pessoas **digitam** na busca do YouTube (autocompletar).
  - Com `YOUTUBE_API_KEY`, mostra as **tags, hashtags e palavras dos títulos** dos vídeos mais vistos do tema nos últimos 60 dias.
- Sem chave ou sem internet no script, pesquise na web: digite o termo na busca do YouTube e anote o autocompletar; veja as hashtags em alta no TikTok Creative Center (país certo); abra 3 vídeos que estouraram e veja título, descrição e hashtags.
- Escolha **uma palavra-chave principal**: a busca real mais específica que combina com o vídeo ("salmo 91 oração de proteção", não "oração"). E 3 a 5 variações (outras buscas do autocompletar).

## 2. Título (um por plataforma, no idioma do público)
- Palavra-chave principal **no começo** (primeiros 40 caracteres) + curiosidade ou emoção. Até 70 caracteres.
- Promete só o que o vídeo entrega. Nada de clickbait mentiroso, milagre ou dinheiro garantido.
- Varie o molde: pergunta, frase direta, número, "você"... Nunca o mesmo molde dois vídeos seguidos.
- YouTube: título com SEO. TikTok/Instagram: a primeira linha da legenda faz o papel do título (eles também são busca).
- Gancho curto **+ o termo que as pessoas buscam pra esse formato**, no mesmo título. Ex.: "3 Guys. 1 Locked Door. 🚪 Funny Animated Story", "Ore isso antes de dormir 🙏 Oração da noite". Só o gancho não é achado na busca; só o termo não dá vontade de clicar.

### Título e capa modelados dos virais (todo vídeo)
Antes de escrever o título, pegue os títulos e as capas dos 3 a 5 virais da pesquisa (os reacts que bombaram no subnicho, de quem reage sem ser famoso (`pesquisa-outliers.md`)). De cada um, anote o que faz clicar: a **emoção** (medo, curiosidade, choque, alívio, polêmica), o **molde** (ex.: "A prova de que X... e por isso é assustador", "Ninguém te conta isso sobre X"), a palavra buscada e o que a capa mostra. Depois escreva a nossa pergunta polêmica com **o mesmo sentido e o mesmo gatilho**, sobre o nosso vídeo, com palavras nossas.
- **Nunca cópia:** nem o título do viral com uma palavra trocada, nem 4 palavras seguidas iguais às dele (fora a palavra buscada do nicho), nem a mesma capa (mesma composição, cores e texto). Título e capa copiados vão pior: o público e a plataforma reconhecem como cópia e o vídeo vira conteúdo repetido.
- Pode pedir a uma IA 5 versões a partir do molde e da emoção, nunca "reescreva este título". A escolha final passa pelas regras de título desta seção.
- Promete só o que o nosso vídeo entrega: o molde do viral não autoriza prometer o que o nosso não mostra.
- Anote no `historico` de qual viral veio o molde (o link e o molde em palavras, não o título dele).

## 3. Descrição (YouTube)
- **1ª linha** (é o que aparece antes do "mais"): palavra-chave principal + gancho, numa frase natural.
- 2 a 4 frases contando o vídeo com as variações da pesquisa, sem encher de palavra-chave.
- O CTA do vídeo (a palavra pra comentar), o CTA pra se inscrever com o link e o link da playlist do tema (o modelo dos padrões de envio já traz isso).
- Hashtags no fim (o YouTube mostra as 3 primeiras acima do título): **1 ou 2 fixas do nicho** (sempre as mesmas no canal) **+ 1 que muda a cada vídeo**.

## 4. Tags (campo do YouTube, até 500 caracteres)
- 10 a 15: a palavra-chave exata, as variações do autocompletar, **o tema deste vídeo em palavras de busca** (ex.: "push or pull door", "oração antes de dormir"), as tags dos vídeos que bombam **que combinam com o vídeo**, o tema em inglês se o público for de fora, e o nome do canal.
- Antes de entregar, confira tag por tag: tire qualquer uma que não esteja no vídeo (inclusive as que vieram do modelo dos padrões de envio).
- Nada de tag que não tem a ver com o vídeo nem com o estilo dele (ex.: "stick figure" num vídeo de desenho cartoon): o YouTube trata como spam (metadados enganosos).
- O próprio YouTube diz que as tags pesam pouco. O que ranqueia é título, descrição, a capa e quanta gente assiste até o fim. Faça as tags, mas capriche no resto.

## 5. Hashtags (todas as plataformas)
- **Específicas do formato e do tema, nunca genéricas**: #shorts, #funny, #viral, #fyp não dizem nada pro algoritmo. Ex. de desenho: #animation #funnyanimation #animatedstory #plottwist #storytime. Ex. de oração: #oracao #oracaodanoite #salmo91 #fe.
- **YouTube**: 1 ou 2 fixas do nicho/formato + 1 que muda a cada vídeo (seção 3).
- **TikTok, Instagram, Facebook, Kwai**: **no máximo 5**, pesquisadas: 1 ampla do nicho + 3 ou 4 específicas do vídeo. Troque a cada vídeo.
- Vão no mesmo bloco do título/legenda.

## 6. Capa
- A capa é o **primeiro quadro do vídeo** (a skill desenha ele bonito, com o texto da capa). Sai em `render/capa.png`.
- YouTube Shorts e TikTok: escolha o primeiro quadro como capa (ou suba `capa.png` onde a plataforma deixar).
- Vídeo deitado no YouTube: suba `render/thumb.jpg` (1280x720) como miniatura personalizada. Precisa do canal verificado por telefone.

## 7. Na hora de subir (YouTube)
- Público: **"Não, não é conteúdo para crianças"** quando não for (conteúdo infantil perde anúncio personalizado e comentários).
- Idioma do vídeo e do título, categoria do nicho, playlist do tema.
- "Conteúdo alterado ou sintético" (a pergunta de uso de IA): fica em **Não** por padrão. Só mude pra **Sim** quando o vídeo parece real: voz clonada de uma pessoa real, cena realista que pode passar por verdadeira (avatar realista de pessoa, por exemplo), ou pessoa real dizendo ou fazendo o que não disse nem fez. Sua gravação de verdade comentando e o trecho original sem alteração ficam em **Não**. É o critério do próprio YouTube (Ajuda do YouTube, "Divulgação de conteúdo alterado ou sintético").
- **Arquivo: sempre o master.** O vídeo do `render/` como saiu (1080x1920 em pé ou 1920x1080 deitado, 60 quadros por segundo). Nada de versão comprimida ou reduzida pra caber em limite de envio: o YouTube guarda a qualidade do que recebe, e vídeo enviado em 720p/30 nunca chega a 1080p60. Confira antes com `confere_envio.py`; se a ferramenta não aceitar o master, quem escolhe o arquivo é a pessoa.
- Visibilidade: **Pública**. Nunca "Não listado" nem "Privado": vídeo não listado não entra no feed nem na busca e não tem como viralizar. Se for agendar, ele fica público na hora marcada.
- Mesmo horário dos outros vídeos do canal. Depois de postar, faça a seção 9.

## 8. O que entregar (pacote de postagem)
Um bloco de código por item, pra copiar com um toque:
1. Arquivo de cada plataforma (`render/video_tiktok.mp4`, `video_youtube.mp4`...) e a capa (`capa.png`, `thumb.jpg` se deitado).
2. Título do YouTube.
3. Descrição do YouTube.
4. Tags do YouTube (separadas por vírgula).
5. Legenda do TikTok (título + até 5 hashtags).
6. Legenda do Instagram/Facebook/Kwai (título + até 5 hashtags).
7. Primeiro comentário do canal (seção 9), num bloco só.

**Postar é com o dono do canal.** Esta skill só entrega o pacote pronto.

## 9. Depois de postar (logo que o vídeo entrar no ar)
A skill entrega o **texto do primeiro comentário** pronto pra copiar e este checklist. Quem faz é o dono do canal (esta skill não mexe nos canais).
1. **Comentar** no vídeo, com a conta do canal: a pergunta do CTA, curta, no idioma do canal (ex.: "Você vai orar antes do celular amanhã? Comenta AMÉM"). Uma pergunta diferente a cada vídeo: confira as últimas em `aprendizados/historico-<canal>.md` e não repita.
2. **Fixar** esse comentário (YouTube: ⋮ > Fixar; TikTok: segure o comentário > Fixar).
3. **Curtir** o comentário (no YouTube, dê o coração de criador também).
4. **Curtir o vídeo** que acabou de postar.
5. **Pôr o vídeo na playlist do tema** (no YouTube isso não é automático): Studio > Conteúdo > o vídeo > Playlists, ou na hora de subir. A skill diz qual playlist; se o tema ainda não tiver uma, entrega o nome e a descrição de uma nova (palavra-chave do tema no nome, 2 frases com SEO na descrição), pra criar e já pôr o vídeo.
6. Na primeira hora, responda e curta os primeiros comentários de quem assistiu.

Anote no histórico do canal a pergunta usada e a playlist, pra o próximo vídeo usar outra pergunta e a mesma playlist do tema.
