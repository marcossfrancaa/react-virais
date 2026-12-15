# Efeitos que os reacts e cortes dos EUA usam (e como a skill faz em Python)

Pesquisa de 13/12/2026 em guias de edição e estudos de clipes curtos. Tudo foi refeito em Python
(Pillow + numpy pra imagem, numpy pra som), sem programa de edição e sem banco de som.

| O que eles fazem | Por quê | Na skill |
|---|---|---|
| Legenda animada, 1 a 2 palavras por vez, palavra falada destacada | 78,6% dos clipes que mais performam usam (estudo de 13,5 mi clipes) | `efeitos.legenda` (2 a 3 palavras, atual em amarelo com pulinho) |
| Texto/legenda acima dos 15% de baixo | a descrição do app cobre o rodapé | zona segura em `comum.FORMATOS` |
| Gancho nos 3 primeiros segundos | quem não entende em 3 s desliza | capa grande no 1º quadro + caixa |
| Pausar o original pra comentar (freeze frame) | marca que agora vem a opinião | `congela_visual` + PAUSEI + flash + scratch |
| Zoom rápido (punch-in) e zoom lento | dá ritmo sem corte | `zoom` no clipe e `punch` em você |
| Círculo/seta apontando o detalhe | guia o olho | `efeitos.circulo` |
| Cartão de checagem (fonte, versículo, dado) | acrescenta informação = comentário de verdade | `efeitos.cartao` |
| Efeito sonoro em momento-chave (whoosh, pop, ding, boom), com moderação | prende a atenção | `tools/sons.py` |
| Música baixa que abaixa quando alguém fala (ducking) | não briga com a voz | `sons.mix` |
| Voz do react mais alta que o original | o comentário é o conteúdo | original 3 dB abaixo |
| Cortar silêncio e usar só o trecho necessário do original | ritmo e reuso menor | `trechos.py` + regra de 15 s |
| Picture-in-picture / tela dividida | os dois ao mesmo tempo | layout em pé (você em cima) e deitado (lado a lado) |
| 1080x1920, 30 fps, AAC 48 kHz | padrão das plataformas | `render.py` |
| Abertura fria (cold open) com o auge, depois rebobina | prende nos 3 primeiros segundos | `abertura` |
| Replay em câmera lenta + zoom dramático com holofote | mostra o detalhe que ninguém viu | `replay`, `foco` |
| Nota de contexto com fonte, selo por fala e veredito no fim | formato de checagem que quase não existe no react brasileiro | `nota`, `selo`, `veredito` |

## Fontes
- Estudo de 13,5 milhões de clipes (legendas animadas, palavras por vez, posição): https://www.opus.pro/blog
- Como fazer react que monetiza (PiP, volume do original, cortar ar morto): https://vidiq.com/blog/
- Efeitos sonoros e música em vídeo curto: https://www.epidemicsound.com/blog/
- Técnicas de edição de reação (jump cut, zoom, freeze, replay, memes, SFX com moderação): https://air.io/en/
- Edição de Shorts (punch-in, zoom lento, texto sincronizado, swoosh/pop, ducking, 1080x1920 30 fps): https://www.hooked.so/blog
