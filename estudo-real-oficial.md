# Relatório Completo: Plataforma Real Oficial (`app.realoficial.com.br`)

**Data da análise:** 16/11/2026  
**Conta utilizada no acesso:** `Papo de Dono` (`canalpapodedono@gmail.com` · ID `01m7jv8x87wpr20kbrffn9nfqm`)  
**Escopo:** Mapeamento completo de todas as funcionalidades (visíveis e rotas internas), modelo de negócios/créditos, arquitetura de engenharia reversa (APIs, pacotes JS, modelos de IA e infraestrutura) e guia prático de implementação técnica (incluindo comparativo e oportunidades diretas para o **AutoClips**).

---

## 1. Visão Geral do Produto e Modelo de Negócios

O **Real Oficial** evoluiu de uma ferramenta de cortes automáticos de vídeos longos (similar a OpusClip, Klap e Vizard) para um **"Estúdio de Cinema com IA" tudo-em-um** voltado a criadores de conteúdo curto (Shorts, Reels, TikTok), canais dark e "clipadores" que monetizam por campeonatos de cortes.

### 1.1. Estrutura de Navegação Principal
A interface web (`https://app.realoficial.com.br`) é dividida em 5 áreas principais no topo e um hub central no Dashboard (`/dashboard`):
1. **Início (`/dashboard`)**: Caixa de criação rápida com 3 abas principais (**Xablau**, **Fantasia [NOVO]** e **Cortes**) + atalhos para **Vídeos com IA** (`/ai-videos`), **Imagens com IA** (`/ai-images`), **Voz** (`/voice`) e **Projetos** (`/projects`), seguidos pelos projetos recentes e vitrine de **Trends do Xablau** (`/ai-studio/trends`).
2. **Criar (Menu Rápido)**: Acesso direto às ferramentas de geração (Cortes, Real Fantasia, Real Xablau, Xablau Lite, Vídeos com IA, Imagens com IA, Seu Personagem, Avatares, Voz, Carrossel, Reframe).
3. **Biblioteca (`/renders`)**: Hub unificado de ativos exportados e enviados, filtrável por `Tudo`, `Cortes`, `Xablaus`, `Fantasia`, `Vídeos gerados`, `Imagens`, `Projetos` e `Arquivos`.
4. **Agendamento (`/schedule`)**: Calendário de publicações multi-rede, **Launchers** (filas de postagem automática) e gerenciamento de **Redes Sociais** (`/redes-sociais`).
5. **Ganhar (`/ganhar` e `/campeonatos`)**: Marketplace de campeonatos de cortes (pagos por CPM/views ou ranking), missões (`quests`), check-in diário e carteira/saques via PIX.

### 1.2. Economia de Créditos, Planos e Limites (`/billing`)
A plataforma opera com uma moeda interna unificada (**Créditos**), onde o valor base de recarga avulsa é **R$ 0,04 por crédito** (US$ 0,008).

| Plano / Tier | Preço Mensal (BRL / USD) | Créditos/mês | Contas Sociais | Lives Simultâneas | Gerações de Vídeo IA em Paralelo | Cota Inclusa no Plano (Bônus Mensal) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Grátis (Free Trial)** | R$ 0 | 0 (até 3 cortes c/ marca d'água) | 0 | 0 | Fila compartilhada | Projetos expiram em **3 dias**; sem upload de arquivo local |
| **Lite** | R$ 59,90 ($9.99) | **1.800** | 1 | 1 | 1 | 50 imagens, 50 vídeos, 20 min voz, 20 min dublagem |
| **Creator** *(Mais Popular)* | R$ 99,90 ($17.99) | **3.000** | 3 | 2 | 2 | 100 imagens, 100 vídeos, 40 min voz, 40 min dublagem |
| **Viral** | R$ 149,90 ($29.99) | **5.400** | 6 | 3 | 3 | 200 imagens, 200 vídeos, 60 min voz, 60 min dublagem |
| **Business** | R$ 2.000,00 | **30.000** | 100 | 3 | 4 | 1.000 imagens, 1.000 vídeos, 300 min voz, 300 min dublagem |

* **Pacotes Avulsos (`/billing?tab=packages`)**: De **300 créditos (R$ 12,00 no PIX)** até **25.000 créditos**. Créditos avulsos servem apenas para processar vídeos de cortes e gerar imagens (1 vídeo IA por vez) e removem marca d'água apenas de cortes reexportados após a compra.
* **Retenção de Armazenamento**: Sem plano ativo, projetos expiram e são apagados em **3 dias**; com plano ativo, ficam armazenados por **30 dias** (`PAID_CONTENT_STORAGE_DAYS = 30`).
* **Tabela de Consumo de Créditos**:
  * **Cortes de vídeos longos**: **1 crédito por minuto** do vídeo original enviado (60 créditos = 1 hora de vídeo bruto).
  * **Monitoramento de Lives**: **1 crédito por corte gerado** ao vivo.
  * **Real Fantasia (What-If)**: **25 créditos** por vídeo completo (50% OFF no lançamento; preço cheio: 50 créditos ≈ R$ 2,00).
  * **Vídeos com IA**: **3 a 98 créditos por segundo gerado**, dependendo do modelo, resolução e áudio.
  * **Real Xablau**: **17 créditos/s** (no modelo completo) ou **8 créditos/s** (no Xablau Lite fora do pool grátis de 20.000s).
  * **Imagens com IA**: **3 a 32 créditos por imagem** (modo *Econômico até 24h* dá 40% de desconto nos modelos GPT Image: 3 créditos em vez de 5).
  * **Avatares IA**: **5 créditos** para gerar retrato + ficha de personagem (*character sheet*).
  * **Clonagem de Voz e Dublagem**: **24 créditos/min** (TTS com voz clonada, ~900 caracteres/min) e **40 créditos/min** (dublagem ou voiceover).
  * **Vaga Extra de Rede Social**: **225 créditos por 30 dias** (50% OFF sobre 450 créditos).

---

## 2. Catálogo Completo de Funcionalidades e Como Funcionam

### 2.1. Cortes Automáticos de Vídeos Longos (`/create-project`, `/projects`)
É o motor clássico de *clipping* da plataforma, acionado via `POST /v1/createShorts`.

* **Fontes de Entrada**:
  * Links do **YouTube, Twitch, Kick, Instagram ou Google Drive** (consulta prévia de metadados em `/v1/videoMetadata`).
  * **Upload direto de arquivos locais** (MP4, MOV, WEBM, MKV, AVI até 10 GB via `/v1/project-video-uploads`, liberado apenas para assinantes ou contas com saldo de créditos; duração mínima de 5 minutos).
* **Parâmetros de Configuração do Projeto**:
  * **Intervalo de tempo (`timeRange` / `startTime` e `endTime`)**: Permite cortar apenas um trecho específico do vídeo longo para economizar créditos (cobrado apenas pelos minutos selecionados).
  * **Duração dos cortes (`clipDuration`)**: `auto` ou janelas fixas (ex.: `<30s`, `30-60s`, `60-90s`).
  * **Proporção (`aspectRatio`)**: Vertical (`9:16`), Horizontal (`16:9`) ou Quadrado (`1:1`).
  * **Prompt de Direcionamento (`prompt`)**: Instrução livre para a IA filtrar temas específicos (ex.: *"foque nas partes sobre vendas e investimentos"*).
  * **Auto-Edit (`autoEdit`)**: Ativa zoom dinâmico, cortes de silêncio e inserções visuais.
  * **Auto-CTA (`autoCta` / `cta`)**: Insere automaticamente uma chamada para ação animada (ex.: banner de inscrição/seguir canal) serializada via `serializeCtaSettings`.
  * **Auto-Thumbnail (`autoThumbnail`)**: Gera automaticamente capas para os cortes.
  * **Tradução de Legendas (`target_languages`)**: Traduz legendas para **mais de 200 idiomas e dialetos** (`/v1/subtitle-translation-languages`).
  * **Dublagem Automática (`dub_languages` + `dub_voice_consent`)**: Dubla os cortes gerados em mais de 60 idiomas mantendo o timbre original.
  * **Autopilot Launcher (`autopilotLauncherId`)**: Quando vinculado a um *Launcher*, os cortes aprovados/gerados já vão automaticamente para a fila de agendamento nas redes sociais.
* **Mecanismos de Fila e Entrega Rápida**:
  * **TTFC (*Time-To-First-Clip*)**: Flag `ttfc: true` que prioriza a entrega dos primeiros cortes rapidamente enquanto o restante do episódio ainda está sendo processado.
  * **FastPass (`/v1/fastpass/me`, `/v1/fastpass/skip-queue`)**: Fila gratuita patrocinada por eventos/campanhas (monitorada em tempo real via polling a cada 10s em `https://cdn.realoficial.com.br/fastpass/metrics.json`). Vídeos enviados de graça pelo FastPass saem com a marca d'água do evento patrocinador; o usuário pode pagar com créditos próprios (`use_own_credits: true` / `skip-queue`) para furar a fila.

---

### 2.2. Reframe, Enquadramentos e "Brainrots" de Retenção (`/reframe-projeto`)
Além do corte automático, a ferramenta possui uma rota dedicada de **Reframe de Vídeo** (`/reframe-projeto`, que chama `/v1/videoMetadata?isReframe=true` e `/v1/createShorts`) e opções avançadas de layout vertical:

1. **Modos de Layout Vertical (`layout`)**:
   * **`auto` (Recomendado)**: A IA detecta quantas pessoas estão em cena e alterna dinamicamente entre tela simples e dividida.
   * **`single`**: 1 pessoa em tela cheia com rastreamento facial (*face tracking*).
   * **`center`**: Vídeo centralizado com preenchimento/desfoque superior e inferior.
   * **`split` (`split-horizontal`)**: Tela dividida horizontalmente (topo/base) para entrevistas e podcasts com 2 interlocutores.
   * **`react`**: Layout de reação (*Picture-in-Picture* / vídeo principal + facecam do streamer).
   * **`gaming` (Modo Gaming / Retenção)**: Divide a tela entre o vídeo principal no topo e um gameplay/vídeo hipnótico de retenção na metade inferior.
2. **Geometrias Editoriais Brasileiras (Mapeadas no Bundle JS `2jm9mqvtnkb6w.js`)**:
   * **Estilo Branco Podpah (`getBrancoPodpahGeometry`)**: Cria um cabeçalho superior branco com o título do corte em caixa alta (`fontSize: 48`, quebra de linha automática calculada pela largura disponível) acima do quadro do vídeo (`squareSize`).
   * **Estilo Choquei / Choquei Invertido (`getChoqueiGeometry`)**: Reproduz o layout viral de páginas de notícias/fofoca: uma imagem de capa ocupando uma fração da tela, o vídeo na outra fração e uma faixa central sobreposta (`barHeight`) com manchete em caixa alta (ex.: `"BREAKING NEWS"`).
3. **Acervo Nativo de "Brainrots" (`https://cdn.realoficial.com.br/brainrots_30s`)**:
   * Para o layout `gaming`/retenção, a plataforma hospeda **474 vídeos de 30 segundos** prontos no CDN, divididos em 8 categorias:
     * `areia` (`sand`): **368 vídeos** de corte de areia cinética ASMR
     * `relax` (`sats`): **42 vídeos** satisfatórios
     * `minecraft`: **34 vídeos** de parkour de Minecraft
     * `carros` (`cars`): **10 vídeos** de corrida/carros
     * `subway`: **6 vídeos** de Subway Surfers
     * `fortnite`: **5 vídeos**
     * `trackmania`: **5 vídeos**
     * `hipnoze`: **4 vídeos** visuais hipnóticos

---

### 2.3. Motor de Legendas Animadas "Real Pulse" (`/docs/caption-templates`)
Um dos maiores diferenciais visuais da plataforma é o catálogo de **320 estilos de legendas animadas**, organizados em 11 coleções (`Originais Real Pulse [33]`, `Viral [38]`, `Minimalista & Editorial [45]`, `Efeitos de Texto [36]`, `Abstrato & Glitch [25]`, `Efeitos de Texto 03 [16]`, `Corporativo [15]`, `Tipografia Cinética [15]`, `Clean & Apple [7]`, `Duplas Tipográficas [3]`, `Movimento Cinematográfico [1]`).

A análise do código-fonte revelou **5 motores distintos de renderização de legendas**:

| Motor (`style` / `renderer`) | Exemplos de Templates | Como Funciona Visualmente |
| :--- | :--- | :--- |
| **`style-map` / `KLAP_CAPTION_TEMPLATES`** | `Verde Fresco`, `Yellow Pop`, `Reaction`, `Karaokê Laranja`, `Renato Cariani`, `Billy`, `Titan`, `Cartoon` | Legendas clássicas de cortes virais: destaque palavra por palavra na cor ativa, *bump* elástico, contorno (`strokeWidth`), sombra e emojis automáticos sincronizados (`emojiEnabled: true`). |
| **`after-effects`** | `Punch Flow`, `Editorial Contrast`, `Condensed Signature`, `Vanishing Point`, `Golden Layers`, `Lime Stack`, `Neon Statement`, `Echo Glide`, `Monument Stack`, `Editorial Rise` | Tipografia cinética multicamada a 30 fps: combina duas fontes contrastantes (ex.: *Tactic Black* + *Playfair* ou *Bebas* + *Tempting* rotacionada), entrada com *motion blur* lateral (`Echo Glide`), ponto de fuga (`Vanishing Point`) ou blocos em cascata. |
| **`rainbow-vfx`** | `Rainbow VFX` | Gradiente espectral contínuo animado a 30 fps com efeito de impacto/escala na palavra pronunciada. |
| **`camera-3d` & `tilted-3d`** | `Presença 3D` (`camera-presence-3d`), `3D Inclinado` (`tilted-3d`) | **Legendas com profundidade e rastreamento facial**:<br>• **Presença 3D**: Posiciona palavras volumétricas (`depth: 60`) **atrás da cabeça da pessoa** (`subjectMode: "behind"`, `followFace: true`), dividindo o texto dos dois lados do rosto.<br>• **3D Inclinado**: Renderiza 18 camadas de extrusão 3D (`layers: 18, depth: 48, tilt: 16`) logo abaixo do queixo (`TILTED_3D_CHIN_GAP: 0.02`, `chinY: 0.4`), invertendo a inclinação a cada troca de interlocutor. |
| **`three` (`chrome-depth`)** | Estilos 3D Metálicos / Hormozi | Usa **Three.js** / projeção 3D (`perspective: 260`, `rotateX/Y/Z`) com textura espelhada (`mirror-texture`) mapeando o próprio quadro do vídeo sobre a face frontal das letras e extrusão lateral (`sideColor`). |

---

### 2.4. Monitoramento de Lives em Tempo Real (`/projects?view=lives`)
Permite monitorar lives da **Twitch, Kick e YouTube** em tempo real (`/v1/lives/monitors` e `/v1/lives/public`):
* **Como funciona**: O usuário cria um monitoramento informando o link do canal ao vivo e um prompt personalizado. A IA acompanha o stream continuamente, avalia os segmentos em tempo real e gera automaticamente apenas os clipes que atingem a nota mínima de viralidade (**custo: 1 crédito por clipe gerado**).
* **Lives Públicas (`/v1/lives/public`)**: A plataforma mantém streams populares monitorados publicamente (ex.: `furq` na Twitch com 1.293 cortes gerados; `zagothe` e `jonvlogs` na Kick), permitindo que os usuários acessem os cortes da live quase instantaneamente para postar em campeonatos.
* **Detalhe técnico importante**: No retorno da API `/v1/lives/public`, canais da Kick possuem a flag `"needs_proxy": true`, indicando o uso de proxies residenciais/rotativos para contornar o bloqueio da Cloudflare/ Akamai da Kick durante a captura do HLS stream.

---

### 2.5. Real Fantasia — Gerador de Vídeos "What-If" / Dark (`/real-fantasia`)
Lançado recentemente (destacado como `NOVO` no Dashboard e operado via `/v1/what-if`), o **Real Fantasia** é uma fábrica automatizada de vídeos curtos narrados e animados para canais dark (estilo *"E se a Terra parasse de girar?"*, *"E se nevasse no Brasil inteiro?"*, *"A história de Ribeirão Preto"*):
* **Catálogo de 73 Estilos Visuais (`https://cdn.realoficial.com.br/what-if/templates/{slug}-preview.mp4`)**:
  * Inclui estilos altamente específicos como: `toy-planet` (*Planeta de Brinquedo — Brinquedo 3D, globo de diorama, nuvens fofas*), `arcade-8bit`, `quadrinho-noir`, `atlas-aquarela`, `central-de-crise`, `anime-entardecer`, `xilogravura`, `planta-tecnica`, `cartaz-granulado`, `desenho-anos-30`, `nanquim-dourado`, `fosforo-verde`, `celula-violeta`, `mesa-pop`, `museu-de-papel`, `prancha-botanica`, `silhueta-sepia`, `primarias`, `grade-suica`, `chapado`, `noite-chapada`, `escala-pessego`, além de 18 modos de "Desafios".
* **Fluxo de Produção em 3 Etapas**:
  1. **Tema ou Roteiro**: O usuário digita apenas uma ideia/pergunta ou cola um roteiro fechado de até 1.000 caracteres (~60 segundos).
  2. **Narração Multilíngue**: Escolha do idioma (`Português`, `Inglês`, `Espanhol`) e da voz da ElevenLabs (`Sarah` [suave/notícias], `Adam` [grave/narração], `Liam` [articulado], `Lily` [quente], `Daniel` [firme/apresentador], `Brian` [grave/narrador], `Bella` [suave], `Charlie` [casual]).
  3. **Geração de Cenas + Renderização**: A IA divide o roteiro em cenas, gera as imagens consistentes no traço do estilo escolhido, anima os quadros, sincroniza a narração e aplica legendas no mesmo tema visual (formato `9:16`, sem marca d'água, por **25 créditos** com garantia de estorno automático se a geração falhar).
* **Integração Direta com Claude**: Possui um botão **"Fazer com o meu Claude"** que redireciona para o conector MCP da plataforma.

---

### 2.6. Real Xablau, Xablau Lite, Trends e Avatares (`/ai-studio/*`)
O módulo **Xablau** é a suíte de **transferência de movimento (*motion transfer*), *face swap* avançado e substituição de personagens em vídeo**:

1. **Real Xablau (`/ai-studio/real-xablau` · 17 créditos/s)**:
   * Recebe um **vídeo base** (enviado pelo usuário em MP4/MOV ou escolhido da aba **Trends**) + **quem entra** (uma foto enviada ou um **Avatar** salvo).
   * Possui **3 modos de operação**:
     * `Trocar personagem` (`Corpo todo` ou `Só a cabeça`, com campo textual para especificar quem substituir no vídeo, ex.: *"o homem de camisa amarela e cabelo curto"*).
     * `Mudar estilo` (transforma o vídeo mantendo o movimento).
     * `Editar cena` (instrução como *"manter o mesmo cenário e a mesma luz"*).
   * Permite escolher a resolução final (`480p`, `720p`, `1080p`) e suporta cenas complexas de até 30s (danças, múltiplos personagens, animais falantes, troca de carros em drift, sincronização labial).
2. **Xablau Lite (`/ai-studio/xablau-lite` · Grátis via Pool Diário ou 8 créditos/s)**:
   * Versão rápida focada em vídeos curtos de **2 a 10 segundos**, suportando trocar a cabeça ou o corpo inteiro de **até 3 pessoas simultaneamente** ("sem censura"), mantendo a voz e o movimento labial originais do vídeo.
   * Conta com uma **fila comunitária gratuita** (`/v1/ai-usage/video/lite-queue`) com um *pool* diário de 20.000 unidades; quando o pool gratuito esgota, custa 8 créditos/s (R$ 0,30/s).
3. **Trends do Xablau (`/ai-studio/trends`, API `/v1/ai-usage/video/xablau-trends`)**:
   * Biblioteca curada de dezenas de templates de vídeo virais (`Originais` e `Comunidade`, traduzidos em PT, EN, ES e FR) prontos para recriar em 1 clique no Real Xablau ou no Xablau Lite (ex.: *Caminhada do Sindicato Noir*, *Dança Felina Enfeitada*, *Pet na Picape*, *Turno do Gato Barista*, *Troca Múltipla de Rostos*, etc.).
4. **Avatares Consistentes (`/ai-studio/avatars`, API `/v1/ai-avatars`)**:
   * Permite enviar 1 foto de rosto nítida e gerar, por **5 créditos**, um personagem salvo no workspace contendo um **retrato (`portrait_url`)** e uma **ficha completa de ângulos (`sheet_url` — frente, 3/4, perfil e corpo inteiro)** nos estilos `Realista`, `Anime`, `3D`, `Massinha` ou `Desenho`.
   * Inclui **20 avatares presets gratuitos** prontos para uso imediato (*Xerife Arco-Íris*, *Zé Olheira*, *Guerreira Cansada*, *Rei do Cacho*, *Executivo Ovo*, *Vovó Punk*, etc.).

---

### 2.7. Estúdio de Vídeos com IA (`/ai-videos` e `/ai-videos/canvas/new`)
Hub completo de geração *Text-to-Video*, *Image-to-Video* e *Reference-to-Video*, dividido em:

1. **Apps e Efeitos (21 Templates Prontos em `/v1/ai-usage/video/models`)**:
   * **Criador**: `opening-hook` (*Abertura do canal* em letras 3D — MiniMax H3, 85 créd), `themed-broll` (*B-roll temático* para cobrir fala: dinheiro, cidade, games, academia, natureza, tecnologia, comida, viagem — 15 créd).
   * **Foto**: `animate-photo` (*Anima sua foto* — 15 créd), `animated-poster` (*Pôster animado* — 15 créd).
   * **Negócios**: `product-ad` (*Comercial de produto* em estúdio — 85 créd).
   * **Estilo**: `claymation` (*Estilo massinha* — 15 créd), `anime` (*Estilo anime* — 15 créd), `k-drama` (15 créd).
   * **Diversão**: `goal-celebration` (15 créd), `meme-reaction` (15 créd), `fruit-soap-opera` (*Novela de frutas* — 15 créd).
   * **Movimentos de Câmera (10 efeitos a 15 créditos cada)**: `crash-zoom`, `orbit-360`, `dolly-in`, `bullet-time`, `explosion-behind`, `eyes-in`, `drone-rise`, `handheld`, `slow-motion`, `whip-pan`.
2. **Modo Livre e Canvas (`/ai-videos/canvas/new`) — 25 Modelos Integrados**:
   * Suporta durações de `4s` a `30s`, proporções `9:16` e `16:9`, imagem inicial e **múltiplas referências de imagem/vídeo**:
   * **Tier Econômico / Incluso no Plano**:
     * `MiniMax Real H3 Ultra` (`minimax-h3-turbo`): **3 créditos/s** (768p, 5–10s, áudio incluso, aceita até 9 imagens de referência + 3 vídeos).
   * **Demais Modelos Disponíveis (por custo em créditos/segundo)**:
     * `Seedance 1.0 Pro Fast` (8 créd/s · 480p/720p)
     * `LTX 2.3 Pro` (13 créd/s · 1080p, 6–10s, áudio incluso, 16:9)
     * `Seedance 2.0 Mini` (13 créd/s · 720p, áudio incluso, até 9 refs + vídeo)
     * `Wan 2.2` (15 créd/s · 720p, 5s, 16:9)
     * `MiniMax H3` (17 créd/s · 768p, áudio incluso)
     * `Vidu Q3 Turbo` (17 créd/s · 720p, áudio incluso, até 7 refs)
     * `Pixverse V6` (18 créd/s · 720p, áudio +6/s, até 3 refs)
     * `Seedance 1.0 Pro` (20 créd/s · 720p)
     * `Pixverse C1` (20 créd/s · 720p, áudio +6/s)
     * `Wan 3.0` (21 créd/s na promo [normal 42] · até 1080p, **5 a 30s**, áudio incluso, até 10 refs + vídeo)
     * `Seedance 2.0 Fast` (25 créd/s · 720p, áudio incluso)
     * `Kling 3.0` e `Kling 3.0 Omni` (33 créd/s · 720p, áudio +16/s)
     * `Grok Imagine` (35 créd/s · 5–10s)
     * `Vidu Q3 Pro` (49 créd/s · 5–10s)
     * `Veo 3.1 Fast` (49 créd/s · 4–8s, Google DeepMind Veo)
     * `HappyHorse 1.1` (55 créd/s · 5–10s)
     * `Seedance 2.0` (61 créd/s · 5–10s)
     * `Kling 4.0` (63 créd/s · **5 a 30s**)
     * `Seedance 2.5 Flash` (64 créd/s)
     * `FLUX 3 Max` (68 créd/s · **5 a 20s**)
     * `Seedance 2.5` (98 créd/s)

---

### 2.8. Estúdio de Imagens com IA, Seu Personagem e Carrossel (`/ai-images`, `/ai-studio/character`, `/carousel`)
1. **Gerador de Projetos de Imagem (`/ai-images/new`, API `/v1/ai-usage/image-flows`)**:
   * Suporta 9 proporções (`1:1`, `16:9`, `9:16`, `4:5`, `5:4`, `4:3`, `3:4`, `3:2`, `2:3`), geração de 1 a 4 variações simultâneas, botão **"Melhorar prompt"** (expansão automática de cena, luz e estilo por LLM) e duas modalidades de entrega: **Na hora** (tempo real) ou **Econômico** (−40% de custo em créditos, entrega em até 24h via batch queue).
   * **14 Modelos de Imagem Integrados (`/v1/ai-usage/image/models`)**:
     * `GPT Image 2`, `GPT Image 2.5 Flare`, `GPT Image 2.5 Sunburst` (**5 créd na hora / 3 créd no Econômico**, inclusos nos planos, até 16 imagens de referência).
     * `GPT Image 2.6 Flare` e `GPT Image 2.6 Sunburst` (14 créd, até 16 refs).
     * `FLUX.2 Klein 4B` (8 créd, incluso no plano, até 4 refs).
     * `Z-Image Turbo` (8 créd, incluso no plano, 1 ref).
     * `Krea 2 Turbo` (10 créd, incluso no plano).
     * `Seedream 5.5` (12 créd, incluso no plano, até 10 refs).
     * `MiniMax-H3-Image` (14 créd, até 16 refs).
     * `Nano Banana 2 Lite` (16 créd, até 14 refs) e `Nano Banana 2` (32 créd, até 14 refs — Gemini Image generation).
     * `Qwen Image Edit` (`qwen-image-edit-2511`, 16 créd, edição guiada por até 3 imagens de referência).
     * `LongCat Image Edit Turbo` (16 créd, edição guiada por imagem de referência).
2. **Seu Personagem (`/ai-studio/character`)**:
   * Transforma uma selfie do usuário em fotos temáticas mantendo a identidade facial usando `GPT Image 2` (5 créditos/foto).
   * Categorias de presets: **Capa de corte** (*Capa: cara de choque*, *Capa: apontando*, *Capa: no estádio* — excelente para thumbnails de YouTube/Shorts!), **Foto de câmera** (*Selfie no espelho*, *Golden hour*, *Flash direto*, *Praia câmera analógica*, *P&B dramático*), **Estilos/Arte** (*Y2K*, *Filme anos 90*, *Rua à noite*, *Editorial roxo*, *Estúdio branco*, *Anime*, *Massinha*, *Setup gamer*, *Pôster de festa*) e **Eleições 2026** (*Foto com o Lula*, *Foto com o Flávio Bolsonaro*).
3. **Carrosséis (`/carousel`)**: Ferramenta para criar carrosséis de imagens para Instagram/TikTok/LinkedIn.

---

### 2.9. Estúdio de Voz: Transcrição, Tradução, Dublagem e Clonagem (`/voice`)
Centralizado nas rotas `/v1/voice/overview`, `/v1/voice/voices`, `/v1/voice/jobs` e `/v1/dubbing/languages`:
* **Clonagem de Voz Instantânea**: O usuário envia um áudio ou vídeo (MP3, WAV, M4A, OGG, MP4, MOV, WEBM, MKV até 200 MB) com 10 a 30 segundos de fala limpa (o backend extrai os primeiros 10s) e exige aceite de termo de consentimento (`voice_consent_accepted`).
* **Texto para Fala (TTS com Voz Clonada)**: Suporta textos de até 5.000 caracteres, controle de idioma e tags de **emoções, sons e efeitos** ao custo de **24 créditos por minuto** (~900 caracteres = 1 minuto).
* **Voiceover e Dublagem Multilíngue**: Dubla vídeos/áudios mantendo sincronia e timbre em **mais de 60 idiomas** (incluindo Português, Inglês, Espanhol, Francês, Alemão, Italiano, Japonês, Coreano, Chinês, Árabe, Russo, Hindi, etc.) ao custo de **40 créditos por minuto** (planos pagos incluem de 20 a 300 minutos mensais na franquia).

---

### 2.10. Brand Kit e Editor de Templates (`/brand-kit`, `/templates`)
* Permite criar layouts reutilizáveis (`9:16` e `16:9`) ou clonar templates da **Galeria Pública** (`/v1/templates/public`, ex.: `template-vicecentral`).
* **Estrutura técnica do Template**: Um documento JSON vetorial/composicional composto por uma lista de `elements` posicionados percentualmente (`x`, `y`, `width`, `height`, `zIndex`, `opacity`, `rotation`, `borderRadius`, `backgroundBlur`, `lockAspectRatio`) dos tipos:
  * `video-slot` (com `crop: "cover"` e máscara)
  * `image` (molduras, logos, overlays PNG/JPG hospedados no CDN)
  * `shape` (faixas coloridas, tarjas, retângulos com `fill`, ex.: `#8441FF`)
  * `text` (títulos fixos ou dinâmicos)

---

### 2.11. Agendamento, Launchers, Redes Sociais, Trends e Viralytics (`/schedule`, `/redes-sociais`, `/trends`, `/analytics`)
1. **Conexão Multi-Rede (`/redes-sociais`, API `/v1/social/accounts`)**:
   * Suporta publicação direta via OAuth em **10 plataformas**: **YouTube, TikTok, Instagram, Facebook, X (Twitter), LinkedIn, Threads, Reddit, Pinterest e Bluesky**.
2. **Agenda e Publicação em Massa (`/schedule`, `/publish/bulk`, API `/v1/publishing/*`)**:
   * Horizonte de agendamento de **30 dias** (`horizon_days: 30`), lotes de até **100 publicações por vez** (`max_batch_items: 100`) e verificação prévia (*preflight*) 10 minutos antes do horário agendado (`preflight_minutes: 10`).
   * **Máquina de estados detalhada**: `Rascunho`, `Agendado`, `Preparando vídeo`, `Enviando`, `Aguardando a rede`, `Publicado parcialmente`, `Publicado`, `Precisa de atenção` e `Fila pausada`.
3. **Launchers (`/agendamento?view=launcher`, API `/v1/launchers`)**:
   * Filas automatizadas de postagem recorrente: o usuário define as contas de destino e os horários fixos do dia, e apenas joga os clipes na fila (ou vincula direto na criação do projeto de cortes via `autopilotLauncherId`).
4. **Trends (`/trends`)**:
   * Painel atualizado diariamente com as **20 Hashtags em alta**, **10 Músicas em alta** e **20 Vídeos virais** do TikTok e YouTube, exibindo volume de visualizações, quantidade de vídeos, taxa de crescimento (`+733.3%`, `+3233.3%`) e taxa de engajamento (`10.5%`, `15.2%`).
5. **Viralytics (`/analytics`)**: Painel de métricas consolidado para acompanhar views e desempenho dos cortes postados nas redes conectadas (exclusivo para assinantes).

---

### 2.12. Campeonatos de Cortes ("Ganhar") e Gamificação (`/ganhar`, `/campeonatos`, `/forum`, `/corte-ninja`)
Diferente do AutoClips (onde você optou por canais próprios por nicho em vez de campanhas Whop/Clipay), o Real Oficial construiu um **ecossistema próprio de campeonatos estilo Whop/Clipay no Brasil** (`/v1/championships`):
* **27 Campeonatos Mapeados na API**:
  * **Pagos por CPM (Views)**:
    * *Campeonato Prime Video 1 & 2 (Invincible, Helluva Boss e Hazbin Hotel)*: **R$ 3,50 e R$ 2,00 por 1.000 views** (pools de R$ 28.000 e R$ 20.000).
    * *Campeonato Rota do Enem*: **R$ 1,75 por 1.000 views** (pool de R$ 5.000).
    * *Campeonato Wild Rift (Wild Rounds 2026)*: **R$ 1,25 por 1.000 views** (559 participantes, 8,2M views).
    * *Campeonato Cacheta League*: **R$ 1,20 por 1.000 views**.
    * *Campeonato CBLOL 2026*, *Danilo e Davi*, *Stream Gabriel Morais*: **R$ 1,00 por 1.000 views**.
    * *Campeonato Marcos & Belutti*, *Blackoutz (Fortnite)*: **R$ 0,75 por 1.000 views**.
    * *Academia Rafael Toro*, *Moço do Te Amo*: **R$ 0,50 por 1.000 views**.
  * **Pagos por Ranking / Créditos Diários**:
    * *Real Creators (IA)*: Divide **30.000 créditos todo dia** entre os 20 criadores com mais views no Instagram Reels (marcando `@realoficial.creators` e escrevendo `"feito com @realoficial.ia"` na legenda, mínimo de 10.000 views) + **R$ 10.000 em dinheiro** para o Top 10 ao final de 30 dias (mínimo 50.000 views).
    * *Campeonato Yuri22* (R$ 222.000 em prêmios, 937,4M views), *Podpah 4.0* (535M views), *Kosky V2* (R$ 15k), *CHASE* (R$ 8,5k), *Paulinho o Loko* (R$ 8k).
* **Verificação de Contas e Saques**:
  * Permite conectar contas via OAuth ou verificar contas manualmente (`/v1/social-accounts/manual/verify`, colando código na bio do perfil).
  * Os ganhos de CPM acumulam na carteira e são sacados via **PIX** (`/v1/championships/my-cpm-earnings/withdraw-ended`, exigindo CPF/CNPJ e chave PIX em `/settings`).
* **Gamificação de Retenção**:
  * **Missões (`/v1/quests`)**: *Boas-vindas concluídas* (+15 créd), *Primeiro projeto criado* (+15 créd), *Primeiro corte gerado* (+30 créd), *Primeira publicação* (+45 créd), *10 cortes gerados* (+75 créd).
  * **Check-in Diário (`/v1/check-in`)**: Bônus por ofensiva (*streak*) de **7 dias (+30 créd)**, **14 dias (+75 créd)** e **30 dias (+180 créd)**.
  * **Roleta (`/v1/roulette/spin`)** e **Corte Ninja (`/corte-ninja`)**: Minigame interativo estilo *Fruit Ninja* dentro da plataforma onde o usuário fatia os momentos de ouro de um vídeo e desvia das partes chatas.

---

### 2.13. Conectividade com Agentes de IA — Servidor MCP Oficial (`/connect-ai` e `/.webmcp/bridge.js`)
Uma das implementações mais modernas da plataforma é o suporte nativo ao **Model Context Protocol (MCP)** em duas frentes:
1. **Servidor MCP Remoto (`https://api.realoficial.com.br/mcp`)**:
   * Na página `/connect-ai`, o usuário encontra tutoriais passo a passo para conectar **Claude (Web/Desktop/Mobile), Claude Code, ChatGPT, Cursor, VS Code (Copilot), Gemini CLI e Windsurf** via OAuth (`/oauth/consent` e `/v1/mcp/grants`).
   * Permite pedir diretamente no chat do assistente:
     * *"Faça cortes verticais desse vídeo do YouTube, só entre 10 e 40 minutos."*
     * *"Renderize o corte com maior nota de viralidade do meu último projeto."*
     * *"Duble meu melhor corte em inglês e traduza as legendas dele para espanhol."*
     * *"Faça 3 capas com IA para o melhor corte do meu último projeto e me deixe escolher uma."*
     * *"Agende os 5 melhores cortes do meu último projeto no TikTok e no YouTube, um por dia às 18h."*
2. **WebMCP no Navegador (`/.webmcp/bridge.js`)**:
   * Script injetado no frontend que implementa a especificação emergente `navigator.modelContext` (`registerTool` / `provideContext`), expondo ferramentas da página atual diretamente para agentes de navegador compatíveis com WebMCP.

---

## 3. Arquitetura Técnica e Formas de Implementação (Engenharia Reversa)

Abaixo está o mapeamento exato de como o Real Oficial foi construído, extraído dos cabeçalhos HTTP, payloads JSON e dos 156 pacotes JavaScript (`/_next/static/chunks/*.js`):

```mermaid
flowchart TB
    subgraph Frontend["Frontend (app.realoficial.com.br)"]
        Next["Next.js 16.2.12 (App Router + Turbopack)"]
        RemotionPlayer["@remotion/player + WebCodecs (Preview & Editor)"]
        ThreeJS["Three.js + SVG Filters (Legendas 3D & After Effects)"]
        WebMCP["WebMCP Bridge (navigator.modelContext)"]
    end

    subgraph Edge["Camada Edge & Storage (Cloudflare + AWS)"]
        CF["Cloudflare WAF + CDN + Polish (WebP)"]
        APIGW["AWS API Gateway (us-east-1)"]
        R2S3["AWS S3 + Cloudflare R2 (cdn.realoficial.com.br)"]
    end

    subgraph Backend["Backend Core (api.realoficial.com.br)"]
        Laravel["Laravel 10/11 (PHP 8.x) + ULIDs (HasUlids)"]
        MCP["Servidor MCP Oficial (/mcp + OAuth2)"]
        Queues["Filas de Jobs (Redis / SQS): FastPass, Cortes, IA, Publicação"]
    end

    subgraph Workers["Workers de Mídia & IA (GPUs / Cloud)"]
        RemotionSSR["Remotion SSR + FFmpeg (Renderização de Cortes)"]
        ASR_NLLB["Whisper (Transcrição) + Meta NLLB-200 (Tradução 200+ idiomas)"]
        Eleven["ElevenLabs / Audio AI (TTS, Clonagem 10s, Dublagem)"]
        VideoAI["Provedores de Vídeo IA (MiniMax, Kling, Wan, Seedance, Veo, Vidu, LTX)"]
        ImageAI["Provedores de Imagem IA (GPT Image 2/2.5/2.6, Nano Banana 2, FLUX, Seedream, Qwen)"]
    end

    subgraph ThirdParty["Pagamentos, Suporte & Growth"]
        Payments["Stripe (Cartão/USD) + Asaas (PIX/BRL)"]
        Support["Chatwoot Self-Hosted (clientezza.codari.com.br)"]
        Growth["FirstPromoter (Afiliados) + Sentry + Meta/TikTok/GA4/OpenAI Pixels"]
    end

    Frontend --> CF --> APIGW --> Laravel
    Frontend --> R2S3
    Laravel --> Queues --> Workers
    Laravel --> Payments
    Workers --> R2S3
```

### 3.1. Stack Tecnológica Identificada
1. **Frontend (`app.realoficial.com.br`)**:
   * **Framework**: **Next.js `16.2.12`** (App Router com React Server Components + **Turbopack** `turbopack-2mm9pvsj8-y2v.js`), hospedado em infraestrutura integrada à Cloudflare (`?dpl=cf-43786718980-1`).
   * **UI & Design System**: Tailwind CSS + Radix UI (`AlertDialog`, `Tooltip`, `Select`) + ícones `lucide-react` e `@tabler/icons-react`.
   * **Preview e Renderização de Vídeo no Browser**: **Remotion** (`@remotion/player`, `_remotionInternalStack`, `remotion_inputProps`) combinado com **WebCodecs API** (`VideoDecoder`, `AudioContext`) e **Three.js** para renderizar em tempo real as 320 legendas animadas, composições de tela dividida e templates sem precisar renderizar um MP4 no servidor a cada alteração.
2. **Backend (`api.realoficial.com.br`)**:
   * **Framework**: **Laravel 10/11 (PHP)** rodando atrás do **AWS API Gateway** (`apigw-requestid` na região `us-east-1`) e **Cloudflare**.
   * **Evidências técnicas no protocolo**:
     * Chaves primárias em **ULID de 26 caracteres Crockford Base32** (ex.: `01m7jv8x87wpr20kbrffn9nfqm`, nativo da trait `Illuminate\Database\Eloquent\Concerns\HasUlids` do Laravel).
     * Paginação padrão do Eloquent (`current_page`, `data`, `per_page`).
     * Mensagens de erro nativas do roteador Symfony/Laravel (`"The route api/v1/... could not be found."` e `"The GET method is not supported for route api/v1/templates. Supported methods: POST."`).
   * **Autenticação**: Bearer Token próprio prefixado com `realofc_...` armazenado em `localStorage.getItem('auth_token')` + `read_only_token` para embeds/previews públicos (`/v1/readonly/*`).
3. **Armazenamento e CDN (`cdn.realoficial.com.br`)**:
   * **AWS S3 (`realoficial.s3`) + Cloudflare CDN / R2** com otimização automática de imagem **Cloudflare Polish** (`cf-polished: webp_bigger`).
   * Upload direto do navegador via URLs pré-assinadas (`/v1/project-video-uploads`, `/v1/media-asset-uploads`), enviando `uploadedDuration` e `uploadedThumbnail` extraídos no cliente (com fallback para `ffprobe` no backend monitorado via Sentry).
4. **Pagamentos, Atendimento e Marketing**:
   * **Pagamentos**: **Asaas** (`asaas_plan_id` para cobranças via PIX no Brasil) e **Stripe** (`stripe_intl_customer_id`, `stripe_account: "intl"` para cartão de crédito e planos em USD).
   * **Suporte ao Cliente**: Instância **Chatwoot** própria hospedada em `https://clientezza.codari.com.br` com autenticação HMAC do usuário logado (`cw_conversation`).
   * **Afiliados**: **FirstPromoter** (`fprmain.js`, `cid: 'arairczz'`) + código de indicação nativo (`referral_code`).
   * **Observabilidade e Pixels**: **Sentry** (`@sentry/nextjs` v10.75.3), Google Tag Manager (`GTM-P6TPC55M`), GA4 (`G-5SEWD4566M`), Meta Pixel (`779297688384053`), TikTok Pixel (4 SDK IDs) e **OpenAI Pixel SDK** (`bzrcdn.openai.com/sdk/oaiq.min.js`).

---

## 4. Como Implementar as Principais Features (Guia Prático para o AutoClips)

Como você já possui o **AutoClips** rodando localmente em Python + FFmpeg + Faster-Whisper (CUDA na RTX 5060) + módulo `dark`, muitas das melhores ideias do Real Oficial podem ser implementadas diretamente na sua stack com **custo zero de assinatura** e sem depender de créditos. Abaixo está o guia de implementação de cada recurso de destaque:

### 4.1. Legendas 3D Atrás da Pessoa ("Presença 3D" / `camera-presence-3d`) e "3D Inclinado" (`tilted-3d`)
* **Como o Real Oficial faz**:
  * No template `camera-presence-3d`, o texto é renderizado em uma camada intermediária entre o fundo original do vídeo e a máscara recortada do apresentador (`subjectMode: "behind"`), acompanhando a coordenada `X` do rosto (`followFace: true`).
  * No template `tilted-3d`, o texto é desenhado logo abaixo da coordenada `Y` do queixo (`chinY: 0.4`, `TILTED_3D_CHIN_GAP: 0.02`) com 18 camadas deslocadas (`layers: 18, depth: 48`) para criar extrusão 3D sólida e inclinação (`tilt: ±16°`) que inverte conforme o interlocutor ativo.
* **Como implementar no AutoClips**:
  1. Você já tem o `rembg` instalado no `.venv` do AutoClips (`/home/mateus/Documents/autoclips/autoClips/.venv/bin/rembg`) e detecção de rosto no pipeline!
  2. **Para o "3D Inclinado" (custo computacional baixíssimo)**: No gerador de legendas em Python (`Pillow` / `Captions`), em vez de desenhar o texto apenas uma vez, desenhe um loop de `i = 18` até `1` deslocando `(x - i * cos(angulo), y + i * sin(angulo))` na cor lateral (`#7C3AED`), depois desenhe a face principal em `#FFFFFF` / `#FFD43B` e aplique uma transformação afim/perspectiva (`Image.Transform.AFFINE` ou `PERSPECTIVE`) inclinada em `+12°` quando a pessoa da esquerda fala e `-12°` quando a pessoa da direita fala, posicionando a caixa logo abaixo do `y_max` do rosto detectado.
  3. **Para o "Presença 3D" (texto atrás da pessoa)**: Nos primeiros 3 a 5 segundos do corte (no gancho!), rode segmentação rápida de pessoa (`MediaPipe Selfie Segmentation` em ONNX ou `rembg` com `u2net_human_seg`) para extrair a máscara alfa do apresentador, componha `Fundo -> Texto 3D Gigante -> Máscara do Apresentador`.

### 4.2. Geometrias Virais "Branco Podpah" e "Choquei"
* **Como o Real Oficial faz**:
  * Em `getBrancoPodpahGeometry(width, height, title)`: reserva o quadrado inferior `1080x1080` (ou `1080x1350`) para o vídeo e preenche o topo (`height - width`) com fundo branco sólido `#FFFFFF` e o título/gancho em fonte bold preta centralizada (`fontSize: 48`, line-height `1.15`).
  * Em `getChoqueiGeometry(width, height, title, variant, ratio)`: divide a tela vertical (1080x1920) em uma imagem de capa no topo (~31,6% da altura, `608/1920`), o vídeo embaixo e uma barra horizontal colorida sobreposta na divisa com a manchete em caixa alta.
* **Como implementar no AutoClips**:
  * No `edit.py` (tanto no render em Python quanto no filtro `filter_complex` do `ffmpeg`), basta adicionar dois novos modos de moldura:
    * **`podpah_branco`**: `pad=1080:1920:0:600:white` no FFmpeg + overlay de um PNG transparente gerado pelo Pillow com o texto do gancho + emoji no topo branco.
    * **`choquei`**: Empilhar uma imagem de contexto (ou frame congelado dramático/gerado) no topo (`1080x608`), o vídeo re-enquadrado embaixo (`1080x1312`) e sobrepor a tarja roxa/vermelha com o gancho no centro da junção (`y = 608 - 0.35 * altura_tarja`).

### 4.3. Modo Retenção / "Brainrots" (`brainrots_30s`)
* **Como o Real Oficial faz**:
  * Mantém um banco estático de clipes de 30s sem áudio (corte de areia cinética, parkour de Minecraft, Subway Surfers, Trackmania, prensa hidráulica) e, no modo `gaming`/`split`, coloca o falante na metade superior (`1080x960`) e sorteia clipes de retenção em loop na metade inferior (`1080x960`).
* **Como implementar no AutoClips**:
  * Criar uma pasta `data/retencao/` com 10 a 20 vídeos curtos de alta retenção visual (ou até B-rolls temáticos de negócios/mercado financeiro para o **Papo de Dono**) e, no `filter_complex` do FFmpeg, usar `vstack` quando o vídeo original tiver apenas 1 câmera estática longa sem troca de ângulo.

### 4.4. Evolução do Módulo `dark` do AutoClips Inspirada no "Real Fantasia" (`/real-fantasia`)
* **Como o Real Oficial faz**:
  * Transforma uma pergunta *"E se...?"* em um vídeo de 60s com **estilo visual fixo** (73 presets de prompt visual como *Planeta de Brinquedo 3D*, *Quadrinho Noir*, *Xilogravura*, *Planta Técnica*, *Fósforo Verde*, *Atlas em Aquarela*).
  * Cada estilo é basicamente um **sufixo/prefixo estruturado de prompt de imagem** (definindo paleta de cores, iluminação, textura e lente) + um estilo correspondente de legenda e transição.
* **Como implementar no AutoClips (`autoclips dark`)**:
  * O AutoClips já possui o comando `uv run autoclips dark "X" --minutos 5`! Você pode adicionar um catálogo de **Presets de Direção de Arte** no `config.yaml` (ex.: `diorama_3d`, `quadrinho_noir`, `fita_vhs`, `planta_arquitetonica`, `nanquim_dourado`) que injeta automaticamente o guia de estilo em todos os prompts de geração de cena do roteiro, garantindo 100% de consistência estética entre todas as cenas do vídeo dark.

### 4.5. Capas de Corte com Rosto Consistente ("Seu Personagem" / `/ai-studio/character`)
* **Como o Real Oficial faz**:
  * Usa modelos de imagem com suporte a *Reference Image* (`GPT Image 2`, `Seedream 5.5`, `FLUX.2` ou `Nano Banana 2`) passando a foto do apresentador/convidado como imagem de referência + um prompt fixo de expressão exagerada de YouTube (*"Capa: cara de choque"*, *"Capa: apontando"*, *"Capa: no estádio"*).
* **Como implementar no AutoClips (`miniatura.py`)**:
  * Durante o corte de um podcast (ex.: PrimoCast, Os Sócios, Irmãos Dias, G4), o AutoClips já detecta os rostos dos participantes. Você pode extrair o melhor frame do rosto do convidado e, se quiser gerar thumbnails ultra-clicáveis via API de imagem com referência, aplicar presets de iluminação dramática + texto de 3 linhas já existente no `miniatura.py`.

### 4.6. Monitoramento de Lives em Tempo Real (`/projects?view=lives`)
* **Como o Real Oficial faz**:
  * Um worker conecta na transmissão ao vivo (HLS/M3U8 via `streamlink` ou `yt-dlp`), grava blocos contínuos de 2 a 5 minutos em buffer circular, roda transcrição rápida + pontuação por LLM e, se a nota passar do corte mínimo, renderiza o clipe na hora enquanto a live ainda está no ar.
* **Como implementar no AutoClips**:
  * Como o PrimoCast, Os Sócios, Irmãos Dias e G4 frequentemente transmitem episódios ao vivo no YouTube (`/streams`), o AutoClips pode ter um modo `uv run autoclips vigiar-live <url>` que lê os segmentos HLS com `yt-dlp --live-from-start` (ou em blocos de 10 minutos), transcreve na sua **RTX 5060** com `faster-whisper` (que leva poucos segundos por bloco) e já deixa os cortes prontos na aba **Revisar** antes mesmo da live terminar!

---

## 5. Resumo Comparativo: Real Oficial vs. AutoClips

| Dimensão | Real Oficial (`app.realoficial.com.br`) | AutoClips (Seu Sistema Local) |
| :--- | :--- | :--- |
| **Custo de Operação** | R$ 59,90 a R$ 2.000/mês + consumo de créditos por minuto/segundo | **R$ 0 de mensalidade** (roda local na RTX 5060 + Mac + Claude Code) |
| **Retenção de Arquivos** | Apaga projetos em **3 dias** (grátis) ou **30 dias** (pago) | Armazenamento local permanente sob seu controle (`uv run autoclips limpar`) |
| **Foco de Cortes** | Cortes curtos (9:16) genéricos e campeonatos de CPM | Cortes curtos (9:16), **vídeos longos (16:9) com partes/pontes** e **compilados por pessoa** |
| **Edição & Legendas** | 320 templates no Remotion (incluindo 3D atrás do rosto e After Effects) | Palavra ativa 12% maior, palavra-chave verde com emoji, zoom nas emendas, whoosh no gancho, cartões de número auditados, tarja de quem fala |
| **Canais Dark** | **Real Fantasia** (até ~60s, 73 estilos visuais, 25–50 créditos/vídeo) | **Módulo Dark** (`autoclips dark`, vídeos completos de 5+ min com roteiro, revisão e produção local) |
| **Geração Vídeo/Imagem/Xablau** | Hub agregador com 25 modelos de vídeo (MiniMax, Kling, Wan, Veo, Seedance) e 14 de imagem | Focado em cortes de podcasts de negócios (`Papo de Dono`) e canal dark (`Ruptura`) |
| **Integrações / Agentes** | Servidor MCP oficial (`/mcp`) + agendamento em 10 redes | Operação direta pelo chat + interface web local (`localhost:8765`) + envio/agendamento YouTube API |
