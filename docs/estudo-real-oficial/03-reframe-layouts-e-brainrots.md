# 03. Reframe, Enquadramentos Verticais, Geometrias Virais e "Brainrots" de Retenção

**Módulos analisados:** `/reframe-projeto`, `/create-project`, `/editor`  
**APIs mapeadas:** `POST /v1/videoMetadata?isReframe=true`, `POST /v1/createShorts`  
**Assets e CDN mapeados:** `https://cdn.realoficial.com.br/single.png`, `split.png`, `react.png`, `center.png`, `modo-gaming.png`, `https://cdn.realoficial.com.br/brainrots_30s/*`  
**Pacotes JS analisados:** `1gj1r8io645_8.js`, `2jm9mqvtnkb6w.js`, `1g8t-icvux6kx.js`

---

## 1. Visão Geral e Estratégia de Produto

Converter um vídeo horizontal (`16:9`, `1920x1080`) em vertical (`9:16`, `1080x1920`) sem perder o contexto visual é um dos problemas técnicos mais importantes em vídeos curtos. O **Real Oficial** ataca esse problema de duas formas:
1. **Embutido no fluxo de Cortes Automáticos (`/create-project`)**: Onde cada corte gerado já nasce reenquadrado no layout escolhido.
2. **Como ferramenta isolada de Reframe (`/reframe-projeto`)**: Para o criador que **já tem um corte pronto** (ou um vídeo curto horizontal de até 10 GB nos formatos MP4, MOV, WEBM, MKV, AVI) e quer apenas converter de `16:9` para `9:16` com rastreamento facial, tela dividida ou fundo de retenção (*Modo Gaming / Brainrot*).

### 1.1. Por que o Reframe e os Layouts Vendem Tanto no Brasil?
* **Identidade Visual de Páginas Milionárias**: No TikTok, Shorts e Instagram Reels brasileiros, certos layouts viraram "padrão de mercado" instantaneamente reconhecíveis pelo público:
  * O **Layout Tela Dividida (Split)** dos canais de cortes de podcasts.
  * O **Layout Branco no Topo ("Branco Podpah")**, onde o título fica fixo numa caixa branca superior com emoji e o vídeo roda num quadrado `1:1` abaixo.
  * O **Layout "Choquei" (Página de Notícias/Fofoca)**, onde uma foto contextual ocupa o topo, o vídeo roda embaixo e uma tarja colorida estilo *BREAKING NEWS* fica exatamente na divisa entre os dois.
  * O **Layout "Brainrot" / Gameplay de Retenção**, onde a metade inferior da tela mostra corte de areia cinética ASMR, parkour de Minecraft ou Subway Surfers para prender a atenção de espectadores com déficit de atenção na Geração Z/Alpha.
* Ao oferecer todos esses layouts prontos em 1 clique, a plataforma elimina a necessidade de abrir o CapCut, Premiere ou After Effects.

---

## 2. Os 6 Modos Principais de Layout Vertical (`1gj1r8io645_8.js`)

No componente de seleção de layout (`1gj1r8io645_8.js`), a plataforma expõe 6 modos principais:

| ID (`selectedLayout`) | Nome na Interface | Imagem de Preview no CDN | Como Funciona na Prática |
| :--- | :--- | :--- | :--- |
| **`auto`** *(Recomendado)* | Automático | — | A IA analisa cada frame/cena do corte: quando há 1 pessoa falando sozinha, usa `single`; quando há 2 pessoas interagindo ou mesa aberta, alterna para `split` ou `center`. |
| **`single`** | Tela Cheia (1 Pessoa) | `cdn.realoficial.com.br/single.png` | Recorta uma janela vertical `9:16` centralizada no rosto do locutor ativo (*Active Speaker Detection*), movendo a câmera virtual suavemente se a pessoa se mexer. |
| **`center`** | Centralizado | `cdn.realoficial.com.br/center.png` | Mantém o quadro original `16:9` íntegro no centro da tela vertical `9:16` (útil quando há gráficos, slides ou muitas pessoas) com fundo desfocado (*background blur*) ou barras pretas/brand kit no topo e na base. |
| **`split`** | Tela Dividida (`split-horizontal`) | `cdn.realoficial.com.br/split.png` | Divide o canvas `9:16` horizontalmente em 2 blocos (`1080x960` no topo e `1080x960` na base), enquadrando o Rosto A em cima e o Rosto B embaixo. |
| **`react`** | Layout React | `cdn.realoficial.com.br/react.png` | Especializado para cortes de streamers reagindo a vídeos: detecta a *facecam* (webcam) no canto da transmissão original e separa em dois recortes independentes (o conteúdo reagido + a webcam ampliada do streamer). |
| **`gaming`** | Modo Gaming / Retenção | `cdn.realoficial.com.br/modo-gaming.png` | Coloca o vídeo original no bloco superior e preenche o bloco inferior com um vídeo hipnótico de retenção (`selectedGame`) escolhido do catálogo de *Brainrots*. |

---

## 3. Engenharia Reversa das Geometrias Especiais (`2jm9mqvtnkb6w.js`)

Inspecionando o módulo `84667` dentro do pacote `2jm9mqvtnkb6w.js`, encontramos o código-fonte matemático exato que calcula a geometria dos layouts editoriais brasileiros no Remotion:

### 3.1. Geometria "Branco Podpah" (`getBrancoPodpahGeometry`)
Código extraído do bundle:
```javascript
function estimateLines(text, availableWidth, fontSize, letterSpacing = 1) {
  let charsPerLine = Math.floor(availableWidth / (0.7 * fontSize + letterSpacing));
  let words = text.split(/\s+/);
  let lines = 1, currentLen = 0;
  for (let word of words) {
    if (currentLen === 0) currentLen = word.length;
    else if (currentLen + 1 + word.length > charsPerLine) {
      lines++;
      currentLen = word.length;
    } else {
      currentLen += 1 + word.length;
    }
  }
  return Math.max(1, lines);
}

function getBrancoPodpahGeometry(width, height, rawTitle) {
  let titleText = (rawTitle || "TÍTULO DO VÍDEO").toUpperCase();
  let textAvailableWidth = width - 80; // Margem de 40px de cada lado
  let estimatedLines = estimateLines(titleText, textAvailableWidth, 48);
  let squareSize = width;              // Vídeo inferior quadrado 1:1 (ex: 1080x1080)
  let topHeight = height - width;      // Topo branco (ex: 1920 - 1080 = 840px)
  let textTotalHeight = Math.round(48 * estimatedLines * 1.15);
  let textTopOffset = Math.round((topHeight - textTotalHeight) / 2);
  return {
    titleText,
    textFontSize: 48,
    textAvailableWidth,
    estimatedLines,
    squareSize,
    topHeight,
    textTotalHeight,
    textTopOffset
  };
}
```
* **Como funciona**: Em um vídeo `1080x1920`, a base inferior de `1080x1080` exibe o corte do vídeo, enquanto os `840px` superiores ficam brancos com o título em caixa alta (`48px`, centralizado verticalmente via `textTopOffset`).

### 3.2. Geometria "Choquei" e "Choquei Invertido" (`getChoqueiGeometry`)
Código extraído do bundle:
```javascript
const DEFAULT_SMALL_RATIO = 608 / 1920; // 31.66% da altura da tela

function calcBar(titleText, width) {
  let textAvailableWidth = width - 80;
  let estimatedLines = estimateLines(titleText, textAvailableWidth, 48);
  let barHeight = Math.round(48 * estimatedLines * 1.15 + 48 * 3.8);
  return { estimatedLines, barHeight, textFontSize: 48, textAvailableWidth };
}

function getChoqueiGeometry(width, height, rawTitle, variant, customRatio) {
  let titleText = (rawTitle || "BREAKING NEWS").toUpperCase();
  let { estimatedLines, barHeight, textFontSize, textAvailableWidth } = calcBar(titleText, width);
  let isInverted = ("choquei-invertido" === variant);
  let smallSectionHeight = Math.round(height * (customRatio ?? DEFAULT_SMALL_RATIO));
  let videoHeight = height - smallSectionHeight - barHeight;
  let barTopPos = isInverted
    ? videoHeight - Math.round(0.35 * barHeight)
    : smallSectionHeight - Math.round(0.35 * barHeight);
  return {
    titleText,
    textFontSize,
    textAvailableWidth,
    estimatedLines,
    barHeight,
    smallSectionHeight,
    videoTop: isInverted ? 0 : smallSectionHeight + barHeight,
    videoHeight,
    coverTop: isInverted ? videoHeight + barHeight : 0,
    coverHeight: smallSectionHeight,
    barTopPos
  };
}
```
* **Como funciona**:
  * No modo **Choquei normal**: Topo (`coverTop = 0`, altura `608px`) recebe uma imagem de capa/contexto; meio recebe a tarja de manchete sobreposta (`barTopPos` avança 35% sobre a imagem de cima); base (`videoTop`) recebe o vídeo.
  * No modo **Choquei Invertido (`choquei-invertido`)**: O vídeo fica no topo (`videoTop = 0`) e a imagem de apoio fica na base (`coverTop`), separados pela tarja de manchete.

---

## 4. O Catálogo Nativo de "Brainrots" (`https://cdn.realoficial.com.br/brainrots_30s`)

No módulo `946442` dos pacotes `1g8t-icvux6kx.js` e `2jm9mqvtnkb6w.js`, descobrimos a estrutura completa do banco de vídeos de retenção hipnótica da plataforma:

```javascript
const BRAINROTS_CATEGORIES = [
  { name: "carros",     path: "cars",       count: 10  },
  { name: "minecraft",  path: "minecraft",  count: 34  },
  { name: "relax",      path: "sats",       count: 42  },
  { name: "subway",     path: "subway",     count: 6   },
  { name: "areia",      path: "sand",       count: 368 },
  { name: "fortnite",   path: "fortnite",   count: 5   },
  { name: "hipnoze",    path: "hipnoze",    count: 4   },
  { name: "trackmania", path: "trackmania", count: 5   }
];
const BRAINROTS_BASE_URL = "https://cdn.realoficial.com.br/brainrots_30s";
// Padrão de URL: https://cdn.realoficial.com.br/brainrots_30s/{path}/{1..count}.mp4
```

* **Total de ativos prontos no CDN**: **474 arquivos MP4 de 30 segundos** (sendo 368 apenas de corte de areia cinética ASMR, que tem altíssima retenção sem distrair do áudio principal!).
* **Como o player compõe o vídeo**: Se o corte tem 60 segundos, ele concatena em loop 2 clipes de 30 segundos da categoria escolhida (`selectedGame`) na metade inferior da tela, com o áudio do gameplay mutado (`volume = 0`), mantendo apenas a voz tratada do corte principal.

---

## 5. Análise de Qualidade: Rastreamento Facial e Cortes de Câmera

1. **Estabilidade do Enquadramento (`Single` e `Split`)**:
   * Um erro comum em ferramentas amadoras de corte é mover o `crop` `X,Y` a cada frame seguindo o bounding box do detector facial, o que causa tremedeira (*jitter*) nauseante.
   * Assim como você já resolveu muito bem no **AutoClips** (onde o `crop` mantém coordenadas suavizadas e o zoom usa `scale@zoom` + `crop` de tamanho fixo `W×H`), o Real Oficial trabalha com janelas de cena estabilizadas (*shot boundary detection* + coordenada média do rosto por tomada).
2. **Quando o Tela Dividida (`Split`) Funciona Melhor**:
   * No Real Oficial, o usuário pode forçar `split` o tempo todo ou deixar em `auto`. No **AutoClips**, o seu render em Python já faz tela dividida com duas pessoas automaticamente quando detecta dois rostos ativos na conversa.

---

## 6. Guia de Implementação Direta no AutoClips (`src/autoclips/edit.py`)

Você pode adicionar os layouts **Branco Podpah**, **Choquei** e **B-Roll de Retenção Superior/Inferior** ao `edit.py` do **AutoClips** com poucas linhas de Python + FFmpeg:

### 6.1. Implementando o Layout "Branco Podpah" e "Choquei" em Python (Pillow + FFmpeg)
```python
from PIL import Image, ImageDraw, ImageFont
import textwrap

def gerar_overlay_podpah(titulo: str, largura: int = 1080, altura: int = 1920, fonte_path: str = "Montserrat-Black.ttf") -> Image.Image:
    """
    Gera um frame PNG 1080x1920 com o topo branco (840px), título centralizado em caixa alta
    e a base (1080x1080) 100% transparente para o FFmpeg encaixar o vídeo quadrado.
    """
    canvas = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    topo_h = altura - largura  # 840px para 1080x1920

    # Preenche o cabeçalho branco
    draw.rectangle([0, 0, largura, topo_h], fill=(255, 255, 255, 255))

    # Quebra o título em linhas (margem de 40px de cada lado -> ~22 chars por linha em 48px)
    fonte = ImageFont.truetype(fonte_path, 48)
    linhas = textwrap.wrap(titulo.upper(), width=22)
    altura_linha = int(48 * 1.15)
    altura_total_texto = len(linhas) * altura_linha
    y_atual = (topo_h - altura_total_texto) // 2

    for linha in linhas:
        bbox = draw.textbbox((0, 0), linha, font=fonte)
        w_linha = bbox[2] - bbox[0]
        x = (largura - w_linha) // 2
        draw.text((x, y_atual), linha, font=fonte, fill=(15, 15, 15, 255))
        y_atual += altura_linha

    return canvas
```

* **Adaptação para a Identidade do "Papo de Dono"**:
  * Como as cores do canal **Papo de Dono** são **preto e amarelo**, em vez de usar o topo branco do Podpah, você pode criar a variante **`topo_papo_de_dono`**: topo preto `#0B0B0B` com filete amarelo `#FFD400`, o gancho do corte em branco/amarelo fixo no topo durante todo o Short (ou nos primeiros 5 segundos) e o vídeo logo abaixo! Isso aumenta muito a retenção de quem entra no Short pelo feed sem som nos primeiros 2 segundos.
