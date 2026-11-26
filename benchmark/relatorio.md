# Relatório do benchmark

Episódio: [O Mounjaro ameaça a Smart Fit? com Diogo Corona | EXTREMOS](https://www.youtube.com/watch?v=ozhjqFK8uD0). Cortes fixos, sem IA. Mediana de cada etapa.

**Resumo:** o pc-linux processou o episódio 2.4× mais rápido que o pc-linux-v1 (tempo de máquina: 6 min 52 s contra 16 min 39 s).

## Máquinas

| | pc-linux-v1 | pc-linux-v2-python | pc-linux |
|---|---|---|---|
| CPU | AMD Ryzen 5 5500X3D 6-Core Processor | AMD Ryzen 5 5500X3D 6-Core Processor | AMD Ryzen 5 5500X3D 6-Core Processor |
| RAM (GB) | 23 | 23 | 23 |
| GPU | NVIDIA GeForce RTX 5060, 595.91.07, 8151 MiB | NVIDIA GeForce RTX 5060, 595.91.07, 8151 MiB | NVIDIA GeForce RTX 5060, 595.91.07, 8151 MiB |
| Sistema | Linux 7.0.0-34-generic | Linux 7.0.0-34-generic | Linux 7.0.0-34-generic |
| Encoder | -c:v h264_nvenc -preset p5 | -c:v h264_nvenc -preset p5 | -c:v h264_nvenc -preset p5 |
| Whisper | faster-whisper (CUDA float16) | faster-whisper (CUDA float16) | faster-whisper (CUDA float16) |
| Modelo | large-v3-turbo | large-v3-turbo | large-v3-turbo |
| ffmpeg | ffmpeg version 6.1.1-3ubuntu5 Copyright (c) 2000-2023 the FFmpeg developers | ffmpeg version 6.1.1-3ubuntu5 Copyright (c) 2000-2023 the FFmpeg developers | ffmpeg version 6.1.1-3ubuntu5 Copyright (c) 2000-2023 the FFmpeg developers |

## Tempo por etapa

| Etapa | pc-linux-v1 | pc-linux-v2-python | pc-linux | Ganho |
|---|---|---|---|---|
| Transcrição (77 min de áudio) | 2 min 01 s | 2 min 03 s | 1 min 59 s | igual |
| Edição dos 7 cortes (tempo real) | 14 min 36 s | 9 min 08 s | 4 min 52 s | 3.0× mais rápido |
| ↳ render dos 5 curtos (soma) | 2 min 12 s | 1 min 36 s | 1 min 09 s | 1.9× mais rápido |
| ↳ render dos 2 longos (soma) | 9 min 38 s | 7 min 31 s | 3 min 43 s | 2.6× mais rápido |
| ↳ tirar pausas (soma) | 2 min 45 s | 0 s | 0 s | eliminado |
| **Tempo de máquina total** | 16 min 39 s | 11 min 11 s | 6 min 52 s | 2.4× mais rápido |
| Downloads (rede, só referência) | 4 min 59 s | 43 s | 39 s | — |
| Análise da IA (só referência) | — | — | — | — |

Cortes editados ao mesmo tempo: pc-linux-v1 1; pc-linux-v2-python 1; pc-linux 1. Com mais de 1, as somas por corte passam do tempo real (os cortes se sobrepõem).

Variação entre repetições (mín–máx do tempo de máquina): pc-linux-v1 16 min 33 s–16 min 44 s; pc-linux-v2-python 11 min 11 s–11 min 11 s; pc-linux 6 min 52 s–6 min 52 s

## Por corte (render)

| Corte | Formato | pc-linux-v1 (fps) | pc-linux-v2-python (fps) | pc-linux (fps) |
|---|---|---|---|---|
| 6 | curto | 31 s (84) | 22 s (117) | 16 s (166) |
| 7 | curto | 23 s (87) | 17 s (116) | 12 s (161) |
| 8 | curto | 28 s (84) | 22 s (111) | 15 s (158) |
| 9 | curto | 19 s (86) | 14 s (116) | 11 s (154) |
| 10 | curto | 28 s (87) | 21 s (117) | 15 s (166) |
| 11 | longo | 2 min 09 s (104) | 1 min 41 s (132) | 50 s (267) |
| 12 | longo | 7 min 31 s (102) | 5 min 49 s (131) | 2 min 53 s (265) |

## Velocidade da transcrição

- pc-linux-v1: 38.2× tempo real (77 min de áudio em 2 min 01 s)
- pc-linux-v2-python: 37.4× tempo real (77 min de áudio em 2 min 03 s)
- pc-linux: 38.8× tempo real (77 min de áudio em 1 min 59 s)

## Memória

- pc-linux-v1: pico de RAM do processo 5381 MB (maior ffmpeg 5381 MB), pico da GPU 3266 MB
- pc-linux-v2-python: pico de RAM do processo 5029 MB (maior ffmpeg 5029 MB), pico da GPU 3127 MB
- pc-linux: pico de RAM do processo 5332 MB (maior ffmpeg 5332 MB), pico da GPU 3004 MB

## Qualidade

- Transcrição: 100.0% das palavras iguais (14574 × 14574 palavras). Diferença no tempo das palavras: média 0.0 s, 95% abaixo de 0.0 s.

| Corte | pc-linux-v1 (MB / kbps) | pc-linux-v2-python (MB / kbps) | pc-linux (MB / kbps) |
|---|---|---|---|
| 6 | 88.8 / 8261 | 88.8 / 8260 | 88.8 / 8255 |
| 7 | 68.5 / 8258 | 68.6 / 8269 | 68.6 / 8252 |
| 8 | 82.6 / 8276 | 82.7 / 8282 | 82.5 / 8265 |
| 9 | 57.2 / 8316 | 57.3 / 8323 | 57.0 / 8284 |
| 10 | 79.4 / 7688 | 79.3 / 7684 | 78.9 / 7643 |
| 11 | 450.1 / 8077 | 450.0 / 8074 | 448.7 / 8053 |
| 12 | 1549.2 / 8114 | 1547.9 / 8107 | 1545.1 / 8092 |

Assista 1 corte curto e 1 longo de cada máquina (legenda, enquadramento e áudio) antes de decidir.

## Projeção: 10 episódios de ~2 h

Transcrição escalada pela duração do áudio; edição igual à deste episódio (7 cortes). Sem rede e sem IA.

- pc-linux-v1: ~17 min 47 s por episódio, **~3.0 h** para 10 episódios
- pc-linux-v2-python: ~12 min 20 s por episódio, **~2.1 h** para 10 episódios
- pc-linux: ~7 min 58 s por episódio, **~1.3 h** para 10 episódios

Referência do Mac pelo `rodada.log` de 28/10 (medida de outro jeito, inclui rede e IA): transcrição 22 min 52 s, episódio inteiro 41 min 45 s.

## Conclusão

- Rodar no **pc-linux**, que tem o menor tempo de máquina.
- Versões do PC: **v1** = primeira adaptação ao Linux; **v2-python** = render em Python otimizado (pausas na mesma passada, leitura/escrita em paralelo, episódio baixado inteiro); **pc-linux** = edição feita inteira dentro do ffmpeg (`edicao.render: ffmpeg`), com o mesmo visual do Pillow.
- Já testado: vários cortes ao mesmo tempo no render em Python (4 simultâneos: 9 min 40 s; 1 por vez: 9 min 08 s). Resultados em `benchmark/testes/`.
- Já testado: transcrição em lote (`BatchedInferencePipeline`, lote 8): 2 min 03 s → 1 min 10 s, mas o tempo de 5% das palavras muda mais de 0,28 s. Desligado para não arriscar a sincronia da legenda.
