# Monetização de react no YouTube (o que pode e o que trava)

Lido nas páginas oficiais do YouTube em 13/12/2026. Confira de novo se a regra mudar.

## Requisitos do Programa de Parcerias (YPP)
- **Anúncios (receita do feed de Shorts):** 1.000 inscritos + 10 milhões de visualizações qualificadas de
  Shorts em 90 dias (ou 4.000 horas de exibição pública em 12 meses).
- **Fan funding (Super Thanks, clube, compras):** 500 inscritos + 3 vídeos em 90 dias + 3 milhões de
  visualizações de Shorts em 90 dias (ou 3.000 horas).
- Fonte: https://support.google.com/youtube/answer/72851

## Conteúdo reutilizado (o que derruba react)
- Pode monetizar: react com **comentário** sobre o original, crítica, análise, versão editada que muda o sentido.
- NÃO pode: conteúdo que ganha visualização com **reação sem voz / sem comentário falado**, trechos curtos
  de vídeos dos outros juntos com pouca narrativa, conteúdo copiado de outra fonte. Ter permissão do dono
  não resolve.
- A revisão olha o **canal inteiro**, não um vídeo: 30 reacts sem voz derrubam o pedido de monetização.
- Fonte: https://support.google.com/youtube/answer/1311392

## Conteúdo inautêntico / repetitivo (julho de 2025)
- Conteúdo em massa, de molde, com pouca variação entre vídeos não monetiza.
- Por isso a skill varia efeitos, trilha, ordem, frase da caixa e limita 1 a 2 reacts por dia.

## Feed de Shorts (outubro de 2026)
- O YouTube passou a mostrar menos reupload que não acrescenta nada próprio.
- Fonte: https://9to5google.com/2026/10/02/

## Kwai
- Conteúdo original no Kwai é o vídeo gravado e produzido por quem posta, com a pessoa aparecendo. Material baixado da
  internet não conta como original, mesmo editado.
- Pro Kwai: você na tela quase o tempo todo (falas com `por_cima`), trechos curtos do original e falas com função.
- Confira as regras do programa de criadores do Kwai antes de contar com monetização de react com vídeo de terceiros.

## Formato abertura crua + checagem (15/12/2026)
- A abertura crua conta como tempo de original no `medir.py` (até 3 s recomendado, 5 s no máximo).
- Nota de contexto, selo e veredito são comentário de verdade: acrescentam informação com fonte, o que o YouTube trata
  como transformação.

## IA e direitos
- Pergunta "conteúdo alterado ou sintético": **Não** por padrão. **Sim** só quando o vídeo parece real: voz clonada de pessoa real, avatar ou cena realista, ou pessoa real dizendo o que não disse (critério do YouTube).
  O YouTube pode pôr o rótulo de IA sozinho; confira no Studio depois de postar.
- Trecho de TV, novela, show e jogo: Content ID reivindica e pode bloquear o vídeo.

## Na prática (o medir.py confere)
| Regra | Mínimo | Meta |
|---|---|---|
| Sua voz no vídeo | 20% | 25 a 40% |
| Trecho seguido do original | até 20 s | até 15 s |
| Original no total | até 75% | 50 a 65% |
| Entradas suas | 2 | 3 a 4 |
