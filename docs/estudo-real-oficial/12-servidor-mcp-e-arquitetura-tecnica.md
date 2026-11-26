# 12. Servidor MCP Oficial, Engenharia Reversa da Arquitetura Full-Stack e Roadmap para o AutoClips

**Escopo deste documento:** Documentação técnica profunda da camada de conectividade com agentes de IA (**Servidor MCP Remoto** em `https://api.realoficial.com.br/mcp` e **WebMCP Bridge** em `/.webmcp/bridge.js`), engenharia reversa completa da arquitetura Full-Stack (Next.js 16 + Turbopack + Remotion + Laravel + AWS + Cloudflare), catálogo de rotas/endpoints e matriz de priorização (Impacto × Esforço) para evolução do **AutoClips**.

---

## 1. Estratégia "AI-Agent First": Servidor MCP Oficial e WebMCP

O Real Oficial é uma das primeiras plataformas SaaS brasileiras de mídia a adotar uma arquitetura **"AI-Agent First"**, expondo todo o seu backend e o seu frontend como infraestrutura acionável por agentes de IA através de dois protocolos complementares:

```mermaid
sequenceDiagram
    autonumber
    actor User as Usuário (Chat da IA ou Browser)
    participant Agent as Agente IA (Claude, ChatGPT, Cursor, Gemini CLI)
    participant OAuth as OAuth Consent (/oauth/consent & /v1/mcp/grants)
    participant MCP as Servidor MCP Remoto (api.realoficial.com.br/mcp)
    participant API as Backend Laravel (/api/v1/*)
    participant Workers as Workers GPU (Remotion, Whisper, ElevenLabs)

    User->>Agent: Conecta URL https://api.realoficial.com.br/mcp
    Agent->>OAuth: Inicia fluxo OAuth2 (escolhe Workspace + escopos)
    OAuth-->>User: Exibe tela de permissão no Real Oficial
    User->>OAuth: Clica em "Permitir" (gera grant ULID em /v1/mcp/grants)
    OAuth-->>Agent: Retorna Access Token vinculado ao Workspace
    User->>Agent: "Faça cortes verticais desse vídeo entre 10 e 40 min e agende os 5 melhores às 18h"
    Agent->>MCP: JSON-RPC Call (create_shorts / list_projects / schedule_posts)
    MCP->>API: Dispara jobs internos autenticados
    API->>Workers: Enfileira corte + transcrição + renderização
    Workers-->>MCP: Notifica conclusão dos primeiros cortes (TTFC)
    MCP-->>Agent: Retorna links dos vídeos renderizados e status da agenda
    Agent-->>User: Exibe links prontos e confirmação do agendamento no chat
```

### 1.1. Servidor MCP Remoto (`https://api.realoficial.com.br/mcp`)
Na rota `/connect-ai`, a plataforma oferece integração nativa com **7 ecossistemas de clientes MCP**:
1. **Claude** (Web `claude.ai`, Desktop e Mobile via *Customize › Connectors › Add custom connector*)
2. **Claude Code** (Terminal CLI)
3. **ChatGPT** (Plus, Pro, Business e Enterprise)
4. **Cursor** (Editor de código)
5. **VS Code / GitHub Copilot** (via deep link automático `https://vscode.dev/redirect/mcp/install?name=...&config=...`)
6. **Gemini CLI** (Terminal)
7. **Outros** (Windsurf, `mcp-remote` e clientes MCP compatíveis com transporte SSE / Streamable HTTP)

#### Governança e Segurança OAuth (`/oauth/consent` e `/v1/mcp/grants`)
* Quando um cliente MCP tenta se conectar a `https://api.realoficial.com.br/mcp`, ele é redirecionado para `/oauth/consent` no frontend.
* O usuário seleciona qual **Workspace** deseja autorizar e aprova as permissões.
* As concessões ativas são listadas em `GET /v1/mcp/grants` e podem ser revogadas individualmente via `DELETE /v1/mcp/grants/{grantId}`.
* Além disso, a plataforma integra botões de **"Deep Prompting"** nas próprias telas de ferramentas (como o botão *"Fazer com o meu Claude"* em `/real-fantasia`), que abrem `https://claude.ai/new?q={prompt_codificado}` já instruindo o Claude a usar o conector MCP do Real Oficial.

#### Capacidades Expostas pelo Servidor MCP (Mapeadas a partir dos Prompts Oficiais em `/connect-ai`)
Os 10 casos de uso oficiais documentados na interface revelam exatamente as *Tools* (ferramentas MCP) disponíveis no servidor `https://api.realoficial.com.br/mcp`:

| Prompt Oficial Sugerido em `/connect-ai` | Tool / Ação Subjacente no Servidor MCP | Endpoints REST Acionados Internamente |
| :--- | :--- | :--- |
| *"Liste meus últimos projetos e diga quais têm cortes prontos."* | Consulta paginada de projetos e status dos cortes gerados. | `GET /v1/projects?page=1&limit=5&sort=created_at&direction=desc` |
| *"Faça cortes verticais desse vídeo do YouTube, só entre 10 e 40 minutos."* | Criação de projeto de cortes com recorte temporal (`startTime: 600, endTime: 2400`) e `aspectRatio: "9:16"`. | `POST /v1/videoMetadata` + `POST /v1/createShorts` |
| *"Espere os primeiros cortes do meu último projeto ficarem prontos e me mande os links."* | Polling inteligente de *Time-To-First-Clip* (`ttfc`) até os primeiros cortes saírem da fila. | `GET /v1/projects/{id}` + `GET /v1/renders` |
| *"Renderize o corte com maior nota de viralidade do meu último projeto."* | Ordenação dos cortes do projeto pelo *virality score* e disparo de renderização SSR. | `POST /v1/shorts/{projectId}/{shortId}` / `/v1/renders` |
| *"Quero comprar mais créditos — me mostra as opções e o PIX."* | Cotação de pacotes de recarga e geração de QR Code / Copia e Cola PIX (Asaas). | `POST /v1/billing/credit-recharge/quote` + `/v1/payment/checkout` |
| *"Duble meu melhor corte em inglês e traduza as legendas dele para espanhol."* | Disparo de job de dublagem (`en`) e tradução de legendas (`es` via NLLB-200). | `POST /v1/voice/jobs` + `/v1/projects/{p}/shorts/{s}/captions` |
| *"Renomeie o melhor corte do meu último projeto para 'O momento' e renderize os cortes que ainda não foram renderizados."* | Mutação de metadados de corte + disparo de renderização em lote. | `PATCH /v1/shorts/{id}` + `POST /v1/renders` |
| *"Faça 3 capas com IA para o melhor corte do meu último projeto e me deixe escolher uma."* | Extração de contexto/frame do corte + geração de 3 variações de thumbnail no Estúdio de Imagens. | `POST /v1/ai-usage/image-flows` |
| *"Agende os 5 melhores cortes do meu último projeto no TikTok e no YouTube, um por dia às 18h."* | Criação de plano de agendamento multi-rede para 5 dias consecutivos às `18:00 America/Sao_Paulo`. | `POST /v1/publishing/plan` + `POST /v1/publishing/operations` |
| *"Quais campeonatos de cortes estão abertos e como foram meus posts nos últimos 30 dias?"* | Consulta ao marketplace de campeonatos ativos + métricas de desempenho de posts e ganhos CPM. | `GET /v1/championships?active=true` + `GET /v1/social/posts` |

---

### 1.2. WebMCP Bridge no Navegador (`https://app.realoficial.com.br/.webmcp/bridge.js`)
Além do servidor MCP remoto no backend, a engenharia reversa revelou o carregamento de um arquivo JavaScript dedicado em todas as páginas da aplicação: `https://app.realoficial.com.br/.webmcp/bridge.js`.

A análise do código-fonte de `bridge.js` mostra uma implementação completa da especificação **WebMCP (`navigator.modelContext`)**, permitindo que agentes de navegador (extensões de IA, navegadores agênticos ou o próprio DevTools) descubram e executem ferramentas diretamente no contexto da aba aberta:

* **Registro de Tool-Packs Estáticos e Dinâmicos (`buildRegistry(packs)`)**:
  * O script organiza ferramentas do DOM/aplicação em *Tool-Packs* (`{ name, tools, handlers, dynamic }`), validando que todo descritor de ferramenta (`tool.name`) possui um `handler` correspondente e aplicando um limite de segurança de **`MAX_TOTAL_TOOLS = 200`**.
* **Parser Nativo de Credenciais de Conteúdo C2PA / CBOR (`src/bridge/packs/c2pa/cbor.ts`)**:
  * O arquivo `bridge.js` inclui um decodificador binário **CBOR (RFC 8949)** completo (`CborDecoder`, com proteção contra aninhamento profundo `depth > 256` e limite de `MAX_INDEFINITE_BYTES = 16 MB`) dentro do pacote `src/bridge/packs/c2pa/`.
  * **Por que isso existe?** O padrão **C2PA (*Coalition for Content Provenance and Authenticity*)** embute manifestos criptográficos assinados (codificados em CBOR dentro de caixas JUMBF) em imagens e vídeos gerados por IA (como os gerados pelos modelos da OpenAI `GPT Image`, Google `Veo`/`Nano Banana` e outros). O pacote `c2pa` do `bridge.js` permite inspecionar e verificar os metadados de proveniência C2PA de mídias diretamente no navegador.

---

## 2. Engenharia Reversa Completa da Stack Full-Stack

A tabela abaixo consolida toda a infraestrutura de software, hardware e serviços de terceiros identificada na investigação dos cabeçalhos HTTP, payloads de rede e dos 156 pacotes JavaScript (`/_next/static/chunks/*.js`):

| Camada | Tecnologia / Provedor | Evidências Técnicas Extraídas |
| :--- | :--- | :--- |
| **Framework Frontend** | **Next.js `16.2.12`** (App Router + React Server Components + **Turbopack**) | Variável global `window.next.version = "16.2.12"`, runtime `turbopack-2mm9pvsj8-y2v.js`, query string de deploy Cloudflare `?dpl=cf-43786718980-1`. |
| **Motor de Vídeo Client-Side** | **`@remotion/player`** + **WebCodecs API** + **Three.js** + **SVG Filters** | Variáveis internas `_remotionInternalStack`, `remotion_inputProps`, `window.remotion_proxyPort`, `OffthreadVideo`, `VideoDecoder`, projeção 3D e filtros de *motion blur* a 30 fps. |
| **UI, Grafo & DevTools** | **Tailwind CSS** + **Radix UI** + **React Flow (`@xyflow/react`)** + **React Grab / React Scan** | Chunks contendo primitivos Radix, atribuição `https://reactflow.dev` (usado no Canvas de Vídeo/Imagem `/ai-videos/canvas/new`) e instrumentação `react-grab.com`. |
| **Framework Backend** | **Laravel 10/11 (PHP 8.x)** | IDs em **ULID de 26 caracteres** (`01m7jv8x87wpr20kbrffn9nfqm`, nativo de `HasUlids` do Laravel), paginação Eloquent (`current_page`, `per_page`, `data`) e mensagens de exceção de rota do Symfony/Laravel (`"The GET method is not supported for route api/v1/templates. Supported methods: POST."`). |
| **API Gateway & Cloud** | **AWS API Gateway (`us-east-1`)** + **Cloudflare WAF / CDN** | Header de resposta `apigw-requestid` em todas as chamadas para `api.realoficial.com.br`, protegido por proxy Cloudflare. |
| **Storage & Entrega de Mídia** | **AWS S3 (`realoficial.s3`)** + **Cloudflare R2 & Polish (`cdn.realoficial.com.br`)** | URLs pré-assinadas de upload (`/v1/project-video-uploads`), cabeçalho `cf-polished: webp_bigger` convertendo imagens para WebP na borda, acervo `brainrots_30s` e `what-if/templates`. |
| **Transcrição & Tradução** | **Whisper (ASR)** + **Meta NLLB-200** | Endpoint `/v1/subtitle-translation-languages` retornando mais de 200 códigos BCP-47 com sufixo de script ISO-15924 (`ace-Latn`, `ace-Arab`, `arb`, `arz`, `ayr`, `azb`), assinatura exata do modelo **No Language Left Behind (NLLB-200)** da Meta AI. |
| **Síntese de Voz & Dublagem** | **ElevenLabs API** + Pipeline de Clonagem Instantânea (10s) | Vozes nativas no `/real-fantasia` (`Sarah`, `Adam`, `Liam`, `Lily`, `Daniel`, `Brian`, `Bella`, `Charlie`) e clonagem com os primeiros 10s de fala limpa (`/v1/voice/*`). |
| **Gateways de Pagamento** | **Asaas** (PIX / BRL) + **Stripe** (Cartão / Internacional USD) | Campos `asaas_plan_id`, `stripe_intl_customer_id`, `stripe_account: "intl"` em `/v1/payment/plans` e `/v1/user`. |
| **Suporte & Atendimento** | **Chatwoot Self-Hosted** (`https://clientezza.codari.com.br`) | Integração com identidade HMAC verificada (`chatwoot_identity` em `/v1/user`) apontando para o domínio corporativo `codari.com.br` (empresa desenvolvedora: **Codari**). |
| **Observabilidade & Erros** | **Sentry (`@sentry/nextjs` `10.75.3`)** | DSN `https://f7a6956ea27c07c1fad3b87850302e74@o4509596426895360.ingest.us.sentry.io/4509885719838720` e rota de teste `/test-sentry`. |
| **Afiliados & Atribuição** | **FirstPromoter** + **GTM / GA4 / Meta / TikTok / OpenAI Pixels** | Script `cdn.firstpromoter.com/fpr.js` (`cid: 'arairczz'`), GTM `GTM-P6TPC55M`, GA4 `G-5SEWD4566M`, Meta Pixel `779297688384053`, 4 TikTok Pixels e **OpenAI Pixel** (`bzrcdn.openai.com/sdk/oaiq.min.js`). |

---

## 3. Mapa Completo de Rotas Frontend e Endpoints REST (`/api/v1/*`)

### 3.1. Todas as Rotas de Páginas do Frontend (`app.realoficial.com.br`)
Organizadas por domínio funcional (incluindo rotas ocultas de debug e webviews mobile):

| Domínio | Rotas Mapeadas nos Bundles JS |
| :--- | :--- |
| **Core & Criação de Cortes** | `/dashboard`, `/home`, `/create-project`, `/create-project?type=viral`, `/criar-projeto`, `/reframe-projeto`, `/projects`, `/projects?view=lives`, `/projects?new=empty`, `/projetos`, `/lives`, `/editor`, `/editor/[id]`, `/mobile/editor/[id]`, `/embed/[id]` |
| **Estúdio de Vídeo IA & Fantasia** | `/real-fantasia`, `/ai-videos`, `/ai-videos?pick=apps`, `/ai-videos/canvas/new`, `/text-to-video` |
| **Estúdio Xablau & Avatares** | `/ai-studio`, `/ai-studio/real-xablau`, `/ai-studio/xablau-lite`, `/ai-studio/trends`, `/ai-studio/avatars`, `/ai-studio/avatars?create=character`, `/ai-studio/character`, `/ai-studio/results`, `/ai-studio/results?type=xablau` |
| **Imagens, Carrosséis & Thumbs** | `/ai-images`, `/ai-images/new`, `/carousel`, `/carousel/new`, `/yt-thumb` |
| **Voz & Dublagem** | `/voice`, `/dubbing/consent` |
| **Marca, Templates & Biblioteca** | `/brand-kit`, `/brand-kit/new`, `/templates`, `/templates/new`, `/renders` (`?view=cuts`, `xablaus`, `fantasia`, `ai-videos`, `images`, `projects`, `files`), `/renderizacoes`, `/library`, `/content-hub`, `/catalog`, `/showcase`, `/explorar` |
| **Publicação, Launchers & Trends** | `/schedule`, `/agendamento`, `/agendamento?view=launcher`, `/launcher`, `/launcher-preview`, `/publish`, `/publish/bulk`, `/publicar`, `/publicar/lote`, `/redes-sociais`, `/social-media`, `/trends` (`/audios`, `/hashtags`, `/videos`, `/favorites`), `/analytics` |
| **Ganhar, Campeonatos & Jogos** | `/ganhar`, `/campeonatos`, `/campeonatos?view=earnings`, `/rewards`, `/forum`, `/forum?view=quests`, `/forum?view=referral`, `/quests`, `/convidar`, `/corte-ninja` |
| **Agentes IA (MCP) & Auth** | `/connect-ai`, `/oauth/consent`, `/auth/sign-in`, `/auth/whatsapp`, `/auth/apple/complete`, `/auth/forgot-password`, `/auth/reset-password`, `/session-entry` |
| **Financeiro, Conta & Workspaces** | `/billing` (`?tab=plans`, `?tab=packages`), `/billing/thank-you`, `/financeiro`, `/financeiro/obrigado`, `/reembolso`, `/settings`, `/workspaces`, `/workspaces?new=1`, `/workspace/accept`, `/support` |
| **Webviews (App Mobile)** | `/webview`, `/webview/create-project`, `/webview/projects`, `/webview/reframe-projeto`, `/webview/renders`, `/webview/video-onboarding` |
| **Rotas Internas de Debug** | `/debug/ae-captions-compare`, `/debug/auto-cta`, `/debug/camera-3d-captions`, `/debug/watermark-preview`, `/docs/caption-templates`, `/test-sentry`, `/maintenance` |

### 3.2. Catálogo Consolidado de Endpoints REST (`https://api.realoficial.com.br/api/v1/*`)

| Grupo | Endpoints REST Identificados |
| :--- | :--- |
| **Usuário, Auth & Workspaces** | `GET /v1/user`, `PUT /v1/profile`, `POST /v1/user/token/rotate`, `POST /v1/updateLanguage`, `POST /v1/updatePassword`, `DELETE /v1/user/deleteAccount`, `GET /v1/user/email-preferences-link`, `GET /v1/account/retention`, `GET /v1/workspaces`, `POST /v1/workspace`, `POST /v1/workspace/invites`, `POST /v1/workspace/leave`, `DELETE /v1/workspace/members/{id}` |
| **Projetos, Cortes & FastPass** | `POST /v1/videoMetadata`, `POST /v1/videoMetadata?isReframe=true`, `POST /v1/createShorts`, `GET /v1/projects`, `POST /v1/projects/{id}/move-workspace`, `GET /v1/projects/{id}/transcription`, `GET/PUT /v1/projects/{p}/shorts/{s}/captions`, `GET /v1/projects/for-publish`, `GET /v1/shorts/for-publish`, `POST /v1/shorts/{id}/suggest-description`, `GET /v1/renders`, `GET /v1/fastpass/me`, `POST /v1/fastpass/skip-queue`, `POST /v1/project-video-uploads`, `POST /v1/imported-video-uploads`, `POST /v1/media-asset-uploads`, `POST /v1/media-transcriptions`, `GET /v1/editor/clipboard-assets` |
| **Lives em Tempo Real** | `GET /v1/lives/public`, `GET /v1/lives/monitors`, `POST /v1/lives/monitor`, `DELETE /v1/lives/monitors/{id}` |
| **Estúdio IA (Vídeo, Imagem, Xablau, Fantasia, Avatares)** | `GET/POST /v1/what-if`, `GET /v1/ai-usage/video/models`, `GET /v1/ai-usage/image/models`, `GET /v1/landing/video-pricing`, `GET /v1/landing/image-pricing`, `GET/POST /v1/ai-usage/video`, `GET/POST /v1/ai-usage/video-flows`, `GET/POST /v1/ai-usage/image-flows`, `GET /v1/ai-usage/video/lite-queue`, `GET /v1/ai-usage/video/xablau-trends`, `GET/POST /v1/ai-avatars`, `POST /v1/ai-avatars/designer`, `GET/POST /v1/carousels`, `POST /v1/carousels/{id}/duplicate` |
| **Estúdio de Voz & Legendas** | `GET /v1/voice/overview`, `GET/POST /v1/voice/voices`, `GET/POST /v1/voice/jobs`, `GET/POST /v1/voice/assets`, `GET /v1/dubbing/languages`, `POST /v1/dubbing/consent`, `GET /v1/subtitle-translation-languages`, `GET /v1/user/caption-styles` |
| **Templates, Brand Kit & Biblioteca** | `GET/POST /v1/brand-kits`, `GET /v1/readonly/brand-kits`, `POST /v1/templates`, `GET /v1/templates/mine`, `GET /v1/templates/public`, `POST /v1/templates/{id}/copy`, `POST /v1/templates/{id}/publish`, `POST /v1/templates/{id}/unpublish`, `POST /v1/templates/{id}/use`, `GET/POST /v1/library/folders`, `GET/POST /v1/library/items`, `GET /v1/library/public/items` |
| **Publicação, Redes & Launchers** | `GET /v1/publishing/policy`, `POST /v1/publishing/preflight`, `POST /v1/publishing/plan`, `GET/POST /v1/publishing/operations`, `GET /v1/publishing/events`, `GET/POST /v1/launchers`, `GET/POST /v1/launchers/{id}/items`, `POST /v1/launchers/{id}/items/{itemId}/retry`, `POST /v1/launchers/{id}/items/retry-failed`, `GET /v1/social/accounts`, `POST /v1/social/connect`, `GET /v1/social/accounts/slots`, `POST /v1/social/accounts/slots/purchase`, `GET/POST /v1/social/posts`, `GET/POST /v1/trends/favorites`, `GET /v1/dashboard/analytics/youtube/post/{id}/daily`, `GET /v1/dashboard/analytics/posts/{id}/sentiment` |
| **Campeonatos & Gamificação** | `GET /v1/championships`, `GET /v1/championships/ended`, `POST /v1/championships/{id}/register`, `GET /v1/championships/{id}/ranking`, `GET /v1/championships/{id}/credit-ranking`, `GET/POST /v1/championships/{id}/submissions`, `POST /v1/championships/{id}/submissions/scrape/{subId}`, `GET /v1/championships/my-participations`, `GET /v1/championships/my-cpm-earnings`, `POST /v1/championships/{id}/cpm/request-payout`, `POST /v1/championships/my-cpm-earnings/withdraw-ended`, `GET /v1/championships/achievements`, `POST /v1/championships/creation-requests`, `POST /v1/social-accounts/manual/verify`, `GET /v1/quests`, `GET /v1/check-in/status`, `POST /v1/check-in`, `GET /v1/check-in/history`, `POST /v1/roulette/spin`, `GET/POST /v1/corte-ninja` |
| **Financeiro, MCP & Telemetria** | `GET /v1/payment/plans`, `POST /v1/payment/checkout`, `POST /v1/payment/promo`, `GET /v1/payment/subscription/current`, `POST /v1/payment/subscription/upgrade`, `POST /v1/payment/subscription/cancel`, `POST /v1/payment/subscription/resume`, `POST /v1/payment/subscription/portal`, `POST /v1/billing/credit-recharge/quote`, `GET /v1/billing/pending-conversions`, `GET /v1/billingHistory`, `GET /v1/pendingDeposits`, `GET/DELETE /v1/mcp/grants`, `GET /v1/referral`, `POST /v1/track/event`, `POST /v1/track/claim` |

---

## 4. Plano Diretor de Evolução para o AutoClips (Matriz Impacto × Esforço)

O **AutoClips** já supera o Real Oficial em várias frentes críticas para quem opera canais próprios sérios:
1. **Custo Marginal Zero**: Roda localmente na sua **RTX 5060** (faster-whisper CUDA + NVENC + Chatterbox TTS) e no **Mac** (mlx-whisper + VideoToolbox + Kokoro), economizando de R$ 1.200 a R$ 24.000/ano em assinaturas e créditos.
2. **Formatos de Alta Monetização**: Enquanto o Real Oficial foca quase exclusivamente em vídeos curtos de 30–60s, o AutoClips produz **vídeos longos (8 a 12 min)** com capítulos e frases-ponte (`partes[].ponte`) e **compilados temáticos de 18 a 28 min** (`compilado.py`), além de documentários completos no módulo **Dark** (`autoclips dark`, canal **Ruptura**).
3. **Integração Nativa com Monetização de Produtos (`Garimpo`)**: O AutoClips detecta produtos citados na fala e injeta automaticamente na descrição e no comentário fixado (`dlc_garimpo.py`), gerando receita direta sem depender de pools de terceiros.

Para absorver o que o Real Oficial tem de melhor na sua engenharia visual e operacional, abaixo está a **Matriz de Priorização Técnica** para o roadmap do AutoClips:

```mermaid
flowchart TB
    subgraph Q1["🔥 Prioridade 1: Alto Impacto & Baixo Esforço (Quick Wins)"]
        P1["1. Geometrias 'Branco Podpah' e 'Choquei' no edit.py"]
        P2["2. Catálogo de Presets Visuais (Estilo Real Fantasia) no dark/"]
        P3["3. Legenda '3D Inclinado' abaixo do queixo (Pillow Extrusion)"]
        P4["4. Preflight de Publicação (T - 10 min) no agendamento.py"]
    end

    subgraph Q2["🚀 Prioridade 2: Alto Impacto & Médio Esforço (Diferenciais Virais)"]
        P5["5. Legenda 'Presença 3D' atrás do apresentador nos 4s do Gancho (rembg)"]
        P6["6. Modo Vigiar Live (HLS chunking + faster-whisper RTX 5060)"]
        P7["7. Servidor MCP Local do AutoClips (autoclips-mcp via stdio/SSE)"]
    end

    subgraph Q3["🛠️ Prioridade 3: Médio Impacto & Baixo Esforço (Qualidade de Vida)"]
        P8["8. B-Roll / Retenção Split-Screen para câmeras estáticas"]
        P9["9. Taxa de Engajamento + Sentimento de Comentários em metricas.py"]
    end

    Q1 --> Q2 --> Q3
```

### Tabela Detalhada de Implementação no AutoClips

| Prioridade | Recurso Inspirado no Real Oficial | Onde Entrará no Código do AutoClips | Esforço Estimado | Como Implementar na Prática |
| :---: | :--- | :--- | :---: | :--- |
| **P1 (Quick Win)** | **Geometrias Editoriais (`Branco Podpah` e `Choquei`)** | `src/autoclips/edit.py` + `config.yaml` | **Baixo** (1 dia) | Adicionar modos de enquadramento no `edit.py`: cabeçalho branco superior `1080x600` com o texto do gancho + emoji centralizado (`podpah_branco`), ou imagem/frame no topo + tarja colorida sobreposta na divisa com o vídeo (`choquei`). |
| **P1 (Quick Win)** | **Presets de Direção de Arte no Módulo Dark (Estilo *Real Fantasia*)** | `src/autoclips/dark/roteiro.py` + `dark/imagens.py` + `config.yaml` | **Baixo** (1 dia) | Criar dicionário de presets estéticos (`diorama_3d`, `quadrinho_noir`, `xilogravura`, `planta_tecnica`, `nanquim_dourado`) que padroniza paleta, textura e iluminação em todas as cenas do vídeo dark. |
| **P1 (Quick Win)** | **Legenda "3D Inclinado" (`tilted-3d`) abaixo do queixo** | `src/autoclips/edit.py` (`Captions`) | **Baixo** (1–2 dias) | Desenhar 16–18 camadas deslocadas do texto no Pillow na cor de sombra/extrusão antes da face frontal, aplicar inclinação (`±12°` alternando conforme quem fala) e posicionar logo abaixo do `y_max` do rosto rastreado. |
| **P1 (Quick Win)** | **Preflight `T - 10 min` na Agenda** | `src/autoclips/agendamento.py` + `publish.py` | **Baixo** ( meio dia) | 10 minutos antes de um envio agendado ao YouTube, validar existência do MP4/miniatura e renovar o token OAuth2; se falhar, emitir alerta imediato em `alertas.py`. |
| **P2 (Alto Valor)** | **Legenda "Presença 3D" (`camera-presence-3d`) atrás da pessoa no Gancho** | `src/autoclips/edit.py` + `.venv/bin/rembg` | **Médio** (2–3 dias) | Aplicar apenas nos **primeiros 3 a 4 segundos do corte** (no título/gancho inicial): extrair máscara da pessoa com `rembg` (`u2net_human_seg` na RTX 5060) e compor `Quadro Original -> Texto 3D Gigante -> Pessoa Recortada`. |
| **P2 (Alto Valor)** | **Corte de Lives Quase em Tempo Real (`vigiar-live`)** | `src/autoclips/pipeline.py` + `yt.py` | **Médio** (2–3 dias) | Como PrimoCast, Os Sócios e Irmãos Dias transmitem ao vivo, capturar blocos de 10–15 min da live em andamento e transcrever na RTX 5060 com `faster-whisper`, deixando os cortes prontos na aba **Revisar** assim que a live encerrar. |
| **P2 (Alto Valor)** | **Servidor MCP Nativo do AutoClips (`autoclips mcp`)** | `src/autoclips/mcp_server.py` + `cli.py` | **Médio** (2 dias) | Expor as funções do AutoClips (`status`, `descobrir`, `processar`, `aprovar`, `coletar`, `dark`) como um servidor MCP local via `FastMCP` (Python), permitindo acionar ferramentas tipadas diretamente pelo Claude Code / Claude Desktop sem precisar invocar comandos bash brutos. |
| **P3 (Opcional)** | **Análise de Engajamento e Sentimento dos Comentários** | `src/autoclips/metricas.py` + `aprendizado.py` | **Baixo** (1 dia) | Calcular taxa de engajamento $(\text{Likes} + \text{Comentários})/\text{Views}$ na aba **Resultados** e resumir os comentários do público via `claude -p` para retroalimentar o `aprendizado.py`. |
