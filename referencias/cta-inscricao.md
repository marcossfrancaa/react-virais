# Convite de inscrição no ponto certo (analisar antes de pôr o CTA)

A pessoa não se inscreve pelo vídeo que já viu: ela se inscreve pelo que o canal promete entregar daqui pra frente. E só pede quem ainda está assistindo. Então o convite tem duas regras: **entra onde a maior parte do público ainda está** e **promete o que vem**.

## 1. Analisar (antes de escrever o roteiro, junto do Passo 0,5)
- **Duração média do canal:** YouTube Studio > Análises > Conteúdo > "Duração média da visualização" (separado em Vídeos e Shorts). No TikTok: Análise > Conteúdo > tempo médio assistido de cada vídeo.
- **Curva de retenção dos últimos vídeos com 48 h ou mais:** YouTube Studio > Conteúdo > o vídeo > Análises > Retenção do público. Marque os trechos onde a curva fica reta (o público está preso) e onde ela cai.
- Com o vidIQ ou a API conectada, leia por lá; sem acesso, peça o print das duas telas. Se não tiver nada, siga com o padrão da seção 3 e diga isso numa linha.
- `metricas.py` já faz a conta: além das quedas, ele sugere o segundo do convite ("convite de inscrição por volta de X s").

## 2. Onde pôr
- **O ponto:** um pouco **antes** da duração média, num trecho em que a curva está reta, logo depois de o vídeo entregar algo (uma resposta, uma virada, uma dica que funcionou). Assim o pedido chega quando a pessoa acabou de ver o valor e a maioria ainda está ali. Exemplo: média de 4 min 20 s num vídeo de 15 min → convite por volta de 3 min 40 s a 4 min.
- **Nunca** em cima de uma queda da curva, nunca cortando o clímax, nunca nos primeiros segundos.
- **Vídeo longo:** um convite no pico de atenção + o do fim (tela final). No máximo esses dois.
- **Short / vídeo curto em loop** (veja a seção 6 pra esta skill): se a duração média chega perto de 100%, o convite do fim já está no pico (regra de sempre). Se a média fica bem abaixo (menos de ~75%), muita gente sai antes do fim: adiante o convite pra começar antes do ponto médio, sem passar da metade do vídeo e sem ficar na emenda do loop.
- Recalcule a cada lote: a duração média muda quando o canal cresce.

## 3. Sem dados ainda (canal novo ou sem vídeo com 48 h)
- Longo: logo depois da primeira virada ou resposta, entre 25% e 40% do vídeo.
- Short: o padrão de sempre, perto do fim.

## 4. Como pedir (com promessa)
- **Diga o que a pessoa ganha nos próximos vídeos**, na língua do canal e no assunto do nicho: "Se inscreve: toda semana tem uma história nova assim", "Follow for a new one every day". Uma frase curta (até uns 10 s falados), com a pílula ou o texto na tela ao mesmo tempo.
- **Nunca** pedir ajuda ("ajuda o canal", "apoia a gente", "help the channel"): ninguém se inscreve pra ajudar quem não conhece. O `medir.py` confere essas frases ("convite com promessa").
- Varie a frase da promessa entre os vídeos do canal, como o resto do CTA.
- Pode pedir inscrição, curtida e comentário; nunca prometa prêmio ou troca por isso.

## 5. Conferir depois (Passo 7)
Compare os **inscritos ganhos a cada 1.000 views** dos vídeos com o convite no pico com os de antes. Anote em `aprendizados/<nicho>.md` o ponto usado, a frase da promessa e o resultado; o próximo vídeo parte disso.

## 6. Nesta skill
- O objetivo nº 1 do react é o comentário (`comentarios.md`). Então o que vai no ponto de pico é **a pergunta do meio** (a que divide o público): ponha um pouco antes da duração média do perfil, num trecho em que a curva está reta, em vez de um ponto fixo.
- Se o dono quiser pedir pra seguir/se inscrever no vídeo, é uma frase curta dele no mesmo ponto (ou no fim), prometendo o próximo react do assunto, nunca "ajuda o canal". Na descrição do YouTube, o CTA de inscrição também promete o que vem.
- O `medir.py` avisa se alguma fala ou texto pede ajuda ("convite com promessa").
