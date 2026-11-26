# Pipeline de Edição Audiovisual, Áudio e Miniaturas

A camada de edição do **AutoClips** ([`edit.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py), [`miniatura.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py), [`sistema.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/sistema.py) e [`marca/gerar.py`](file:///home/mateus/Documents/autoclips/autoClips/marca/gerar.py)) realiza o corte dinâmico de silêncios, rastreamento facial (`YuNet`) com detecção de corte de cena, enquadramento vertical simples ou em **tela dividida 50/50** para duas pessoas, legendas palavra por palavra com **palavras-chave verdes e emojis coloridos**, **zoom dinâmico** nas palavras-chave e nos *jump cuts*, sobreposição de marca d'água, cartelas de capítulos, vinheta/selo e geração de **3 opções de miniatura** com reconhecimento facial (`SFace`) e recorte de fundo (`rembg`).

---

## 1. Remoção de Pausas na Mesma Passada do Render ([`edit.pausas`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L1578-L1612))

Diferente de abordagens lentas que usam `silencedetect` sobre o áudio bruto e geram arquivos intermediários, o AutoClips calcula os *jump cuts* **diretamente a partir dos timestamps de cada palavra do Whisper** e executa o corte **dentro da própria passada de renderização**:

```mermaid
flowchart LR
    A["Palavras do trecho (words) com tempos [s, e] relativos"] --> B["edit.pausas(dur, words, pausa_max) · Curto: 0.35s | Longo e Compilado: 0.60s"]
    B --> C{"Gap entre palavras > pausa_max?"}
    C -- "Sim" --> D["Mantém meia pausa (pausa_max / 2) depois da anterior e antes da próxima (encurta para pausa_max)"]
    C -- "Não" --> E["Mantém trecho contínuo"]
    D & E --> F{"Economia total >= 1.0s?"}
    F -- "Não (< 1.0s)" --> G["Retorna None (mantém vídeo original)"]
    F -- "Sim (>= 1.0s)" --> H["Recalcula timestamps das palavras (novas) e gera segmentos segs = [[a, b], ...]"]
    H --> I["Vídeo: select='between(t,a,b)+...', setpts=N/(fps)/TB · Áudio: aselect='between(t,a,b)+...', asetpts=N/SR/TB"]
```

- **Ritmo Adaptativo por Formato ([`edit.pausa_maxima`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L896-L898))**:
  - **`curto` (30–90 s)**: `0.35 s` — ritmo rápido para retenção imediata no Shorts e TikTok.
  - **`longo` (8–12 min) e `compilado` (18–28 min)**: `0.60 s` — preserva a respiração natural da conversa para não causar fadiga em vídeos longos.
- **Sincronia Perfeita de Legendas e Zoom**: Como `edit.pausas` devolve a lista `novas` com os tempos acumulados já descontando os trechos cortados e `segs` com os segmentos originais, a legenda, o rastreamento facial e os pontos de zoom ([`pulos_de`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L1036-L1041)) operam diretamente no tempo pós-corte, eliminando qualquer atraso labial.

---

## 2. Cadeia de Tratamento e Masterização de Áudio ([`edit._filtro_audio`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L1246-L1267))

Todo trecho renderizado aplica um grafo de filtros de áudio (`-af`) no FFmpeg para igualar volumes de estúdios diferentes, limpar ruídos graves e evitar estalos nas transições:

```mermaid
flowchart LR
    A["Áudio de Entrada"] --> B["1. Corte de Pausas (se ativo): aselect='between(t,...)', asetpts=N/SR/TB"]
    B --> C["2. Filtro Passa-Altas: highpass=f=80"]
    C --> D["3. Compressor Dinâmico: acompressor=threshold=-18dB:ratio=3:attack=15:release=150"]
    D --> E["4. Normalização EBU R128: loudnorm=I=-14:TP=-1.5:LRA=11"]
    E --> F["5. Micro-Fades Anti-Estalo: afade=t=in:st=0:d=0.15, afade=t=out:st=dur-0.2:d=0.2"]
    F --> G["6. Alinhamento com Cartela / Vinheta: adelay + asetpts (se cartela_s > 0) e apad"]
    G --> H["Codificação Final: AAC 160 kbps @ 48 kHz"]
```

### Parâmetros Exatos no Código:
1. **`highpass=f=80`**: Corta frequências subsônicas abaixo de 80 Hz (batidas na mesa, pedestal de microfone e ruído de ar-condicionado).
2. **`acompressor=threshold=-18dB:ratio=3:attack=15:release=150`**: Reduz a diferença entre falas baixas e risadas/gritos, nivelando a presença vocal (especialmente importante quando um compilado mistura episódios do *PrimoCast*, *Os Sócios* e *G4*). Pode ser desligado com `edicao.limpar_voz: false`.
3. **`loudnorm=I=-14:TP=-1.5:LRA=11`**: Normaliza a sonoridade integrada para **-14 LUFS** (padrão oficial do YouTube), com *True Peak* em **-1.5 dBTP** e *Loudness Range* de **11 LU**.
4. **`afade` nas Pontas (`0.15s` entrada / `0.20s` saída)**: Elimina cliques e cortes bruscos de ambiência ao concatenar múltiplos capítulos com `edit.juntar`.
5. **`adelay` + `asetpts=N/SR/TB`**: Nos capítulos de compilado que iniciam com cartela visual (`1.5 s`), atrasa o início do áudio em `1500 ms` e reconstrói os timestamps de amostras para que a concatenação subsequente não desloque o áudio.
6. **`apad`**: Preenche os `3.0 s` finais da vinheta com silêncio digital até `-shortest` / duração total.

---

## 3. Enquadramento Inteligente, Rastreamento Facial (`YuNet`) e Tela Dividida 50/50

Para converter vídeos horizontais (`16:9`) em cortes verticais (`9:16`, `1080×1920`), o AutoClips utiliza o modelo neural **OpenCV YuNet** (`models/face_detection_yunet_2023mar.onnx`):

### 3.1. Amostragem a 4 FPS e Detecção de Corte de Cena ([`edit.track_faces`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L200-L230))
- Redimensiona os quadros já sem pausas para `480 px` de largura a `4.0 fps`.
- Detecta rostos com confiança `>= 0.75`, ignorando rostos minúsculos ao fundo (`área <= 0.4%` do quadro, como quadros na parede ou plateia). Cada rosto guarda `(cx, area, cy, rh)`.
- **Detecção de Corte de Cena (`corte=True`)**: Compara a correlação do histograma HSV (`HISTCMP_CORREL < 0.72`) e a diferença média em escala de cinza `64×36` (`diff > 28`) entre amostras consecutivas. Quando o editor do podcast troca de câmera no vídeo original, a amostra recebe `corte=True`.

### 3.2. Decisão Automática de Layout (`edicao.layout: auto`)
- **Vertical (`1080×1920`)**:
  - Se há rosto detectado em **`>= 60%`** dos quadros amostrados $\rightarrow$ layout **`rosto`** (ou **`dividida`** nos planos com 2 pessoas quando `edicao.tela_dividida: true`).
  - Se há rosto em **`< 60%`** dos quadros (ex.: tela compartilhada ou gráfico) $\rightarrow$ layout **`desfocado`** ([`_encaixar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L946-L957): vídeo 16:9 inteiro centralizado sobre fundo borrado com GaussianBlur e escurecido a 55%).
- **Horizontal (`1920×1080`)**: Usa layout **`original`** (ou `desfocado` se a fonte for vertical).

### 3.3. Câmera Virtual Suavizada ([`edit.camera_path`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L278-L300))
- Quando há mais de um rosto relevante (`>= 60%` do maior rosto), prioriza o mais próximo da posição atual para evitar pulos indecisos.
- **Troca de câmera (`|target - cur| > 0.22` ou `corte=True`)**: Faz um **corte seco instantâneo** acompanhando a troca de câmera da edição do podcast.
- **Movimento da pessoa (`0.03 < |target - cur| <= 0.22`)**: Move suavemente com amortecimento exponencial (`cur += (target - cur) * 0.35`).
- **Zona morta (`<= 0.03`)**: Mantém a câmera parada para não tremer quando a pessoa mexe levemente a cabeça.

### 3.4. Tela Dividida 50/50 com Duas Pessoas ([`edit.plano_dividido`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L321-L340) + [`trilhas_dupla`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L351-L376))
Quando a câmera aberta do podcast mostra dois interlocutores conversando:
1. **Critério de 2 Pessoas ([`plano_dividido`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py))**: Dois rostos com área comparável (o menor tem pelo menos `35%` da área do maior e `>= 0.6%` do quadro), separados horizontalmente (`>= 0.22` da largura) e na mesma faixa vertical (`|cy1 - cy2| <= 0.25`).
2. **Decisão por Plano e Suavização ([`_suavizar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L301-L318))**: A decisão é tomada por plano de câmera (entre cortes de cena `corte=True` quando mais de 50% das amostras têm 2 pessoas) e trechos curtos de menos de `1.5 s` (6 amostras) são absorvidos pelo vizinho para nunca piscar.
3. **Composição Visual ([`_metade`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L379-L391))**:
   - A metade superior (`1080×958`) enquadra a pessoa da esquerda e a metade inferior (`1080×958`) enquadra a pessoa da direita, separadas por um divisor escuro de `4 px` no centro (`y = 958..962`).
   - Cada metade segue o centro `(cx, cy)` do respectivo rosto com sua própria trilha suavizada (`trilhas_dupla`), posicionando os olhos a ~42% da altura de cada metade.
   - Nos planos em tela dividida, a legenda se move automaticamente para a linha central (`y = 50%`), ficando exatamente sobre a divisória entre os dois falantes.

---

## 4. Composição Visual: Legendas, Palavras-Chave Verdes, Emojis, Zoom, Gancho, Cartelas e Vinheta/Selo

| Elemento | Especificação Visual (`ESTILO` em `edit.py`) | Comportamento |
|---|---|---|
| **Legendas (`Captions`)** | Vertical: fonte `82 px`, borda preta `9 px`, `y = 66%` da altura (`50%` na tela dividida).<br/>Horizontal: fonte `58 px`, borda preta `6 px`, `50 px` acima da base; no estilo documentário (padrão dos longos e compilados), fonte `46 px` e borda `4 px`. | Blocos de até `3` palavras (`palavras_por_legenda: 3`), quebrando em pontuação (`.!?,`) ou pausa `> 0.6s`. Palavra falada em amarelo `#FFD400`, **palavras-chave da IA em verde `#3DDC84`** (`cor_palavra_chave`) e demais em branco `#FFFFFF`. |
| **Emoji nas Palavras-Chave (`_emoji_img`)** | Emoji colorido `120 px` (vertical) ou `90 px` (horizontal) renderizado via `Apple Color Emoji` (Mac) ou `Noto Color Emoji` (Linux) com `embedded_color=True`. | Exibido centralizado acima do bloco de legenda sempre que o bloco contiver uma palavra-chave com emoji marcada pela IA em `destaques` (`edicao.emoji: true`). |
| **Zoom Dinâmico (`zoom_em`)** | Palavra-chave: **`1.12x`** (vertical) / **`1.08x`** (horizontal) com rampa suave de `0.12 s`.<br/>Corte de pausa (*jump cut*): alterna **`1.00x ↔ 1.07x`** nos cortes ímpares (`>= 1.5 s`). | Aproxima sutilmente na palavra de impacto e alterna o plano nos cortes de silêncio (*Fake Multi-Cam*) para disfarçar o *jump cut* (`edicao.zoom: true`; desativado nos quadros em tela dividida). |
| **Gancho Inicial (`imagem_gancho`)** | Caixa branca arredondada (`radius=26`, opacidade `245/255`) com texto preto em caixa alta (`60 px` no vertical, `52 px` no horizontal). | Exibido nos primeiros **`3.5 s`** nos cortes curtos e **`5.0 s`** (`3.5 + 1.5`) nos vídeos horizontais (`longo` e cada capítulo de `compilado`). |
| **Logo / Marca d'água (`imagem_logo`)** | Arquivo `marca/marca-dagua.png` com opacidade `0.7`. | Vertical: alto à esquerda (`x=40, y=150, larg=120`) para fugir dos botões do Shorts/TikTok.<br/>Horizontal: alto à direita (`x=-40, y=40, larg=100`) para não cobrir o logo do podcast à esquerda. |
| **Cartela de Capítulo (`imagem_cartela`)** | Fundo `#0E0E0E` com faixas diagonais `#181818`, rótulo `"SEGREDO 02"` em `#FFD400` + traço amarelo + ideia em branco + rodapé `"no <Podcast>"`. | Exibida por **`1.5 s`** (`formatos.compilado.cartela_s`) com *fade-in* e *fade-out* de `0.25 s` antes de cada capítulo do compilado **a partir do 2º capítulo** (`k > 0`). |
| **Vinheta Final (`imagem_vinheta`) ou Selo de Loop (`imagem_selo`)** | **Vinheta (3.0 s)**: Tela final `#0E0E0E` com balão `"PD"`, `"PAPO DE DONO"`, chamada por orientação (`"Inscreva-se para mais cortes"` no vertical / `"Inscreva-se no Papo de Dono"` no horizontal) e crédito.<br/>**Selo (2.5 s)**: Cápsula escura com borda amarela `"Inscreva-se @papodedonocortes"` sobre o próprio vídeo (`edicao.vinheta.selo`). | Vídeos longos e compilados usam sempre a **vinheta de 3 s**. Nos Shorts (`curto`), `edicao.vinheta.curto` escolhe entre `vinheta` ou `selo` (o canal usa `selo`) (exibe o selo nos últimos `2.5 s` sem tela preta final, preservando o *Seamless Loop*). |

### 4.1. Recursos Novos dos Longos e Compilados (fase 1 do `plano-melhorias-cortes.md`, 13/11)
- **Legenda de documentário** (`edicao.legenda_horizontal`, `Captions.doc`): no 16:9, a legenda mostra a frase inteira (até `7` palavras), menor e sem piscar palavra por palavra, sem emoji. `estilo: dinamica` volta à legenda dos curtos.
- **Cartela "PARTE 02" + frase-ponte** (`formatos.longo.cartela_s: 1.5`): no longo feito de várias partes, antes da 2ª parte em diante entra uma cartela com o rótulo e a frase-ponte que a IA escreveu (`partes[].ponte`), no mesmo desenho da cartela do compilado (`imagem_cartela`).
- **Tarja de quem fala** (`edicao.tarja`, [`edit.imagem_tarja`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py), `pipeline._tarja_da_parte`): "NOME / no Podcast" embaixo à esquerda por `4 s` (`TARJA_S`). No longo, aparece na 1ª frase da pessoa segundo a IA (`cortes.quem_fala` + `cortes.quem_fala_s`; sem certeza, sem tarja). No compilado, no começo de cada capítulo. O nome pode ser corrigido no campo **Quem fala** da revisão.

### 4.2. Recursos Novos dos Curtos (itens da fase 3, 13/11)
- **Palavra ativa maior** (`edicao.palavra_ativa_escala: 1.12`): a palavra dita cresce 12%. A folga em cima entra na faixa reservada da legenda (`Captions.faixa`), então o texto não muda de lugar.
- **"Whoosh" no gancho** (`edicao.efeito_gancho: 0.25` = volume): [`edit.efeito_no_gancho`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py) remixa só o áudio depois do render, com o som de `data/sons/efeitos/whoosh/` ou o sintetizado de `dark/som.py`.
- **Cartões de número** (`edicao.cartoes`, [`cartoes.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/cartoes.py)): a IA sugere até `2` (`cartoes: [{texto, tempo}]`) e `cartoes.conferir` só aceita se cada número do texto foi dito na fala perto daquele instante (lê algarismos e números por extenso; na dúvida, sem cartão). Ficam em `cortes.cartoes` (`[{texto, o}]`) e aparecem como caixa amarela no lugar do gancho por `2,5 s` (`edit.imagem_cartao`, `edit.janelas_cartoes`, que evita sobrepor o gancho e o selo).

Tarja e cartões usam a mesma lista de sobreposições do render, nos dois motores.

---

## 5. Os Dois Motores de Renderização (`python` vs. `ffmpeg`)

O AutoClips possui dois backends de renderização que produzem **exatamente o mesmo resultado visual** (pois ambos geram textos, emojis, ganchos, cartelas, selos e vinhetas com Pillow):

```mermaid
flowchart TD
    subgraph RenderPython ["Modo 1: edicao.render = 'python' (Padrão no Mac e na Tela Dividida)"]
        P1["FFmpeg decodifica vídeo (-vf fps, select, setpts) → Thread leitora com pipe de 1 MB (fila de 6 quadros)"] --> P2["Loop em Python (OpenCV + NumPy): Aplica zoom_em, recorta rosto ou tela dividida (_metade) e mistura overlays em 16-bit (Sobreposicao._blend)"]
        P2 --> P3["Thread escritora (_Escritor) → Pipe para FFmpeg: Codifica vídeo (VideoToolbox / NVENC / libx264) + áudio (-af)"]
    end

    subgraph RenderFFmpeg ["Modo 2: edicao.render = 'ffmpeg' (Padrão no Linux — 2,4x mais rápido)"]
        F1["Salva PNGs únicos de cada estado da legenda + emoji (leg_j_k.png) + ffconcat (legenda.txt) + comandos de câmera e zoom (camera.cmd)"] --> F2["Gera grafo completo em grafo.txt (-filter_complex_script): sendcmd (crop x/y/w/h com zoom) + scale + overlays + concat de cartela e vinheta"]
        F2 --> F3["Execução única do FFmpeg sem passar quadros pelo Python (~161 fps em curtos e ~266 fps em longos com h264_nvenc)"]
    end
```

> [!TIP]
> **Fallback Automático**: Se um corte tiver quadros em **tela dividida** (`usar_dividida`) ou se o backend `ffmpeg` retornar qualquer erro em um corte específico, [`edit.render`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L1042-L1243) alterna automaticamente para o renderizador em Python sem interromper a rodada.

---

## 6. Miniaturas Automáticas e Reconhecimento Facial (`miniatura.py` + `edit.py`)

### 6.1. Miniatura de Quadro para Cortes Curtos ([`edit.escolher_miniatura`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L253-L275))
- Varre o vídeo renderizado a cada `0.25 s`, procurando primeiro durante a janela do gancho inicial (`0.4 s` até `hook_secs`, onde o card do título já aparece na imagem) e depois até `15.0 s`.
- A função [`_nota_quadro`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L233-L250) pontua cada frame com base em: rosto inteiro (sem tocar nas bordas), área relativa do rosto, centralização horizontal, nitidez via variância do Laplaciano (`cv2.Laplacian`) e confiança do `YuNet`.

### 6.2. As 3 Opções de Miniatura para Vídeos Longos e Compilados ([`pipeline._miniaturas`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/pipeline.py#L744-L769))
Para todo vídeo `longo` e `compilado` (quando `edicao.miniaturas: true`), o sistema gera até **3 opções de miniatura `1280×720`** (salvas em `cortes.miniaturas` para escolha em 1 clique na aba **Revisar → Miniatura**):

1. **Opção 1 — Estilo do Canal (`corte_<cid>_miniatura.jpg` via [`miniatura.gerar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L203-L234))**:
   - **Identificação do Convidado Principal ([`_pessoa_principal`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L71-L103))**: Amostra quadros ao longo de cada capítulo, detecta rostos com `YuNet` e extrai o vetor de características faciais com **OpenCV SFace** (`models/face_recognition_sface_2021dec.onnx`), agrupando por similaridade de cosseno (`>= 0.363`) para escolher a pessoa presente em mais episódios/capítulos.
   - **Recorte `rembg`, Acabamento e Sombra**: Recorta o busto com **`rembg`** (`u2net_human_seg`), aplica realce de contraste (`1.12x`), cor (`1.08x`) e nitidez (`UnsharpMask` em [`_acabamento`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L149-L156)) e projeta sombra suave (`GaussianBlur` em [`_sombra`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L159-L166)). Salva `corte_<cid>_pessoa.png`.
   - **Composição**: Fundo branco (`#FFFFFF`), busto à direita (`96%` da altura) e **3 linhas de texto em caixa alta à esquerda**, com a **2ª linha dentro da faixa amarela de destaque** (`#FFD400`).
   - **Botão "Espelhar pessoa" (*Gaze Cueing* via [`miniatura.espelhar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L169-L174))**: Espelha horizontalmente `corte_<cid>_pessoa.png` e reconstrói a miniatura em menos de 1 segundo para que o rosto olhe em direção ao texto à esquerda.
2. **Opções 2 e 3 — Melhores Quadros do Vídeo com Gancho ([`edit.miniaturas`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L1525-L1577))**:
   - Escolhe momentos distintos do vídeo (espaçados em pelo menos 15% da duração) com rosto grande e nítido, aplica vinheta escura do lado oposto ao rosto ([`_compor_miniatura`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L1483-L1522)), desenha o texto do gancho em letras grandes com a última linha em amarelo `#FFD400` e adiciona uma barra inferior amarela de `10 px`.

### 6.3. Alerta de Capítulo sem a Pessoa Principal nos Compilados ([`capitulos_sem_pessoa`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L106-L119))
- Chamado por [`pipeline.renderizar_corte`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/pipeline.py#L582-L741). Se algum capítulo do compilado não contiver o rosto da pessoa principal em nenhum dos 6 pontos amostrados, grava um alerta amarelo na revisão avisando que aquele trecho pode ser fala do apresentador.
