# 20. Análise Completa do Frontend, Design System, UI/UX e Engenharia de Interface (Guia de Inspiração para o AutoClips)

**Arquivos CSS e JS dissecados:**
* `1sr8pld2xjx3j.css` (Sistema tipográfico e métricas anti-CLS)
* `3u0hrum-gn6rl.css` (Tailwind CSS v4 + `@property` + `shadcn/ui` + `sonner`)
* `1w4h3jadosr6n.css` (Design Tokens `.studio-app` + Container Queries)
* `1ouabdzttvi-y.css` (Arquitetura da `Shell v7`: Topbar Glassmorphism, Mega-Menu Vitrine e Bottom Nav Mobile)
* `0r4252nwm56eu.css` (Arquitetura da `Home v7`: Hero Cinematográfico, Cards Flutuantes, Omnibox e Portas)
* `1pzua0vkia0yk.css` e `0ju0_fhtx6lm-.css` (Padrão `Workbench Swap v4`: Estúdio de 2 Colunas, Scroll Inteligente, Micro-interações e Hover Video Cards)
* `3r2d-jvsg4e2s.css` (Engenharia do `StudioCanvas`: Editor Visual com Handles, Safe Area e Snap Guides)

---

## 1. Visão Geral da Arquitetura Frontend

O frontend do **Real Oficial** (`app.realoficial.com.br`) é uma aplicação **Next.js `16.2.12`** (App Router + **Turbopack**) que combina **4 camadas de estilização e componentes**:

```mermaid
flowchart TB
    subgraph Layer1["Camada 1: Fundação & Tokens (Tailwind v4 + CSS Variables)"]
        TW4["Tailwind CSS v4 (@layer theme, @property --tw-*)"]
        Tokens["Dual Token System:<br/>1) shadcn/ui (:root / .dark)<br/>2) Studio Tokens (--studio-bg, --studio-surface, --studio-accent)"]
        Fonts["7 Famílias de Fontes Locais (woff2/ttf) c/ Fallback Metrics Anti-CLS"]
    end

    subgraph Layer2["Camada 2: Primitivas Acessíveis (Radix UI + shadcn/ui)"]
        Radix["Radix Primitives (Dialog, DropdownMenu, Popover, Tabs, Select, Tooltip, ScrollArea)"]
        Slots["Arquitetura data-slot ('card', 'dialog-title', 'input', 'dropdown-menu-item')"]
        Sonner["Sistema de Toasts (Sonner) + Command Palette (⌘K)"]
    end

    subgraph Layer3["Camada 3: Arquitetura de Layouts Proprietários (v7 Design Language)"]
        ShellV7["Shell v7 (.shell-v7): Topbar Blur + Mega-Menu Vitrine 4x + Mobile Bottom Bar"]
        HomeV7["Home v7 (.home-v7): Hero Cinematográfico c/ Cards Flutuantes + Omnibox"]
        SwapV4["Studio Workbench (.swap-v4): Coluna Sticky 440px + Palco de Preview 1fr"]
    end

    subgraph Layer4["Camada 4: Motores Visuais Interativos"]
        StudioCanvas["StudioCanvas (.StudioCanvas-module): Drag, Resize, Rotate, Snap Guides"]
        Remotion["@remotion/player + WebCodecs + Three.js + React Flow (.react-flow)"]
    end

    Layer1 --> Layer2 --> Layer3 --> Layer4
```

### 1.1. O Que Torna a Interface Deles "Com Cara de Produto Bilionário"?
Diferente de dashboards administrativos comuns (que parecem tabelas de ERP), o Real Oficial usa 5 princípios de design de *Creator Tools* modernas (inspirados em **RunwayML, CapCut Web, Linear, Vercel e Raycast**):
1. **Viewport App-Like (`100svh` sem bounce)**: O `<html>` e `<body>` usam `overflow: hidden; height: 100svh; overscroll-behavior: none;` com áreas de rolagem independentes e barras de rolagem finas customizadas (`scrollbar-width: thin`).
2. **Profundidade por Camadas Translúcidas (`color-mix` + `backdrop-filter`)**: Em vez de bordas sólidas pesadas, quase todos os painéis usam `color-mix(in srgb, var(--studio-surface) 82%, transparent)` com `backdrop-filter: blur(16px..22px)` e sombras difusas negativas (`0 30px 80px -30px #0000008c`).
3. **Uso Massivo de `@container` (CSS Container Queries)**: Em vez de depender apenas de `@media (max-width: ...)` da tela inteira, os componentes (`.studio-header`, `.studio-page`, `.studio-tool-page`) declaram `container: nome / inline-size` e se adaptam ao espaço real disponível no painel!
4. **Vídeo Vivo em Vez de Ícones Estáticos**: Nos seletores de estilo, trends e modelos, os cards são pôsteres verticais `9:16` (`aspect-ratio: 9/16`) que tocam o vídeo `<video autoPlay muted loop playsInline>` instantaneamente quando o usuário passa o mouse (`onMouseEnter`).
5. **Prevenção de FOUC (Flash of Unstyled Content)**: Um script inline síncrono (`theme-lang-init.js`) roda no `<head>` antes da hidratação do React para aplicar o tema (`dark`/`light`), a cor da barra do navegador (`#09090b`) e o idioma (`pt-BR`/`en`/`es` conforme o domínio `realoficial.com.br`, `viral.day` ou `clipero.es`).

---

## 2. Sistema de Cores, Temas e Tokens CSS (`1w4h3jadosr6n.css` e `0r4252nwm56eu.css`)

O frontend mantém uma paleta escura levemente **violeta-azulada profunda** (`#13131b` em vez de cinza puro `#000000`), o que dá a sensação de "sala de edição de cinema / estúdio criativo".

### 2.1. Tabela Completa dos Tokens `--studio-*` (Claro vs. Escuro)

| Token CSS | Modo Claro (`.studio-app`) | Modo Escuro (`.dark .studio-app`) | Papel Visual na Interface |
| :--- | :---: | :---: | :--- |
| **`--studio-bg`** | `#f9f9fc` | **`#13131b`** | Fundo principal da página (tom noturno de estúdio) |
| **`--studio-surface`** | `#ffffff` | **`#1b1b26`** | Superfície de cartões, painéis de formulário, cabeçalho e modais |
| **`--studio-raised`** | `#f0eff5` | **`#272734`** | Elementos elevados, rodapés de painel, abas inativas, hover de itens |
| **`--studio-text`** | `#24232c` | **`#f1eef7`** | Texto principal (branco levemente aquecido/lavanda para não cansar a vista) |
| **`--studio-muted`** | `#6d6978` | **`#aaa5b7`** | Textos secundários, descrições, placeholders e ícones inativos |
| **`--studio-line`** | `#e6e4ed` | **`#343240`** | Bordas sutis de `1px` entre painéis e inputs |
| **`--studio-accent`** | `#6430ce` | **`#c5a2ff`** | Cor de destaque primária (lilás luminoso no dark, roxo forte no light) |
| **`--studio-soft`** | `#eee7fc` | **`#352749`** | Fundo suave de pílulas selecionadas, badges e anéis de foco (`box-shadow: 0 0 0 3px`) |

### 2.2. Os Gradientes de Assinatura (`Home v7` & `Shell v7`)
Para botões de ação principal (CTA), selos `"NOVO"` e títulos heroicos, eles não usam cor chapada — usam um **gradiente de 3 paradas (Roxo → Rosa Choque → Laranja Dourado)** combinado com brilho interno (`inset 0 1px #ffffff40`) e sombra colorida projetada:

```css
/* Gradiente de botões CTA, portas ativas e badges "NOVO" */
--v7-grad: linear-gradient(100deg, #8e51ff 0%, #ff3d9a 55%, #ffb36b 100%);
--v7-glow: 0 10px 30px -10px #ff3d9a73;

/* Botão CTA Principal (.home-v7-cta) */
.home-v7-cta {
  background: var(--h7-grad);
  color: #fff;
  border-radius: 999px;
  height: 44px;
  padding: 0 18px;
  font-size: 13.5px;
  font-weight: 700;
  box-shadow: 0 10px 30px -10px #ff3d9a8c, inset 0 1px #ffffff40;
  transition: transform .15s, filter .15s;
}
.home-v7-cta:hover {
  filter: brightness(1.07);
  transform: translateY(-1px);
}

/* Texto com Gradiente e Glow no Modo Escuro (.home-v7-grad) */
.home-v7-grad {
  background: linear-gradient(95deg, #c59bff 0%, #ff6fb1 48%, #ffc777 100%);
  color: transparent;
  -webkit-background-clip: text;
  background-clip: text;
  filter: drop-shadow(0 0 22px #ff6fb147) drop-shadow(0 2px 2px #00000026);
}
```

### 2.3. Tokens Derivados Dinamicamente com `color-mix()`
Em vez de criar 50 variáveis manualmente para estados de vidro, bordas e chips, eles calculam tudo dinamicamente no CSS moderno usando `color-mix(in srgb, ...)`:
```css
--h7-glass:   color-mix(in srgb, var(--studio-surface) 82%, transparent);
--h7-line:    color-mix(in srgb, var(--studio-text) 12%, transparent);
--h7-chip:    color-mix(in srgb, var(--studio-text) 7%, transparent);
--h7-chip-on: color-mix(in srgb, var(--studio-text) 14%, transparent);
```

---

## 3. Tipografia e Engenharia Anti-CLS (`1sr8pld2xjx3j.css` e `0r4252nwm56eu.css`)

A hierarquia tipográfica mistura uma fonte Display com personalidade forte para títulos e fontes geométricas ultra-legíveis para controles:

1. **Fonte Display Heroica (`Studio Home Display` = `TikTokSans-Bold.ttf`)**:
   * Usada nos grandes títulos do Dashboard (`"O que vamos criar hoje, Papo?"`), títulos de seções e modais de upgrade.
   * Configuração: `font-weight: 700; letter-spacing: -0.035em; line-height: 0.98;` com tamanho fluido `font-size: clamp(42px, 6.2vw, 84px)`.
2. **Fonte de Interface do Estúdio (`Instrument Sans` + `Inter` + `Geist`)**:
   * `Instrument Sans` (`--studio-font`) dá um toque técnico moderno aos botões, labels e abas do estúdio.
   * Títulos internos de ferramentas (`.studio-page-title-row h1`) usam **unidades de Container Query (`cqi`)**: `font-size: clamp(24px, 2.5cqi, 34px); letter-spacing: -0.045em; font-weight: 650`.
3. **Números Tabulares (`tabular-nums`) em Toda a Aplicação**:
   * Todos os contadores de créditos, cronômetros, preços e porcentagens usam `font-variant-numeric: tabular-nums` para que os dígitos nunca "pulem" horizontalmente quando um valor atualiza em tempo real.
4. **Fontes de Fallback Calibradas (Zero Layout Shift)**:
   * Para evitar que a tela pisque enquanto os arquivos `.woff2` carregam, eles geraram `@font-face` de fallback ajustando matematicamente a métrica da fonte `Arial` local:
     ```css
     @font-face {
       font-family: Instrument Sans Fallback;
       src: local(Arial);
       ascent-override: 94.42%;
       descent-override: 24.33%;
       line-gap-override: 0.0%;
       size-adjust: 102.74%;
     }
     ```

---

## 4. Anatomia dos 4 Grandes Padrões de Layout da Plataforma

### 4.1. Padrão 1: A `Shell v7` (Navegação Superior + Mega-Menu Vitrine + Barra Inferior Mobile)
Extraído de `1ouabdzttvi-y.css`:
* **Desktop (`.shell-v7-top`)**:
  * Altura de `64px`, fundo translúcido `--v7-bar` com `backdrop-filter: blur(16px)` e borda inferior de `1px`.
  * **Esquerda**: Logo (`26x26px`) + links em pílula de `30px` de altura (`Início`, botão `Criar` com badge `2 NOVOS`, `Biblioteca`, `Agendamento`, `Ganhar`).
  * **Mega-Menu Vitrine (`.shell-v7-vitrine`)**: Quando o usuário clica em **`Criar`**, não abre uma listinha vertical sem graça — abre um **painel de `760px` de largura com uma grade de 4 colunas (`grid-template-columns: repeat(4, minmax(0, 1fr))`)**, onde cada ferramenta tem uma capa visual `aspect-ratio: 16/10` (`.shell-v7-vitrine-cover`), selo `NOVO` no canto superior esquerdo, título em negrito e descrição curta em 2 linhas!
  * **Direita**: Botão de busca global em formato pílula (`.shell-v7-search`, `width: 220px`, `border-radius: 999px`) com atalho `<kbd>⌘ K</kbd>`, pílula de recursos/créditos (`.studio-header-resources`), botão de upgrade e avatar com bolinha verde de status online (`.shell-v7-avatar-dot`, `background: #22c55e`).
* **Responsividade Progressiva (2 Breakpoints + Container Queries)**:
  * Em `< 1100px`: A barra de busca de `220px` encolhe automaticamente para um botão redondo de `38x38px` só com a lupa (escondendo o texto `"Buscar"` e o `<kbd>⌘ K</kbd>`), e os rótulos secundários de créditos somem.
  * Em `< 767px` (Celular): A barra desktop some e entra uma barra compacta de `54px` no topo + uma **Barra de Navegação Inferior Fixa de 5 Colunas (`.shell-v7-bottom`)** com `backdrop-filter: blur(18px)` e `padding-bottom: calc(6px + env(safe-area-inset-bottom, 0px))` (exatamente como aplicativos nativos iOS/Android).

### 4.2. Padrão 2: O Hero Cinematográfico e a "Omnibox" (`.home-v7` no `/dashboard`)
Extraído de `0r4252nwm56eu.css`:
* **Fundo Cinematográfico em 3 Camadas**:
  1. **`.home-v7-sky` + `.home-v7-fl`**: Cartões de vídeo/imagem posicionados ao redor da tela com `border-radius: 18px`, `opacity: 0.85` e uma animação perpétua suave de flutuação de 14 segundos (`@keyframes home-v7-drift { 0% { transform: translateY(0) rotate(var(--r, 0deg)) } to { transform: translateY(-26px) rotate(var(--r, 0deg)) } }`).
  2. **`.home-v7-fog`**: Uma máscara radial (`radial-gradient(46% 42% at 50% 56%, ...)`) que "apaga" os vídeos flutuantes no centro da tela para garantir 100% de leitura no título e na caixa de criação!
  3. **`.home-v7-glow`**: Uma elipse de `900x500px` com `filter: blur(30px)` e gradiente roxo/rosa atrás da caixa principal.
* **Seletor de Portas em Pílula (`.home-v7-doors`)**:
  * Acima da caixa de texto, um controle segmentado arredondado (`border-radius: 999px; backdrop-filter: blur(12px)`) permite alternar entre **`Xablau`**, **`Fantasia NOVO`** e **`Cortes`**. O botão ativo recebe o gradiente `--h7-grad` e sombra rosa luminosa.
* **A Caixa Unificada de Criação — "Omnibox" (`.home-v7-box`)**:
  * Container de vidro (`border-radius: 28px; backdrop-filter: blur(22px); box-shadow: 0 30px 80px -30px #0000008c`).
  * No topo (`.home-v7-in`): botão quadrado de `+` (`44x44px`, `.home-v7-plus`) para anexar arquivo + `<input>` transparente de `48px` de altura com `font-size: 17px`.
  * No meio (`.home-v7-alts`): chips clicáveis de sugestões rápidas (`.home-v7-altchip`, ex.: *"E se a Terra parasse de girar?"* ou *"Enviar um vídeo"*).
  * No rodapé interno (`.home-v7-foot`): texto tranquilizador à esquerda (*"Nada é gerado sem você confirmar"*) e botão CTA com gradiente à direita.
* **Grade de Ferramentas Secundárias (`.home-v7-tools`)**:
  * Logo abaixo da Omnibox, um divisor horizontal com linhas laterais (`"TAMBÉM NO ESTÚDIO"`) e 4 cartões horizontais compactos (`grid-template-columns: repeat(4, minmax(0, 1fr))`) com ícone colorido de `32x32px` e efeito `transform: translateY(-2px)` no hover.

### 4.3. Padrão 3: O "Studio Workbench" de 2 Colunas (`.swap-v4` em `/real-fantasia`, `/ai-studio/*`, `/ai-videos`)
Extraído de `1pzua0vkia0yk.css` e `0ju0_fhtx6lm-.css`:

```mermaid
flowchart LR
    subgraph LeftCol["Coluna Esquerda: Painel Compositor Sticky (440px)"]
        Sec1["1. Seletor Visual de Estilo / Modelo<br/>(Miniaturas 9:16 + Botão 'Trocar')"]
        Sec2["2. Input de Tema / Roteiro / Upload<br/>(Textarea + Chips de Ideias)"]
        Sec3["3. Opções de Voz / Idioma / Resolução<br/>(Segmented Control + Grid 2x de Vozes)"]
        ScrollHint["Botão Flutuante '⌄ Mais opções abaixo'<br/>(Aparece via ResizeObserver se houver scroll)"]
        Footer["Rodapé Fixo (.studio-compose-footer):<br/>Preço Grande (25 créditos) + Botão Gerar + Botão Claude"]
    end

    subgraph RightCol["Coluna Direita: Palco & Resultados (minmax(0, 1fr))"]
        StageCard["Palco Principal (.rf-stagecard):<br/>Vídeo 9:16 em Loop (360px) + Resumo Passo a Passo (1, 2, 3)"]
        RecentStrip["Faixa Horizontal de Projetos Recentes (.rf-strip):<br/>Cards 9:16 c/ Barra de Progresso ou Link p/ Editor"]
    end

    LeftCol --- RightCol
```

* **Detalhes de Engenharia de UX no Workbench**:
  1. **Coluna Esquerda `440px` Sticky com Scroll Interno e Rodapé Travado**:
     * `.swap-v4` define `grid-template-columns: 440px minmax(0, 1fr); gap: 24px`.
     * O formulário `.swap-v4-form` tem `position: sticky; top: 16px; max-height: calc(100dvh - 32px)`. O miolo (`.swap-v4-scroll`) rola por dentro, enquanto o rodapé com o preço e o botão **"Gerar"** (`.studio-compose-footer`) fica **sempre visível na base do painel**!
  2. **Detector Inteligente de "Mais Opções Abaixo" (`.swap-v4-more`)**:
     * No React (`2ihegez8tmckz.js`), um `ResizeObserver` + `MutationObserver` + listener de `scroll` mede se `el.scrollHeight - el.scrollTop - el.clientHeight > 12`.
     * Enquanto houver conteúdo escondido para baixo no formulário, aparece um degradê inferior com uma pílula flutuante animada (`@keyframes swap-v4-more-bob`) escrita **"⌄ Mais opções abaixo"**. Ao clicar nela, faz `scrollBy({ top: clientHeight * 0.7, behavior: "smooth" })`!
  3. **Animações de Feedback de Validação (`swap-v4-seg--pending` e `swap-v4-seg--nudge`)**:
     * Quando o usuário esquece de preencher um controle obrigatório, o grupo não mostra apenas um texto vermelho estático: ele aplica uma pulsação âmbar (`@keyframes swap-v4-seg-pulse`) e um chacoalhão horizontal de 3 ciclos (`@keyframes swap-v4-seg-nudge: translate(-5px) <-> translate(5px)`).
  4. **Avatares e Fundos com Cores Determinísticas por Hash (`ea(id)` e `er(id)`)**:
     * Para que nenhum card sem imagem ou botão de voz (`Sarah`, `Adam`, `Liam`...) fique cinza sem graça, eles usam uma função hash de 1 linha no JS que converte qualquer string (ID do estilo ou nome da voz) em um ângulo HSL único (`0..360`):
       ```javascript
       const hashHue = str => [...str].reduce((acc, ch) => (31 * acc + ch.charCodeAt(0)) % 360, 7);
       const bgGradient = str => {
         const h = hashHue(str);
         return `linear-gradient(160deg, hsl(${h} 55% 22%), hsl(${(h + 50) % 360} 70% 48%))`;
       };
       ```
     * Para os avatares redondos das vozes (`.rf-av`), passam `--h: ${hashHue(voice.id)}` como variável CSS inline e o CSS desenha:
       `background: linear-gradient(135deg, hsl(var(--h) 70% 58%), hsl(calc(var(--h) + 40) 70% 40%))`.
  5. **Responsividade Mobile do Workbench (`.swap-v4-mtabs`)**:
     * Quando a largura do container cai abaixo de `1040px` (`@container studio-tools (max-width: 1040px)`), o layout de 2 colunas vira 1 coluna só e aparece no topo uma chave seletora de 2 abas (`.swap-v4-mtabs`): **`✨ Criar`** vs. **`🎬 Seus vídeos (N)`**, alternando entre o formulário e os resultados sem precisar rolar quilômetros de tela no celular!

### 4.4. Padrão 4: O Canvas Interativo de Edição (`.StudioCanvas-module` em `3r2d-jvsg4e2s.css`)
Usado no editor de cortes, templates e carrosséis:
* **Caixa de Seleção Vetorial (`.StudioCanvas-module__selection`)**: Borda sólida `#c3afff` de `1px` (ou tracejada `#93869e` quando `data-locked`) com **6 alças de redimensionamento** (`nw`, `ne`, `se`, `sw` quadradas de `7x7px` e `e`, `w` retangulares de `5x13px` com área de toque invisível expandida para `24x24px` no desktop e `30x30px` no mobile!).
* **Alça de Rotação (`.StudioCanvas-module__rotate`)**: Posicionada a `28px` abaixo da base do elemento selecionado, ligada por uma haste vertical de `1px` (`:before`), exibindo ao lado uma etiqueta flutuante (`.StudioCanvas-module__rotationLabel`) com o ângulo exato em graus.
* **Safe Area e Guias Magnéticas (`.StudioCanvas-module__safeArea` e `guideVertical`/`guideHorizontal`)**:
  * Uma margem interna de `inset: 6%` tracejada em lilás (`#cfb1ff66`) mostra a área segura do TikTok/Reels/Shorts.
  * Guias centrais (`left: 50%` e `top: 50%`) ficam tracejadas e mudam para linha sólida brilhante (`#dca8ff`) quando o elemento encaixa no centro (`[data-snapped]`).

---

## 5. Comparativo Direto: Frontend Real Oficial vs. Frontend AutoClips Atual (`src/autoclips/static/app.css`)

Inspecionamos também o seu código atual em [`src/autoclips/templates/base.html`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/templates/base.html) e [`src/autoclips/static/app.css`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/static/app.css).

### 5.1. O Que o Seu AutoClips Já Faz Muito Bem!
1. **Arquitetura Leve e Rápida (Jinja2 + HTMX + CSS Nativo Moderno)**:
   * O seu `app.css` já usa `color-mix(in srgb, ...)`, `font-variant-numeric: tabular-nums`, variáveis CSS limpas (`--bg`, `--card`, `--brand: #ffd400`, `--side: #111113`), script anti-FOUC no `<head>` (`autoclips.tema`) e barra lateral fixa com indicador pulsante de rodada ao vivo (`.pulso` com `@keyframes pulso`).
2. **Zero Complexidade Desnecessária de Build**:
   * Enquanto o Real Oficial precisa baixar ~2,5 MB de JavaScript (Next.js + Turbopack + Radix) só para abrir o Dashboard, o seu AutoClips carrega instantaneamente em `localhost:8765` com apenas `app.css` (54 KB) + `htmx.min.js` (50 KB) + `app.js` (19 KB).

### 5.2. O Que Podemos Trazer do Frontend do Real Oficial para Turbinar o AutoClips

Abaixo estão **6 padrões visuais e de UX** do Real Oficial traduzidos diretamente para a identidade **Preto e Amarelo (`#ffd400`)** do **AutoClips**:

#### Inspiração 1: O Padrão "Studio Workbench" (`.swap-v4`) na Aba `Dark → Novo Vídeo` e `Cortar → Compilado`
Hoje, as telas de criação do AutoClips empilham os blocos verticalmente (`grid-template-columns: minmax(0, 1fr)`). Adotar o layout **Workbench de 2 Colunas** (coluna esquerda `420px` sticky com formulário rolável e rodapé fixo de ação + coluna direita `1fr` com palco de prévia 9:16/16:9 e histórico) deixa a aba **Dark** e **Cortar** com ergonomia de estúdio profissional:

```css
/* Inspiração Workbench (.swap-v4) adaptada para o app.css do AutoClips */
.workbench {
  display: grid;
  grid-template-columns: 420px minmax(0, 1fr);
  gap: 24px;
  align-items: start;
}
.workbench-form {
  position: sticky;
  top: 20px;
  max-height: calc(100dvh - 40px);
  display: flex;
  flex-direction: column;
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 20px;
  overflow: hidden;
  box-shadow: var(--sombra);
}
.workbench-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  scrollbar-width: thin;
}
.workbench-footer {
  background: var(--card2);
  border-top: 1px solid var(--line);
  padding: 16px 20px;
}
@media (max-width: 980px) {
  .workbench { grid-template-columns: minmax(0, 1fr); }
  .workbench-form { position: static; max-height: none; }
}
```

#### Inspiração 2: A "Omnibox" de Comando Rápido no Topo da Aba `Cortar` (`.home-v7-box`)
Em vez de um formulário comum para colar link de episódio, criar uma **Omnibox estilo Home v7** com bordas arredondadas (`24px`), brilho sutil amarelo no `:focus-within`, pílulas de filtro rápido (nichos `negocios`, `historias`, ou atalho para `Compilado`) e detecção automática de metadados assim que você cola o link do YouTube:

```css
/* Omnibox de Criação Rápida estilo Real Oficial (.home-v7-box) nas cores do AutoClips */
.omnibox {
  background: color-mix(in srgb, var(--card) 88%, transparent);
  backdrop-filter: blur(20px);
  border: 1px solid var(--line);
  border-radius: 24px;
  padding: 10px 12px;
  box-shadow: 0 24px 60px -28px rgba(0, 0, 0, 0.45);
  transition: border-color .15s, box-shadow .15s;
}
.omnibox:focus-within {
  border-color: var(--brand);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--brand) 22%, transparent),
              0 24px 60px -28px rgba(0, 0, 0, 0.55);
}
```

#### Inspiração 3: Cards 9:16 com Auto-Preview de Vídeo no Hover e Gradiente por Hash HSL (`.rf-st`)
Na aba **Revisar** e **Postar**, ou para escolher estilos visuais no módulo **Dark**, usar cards verticais `aspect-ratio: 9/16` onde a legenda/título fica sobre um degradê escuro na base (`linear-gradient(transparent, rgba(0,0,0,0.88))`) e o vídeo toca silenciosamente ao passar o mouse, mais avatares/capas coloridos por hash HSL quando ainda não há imagem gerada.

#### Inspiração 4: Botão de Ação com Brilho Interno (`inset 0 1px`) e Gradiente Sutil
No Real Oficial, os botões principais têm um acabamento tátil porque combinam `box-shadow` externo colorido + `inset 0 1px rgba(255,255,255,0.35)` (luz batendo na borda superior da pílula). No botão `.btn.pri` amarelo do AutoClips:
```css
.btn.pri {
  background: linear-gradient(180deg, #ffe033 0%, #ffd400 100%);
  color: #141414;
  font-weight: 750;
  box-shadow: 0 8px 24px -10px rgba(255, 212, 0, 0.55),
              inset 0 1px 0 rgba(255, 255, 255, 0.45);
}
```

#### Inspiração 5: Feedback Tátil de Validação (`nudge` + `pulse`)
Adicionar as duas animações de `swap-v4-seg--nudge` e `swap-v4-seg--pulse` no `app.css` do AutoClips para destacar campos obrigatórios ou cortes recém-finalizados na fila de revisão.

#### Inspiração 6: Paleta de Comandos Rápida (`⌘K` / `Ctrl+K`)
Adicionar um modal leve acionado por `Ctrl+K` / `⌘K` no `app.js` do AutoClips que permite buscar instantaneamente qualquer corte pelo título/transcrição, pular para qualquer episódio ou disparar ações rápidas (`Rodar descoberta`, `Limpar disco`, `Novo vídeo Dark`).
