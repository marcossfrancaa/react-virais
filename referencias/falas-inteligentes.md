# Falas inteligentes: pesquisa antes de gravar

O que segura quem assiste não é o efeito, é a fala que a pessoa não esperava. Toda fala nasce de pesquisa,
nunca de improviso. Vale pra qualquer nicho e qualquer idioma.

## 1. Dossiê (antes de escrever qualquer fala)
Crie `dossie.md` no projeto (modelo em `exemplo/dossie.md`) e responda:
1. **Quem é a pessoa do vídeo** e por que ela fala com autoridade (ou não).
2. **Contexto:** onde, quando e por que isso foi dito. É um corte? O que veio antes e depois?
3. **O que foi cortado:** procure o vídeo inteiro ou a fonte original. O "contexto que faltou" é a fala mais forte.
4. **O que os comentários discutem:** os 2 lados da briga (vidIQ `vidiq_video_comments` ou os comentários do vídeo).
5. **Dados oficiais:** números, leis, estudos, versículos, regras da plataforma. Sempre de fonte primária.

Cada fato vai numa linha com **fonte e data**. Separe **fato** de **opinião**. Nada de acusar alguém sem fonte:
na dúvida, vira pergunta, não afirmação.

## 2. Funções das falas (cada fala faz uma coisa diferente)
| funcao | O que a fala faz | Exemplo de forma |
|---|---|---|
| `contexto` | conta o que foi cortado ou o que veio antes | "Volta isso. O que ele falou logo depois muda tudo..." |
| `concordo_viro` | concorda com a primeira parte e vira | "Até aqui ele tem razão. Só que..." |
| `dado` | o número que ninguém conhece | "Segundo [fonte], [número]." |
| `contraponto` | o outro lado, com respeito | "Quem discorda vai dizer que..." |
| `pergunta` | a pergunta que divide os comentários | "E se fosse com você, faria igual?" |
| `previsao` | o que vai acontecer depois | "Daqui a uma semana isso vai..." |
| `veredito` | o placar, sem fechar a questão | "Placar: meia-verdade e um exagero. Mas quem decide é você." |
| `provoca` | a última fala: pergunta curta pra quem assiste, que se responde com um lado | "Você perdoaria ou ia embora?" |

Regras:
- No mínimo 3 funções diferentes por vídeo (o `medir.py` avisa).
- Cada fala de 4 a 8 s (10 a 20 palavras). Fala longa perde o espectador.
- Nunca só "olha isso", "nossa", "que absurdo": isso não acrescenta nada e conta como conteúdo reutilizado.
- Fala com fato na tela → `nota` ou `cartao` com `fonte`.
- Marque o `selo` de cada fala honestamente: o placar no fim só convence se for justo.
- A última fala termina com uma pergunta pra quem assiste, que se responde escolhendo um lado; nunca com "é isso" nem
  com a resposta fechada. Tome posição no meio, mas deixe uma ponta que dá pra ler dos dois jeitos
  (`referencias/comentarios.md`).

## 3. Gravação
`python tools/roteiro.py projetos/<nome>` mostra as falas na ordem com o tempo de cada uma.
Grave tudo numa tomada só, com 1 s calado entre as falas e uns 3 s calado no começo (vira a sua reação ouvindo).
