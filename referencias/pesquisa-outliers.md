# Pesquisa de outliers (o método, pra qualquer nicho)

**Outlier** = vídeo com views muito acima do tamanho do canal (5x os inscritos ou mais). Ele prova que a ESTRUTURA funcionou, não o canal grande.

## Onde procurar
- **EUA primeiro** (a tendência chega lá antes): termos em inglês do nicho + "shorts". Ex.: oração = "prayer", "pray before", "God told me", "what if you prayed"; finanças = "what if you saved"; curiosidades = "what happens if".
- **Brasil** depois: os mesmos temas em português, pra ver o que já chegou e o que ainda não tem.
- YouTube (filtro Shorts, últimos 3 meses, ordenar por visualizações), TikTok (busca + aba Vídeos) e Instagram Reels.
- Com `YOUTUBE_API_KEY`: `python tools/outliers.py "termo" --pais US --idioma en` e depois `--pais BR --idioma pt`.

## O que anotar de cada outlier (só estrutura)
| campo | exemplo |
|---|---|
| gancho 0-2 s | pergunta "E se...?" com a situação já na tela |
| promessa | o que vai acontecer se a pessoa continuar assistindo |
| formato | qual de `formatos.md` (desafio de dias, E se, lista, história...) |
| partes | como divide (dias, níveis, itens, antes/depois); contagem só se o vencedor usa |
| complicação | o que tenta atrapalhar em cada marco |
| virada | o resultado inesperado (cortes rápidos) |
| segunda virada | o detalhe que faz rever ("Pera... o quê?") |
| final | volta pro começo (loop) |
| CTA | uma palavra no comentário |
| duração e ritmo | duração do viral (a nossa é sempre 1 minuto), quantos cortes em 10 s |

Depois escolha a estrutura que mais se repete entre os vencedores e escreva uma situação NOVA nela. Nunca copie texto, desenho, personagem ou música.
