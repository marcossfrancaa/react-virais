# Feito pra comentar

O objetivo número 1 de todo react é **o público se dividir em dois lados e discutir nos comentários**. Comentário e
resposta a comentário pesam mais que curtida pro TikTok e pro YouTube mandarem o vídeo pra mais gente. Um react que
explica tudo e dá a resposta pronta é "videozinho": a pessoa assiste, concorda e passa.

## 0. O que já viralizou no seu perfil
Antes de escolher, leia os números do próprio perfil (TikTok e YouTube) e separe os virais (3 vezes ou mais a mediana
de views) dos fracos. A receita está no que os virais têm em comum: o tipo de briga, o gancho, a duração e onde a
pergunta entra. Repita a receita com outro original e anote qual viral está repetindo em `escolha.modelo`. Detalhes no
passo 00 da seção 3 do SKILL.md.

## 1. Escolha do original (antes de qualquer coisa)
Só entra vídeo que passa nos três testes. Anote no `react.json` em `escolha`; o `medir.py` reprova sem isso.
1. **Divide em dois lados:** dá pra escrever a briga em duas palavras ("É obrigação" x "É escolha", "Ele tá certo" x
   "Ele tá errado"). Se todo mundo concorda, não serve. `escolha.lados`.
2. **Já é viral ou está pegando:** o original tem muita view e, principalmente, comentários brigando. Leia os 20 mais
   curtidos: se os dois lados aparecem, serve. `escolha.viral` (ex.: "800 mil views, comentários divididos").
3. **Não parece velho:** tema **atemporal** (relacionamento, dinheiro, fé, criação de filho, trabalho, comportamento)
   ou **recente** (até uns 4 meses). Assunto datado não entra: campanha eleitoral que já passou, polêmica que já
   esfriou, notícia resolvida, gíria ou meme que morreu. Mesmo atemporal, nada na tela pode entregar a data (data no
   canto, "nessa eleição", roupa de evento passado): corte ou esconda. `escolha.publicado` (AAAA-MM-DD),
   `escolha.atemporal: true`, e `escolha.datado: "motivo"` quando o assunto já passou (reprova).

Nunca use nome de pessoa real como exemplo na skill, nos exemplos ou no GitHub.

## 2. O que faz comentar (e o que mata)
- **Pergunta aberta, nunca resposta fechada.** O fim do vídeo é a placa "E VOCÊ?" com dois lados (`veredito` no
  modo aberto, o padrão). A régua com ponteiro (`"modo": "fechado"`) dá a resposta e encerra a discussão: só use se o
  dono pedir.
- **Opinião forte + uma ponta solta.** Você toma posição, mas deixa um ponto que pode ser lido dos dois jeitos. Quem
  discorda corre pros comentários pra te corrigir; quem concorda corre pra defender.
- **Pergunta no meio também** (`pergunta` num comentário entre 30% e 70% do vídeo; com métricas, um pouco antes da duração média do perfil, num trecho sem queda: veja `cta-inscricao.md`): a pessoa já começa a pensar na
  resposta antes do fim.
- **Última fala termina em pergunta pra quem assiste** (`funcao: "provoca"`), em uma frase curta que se responde com
  um lado: "Você daria outra chance ou ia embora?".
- **Capa e título com a pergunta** (já é regra na seção 7 do SKILL.md).
- **Comentário fixado** (`comentario_fixado`): a primeira provocação, com a conta do canal, assim que postar. Mais
  afiado que a pergunta do vídeo, pra abrir a briga. Responda os primeiros comentários dos dois lados.
- Negatividade e crítica geram mais comentários que elogio, mas **critique a ideia, nunca ataque a pessoa**:
  xingamento e ataque pessoal derrubam o vídeo na moderação e na monetização.

## 3. Isca proibida (derruba o alcance)
Perguntar de verdade pode. Trocar interação por algo, não. O `medir.py` reprova:
- voto por curtida ou compartilhamento: "curte se concorda, comenta se discorda", "dá like se...", "coração se...";
- prêmio ou sorteio por comentário, curtida ou seguir.
O TikTok tira do Para Você o conteúdo que tenta "enganar ou manipular" pra ganhar curtida, seguidor ou view, com
promessa falsa ou troca. O YouTube permite pedir curtida, comentário e inscrição, mas trata recompensa em troca de
interação como spam.

Fontes:
- TikTok, diretrizes de Integridade e Autenticidade (Para Você): https://www.tiktok.com/community-guidelines/en/integrity-authenticity/
- YouTube, política de spam e práticas enganosas: https://support.google.com/youtube/answer/2801973
- Cheng e Li (2025), Computers in Human Behavior, 578 mil vídeos do TikTok: crítica e negatividade aumentam comentários; incivilidade também, mas arrisca moderação: https://www.psypost.org/negativity-drives-engagement-on-political-tiktok/
