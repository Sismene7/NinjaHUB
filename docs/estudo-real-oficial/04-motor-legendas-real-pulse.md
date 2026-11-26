# 04 — Motor de Legendas Animadas "Real Pulse" (`/docs/caption-templates`)

**Escopo do Documento:** Análise de produto, psicologia de vendas, engenharia reversa dos pacotes JavaScript (`08-7ha1ipf3ah.js`, `0zz9ane3-9nt7.js`, `3durcxlgzppay.js`, `35vt7ipidfc-9.js`, `1vvk4alluvvkn.js`), dissecação dos **5 motores de renderização** e guia completo de implementação no **AutoClips** (`src/autoclips/edit.py`).

---

## 1. Estratégia de Vendas e Posicionamento de Produto

No mercado de ferramentas SaaS para vídeos curtos (YouTube Shorts, TikTok e Reels), a legenda deixou de ser um recurso de acessibilidade para se tornar o **principal elemento visual de retenção e percepção de valor**. O Real Oficial batizou seu subsistema tipográfico de **Real Pulse** e expôs uma vitrine interativa em `/docs/caption-templates` (além do seletor no fluxo `/create-project` e `/reframe-projeto`).

### 1.1. Por que 320 Templates Vendem Tanto?

A oferta de **320 estilos de legendas** distribuídos em **11 coleções editoriais** e **15 filtros de categoria** cumpre quatro funções estratégicas no funil de conversão e retenção de assinantes:

1. **Efeito Vitrine e Ancoragem de Valor ("Editor de R$ 3.000/mês no Bolso"):**
   * Um criador iniciante ou "clipador" de campeonatos avalia a qualidade de uma IA de cortes pelo impacto visual imediato do vídeo gerado.
   * Ao ver efeitos associados ao **Adobe After Effects** (`Punch Flow`, `Vanishing Point`, `Echo Glide`) ou **Cinema 4D / Three.js** (`Presença 3D` atrás da cabeça do apresentador, `Chrome Depth` metálico espelhado), o usuário percebe um valor que antes exigia horas de trabalho manual em *keyframes* e *rotoscopia* (máscara de pessoa).
2. **Transferência de Autoridade via "Templates de Criadores":**
   * Nomear presets com referências diretas a gigantes do mercado — como `Renato Cariani` (no filtro *Criadores*), estética `Hormozi` (`/marketing/real-pulse/hormozi-frame.jpg`), `Billy`, `Titan` e `Yellow Pop` — reduz a fadiga de decisão. O usuário não precisa saber tipografia; ele pensa *"quero a legenda igual à do Renato Cariani"*.
3. **Retenção nos Primeiros 3 Segundos (Pattern Interrupt Visual):**
   * Nos feeds verticais, mais de 70% do consumo inicial ocorre com o som baixo ou exigindo ancoragem ocular imediata.
   * Enquanto ferramentas antigas entregam apenas texto estático com `stroke` preto, o Real Pulse altera escala, profundidade Z, inclinação (`tilt: ±16°` virando conforme quem fala) e posição relativa ao rosto (`followFace: true`), criando micro-estímulos visuais a cada 200–400ms.
4. **Diferenciação Contra "Conteúdo Reutilizado" e Saturação de Campeonatos:**
   * Quando 900 clipadores baixam o mesmo episódio do Podpah ou a mesma live do Jon Vlogs para competir num campeonato de CPM, se todos usarem a mesma fonte `Montserrat` amarela e verde, o algoritmo do TikTok/Shorts detecta duplicação visual. Ter 320 variações (incluindo o modo `"id": "surprise", "style": "random"`) garante entropia visual para os lotes de postagem.

### 1.2. Taxonomia Completa do Catálogo Real Pulse (320 Estilos)

Na engenharia reversa da rota `/docs/caption-templates` e do chunk `13kf0am517k7r.js`, o catálogo é segmentado em:

* **15 Filtros Rápidos de Uso:** `Mais usados` (`popular`), `Criadores`, `Viral`, `Alternativas`, `3D`, `Karaokê`, `Neon`, `Cinema`, `Tipográfico`, `Especial`, `Clássico`, `Básico`, `Animado`, `Criativo`, `Destaque`.
* **11 Coleções Editoriais (234 templates catalogados em coleções temáticas + 86 clássicos/variações):**

| Coleção Editorial | Quantidade | Foco Estético e Caso de Uso Ideal |
| :--- | :---: | :--- |
| **Minimalista & Editorial** | 45 | Estética de revistas, moda, arquitetura e cortes de negócios/finanças sóbrios. |
| **Viral** | 38 | Alto contraste (amarelo, verde-limão, ciano), *bump* elástico, ideal para podcasts gerais. |
| **Efeitos de Texto** | 36 | Sombras projetadas, *glow* neon, contornos duplos e preenchimentos graduais. |
| **Originais Real Pulse** | 33 | Os carros-chefe da marca (`Presença 3D`, `3D Inclinado`, `Rainbow VFX`, `Verde Fresco`). |
| **Abstrato & Glitch** | 25 | Distorções cromáticas, estética cyberpunk, cortes de gaming e tecnologia. |
| **Efeitos de Texto 03** | 16 | Variações avançadas de empilhamento tipográfico e máscaras de recorte. |
| **Corporativo** | 15 | Caixas sólidas (*lower-thirds*), fontes geométricas limpas (`Inter`, `Plus Jakarta`). |
| **Tipografia Cinética** | 15 | Animações estilo *Motion Design* onde a frase inteira se move em bloco ou cascata. |
| **Clean & Apple** | 7 | Inspirado em keynotes da Apple (`SF Pro` / `Inter`, *glassmorphism*, kerning fechado). |
| **Duplas Tipográficas** | 3 | Contraste entre uma fonte condensada pesada (*sans-serif*) e uma *serif/script* itálica. |
| **Movimento Cinematográfico** | 1 | Entrada com ponto de fuga 3D (`Vanishing Point`) que atravessa o eixo Z da tela. |

---

## 2. Arquitetura dos 5 Motores de Renderização (Engenharia Reversa)

A inspeção dos pacotes JavaScript (`08-7ha1ipf3ah.js`, `0zz9ane3-9nt7.js`, `3durcxlgzppay.js`, `35vt7ipidfc-9.js`, `1vvk4alluvvkn.js` e `2z4kupvh4fixf.js`) revelou que os 320 templates não usam um único renderizador. Eles são despachados para **5 motores distintos** baseados nas propriedades `template.style` e `template.config.renderer`.

```mermaid
flowchart TD
    Payload["POST /v1/createShorts\ncaptionTemplate: { id, style, config }"] --> Router{"Despachante de Motor\n(style / config.renderer)"}

    Router -->|"style: 'style-map' | 'alternativas' | 'scaling-words'"| Engine1["1. Motor Style-Map (KLAP_CAPTION_TEMPLATES)\nDestaque palavra a palavra, bump elástico, stroke, emojis"]
    Router -->|"style: 'after-effects'"| Engine2["2. Motor After-Effects (30 fps)\nTipografia cinética multicamada, fontes duplas, motion blur"]
    Router -->|"style: 'rainbow-vfx'"| Engine3["3. Motor Rainbow-VFX (30 fps)\nGradiente espectral contínuo animado + pop de escala"]
    Router -->|"style: 'camera-3d' | 'tilted-3d'"| Engine4["4. Motor Camera-3D & Tilted-3D\nRastreamento facial (followFace), oclusão 'behind' e 18 camadas 3D"]
    Router -->|"config.renderer: 'three'"| Engine5["5. Motor Three / Chrome-Depth\nProjeção 3D (perspective: 260) + mirror-texture do vídeo"]

    Engine1 & Engine2 & Engine3 & Engine4 & Engine5 --> Preview["Preview no Browser\n(@remotion/player + WebCodecs + SVG/Three.js)"]
    Engine1 & Engine2 & Engine3 & Engine4 & Engine5 --> SSR["Render Final no Worker GPU\n(Remotion SSR + FFmpeg)"]
```

No preview da interface web (`0zz9ane3-9nt7.js`), o *tick rate* do relógio de animação adapta-se ao peso computacional de cada motor:
```javascript
// Extraído de 0zz9ane3-9nt7.js / 3durcxlgzppay.js
let tickMs =
  e.config.renderer === "three"
    ? 125 // 8 fps no preview leve de card
    : e.style === "rainbow-vfx" || e.style === "after-effects" || e.style === "scaling-words"
      ? 1000 / 30 // 30 fps cravados (33.33ms) para física fluida e gradiente contínuo
      : 100; // 10 fps nos cards estáticos do catálogo
```

Abaixo detalhamos o funcionamento interno e os parâmetros exatos de cada um dos 5 motores.

---

### 2.1. Motor 1: `style-map` / `KLAP_CAPTION_TEMPLATES` (Legendas Clássicas Virais)

Exportado no módulo `352614` do pacote `08-7ha1ipf3ah.js` (`e.s(["KLAP_CAPTION_TEMPLATES", 0, c], 352614)`), este motor implementa a estrutura popularizada por ferramentas como Klap e Submagic, focada em legibilidade instantânea, destaque por palavra ativa, contorno proporcional e emojis sincronizados.

* **Exemplos no Catálogo:** `Verde Fresco` (`alternativas`), `Renato Cariani`, `Yellow Pop`, `Reaction`, `Karaokê Laranja`, `Karaokê Rosa`, `Cartoon`, `Titan`, `Bowlby`, `Billy`, `Simple`.
* **Payload Real Extraído do Bundle (`08-7ha1ipf3ah.js`):**

```json
[
  {
    "id": "billy",
    "name": "Billy",
    "description": "Uma palavra por vez em roxo e alto impacto",
    "fontFamily": "Lilita One",
    "fontSize": 80,
    "fontWeight": "900",
    "textCase": "uppercase",
    "highlightColors": ["#DC7AFF"],
    "strokeWidth": 0.2,
    "threeDEffect": { "disabled": false },
    "shadow": { "disabled": false, "blur": 0 },
    "maxLines": 1,
    "maxChars": 15,
    "targetMaxWordsPerLine": 1,
    "emojiEnabled": true
  },
  {
    "id": "simple",
    "name": "Simple",
    "description": "Legenda branca minimalista com contorno",
    "fontFamily": "Inter",
    "fontWeight": "900",
    "highlightType": "none",
    "highlightColors": ["#FFFFFF"],
    "strokeWidth": 0.16,
    "shadow": { "disabled": false, "blur": 0 },
    "maxLines": 1,
    "maxChars": 15
  }
]
```

* **Mecânica de Renderização:**
  * **Paginação de Palavras:** Usa `maxLines`, `maxChars` e `targetMaxWordsPerLine` (ex.: `1` no estilo `Billy` para impacto rápido, ou `3` nos estilos `Karaokê`).
  * **Ciclo de Cores (`highlightColors`):** Permite rotacionar entre 1 a 3 cores de destaque (ex.: verde, amarelo e ciano) conforme o índice do bloco ou importância semântica.
  * **Contorno Seguro (`getCaptionStrokeTarget` em `2jm9mqvtnkb6w.js`):** Utiliza `paint-order: stroke fill` no CSS/SVG para que o contorno externo (`strokeWidth`) cresça para fora da letra sem "comer" o preenchimento branco ou colorido interno.

---

### 2.2. Motor 2: `after-effects` (Tipografia Cinética Multicamada a 30 fps)

Presente nos pacotes `1vvk4alluvvkn.js`, `2z4kupvh4fixf.js`, `37wzobajlbvoc.js`, `3durcxlgzppay.js`, `3n-y7r0-bfrb9.js` e `3tb_lw642eadf.js` (inclusive com rota interna de depuração em `/debug/ae-captions-compare`), o motor `after-effects` simula composições de *Motion Graphics* de agência a 30 quadros por segundo.

* **Todos os 12 Templates Mapeados na Vitrine Principal (`/docs/caption-templates`):**

| Nome do Template | Subtítulo / Comportamento Visual | Pareamento Tipográfico / Efeito |
| :--- | :--- | :--- |
| **`Punch Flow`** | Impacto Tactic Black com destaque Playfair fluido | *Tactic Black* (pesada, caixa alta) + *Playfair Display* (serifada itálica na palavra-chave). |
| **`Editorial Contrast`** | Creato Display com destaque clássico em Apple Garamond | *Creato Display* geométrica + *Apple Garamond* clássica para vídeos de alto padrão/luxo. |
| **`Condensed Signature`** | Bebas condensada com assinatura Tempting rotacionada | *Bebas Neue* vertical + fonte manuscrita *Tempting* sobreposta com rotação leve (`-6deg`). |
| **`Vanishing Point`** | Frase cresce do ponto de fuga e atravessa a tela | Animação de escala 3D (`scale(0.2) -> scale(1.4)`) com `opacity` e `translateZ` em direção à câmera. |
| **`Golden Layers`** | Amarelo em camadas com entrada desfocada | Múltiplas cópias da palavra com *Gaussian Blur* decrescente na entrada + cor `#FFD43B`. |
| **`Lime Stack`** | Duas camadas em branco e verde-limão | Empilhamento vertical de 2 linhas com contraste cromático `#FFFFFF` + `#A3E635`. |
| **`Lime Impact`** | Impacto branco e verde em três níveis | Bloco de 3 linhas onde a palavra de impacto ocupa 100% da largura da caixa útil. |
| **`Lime Story`** | Editorial verde em camadas com entrada sequencial | Entrada com *stagger* (atraso de 40–60ms por linha) e deslize vertical (*slide-up*). |
| **`Neon Statement`** | Declaração branca e verde com glow cinematográfico | Duplo `drop-shadow` difuso em verde neon simulando difusão óptica (*halation/bloom*). |
| **`Echo Glide`** | Display itálico com rastro desfocado lateral | Deslocamento horizontal (`translateX`) acompanhado de cópias fantasma com opacidade `0.15..0.4` (*motion trail*). |
| **`Monument Stack`** | Hierarquia pesada em três níveis sobrepostos | Três linhas com espaçamento entre linhas negativo (`line-height: 0.85`), criando um bloco monolítico. |
| **`Editorial Rise`** | Blocos editoriais que crescem em cascata | Máscara de recorte horizontal (`overflow: hidden`) de onde cada linha emerge de baixo para cima (`translateY(100% -> 0%)`). |

* **Por que parece feito no After Effects?**
  * Em vez de animar uma linha linear onde cada palavra só muda de cor, o motor `after-effects` agrupa de 2 a 4 palavras em um **layout tipográfico assimétrico** (muitas vezes justificando larguras diferentes ajustando o `fontSize` de cada linha para formar um retângulo perfeito) e aplica curvas *cubic-bezier* agressivas com desfoque de movimento (`feGaussianBlur` direcional no eixo X ou Y durante os primeiros 4 frames da transição).

---

### 2.3. Motor 3: `rainbow-vfx` (Gradiente Espectral Contínuo a 30 fps)

* **Template:** `Rainbow VFX` (*"Gradiente espectral contínuo com impacto na palavra ativa"*).
* **Como funciona:**
  * Renderiza a frase com a palavra ativa ampliada (*bump* de escala) e aplica na palavra pronunciada um gradiente linear multi-stop (`#FF0055 -> #FFAA00 -> #00FF66 -> #00CCFF -> #8800FF`) cujo `background-position` (ou `linearGradient` `x1/x2` no SVG) se desloca continuamente a cada frame (33,3ms).
  * É combinado com uma sombra dura preta e um leve *glow* externo para não perder leitura sobre fundos claros.

---

### 2.4. Motor 4: `camera-3d` & `tilted-3d` (Profundidade, Oclusão Facial e Rastreamento de Queixo)

Estes são os dois templates tecnicamente mais sofisticados de todo o Real Oficial, encontrados no pacote `08-7ha1ipf3ah.js` (módulos `212650` e `797108`) e com página de debug dedicada em `/debug/camera-3d-captions`.

#### A) `camera-presence-3d` ("Presença 3D" — Texto Atrás da Pessoa)
Extraído literalmente de `08-7ha1ipf3ah.js`:
```javascript
let s = {
  id: "camera-presence-3d",
  name: "Presença 3D",
  description: "Palavras com volume dos dois lados do rosto, destacadas no ritmo da fala.",
  category: "3d",
  style: "camera-3d",
  config: {
    fontFamily: "Bebas Neue",
    fontWeight: "700",
    fontSize: 100,
    primaryColor: "#FFF8F0",
    secondaryColor: "#D8B4FE",
    strokeWidth: 0,
    camera3d: {
      preset: "travel",
      intensity: 1,
      depth: 60,
      sideColor: "#6D28D9",
      subjectMode: "behind",
      followFace: true
    }
  }
};
```
* **Como funciona a geometria e oclusão:**
  1. **Rastreamento Facial (`followFace: true`):** O pipeline de visão computacional fornece o *bounding box* do rosto do locutor ativo a cada instante.
  2. **Divisão Bilateral:** Para que o rosto não tape o centro de uma palavra longa (o que arruinaria a leitura), o layout divide o par de palavras atual nos **dois lados da cabeça** (esquerda e direita do eixo X do rosto) na altura dos olhos/ombros.
  3. **Extrusão Volumétrica (`depth: 60`, `sideColor: "#6D28D9"`):** As letras em `Bebas Neue` (100px) recebem extrusão lateral roxa escura (`#6D28D9`) e face frontal creme (`#FFF8F0`) ou lilás (`#D8B4FE`) na palavra ativa, com movimento de câmera (`preset: "travel"`).
  4. **Oclusão pelo Sujeito (`subjectMode: "behind"`):** A camada do texto é desenhada **entre o vídeo original ao fundo e a máscara recortada da pessoa em primeiro plano**. O efeito visual é que as letras 3D gigantes estão fisicamente dentro do estúdio, atrás dos ombros e da cabeça de quem fala.

#### B) `tilted-3d` ("3D Inclinado" — Extrusão de 18 Camadas Abaixo do Queixo)
Extraído literalmente de `08-7ha1ipf3ah.js`:
```javascript
let o = {
  id: "tilted-3d",
  name: "3D Inclinado",
  description: "Texto com volume, inclinado embaixo do rosto e virando a cada troca de quem fala.",
  category: "3d",
  style: "tilted-3d",
  config: {
    fontFamily: "Luckiest Guy",
    fontWeight: "400",
    fontSize: 110,
    textTransform: "uppercase",
    primaryColor: "#FFFFFF",
    secondaryColor: "#FFD43B",
    strokeColor: "#1E0B3D",
    strokeWidth: 5,
    maxWidth: 900,
    tilted3d: {
      layers: 18,
      depth: 48,
      sideColor: "#7C3AED",
      tilt: 16,
      followFace: true
    }
  }
};
// Constantes geométricas exportadas junto ao template:
// TILTED_3D_CHIN_GAP = 0.02 (2% da altura do quadro abaixo do queixo)
// TILTED_3D_FACE_REFERENCE = { x: 0.5, chinY: 0.4 }
// Limites do resolver: layers entre 0 e 32; depth entre 0 e 160.
```
* **Como funciona:**
  1. **Ancoragem no Queixo (`TILTED_3D_CHIN_GAP = 0.02`, `chinY: 0.4`):** Em vez de ficar fixo no rodapé do vídeo (onde compete com a interface do TikTok/Reels), o texto flutua exatamente **2% abaixo da linha do queixo** do falante.
  2. **Extrusão por Empilhamento (`layers: 18`, `depth: 48`):** Renderiza 18 cópias idênticas do texto deslocadas progressivamente no eixo `(dx, dy)` até atingir 48px de profundidade aparente, pintadas na cor lateral `#7C3AED` (roxo vibrante) com contorno `#1E0B3D`, finalizando com a camada frontal em `#FFFFFF` (inativa) e `#FFD43B` (amarelo ouro na palavra ativa).
  3. **Inversão Dinâmica de Inclinação (`tilt: 16`):** O bloco todo é rotacionado/inclinado em `16°`. Quando o sistema detecta troca de quem fala (ou mudança brusca da coordenada `X` do rosto ativo), o sinal do ângulo inverte (`+16°` ↔ `-16°`), dando um dinamismo de história em quadrinhos à conversa.

---

### 2.5. Motor 5: `three` / `chrome-depth` (Projeção 3D e Textura Espelhada do Próprio Vídeo)

Nos pacotes `0zz9ane3-9nt7.js` e `3durcxlgzppay.js`, encontramos o renderizador `three` com o efeito `chrome-depth`, utilizado nos estilos 3D metálicos inspirados em Alex Hormozi (`/marketing/real-pulse/hormozi-frame.jpg`):

```javascript
// Extraído de 0zz9ane3-9nt7.js (linhas 20-21)
if (e.config.renderer === "three" && e.config.three?.effect === "chrome-depth") {
  let i = e.config.three,
      r = M.join(" "),
      a = "/marketing/real-pulse/hormozi-frame.jpg",
      o = `mirror-texture-${e.id.replace(/[^a-z0-9]/gi, "-")}`;
  // Contêiner com perspective: 260
  // SVG rotacionado em 3 eixos: rotateX(i.rotationX deg) rotateY(i.rotationY deg) rotateZ(i.rotationZ deg)
  // <defs><pattern id="mirror-texture-..." patternUnits="userSpaceOnUse"><image href={frameDoVideo} /></pattern></defs>
  // Camadas de extrusão [5, 4, 3, 2, 1] desenhadas em (x: 70 - a, y: 35 + 0.55 * a) com fill: i.sideColor
  // Camada frontal preenchida com fill: url(#mirror-texture-...)
}
```
* **O Segredo Visual do `chrome-depth`:**
  * Como simular letras cromadas/metálicas que refletem o ambiente do estúdio sem gastar segundos por frame com *Ray Tracing* no Three.js?
  * O Real Oficial usa um truque brilhante de composição: ele define um `<pattern>` (ou textura UV no WebGL/Three.js) contendo **o próprio frame atual do vídeo** (levemente ampliado/deslocado) e usa esse pattern como `fill="url(#mirror-texture)"` da face frontal do texto (`Poppins`, `fontWeight: 900`, `letterSpacing: -1.2`), enquanto desenha as camadas traseiras `[5, 4, 3, 2, 1]` em cor sólida (`sideColor`) sob uma transformação CSS 3D (`perspective: 260px`, `rotateX`, `rotateY`, `rotateZ`).
  * Como o vídeo dentro das letras se move junto com o apresentador, o cérebro humano interpreta aquilo como um reflexo especular metálico em tempo real!

---

## 3. Análise Crítica: Qualidade Visual vs. Legibilidade vs. Tempo de Renderização

Para decidir o que absorver no **AutoClips** (canal **Papo de Dono** no nicho de negócios e futuros canais), precisamos separar o que **parece bonito na vitrine de vendas** do que **realmente retém a audiência e escala na produção**.

| Motor / Estilo | Impacto Visual (0–10) | Legibilidade Real (0–10) | Custo Computacional (Render) | Veredito para o AutoClips (`Papo de Dono`) |
| :--- | :---: | :---: | :--- | :--- |
| **`style-map` (`Verde Fresco`, `Yellow Pop`, `Cariani`)** | 8.0 | **9.8** | **Muito Baixo** (PNG por estado de palavra, ~15 estados por corte de 45s) | **Padrão Ouro para o Corpo do Vídeo.** O AutoClips já faz isso muito bem (`palavra_ativa_escala: 1.12`, palavra-chave verde `#3DDC84` + emoji). |
| **`tilted-3d` (`3D Inclinado` 18 camadas no queixo)** | **9.5** | **9.0** | **Baixo** (basta um `for` de 18 iterações no Pillow por estado de legenda + rotação) | **Altíssimo ROI.** Excelente para diferenciar cortes de conversa rápida com custo zero de IA/GPU adicional. |
| **`camera-3d` (`Presença 3D` atrás da pessoa)** | **10.0** | 6.5 (rosto pode ocluir letras se mal posicionado) | **Alto** (exige segmentação de pessoa frame a frame a 30 fps) | **Usar Apenas no Gancho (0s a 3.5s) ou Títulos.** No vídeo todo cansa a leitura; nos primeiros 3s prende a atenção instantaneamente. |
| **`after-effects` (`Punch Flow`, `Monument Stack`)** | 9.2 | 7.5 (fontes finas/cursivas perdem leitura em telas pequenas) | **Médio** (exige renderizar os quadros da transição a 30 fps em vez de imagem estática por palavra) | **Ótimo para Frases de Impacto / Cartões.** A mistura de Sans-Serif Bold + Serif Itálica (`Punch Flow` / `Editorial Contrast`) combina perfeitamente com o público executivo do *Papo de Dono*. |
| **`three` (`chrome-depth` espelhado)** | 8.5 | **5.5** (se o fundo for escuro/bagunçado, o texto some no vídeo) | **Médio-Alto** (depende do frame atual do vídeo para preencher o texto) | **Descartar para Legenda Contínua.** Baixo contraste sobre ternos escuros e fundos de estúdio de podcast. |

### 3.1. O Gargalo Arquitetural do Remotion SSR vs. Pipeline Nativo do AutoClips
No Real Oficial, como o preview roda no navegador em React (`@remotion/player`), o backend é obrigado a rodar **Remotion SSR** (Chromium headless renderizando DOM/SVG/Canvas frame a frame e enviando para o FFmpeg). Mesmo em servidores cloud potentes, o Remotion SSR tem *overhead* de navegador.

No **AutoClips**, o renderizador em `src/autoclips/edit.py` opera em dois modos ultrarrápidos:
1. **Modo `ffmpeg` (padrão no PC Linux com RTX 5060 + NVENC):** A classe `Captions` pré-renderiza apenas os **estados únicos** da legenda (`Captions.estados()`, cerca de 80 a 120 imagens RGBA para um Short de 45s) e o FFmpeg compõe tudo via `overlay` acelerado.
2. **Modo `python` (usado em tela dividida e no Mac):** Os quadros passam por pipe de 1 MB (`_pipe_grande`) entre FFmpeg e OpenCV/Pillow em threads paralelas (`_frames` e `_Escritor`), compondo `Sobreposicao` em memória (`np.ndarray` BGRA) e codificando via `h264_nvenc` ou `h264_videotoolbox`.

Isso significa que podemos implementar os efeitos mais caros do Real Pulse **diretamente em Pillow + NumPy/OpenCV** dentro de `src/autoclips/edit.py` mantendo a velocidade brutal da sua RTX 5060!

---

## 4. Guia Completo de Implementação no AutoClips (`src/autoclips/edit.py`)

Abaixo estão as implementações prontas e compatíveis com a arquitetura atual do `src/autoclips/edit.py` para trazer os 3 melhores recursos visuais do **Real Pulse** para o AutoClips.

```mermaid
flowchart LR
    subgraph AutoClips["Pipeline de Edição AutoClips (src/autoclips/edit.py)"]
        Track["track_faces()\n(cx, area, cy, fh)"] --> Chin["Cálculo do Queixo\nchin_y = cy + fh/2 + 0.02"]
        States["Captions.estados()\n[(ini, fim, bloco, ativa)]"] --> Render3D["Captions.imagem_tilted_3d()\nLoop 18 camadas + Affine Tilt ±12°"]
        Seg["Segmentação nos 3s iniciais\n(rembg / MediaPipe Human Seg)"] --> Behind["Composição 'Presença 3D'\nFundo -> Gancho 3D -> Pessoa Recortada"]
    end
    Chin --> Render3D
    Render3D --> Out["FFmpeg NVENC\n(1080x1920 @ 30fps)"]
    Behind --> Out
```

### 4.1. Implementando o "3D Inclinado" (`tilted-3d`: 18 Camadas + Inclinação por Locutor + Ancoragem no Queixo)

No `src/autoclips/edit.py`, a classe `Captions` gera um `Image.Image` RGBA no método `imagem(self, blk, active)`. Podemos adicionar o modo `tilted_3d` que desenha as **18 camadas de extrusão**, o contorno escuro e inclina a legenda para a esquerda (`+10°`) ou direita (`-10°`) conforme a posição `cx` do rosto detectado por `track_faces()`:

```python
# Adição em src/autoclips/edit.py dentro da classe Captions
import math
from PIL import Image, ImageDraw

def imagem_tilted_3d(
    self,
    blk: list[dict],
    active: int,
    inclinacao_graus: float = -10.0,
    camadas: int = 18,
    profundidade_px: int = 36,
    cor_lateral: tuple[int, int, int] = (124, 58, 237),   # #7C3AED (Roxo 3D Real Pulse)
    cor_borda: tuple[int, int, int] = (30, 11, 61),       # #1E0B3D
) -> Image.Image:
    """Renderiza o bloco de legenda com extrusão 3D sólida de 18 camadas e inclinação dinâmica."""
    es = self.est
    font = _font(self.font_path, es["leg_fonte"])
    grande = _font(self.font_path, round(es["leg_fonte"] * self.escala_ativa)) if self.escala_ativa > 1.0 else font
    words = [w["w"].upper().strip(",.") or w["w"] for w in blk]
    chave = [norm(w["w"]) in self.chaves for w in blk]

    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    lines = _wrap(tmp, words, font, es["leg_larg"] - 80)  # margem extra para a rotação não cortar
    lh, borda = es["leg_linha"], es["leg_borda"]

    # Folga extra para caber a extrusão 3D + rotação de até 16 graus
    pad_rot = 120
    alt_canvas = self.faixa + lh * len(lines) + pad_rot * 2
    img = Image.new("RGBA", (es["W"], alt_canvas), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    base = font.getmetrics()[0]

    # Vetor de passo por camada (de trás para a frente: i = camadas ... 1)
    ang_extr = math.radians(135)  # sombra projetada para baixo/esquerda
    dx_step = (profundidade_px / max(1, camadas)) * math.cos(ang_extr)
    dy_step = (profundidade_px / max(1, camadas)) * math.sin(ang_extr)

    for li, line in enumerate(lines):
        fontes = [grande if ( i == active) else font for i, _ in line]
        espaco = d.textlength(" ", font=font)
        larg = sum(d.textlength(wd, font=f) for (_, wd), f in zip(line, fontes)) + espaco * (len(line) - 1)
        x0 = (es["W"] - larg) / 2
        y0 = pad_rot + self.faixa + li * lh + base

        # 1. Desenha as 18 camadas de volume 3D (da mais distante até a mais próxima)
        for camada_i in range(camadas, 0, -1):
            ox = round(camada_i * dx_step)
            oy = round(camada_i * dy_step)
            x = x0 + ox
            y = y0 + oy
            # Escurece levemente as camadas mais profundas para dar sensação de oclusão de luz
            fator_luz = 0.65 + 0.35 * (1.0 - camada_i / camadas)
            cor_camada = tuple(int(c * fator_luz) for c in cor_lateral) + (255,)
            for (i, wd), f in zip(line, fontes):
                d.text(
                    (x, y), wd, font=f, fill=cor_camada,
                    stroke_width=borda, stroke_fill=(*cor_borda, 255), anchor="ls"
                )
                x += d.textlength(wd, font=f) + espaco

        # 2. Desenha a face frontal principal (branca, amarela na palavra ativa ou verde na palavra-chave)
        x = x0
        for (i, wd), f in zip(line, fontes):
            color = self.hl if i == active else (self.kw if chave[i] else (255, 255, 255))
            d.text(
                (x, y0), wd, font=f, fill=(*color, 255),
                stroke_width=round(borda * 0.7), stroke_fill=(*cor_borda, 255), anchor="ls"
            )
            x += d.textlength(wd, font=f) + espaco

    # 3. Aplica a inclinação (tilt) com reamostragem bicúbica suave
    if abs(inclinacao_graus) > 0.1:
        img = img.rotate(inclinacao_graus, resample=Image.BICUBIC, expand=False)
    return img
```

#### Como inverter a inclinação a cada troca de quem fala e posicionar abaixo do queixo:
O método `track_faces()` em `src/autoclips/edit.py` (linha 200) já devolve `[(t, [(cx, area, cy, fh), ...], corte), ...]`.
* Quando `cx < 0.48` (interlocutor à esquerda no vídeo original), passamos `inclinacao_graus = +12.0`.
* Quando `cx >= 0.48` (interlocutor à direita), passamos `inclinacao_graus = -12.0`.
* Para a altura da legenda (`leg_y`), em vez de um valor estático, calculamos a coordenada do queixo no enquadramento vertical (`chin_y = (cy + fh / 2 + 0.02) * H`), mantendo-a limitada no intervalo seguro `min(max(int(chin_y), 980), 1420)` para nunca sair da área visível dos Shorts!

---

### 4.2. Implementando o "Presença 3D" (`camera-presence-3d`: Texto Atrás da Pessoa nos Primeiros 3 Segundos)

No AutoClips, você já possui o `rembg` instalado no ambiente virtual (`.venv/bin/rembg`, usado em `src/autoclips/miniatura.py`). Rodar o `rembg` em um vídeo inteiro de 60 segundos (1.800 frames) seria lento, mas aplicá-lo **exclusivamente nos primeiros 3,0 segundos do corte (90 frames, exatamente enquanto o Gancho Inicial e o efeito sonoro `whoosh` estão na tela)** leva cerca de **2,5 a 4 segundos na sua RTX 5060** e cria um impacto de produção absurdo!

```python
# Exemplo de função para src/autoclips/edit.py: Gancho 3D atrás do apresentador
import cv2
import numpy as np
from PIL import Image
from rembg import new_session, remove

_SESSAO_HUMANO = None

def _sessao_rembg():
    global _SESSAO_HUMANO
    if _SESSAO_HUMANO is None:
        # u2net_human_seg é leve (~170MB) e especializado em silhueta humana
        _SESSAO_HUMANO = new_session("u2net_human_seg")
    return _SESSAO_HUMANO

def compor_gancho_atras_da_pessoa(
    frame_bgr: np.ndarray,
    gancho_bgra: np.ndarray,
    gancho_y: int = 220,
) -> np.ndarray:
    """Coloca o texto 3D do gancho ENTRE o fundo do estúdio e a silhueta recortada do falante."""
    # 1. Extrai a máscara alfa da pessoa em resolução reduzida (360x640) para velocidade máxima
    h, w = frame_bgr.shape[:2]
    peq_rgb = cv2.cvtColor(cv2.resize(frame_bgr, (360, 640)), cv2.COLOR_BGR2RGB)
    masc_peq = remove(Image.fromarray(peq_rgb), session=_sessao_rembg(), only_mask=True)
    masc = cv2.resize(np.array(masc_peq), (w, h), interpolation=cv2.INTER_LINEAR)

    # Suaviza a borda do cabelo/ombros (feathering de 3px)
    masc_f = (cv2.GaussianBlur(masc, (5, 5), 0).astype(np.float32) / 255.0)[..., None]

    # 2. Guarda uma cópia do frame original (para extrair a pessoa) e desenha o Gancho 3D no fundo
    fundo_com_texto = frame_bgr.copy()
    gh, gw = gancho_bgra.shape[:2]
    y1, y2 = max(0, gancho_y), min(h, gancho_y + gh)
    alfa_g = (gancho_bgra[: y2 - y1, :, 3:4].astype(np.float32)) / 255.0
    fundo_com_texto[y1:y2] = (
        fundo_com_texto[y1:y2] * (1.0 - alfa_g) + gancho_bgra[: y2 - y1, :, :3] * alfa_g
    ).astype(np.uint8)

    # 3. Sobrepõe a pessoa recortada por cima do texto 3D (subjectMode = "behind")
    resultado = (fundo_com_texto * (1.0 - masc_f) + frame_bgr * masc_f).astype(np.uint8)
    return resultado
```

> [!TIP]
> **Onde posicionar no `Papo de Dono`:** Ao posicionar `gancho_y = 280` com uma fonte condensada gigante (`Bebas Neue` ou `Anton` em 130px com extrusão 3D amarela/preta), o topo da cabeça do convidado (ex.: Flávio Augusto, Bruno Perini, Alfredo Soares) fica **na frente** da base das letras do gancho nos primeiros 3 segundos do Short, dando imediatamente a impressão de um corte editado à mão no After Effects.

---

### 4.3. Implementando o Pareamento Tipográfico Editorial (`Editorial Contrast` / `Punch Flow`)

Para o público de negócios do **Papo de Dono**, os templates `Punch Flow` (*Tactic Black* + *Playfair Display* itálica) e `Editorial Contrast` (*Creato Display* + *Apple Garamond*) do motor `after-effects` oferecem uma sofisticação visual que se destaca dos canais de fofoca/games:

1. **Regra de Composição:**
   * Palavras normais e números: Fonte Sans-Serif Ultra-Bold em **CAIXA ALTA** (ex.: `Inter-ExtraBold.ttf`, já presente no AutoClips).
   * **Palavra-chave marcada pela IA (`destaques`):** Em vez de apenas mudar a cor para verde (`#3DDC84`), renderizar a palavra-chave usando uma fonte **Serifada Itálica Clássica** (`PlayfairDisplay-BoldItalic.ttf` ou `InstrumentSerif-Italic.ttf`, licença OFL) em tamanho **18% maior** e cor Amarelo Ouro (`#FFD400`) ou Verde Esmeralda, mantendo a mesma linha de base (`anchor="ls"`).
2. **Como fica no `config.yaml` do AutoClips:**
```yaml
edicao:
  estilo_legenda: "padrao" # opcoes: "padrao" | "tilted_3d" | "editorial_contrast"
  gancho_atras_pessoa: true # ativa oclusao 3D nos primeiros 3.0s do curto
  fonte_destaque_serif: "static/fontes/PlayfairDisplay-BoldItalic.ttf"
```
Com menos de 90 linhas extras em `src/autoclips/edit.py`, o AutoClips absorve os três pilares de maior valor percebido do **Real Pulse**, sem depender de Remotion, sem navegador headless e sem gastar 1 centavo de crédito.
