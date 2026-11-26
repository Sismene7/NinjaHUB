# 06 — Real Fantasia: Gerador de Vídeos "What-If" e Canais Dark (`/real-fantasia`)

**Escopo do Documento:** Análise de lançamento, precificação e psicologia de vendas do módulo **Real Fantasia** (`https://app.realoficial.com.br/real-fantasia`, rota interna `GET/POST /api/v1/what-if`), dissecação técnica do catálogo de **73 Estilos Visuais + 18 Desafios** (incluindo os 22 estilos do `WHAT_IF_SHOWCASE` extraídos dos pacotes `0gt9q2algj2zk.js`, `0u660zim3q_gn.js` e `32ej_vyqkfsa_.js`), arquitetura do pipeline em 3 etapas com ElevenLabs, e guia completo de comparação e absorção de Direção de Arte no módulo `dark` do **AutoClips** (`uv run autoclips dark` / canal **Ruptura**).

---

## 1. Estratégia de Vendas, Posicionamento e Psicologia de Lançamento

O **Real Fantasia** (identificado internamente na API e no CDN pelo codinome `what-if`) recebe destaque máximo na interface do Real Oficial: selo `NOVO` no menu lateral **Criar** e aba principal dedicada no topo do `/dashboard` ao lado de *Xablau* e *Cortes*.

### 1.1. Por que o Formato "E se...?" (*What-If*) é uma Mina de Ouro para SaaS?

1. **Zero Dependência de Direito de Imagem:**
   * A maior dor de quem vive de cortes de terceiros é levar *strike* de direitos autorais, ter a monetização negada pelo YouTube por "Conteúdo Reutilizado" ou depender da agenda de podcasts famosos.
   * O Real Fantasia vende a promessa do **Canal Dark 100% Original em 1 Clique**: vídeos de curiosidades científicas, história alternativa e cenários hipotéticos (*"E se a Terra parasse de girar?"*, *"E se nevasse no Brasil inteiro?"*, *"E se a Amazônia virasse deserto?"*, *"A história de Ribeirão Preto"*).
2. **Eliminação da "Síndrome da Tela em Branco" com Chips de 1 Clique:**
   * Logo abaixo da caixa `TEMA OU ROTEIRO (0/1000)`, a interface oferece três botões clicáveis prontos:
     * `E se a Terra parasse de girar?`
     * `E se nevasse no Brasil inteiro?`
     * `E se a Amazônia virasse deserto?`
   * O usuário não precisa saber escrever prompt de imagem nem roteiro de retenção; ele clica em uma pergunta curiosa ou digita o nome da própria cidade.
3. **Ancoragem de Preço Agressiva + Reversão Total de Risco:**
   * Na interface de checkout do `/real-fantasia`, o preço é exibido com ancoragem dupla:
     > ~~`50`~~ **`25 créditos`** · `50% OFF no lançamento` · **`≈ R$ 1,00`**
     > `Sem marca d'água` · **`Se não sair, os créditos voltam`**
   * Converter "25 créditos" explicitamente para **`≈ R$ 1,00`** na tela desarma qualquer objeção financeira: por R$ 1,00 (menos que um café), o usuário recebe roteiro, narração neural, ~8 a 12 cenas ilustradas no mesmo traço artístico, animação de câmera e legendas sincronizadas sem marca d'água. E a garantia *"Se não sair, os créditos voltam"* (estorno transacional automático no Laravel caso o job de geração falhe) elimina o medo de perder saldo com bugs de IA.
4. **O Botão "Fazer com o meu Claude" (Efeito Lock-in via MCP):**
   * Ao lado do botão principal de geração, há um CTA secundário: **`Fazer com o meu Claude`**, que leva o usuário a conectar sua conta do Claude via protocolo MCP (`https://api.realoficial.com.br/mcp`). Isso permite que criadores de canais dark peçam ao Claude para pesquisar 10 temas históricos e disparar a fila de geração no Real Fantasia diretamente pela conversa.

---

## 2. Catálogo de 73 Estilos Visuais e 18 Desafios (`what-if/templates`)

O maior problema de gerar vídeos de IA para canais dark com prompts soltos é a **inconsistência estética**: a Cena 1 sai parecendo foto realista, a Cena 2 sai parecendo pintura a óleo e a Cena 3 sai parecendo anime.

O Real Fantasia resolve isso transformando a escolha estética em um **Catálogo de 73 Estilos Fechados** (+ **18 modos de Desafios**), onde cada estilo possui um vídeo de demonstração pré-renderizado no CDN (`https://cdn.realoficial.com.br/what-if/templates/{slug}-preview.mp4` e `{slug}-poster.jpg`).

### 2.1. Engenharia Reversa dos 22 Estilos do `WHAT_IF_SHOWCASE`

Nos pacotes JavaScript `0gt9q2algj2zk.js`, `0u660zim3q_gn.js` e `32ej_vyqkfsa_.js` (módulo `929823`), extraímos a lista oficial dos **22 estilos principais da vitrine (`WHAT_IF_SHOWCASE`)**:

```javascript
// Extraído de 0gt9q2algj2zk.js (módulo 929823)
let t = "https://cdn.realoficial.com.br/what-if/templates";
e.s([
  "WHAT_IF_SHOWCASE",
  0,
  [
    "toy-planet",        "arcade-8bit",      "quadrinho-noir",
    "atlas-aquarela",    "central-de-crise", "anime-entardecer",
    "xilogravura",       "planta-tecnica",   "cartaz-granulado",
    "desenho-anos-30",   "nanquim-dourado",  "fosforo-verde",
    "celula-violeta",    "mesa-pop",         "museu-de-papel",
    "prancha-botanica",  "silhueta-sepia",   "primarias",
    "grade-suica",       "chapado",          "noite-chapada",
    "escala-pessego"
  ],
  "whatIfPosterUrl", 0, e => `${t}/${e}-poster.jpg`,
  "whatIfPreviewUrl", 0, e => `${t}/${e}-preview.mp4`
]);
```

Abaixo está a dissecação completa de direção de arte de todos os **22 estilos do showcase** e como cada um funciona tecnicamente como um *Style Token* para geração de imagem/vídeo:

| # | Slug no CDN (`what-if/templates`) | Nome / Família Estética | Paleta, Textura, Iluminação e Caso de Uso Ideal |
| :---: | :--- | :--- | :--- |
| 1 | **`toy-planet`** | **Planeta de Brinquedo** *(Padrão da Tela)* | *Brinquedo 3D · globo de diorama · nuvens fofas*. Lente macro *tilt-shift*, plástico fosco/argila suave, iluminação global *octanerender*. Ideal para geografia e *"E se a Terra..."*. |
| 2 | **`arcade-8bit`** | **Arcade 8-Bit** | Pixel art retrô anos 80/90, paleta limitada de 16/32 cores, scanlines CRT sutis. Ideal para tecnologia, games e paradoxos lógicos. |
| 3 | **`quadrinho-noir`** | **Quadrinho Noir** | Alto contraste P&B (*Sin City* / *Frank Miller*), hachuras pesadas em nanquim, sombras dramáticas e 1 cor de acento (vermelho ou amarelo). Excelente para crimes, fraudes e colapsos! |
| 4 | **`atlas-aquarela`** | **Atlas em Aquarela** | Papel *cold-press* texturizado, manchas de aquarela translúcida com contornos de bico de pena cartográfico. Ideal para história de cidades e geopolítica. |
| 5 | **`central-de-crise`** | **Central de Crise** | Telas táticas de sala de guerra (*War Room*), mapas vetoriais escuros com linhas ciano/âmbar luminosas, estética *DEFCON / Bloomberg Terminal*. **Perfeito para negócios, crises econômicas e guerras.** |
| 6 | **`anime-entardecer`** | **Anime Entardecer** | Estética *Makoto Shinkai* (*Your Name*), céus dramáticos em púrpura/laranja dourado, reflexos de lente (*lens flare*) e traço cel-shaded detalhado. |
| 7 | **`xilogravura`** | **Xilogravura** | Entalhe em madeira tradicional / literatura de cordel / gravura clássica, sulcos marcados em preto sobre fundo marfim envelhecido. |
| 8 | **`planta-tecnica`** | **Planta Técnica (Blueprint)** | Fundo azul prussiano ou grafite técnico com linhas ortogonais brancas milimetradas, cotas de engenharia e cortes esquemáticos. **Excelente para explicar engenharia e aviação (ex.: Concorde).** |
| 9 | **`cartaz-granulado`** | **Cartaz Granulado** | Pôster construtivista/serigrafia dos anos 50/60, grão de filme pesado (*film grain*), meios-tons (*halftone dots*) e cores terrosas/retrô. |
| 10 | **`desenho-anos-30`** | **Desenho Anos 30** | Animação *Rubber Hose* clássica (*Cuphead* / *Fleischer Studios*), olhos estilo *pie-eyes*, efeito de película envelhecida com riscos verticais. |
| 11 | **`nanquim-dourado`** | **Nanquim Dourado** | Ilustração editorial escura traçada a nanquim com pinceladas e folhas de ouro metálico (*kintsugi* / luxo). **Excelente para histórias de impérios financeiros, bancos e bilionários.** |
| 12 | **`fosforo-verde`** | **Fósforo Verde** | Monitor monocromático CRT anos 70/80 (`#00FF66` sobre `#051008`), *bloom* de fósforo, estética *Fallout / Matrix / Hacker*. Ideal para ciberataques e falhas de software. |
| 13 | **`celula-violeta`** | **Célula Violeta** | Visualização microscópica/bioluminescente em tons de violeta, magenta e azul profundo. Ideal para biologia, pandemias, medicina e espaço. |
| 14 | **`mesa-pop`** | **Mesa Pop** | Colagem *Pop Art* vibrante sobre superfície plana (*flat-lay*), recortes de revista com borda branca, cores saturadas e sombras duras. |
| 15 | **`museu-de-papel`** | **Museu de Papel (Paper Cutout)** | Diorama de camadas de papel recortado (*paper craft*) com iluminação lateral realçando a sombra entre cada folha empilhada. |
| 16 | **`prancha-botanica`** | **Prancha Botânica** | Ilustração científica naturalista do século XIX (estilo *Ernst Haeckel* / enciclopédia), fundo pergaminho com anotações caligráficas. |
| 17 | **`silhueta-sepia`** | **Silhueta Sépia** | Teatro de sombras contra-luz em degradê sépia/âmbar quente, atmosfera melancólica e cinematográfica. |
| 18 | **`primarias`** | **Cores Primárias (Bauhaus)** | Composição modernista usando exclusivamente Vermelho, Azul, Amarelo, Preto e Branco em formas geométricas puras. |
| 19 | **`grade-suica`** | **Grade Suíça (Swiss International Style)** | Design tipográfico suíço (*Josef Müller-Brockmann*), grid modular visível, tipografia grotesca assimétrica e fotografia em P&B tratada. |
| 20 | **`chapado`** | **Chapado (Flat Vector)** | Ilustração vetorial contemporânea estilo *Kurzgesagt*, cores chapadas sem contorno, formas geométricas arredondadas. |
| 21 | **`noite-chapada`** | **Noite Chapada** | Variante noturna do estilo *flat vector* (fundo azul-marinho/roxo profundo com acentos neon). |
| 22 | **`escala-pessego`** | **Escala Pêssego** | Ilustração editorial monocromática/duotone suave em tons de pêssego, coral e terracota (*estilo The New Yorker / Notion*). |

---

## 3. Arquitetura do Pipeline em 3 Etapas (`/v1/what-if`)

O fluxo de produção do **Real Fantasia** é totalmente automatizado em um pipeline de 3 estágios que transforma uma string de até 1.000 caracteres em um MP4 `9:16` pronto para postar:

```mermaid
flowchart LR
    subgraph Step1["Etapa 1: Tema ou Roteiro (até 1.000 chars)"]
        Input["Input do Usuário:\n• Pergunta curta ('E se nevasse no Brasil?')\n• Ou roteiro fechado (~60s)"]
        ScriptLLM["LLM Roteirista + Storyboarder\n1. Expande pergunta em roteiro de ~130-150 palavras\n2. Quebra em 8 a 12 cenas de ~5s\n3. Injeta o Style Prompt do template escolhido"]
    end

    subgraph Step2["Etapa 2: Narração ElevenLabs + Alinhamento"]
        TTS["ElevenLabs TTS Multilíngue (PT / EN / ES)\n8 Vozes: Sarah, Adam, Liam, Lily,\nDaniel, Brian, Bella, Charlie"]
        Align["Timestamps Palavra por Palavra\n(Sincronização exata de cenas e legendas)"]
    end

    subgraph Step3["Etapa 3: Geração Visual + Composição 9:16"]
        ImgGen["Geração Paralela de Cenas Consistentes\n(GPT Image / Flux / Seedream com Style Guide)"]
        Anim["Animação de Quadros\n(Ken Burns 2.5D / Pan / Zoom / I2V leve)\n+ Legenda Temática do Estilo"]
        Refund{"Job Concluído?"}
        Success["Vídeo 9:16 Sem Marca d'Água\nSalvo em /renders (25 créditos)"]
        Rollback["Falha no Worker:\nEstorno Automático dos 25 Créditos"]
    end

    Input --> ScriptLLM --> TTS --> Align --> ImgGen --> Anim --> Refund
    Refund -->|"Sim"| Success
    Refund -->|"Erro"| Rollback
```

### 3.1. Catálogo de Vozes ElevenLabs Mapeado no `/real-fantasia`

Na seção `NARRAÇÃO` da página `/real-fantasia` (extraída do dump em `steps/106/output.txt`, linhas 42–70), o usuário escolhe entre **3 idiomas** (`Português`, `Inglês`, `Espanhol`) e **8 vozes pré-configuradas da ElevenLabs** (visíveis também na dependência `elevenlabs` dentro do chunk `31uxj78g4yb9t.js`):

| Inicial | Nome da Voz | Descrição na UI do Real Fantasia | Perfil Vocal e Uso Recomendado |
| :---: | :--- | :--- | :--- |
| **`S`** | **Sarah** | `suave · notícias` | Tom jornalístico limpo, cadência neutra de telejornal/curiosidades. |
| **`A`** | **Adam** | `grave · narração` | A clássica voz masculina profunda de documentários e trailers virais do TikTok. |
| **`L`** | **Liam** | `articulado · narração` | Dicção clara e jovem, excelente para explicações científicas e tecnologia. |
| **`L`** | **Lily** | `quente · narração` | Timbre feminino acolhedor, ideal para histórias humanas, biografias e cultura. |
| **`D`** | **Daniel** | `firme · apresentador` | Tom de autoridade, ritmo assertivo de apresentador de TV / negócios. |
| **`B`** | **Brian** | `grave · narrador` | Voz masculina encorpada para suspense, mistérios e cenários apocalípticos (*What-If*). |
| **`B`** | **Bella** | `suave · narração` | Tom calmo e envolvente para vídeos contemplativos ou históricos. |
| **`C`** | **Charlie** | `casual · conversa` | Ritmo coloquial e descontraído, menos "locutor" e mais conversa de podcast. |

---

## 4. Comparativo Profundo: Real Fantasia vs. Módulo `dark` do AutoClips (Canal **Ruptura**)

Você já construiu no **AutoClips** um motor completo de canais dark (`src/autoclips/dark/`, operado via `uv run autoclips dark "tema" --minutos 5` ou pela aba **Dark** em `http://localhost:8765/dark`), alimentando o canal **Ruptura** (`@OCanalARuptura` — focado em colapsos de empresas e grandes projetos).

Como o **Real Fantasia** se compara ao que o **AutoClips Dark** já faz hoje?

| Dimensão Técnica e Editorial | Real Fantasia (`/real-fantasia`) | AutoClips Módulo `dark` (`src/autoclips/dark/`) |
| :--- | :--- | :--- |
| **Formato e Duração Alvo** | **Curtos Verticais (`9:16`) de até ~60s** (máx. 1.000 caracteres de roteiro). Focado em Shorts/Reels/TikTok de consumo rápido. | **Documentários Horizontais (`16:9`) de 5 a 12+ minutos** (~725 a 1.700 palavras divididas em 3 a 7 capítulos). Monetização de RPM alto no YouTube longo! |
| **Profundidade de Roteiro** | Resumo superficial de 130 palavras sem checagem de fatos. | **Estrutura Fable (`roteiro.py`):** Contrato da premissa numa linha, encadeamento causal (`porque` / `então` / `só que`), frases-ponte entre capítulos e campo obrigatório `checar` com trava de verificação humana antes de produzir! |
| **Tipologia de Cenas** | Apenas imagens ilustradas por IA com movimento de câmera + legenda sobreposta. | **10 Modelos de Cenas Explicativas em `cenas.py`:** `abertura`, `capitulo`, `numero` (contador animado), `frase`, `lista`, `linha_tempo`, `grafico` (barras na mesma unidade), `comparacao` (A × B), `citacao`, `foto` (Wikimedia/Pexels real) e `manchete` (jornal com marca-texto). |
| **Veracidade Visual vs. Fantasia** | **100% Ilustração Sintética (IA):** Ótimo para cenários irreais (*"E se a Terra parasse?"*), mas ruim quando o público quer ver a foto real da fábrica da Kodak ou do avião Concorde. | **Fotos Históricas Reais (`dark/imagens.py`):** Busca fotos reais com licença livre no Wikimedia Commons / Pexels, valida o título e insere os créditos automaticamente na descrição. |
| **Narração (TTS) e Custo** | ElevenLabs na nuvem (custo embutido nos 25 créditos = R$ 1,00 por vídeo de 60s). | **100% Local e Gratuito:** **Chatterbox** (MIT) na RTX 5060 com voz de referência brasileira real (`data/modelos/vozes-ref/jeff.wav`, CC0) ou Kokoro no Mac. Custo R$ 0 para narrar 10 minutos! |
| **Design Sonoro (Sound Design)** | Apenas voz (ou áudio básico de modelo). | **Trilha Musical por Clima + SFX (`dark/som.py`):** 15 trilhas CC BY 4.0 separadas em 5 climas (`auge`, `investigacao`, `tensao`, `queda`, `resolucao`) niveladas por RMS + efeitos reais (`rachadura`, `impacto`, `papel`, `maquina`, `tique`) sincronizados com os elementos gráficos da tela. |

### Conclusão do Comparativo:
Para **documentários investigativos longos (16:9) sobre colapsos de empresas** (canal **Ruptura**), o seu pipeline em `src/autoclips/dark/` é **muito superior em retenção intelectual, credibilidade jornalística (fotos reais + gráficos de dados + checagem de fatos) e sonorização** do que o Real Fantasia.

Porém, o Real Fantasia tem **duas ideias brilhantes** que podemos absorver diretamente no AutoClips:
1. **Catálogo de Presets de Direção de Arte (`Estilo` em `cenas.py`):** Permitir que o módulo `dark` troque instantaneamente a atmosfera visual (ex.: `ruptura_padrao`, `central_de_crise`, `planta_tecnica`, `nanquim_dourado`, `fosforo_verde`) de acordo com o tema do episódio ou para criar novos canais dark em outros nichos.
2. **Modo `dark --curto` (Shorts de 60s em `9:16`):** Gerar automaticamente um **Short vertical de 55 segundos ("E se / Como quebrou")** derivado do episódio longo do **Ruptura** (ou avulso) para servir de funil de tráfego para o vídeo de 8 minutos!

---

## 5. Guia Completo de Implementação no AutoClips (`src/autoclips/dark/`)

Abaixo mostramos como expandir a dataclass `Estilo` em `src/autoclips/dark/cenas.py` e o `config.yaml` para absorver os melhores estilos visuais do **Real Fantasia** nos vídeos do **Ruptura** (e em futuros canais dark locais).

### 5.1. Absorvendo Presets de Direção de Arte em `src/autoclips/dark/cenas.py`

Hoje, `src/autoclips/dark/cenas.py` (linhas 20–40) define a dataclass `Estilo` com o tema escuro/amarelo/coral padrão do **Ruptura** e desenha uma grade animada em `fundo(est, t_global)`.

Podemos adicionar um dicionário `PRESETS_ESTILO` inspirado nos estilos mais fortes de negócios/engenharia/história do Real Fantasia (`central-de-crise`, `planta-tecnica`, `nanquim-dourado`, `fosforo-verde`, `cartaz-granulado`):

```python
# Adição em src/autoclips/dark/cenas.py
PRESETS_ESTILO: dict[str, dict] = {
    "ruptura": {
        "descricao": "Documentário investigativo escuro com destaque amarelo ouro e alerta coral",
        "fundo": (17, 17, 19),
        "fundo2": (28, 26, 30),
        "texto": (238, 236, 232),
        "apagado": (120, 118, 124),
        "destaque": (245, 183, 0),    # Amarelo Ruptura
        "alerta": (232, 84, 64),      # Coral Queda
        "textura_fundo": "grade",
        "prompt_ia_sufixo": (
            "dark documentary photography, high contrast cinematic lighting, "
            "subtle film grain, deep shadows, warm amber and crimson accents"
        ),
    },
    "central-de-crise": {
        "descricao": "Terminal tático de sala de crise / Bloomberg / Geopolítica",
        "fundo": (7, 13, 22),
        "fundo2": (14, 26, 43),
        "texto": (224, 242, 254),
        "apagado": (100, 135, 165),
        "destaque": (56, 189, 248),   # Ciano Tático
        "alerta": (251, 113, 133),    # Vermelho Radar
        "textura_fundo": "radar",
        "prompt_ia_sufixo": (
            "tactical war room display aesthetic, dark navy background, glowing cyan and amber "
            "telemetry vectors, high-tech command center atmosphere, sharp details"
        ),
    },
    "planta-tecnica": {
        "descricao": "Blueprint de engenharia / aviação / megaprojetos",
        "fundo": (12, 35, 64),
        "fundo2": (20, 54, 96),
        "texto": (240, 249, 255),
        "apagado": (125, 165, 205),
        "destaque": (250, 204, 21),   # Amarelo Paquímetro
        "alerta": (248, 113, 113),
        "textura_fundo": "blueprint",
        "prompt_ia_sufixo": (
            "architectural and mechanical engineering blueprint, Prussian blue background, "
            "precise white technical line art, isometric cross-section schematic, measurement annotations"
        ),
    },
    "nanquim-dourado": {
        "descricao": "Impérios financeiros, bancos, fraudes bilionárias e luxo",
        "fundo": (14, 12, 10),
        "fundo2": (28, 23, 18),
        "texto": (245, 240, 230),
        "apagado": (140, 128, 110),
        "destaque": (212, 175, 55),   # Ouro Metálico
        "alerta": (190, 45, 45),
        "textura_fundo": "papel_escuro",
        "prompt_ia_sufixo": (
            "black sumi ink editorial illustration accented with metallic gold leaf kintsugi, "
            "dramatic chiaroscuro, luxury financial magazine art direction"
        ),
    },
    "fosforo-verde": {
        "descricao": "Colapsos de software, bugs fatais, bolsas de valores anos 80/90 e hackers",
        "fundo": (4, 14, 7),
        "fundo2": (9, 28, 14),
        "texto": (209, 250, 229),
        "apagado": (74, 140, 98),
        "destaque": (34, 197, 94),    # Fósforo CRT Verde
        "alerta": (245, 158, 11),     # Âmbar Terminal
        "textura_fundo": "scanlines",
        "prompt_ia_sufixo": (
            "retro monochrome green phosphor CRT monitor aesthetic, subtle scanlines, "
            "glowing terminal vectors on deep black-green background, 1980s computing"
        ),
    },
}
```

### 5.2. Texturas Procedurais Leves no Pillow (`fundo` em `cenas.py`)

Para que cada preset mude não apenas as cores, mas a **atmosfera física da tela** (exatamente como nos vídeos de preview do Real Fantasia), basta estender a função `fundo(est: Estilo, t_global: float)` em `src/autoclips/dark/cenas.py`:

```python
def fundo_com_textura(est: Estilo, t_global: float, textura: str = "grade") -> Image.Image:
    """Desenha o fundo base e aplica a textura procedural do preset escolhido."""
    img = _fundo_base(est.fundo, est.fundo2).copy()
    d = ImageDraw.Draw(img)

    if textura == "blueprint":
        # Malha técnica dupla: subdivisões finas a cada 30px e linhas mestras a cada 150px
        cor_fina = misturar(est.fundo, est.texto, 0.04)
        cor_mestra = misturar(est.fundo, est.texto, 0.09)
        off = int((t_global * 4) % 150)
        for x in range(-150, L + 150, 30):
            eh_mestra = ((x - off) % 150) == 0
            d.line([(x + off, 0), (x + off, A)], fill=cor_mestra if eh_mestra else cor_fina, width=1)
        for y in range(-150, A + 150, 30):
            eh_mestra = (y % 150) == 0
            d.line([(0, y), (L, y)], fill=cor_mestra if eh_mestra else cor_fina, width=1)

    elif textura == "scanlines":
        # Linhas horizontais de monitor CRT + barra de varredura suave descendo
        cor_scan = misturar(est.fundo, (0, 0, 0), 0.35)
        for y in range(0, A, 4):
            d.line([(0, y), (L, y)], fill=cor_scan, width=1)
        y_barra = int((t_global * 90) % A)
        cor_barra = misturar(est.fundo, est.destaque, 0.05)
        d.rectangle([0, y_barra, L, min(A, y_barra + 24)], fill=cor_barra)

    else:
        # Grade padrão do Ruptura
        passo = 120
        off = (t_global * 6) % passo
        cor = misturar(est.fundo, est.texto, 0.035)
        for x in range(-passo, L + passo, passo):
            d.line([(x + off, 0), (x + off, A)], fill=cor, width=1)
        for y in range(-passo, A + passo, passo):
            d.line([(0, y + off * 0.5), (L, y + off * 0.5)], fill=cor, width=1)

    return img
```

### 5.3. Tratamento Estético Automático nas Fotos do Wikimedia (`src/autoclips/dark/imagens.py`)

Quando o canal **Ruptura** usa fotos históricas reais do Wikimedia Commons (`cenas` tipo `foto`, `manchete` e `abertura`), podemos aplicar um filtro **Duotone / Color Grading** automático em `dark/imagens.py` guiado pelo `Estilo` ativo:
* Se o vídeo usa o preset **`planta-tecnica`** (ex.: o colapso de um avião ou ponte), as fotos secundárias recebem um leve *tint* azul-ciano técnico com contraste acentuado nas bordas.
* Se o vídeo usa **`fosforo-verde`** (ex.: o bug da Knight Capital que perdeu US$ 440 milhões em 45 minutos por um erro de software), as fotos ganham tonalidade esverdeada de monitor e *halftone* sutil.
* Se usa **`ruptura`** ou **`nanquim-dourado`**, mantém-se a dessaturação parcial elegante com sombras profundas e realces quentes.

### 5.4. Criando o "Teaser Short 9:16" Automático a partir do Roteiro do Ruptura

Para capturar também o tráfego vertical que o **Real Fantasia** mira (sem ter que criar roteiros rasos do zero), o `dark/montar.py` pode exportar, ao final de cada vídeo longo de 5–8 minutos do **Ruptura**, um arquivo adicional `teaser_short_9x16.mp4` (50 a 58 segundos):
1. Junta automaticamente a **Cena 1 (`abertura`)** + as **3 cenas mais impactantes do Capítulo 1 e 2** (priorizando cenas do tipo `numero`, `grafico` e `manchete`).
2. Renderiza em `1080x1920` (`9:16`) reaproveitando os arquivos `voz/<código>.wav` já gerados pelo **Chatterbox**!
3. Substitui a última frase por um gancho direto apontando para o vídeo relacionado do YouTube (*"A história completa de como isso destruiu a empresa está no vídeo linkado aqui embaixo"*), unindo o alcance explosivo dos Shorts estilo *What-If* com o RPM alto dos documentários longos do **Ruptura**.
