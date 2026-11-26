# Benchmark: Mac (M1, 8 GB) × PC (Ryzen 5 5500X3D, RTX 5060, 24 GB, Linux)

Objetivo: adaptar o AutoClips para rodar no Linux com NVIDIA, medir cada etapa nas duas máquinas
com **o mesmo episódio** e gerar um relatório comparando.

**Status (05/11/2026):** as seções 2 a 4 estão prontas e o benchmark já rodou no PC (Zorin OS, RTX 5060):
6 min 52 s de máquina por episódio de 77 min (`benchmark/relatorio.md`). Falta rodar no Mac
(`uv run autoclips benchmark --repeticoes 3`) e gerar o relatório de novo.

---

## 1. Episódio de teste

| Campo | Valor |
|---|---|
| Podcast | G4 Podcasts (liberado) |
| Episódio | O Mounjaro ameaça a Smart Fit? com Diogo Corona \| EXTREMOS |
| URL | https://www.youtube.com/watch?v=ozhjqFK8uD0 |
| ID | `ozhjqFK8uD0` |
| Duração | ~77 min |

### Cortes fixos (os mesmos que a IA escolheu na rodada de 28/10)

A IA não devolve sempre os mesmos cortes. Para a comparação ser justa, o benchmark **não chama a IA**
e renderiza sempre estes trechos:

| Corte | Formato | Início (s) | Fim (s) |
|---|---|---|---|
| 6 | curto (vertical, rosto) | 289 | 377 |
| 7 | curto | 1831 | 1901 |
| 8 | curto | 3936 | 4020 |
| 9 | curto | 1919 | 1979 |
| 10 | curto | 430 | 514 |
| 11 | longo (horizontal) | 289 | 752 |
| 12 | longo | 1589 | 3227 |

> O corte 12 tem 3 partes na rodada original. No benchmark, pode ser tratado como um trecho único
> (1589–3227) ou copiar as `partes` da tabela `cortes` do banco do Mac. O importante é usar a mesma
> coisa nas duas máquinas.

### Referência já medida no Mac (do `data/rodada.log` de 28/10)

| Etapa | Tempo no Mac |
|---|---|
| Baixar áudio | ~13 s |
| Transcrição (`whisper-large-v3-turbo`, MLX) | **~22 min 52 s** |
| Análise da IA (curto) | ~1 min 41 s |
| 5 cortes curtos (baixar trecho + render) | ~7 min 50 s (~60–75 s download + ~25–35 s render cada) |
| Análise da IA (longo) | ~57 s |
| Baixar episódio completo | ~1 min 45 s |
| 2 cortes longos (render) | ~6 min 25 s |
| **Total do episódio** | **~41 min 45 s** |

> Desde 05/11 a rodada baixa o episódio inteiro uma vez, junto com a transcrição, e usa esse arquivo em
> todos os cortes (não baixa mais trecho por trecho). Os números acima são da versão antiga.

Esses números servem de comparação inicial. O certo é rodar o script de benchmark (seção 3) **também
no Mac**, para medir as duas máquinas do mesmo jeito.

---

## 2. Adequar o AutoClips ao Linux

Regra geral: o código detecta o sistema e escolhe sozinho. Nada pode quebrar no Mac.

### 2.1 Preparar o PC

1. Driver NVIDIA recente com suporte à série 50 (Blackwell): driver 570 ou mais novo, e CUDA 12.8 ou mais.
   Conferir com `nvidia-smi`.
2. Pacotes: `ffmpeg` (com `h264_nvenc`; conferir com `ffmpeg -encoders | grep nvenc`), `git`, `sqlite3`,
   uma fonte parecida com Arial Black (ex.: `fonts-dejavu` ou instalar a Arial Black em `~/.local/share/fonts`).
3. Instalar `uv` e o Claude Code (`claude`), e fazer login no Claude Code.
4. `git clone https://github.com/mateus9levy/autoClips` e criar o `.env` (copiar do Mac; ele não está no GitHub).
5. Baixar o modelo de rosto para `models/face_detection_yunet_2023mar.onnx`. Ele também não está no
   GitHub; vem do repositório `opencv/opencv_zoo` ou é copiado do Mac.

### 2.2 Mudanças no código

| Arquivo | Hoje (só Mac) | Mudança |
|---|---|---|
| `pyproject.toml` | `mlx-whisper` | Marcar só para Mac: `mlx-whisper; sys_platform == 'darwin'`. Adicionar `faster-whisper; sys_platform == 'linux'` |
| `src/autoclips/transcribe.py` | `mlx_whisper.transcribe(...)` | No Linux, usar `faster_whisper.WhisperModel(modelo, device="cuda", compute_type="float16")` com `word_timestamps=True`, `language="pt"`, `condition_on_previous_text=False`. Converter a saída para o **mesmo JSON** (`segments` → `start/end/text/words[w,s,e]`) |
| `config.yaml` | `whisper_modelo: mlx-community/whisper-large-v3-turbo` | Separar por sistema, ex.: `whisper_modelo: {mac: mlx-community/whisper-large-v3-turbo, linux: large-v3-turbo}`. Mesmo modelo nas duas máquinas, para o teste ser justo |
| `src/autoclips/edit.py` (linhas ~296 e ~405) | `-c:v h264_videotoolbox` | Função `encoder()`: Mac → `h264_videotoolbox`; Linux com NVIDIA → `h264_nvenc -preset p5`; sem GPU → `libx264 -preset veryfast`. Mesmo bitrate (`8M` / `14M`) |
| `config.yaml` (`edicao.fonte`) | `/System/Library/Fonts/Supplemental/Arial Black.ttf` | Aceitar uma lista de caminhos e usar o primeiro que existir (Mac e Linux) |
| `src/autoclips/__init__.py` (`instalar-agendamento`) | LaunchAgent do macOS | No Linux, criar um timer `systemd --user` ou avisar que ainda não é suportado. Não afeta o benchmark |
| `app.py` (`/abrir-exportados`) | já resolvido em `sistema.abrir` (`open` no Mac, `xdg-open` no Linux) | nada |
| `verificar` | confere coisas do Mac | No Linux, conferir `nvidia-smi`, `h264_nvenc` e `faster_whisper` com CUDA |

**Feito:** tudo da tabela (no PC, em 28/10, e juntado com a tela nova em 05/11). O `uv sync` no Linux traz
as bibliotecas CUDA do faster-whisper (sem placa, ele usa o processador). A edição ganhou o render pelo
ffmpeg (`edicao.render: ffmpeg` no Linux) e as pausas passaram a ser cortadas na mesma passada. O render
pelo ffmpeg usa a opção de filtro em arquivo certa para a versão do ffmpeg (6.1 do Ubuntu ou 7+).

Opcional, para outra rodada de testes: `cv2.FaceDetectorYN` pode usar CUDA só com um OpenCV compilado com CUDA.
O `opencv-python-headless` do pip não tem CUDA. Manter na CPU nos dois para comparar igual.

### 2.3 Conferir que funciona

- `uv sync` sem erro no Linux e no Mac.
- `uv run autoclips verificar` passa nos dois.
- `uv run autoclips processar https://www.youtube.com/watch?v=ozhjqFK8uD0 --nicho negocios` gera cortes
  no Linux. Usar um `data/` vazio para não misturar com nada.

---

## 3. Script de benchmark

Criar `src/autoclips/benchmark.py` e o comando `uv run autoclips benchmark`.

**Feito:** `uv run autoclips benchmark [--repeticoes 3] [--com-ia] [--maquina mac] [--simultaneos 1]`.
O corte 12 é medido como um trecho único (1589–3227). O modelo do Whisper é carregado antes de medir.
A qualidade do vídeo é comparada por tamanho e taxa de bits (VMAF fica para depois).

### 3.1 O que ele faz

1. Usa uma pasta própria, `data/benchmark/<máquina>/`, e apaga antes de começar. Assim nada vem do cache
   (`transcricao.json`, `audio.m4a`, trechos já baixados).
2. Mede cada etapa com `time.perf_counter()`:
   - `download_audio`: baixar o áudio
   - `transcribe`: transcrição (o principal)
   - para cada corte fixo da seção 1, separando:
     - `download`: `download_video` uma vez (curtos e longos; na rodada normal ele roda junto com a transcrição)
     - `tirar_pausas`
     - `render`: rosto, legenda e codificação
   - `ia_analise` (**opcional**, flag `--com-ia`): depende da internet e do Claude, não da máquina.
     Medir à parte e não somar no total principal.
3. Separa **tempo de máquina** (transcrição + edição + render) de **tempo de rede** (downloads).
   A rede varia de casa para casa e de hora para hora. O que compara as máquinas é o tempo de máquina.
4. Coleta também:
   - pico de memória RAM do processo (`resource.getrusage` / `psutil`)
   - no Mac: se usou swap (`sysctl vm.swapusage` antes e depois)
   - no Linux: pico de memória da GPU (`nvidia-smi --query-gpu=memory.used --format=csv -l 1` em segundo plano)
   - quadros por segundo no render (`quadros / tempo de render`)
   - informação da máquina: CPU, RAM, GPU, sistema, versão do ffmpeg, encoder usado, modelo Whisper
5. Roda **3 vezes** a transcrição e o render (os downloads podem ficar em cache depois da 1ª vez) e guarda
   mediana, mínimo e máximo.
6. Salva o resultado em `benchmark/resultados/<maquina>-<data>.json`. Esses arquivos vão para o GitHub
   para dar para juntar Mac e PC.

### 3.2 Qualidade (o resultado precisa ser o mesmo)

Velocidade não vale se a qualidade cair:

- **Transcrição:** comparar o texto do Mac e do Linux (WER entre os dois com `jiwer`, ou % de palavras iguais)
  e a diferença média dos tempos das palavras. Legenda fora de sincronia é pior que lenta.
- **Vídeo:** guardar tamanho do arquivo e bitrate de cada corte. Opcional: VMAF/SSIM com `ffmpeg -lavfi libvmaf`
  usando o trecho original como referência.
- Abrir 1 corte curto e 1 longo de cada máquina e assistir: legenda, enquadramento e áudio.

### 3.3 Como rodar

Nos dois computadores, com o mesmo commit do GitHub:

```bash
uv run autoclips benchmark --repeticoes 3
```

Fechar outros programas pesados antes. No Mac, deixar na tomada.

---

## 4. Relatório

**Feito** (sem o `relatorio.html` opcional). Pega o resultado mais recente de cada máquina; o Mac
aparece primeiro.

Criar `uv run autoclips benchmark-relatorio`. Ele lê todos os JSON de `benchmark/resultados/` e gera
`benchmark/relatorio.md`, e opcionalmente um `relatorio.html` com gráfico de barras, com:

1. **Resumo em uma frase:** ex. "O PC processou o episódio X vezes mais rápido (tempo de máquina)".
2. **Tabela das máquinas:** CPU, RAM, GPU, sistema, encoder, modelo Whisper.
3. **Tabela por etapa:** Mac | PC | quanto mais rápido (×), com a mediana das 3 repetições.

   | Etapa | Mac | PC | Ganho |
   |---|---|---|---|
   | Transcrição (77 min de áudio) | | | |
   | Render curto (média por corte) | | | |
   | Render longo (total) | | | |
   | Tirar pausas | | | |
   | **Tempo de máquina total** | | | |
   | Downloads (rede, só referência) | | | |
   | Análise da IA (só referência) | | | |

4. **Velocidade da transcrição:** minutos de áudio por minuto de processamento (ex.: "3,4× tempo real").
5. **Memória:** pico de RAM, uso de swap no Mac e pico de memória da GPU no PC.
6. **Qualidade:** diferença na transcrição e no tamanho e bitrate dos vídeos.
7. **Projeção:** quanto tempo levaria uma rodada com 10 episódios de ~2 h em cada máquina.
8. **Conclusão:** em qual máquina rodar e o que ainda poderia acelerar (ex.: rosto na GPU, `batch_size` no
   faster-whisper, baixar trechos em paralelo).

---

## 5. Ordem sugerida

1. Preparar o PC (2.1).
2. Mudanças no código (2.2), conferindo que o Mac continua funcionando.
3. Criar `benchmark.py` e o comando (3).
4. Rodar no PC, commitar o resultado e dar `git pull` no Mac.
5. Rodar no Mac e commitar o resultado.
6. Gerar o relatório (4).
