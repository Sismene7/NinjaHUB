# 10. Brand Kit, Editor de Templates, Biblioteca, Agendamento, Launchers, Trends e Viralytics

**Escopo deste documento:** Análise profunda do ecossistema de pós-produção, retenção de ativos, distribuição multi-rede e inteligência de tendências da plataforma Real Oficial (`app.realoficial.com.br`), cobrindo as rotas `/brand-kit`, `/templates`, `/renders`, `/schedule`, `/agendamento?view=launcher`, `/redes-sociais`, `/trends` e `/analytics`, além de diretrizes práticas de adaptação para o **AutoClips**.

---

## 1. Estratégia de Lock-in (Retenção, Custo de Troca e Upsell)

Enquanto ferramentas de *clipping* tradicionais sofrem com alto *churn* (o usuário assina por um mês, corta seus vídeos, baixa os MP4s e cancela), o Real Oficial estruturou quatro pilares de **Lock-in (aprisionamento estratégico)** que transformam a plataforma no centro de operação diária do canal, elevando drasticamente o custo de troca (*switching cost*) e criando alavancas de receita recorrente incremental (*Expansion MRR*):

```mermaid
flowchart LR
    subgraph LockIn["Pilares de Retenção e Lock-in (Real Oficial)"]
        BK["1. Brand Kit & Templates JSON\n(/brand-kit, /v1/templates)\nIdentidade visual proprietária"]
        LIB["2. Biblioteca Efêmera\n(/renders, /v1/library/*)\n3 dias (Grátis) vs. 30 dias (Pago)"]
        LAU["3. Launchers (Autopilot)\n(/v1/launchers)\nFilas contínuas de postagem"]
        SLOTS["4. Vagas de Redes Sociais\n(/v1/social/accounts/slots/purchase)\nUpsell de +225 créd / 30 dias"]
    end

    BK -->|"Cortes já saem no layout da marca"| LIB
    LIB -->|"Expiração força assinatura contínua"| LAU
    LAU -->|"Demanda múltiplas contas conectadas"| SLOTS
    SLOTS -->|"Consome créditos mensais"| Recarga["Recarga / Upgrade de Plano"]
```

### 1.1. A Regra de Expiração de Armazenamento (`3 dias` vs. `30 dias`)
Na rota `/projects` e em `/billing?tab=packages`, a plataforma explicita uma regra de negócio implacável:
> *"Sem plano, seus projetos ficam só 3 dias (30 com plano). Créditos não são armazenamento."*

* **Constante identificada no bundle JS**: `PAID_CONTENT_STORAGE_DAYS = 30`.
* **Implicação econômica e psicológica**:
  * Mesmo que um usuário compre um **Pacote Avulso de Créditos** (ex.: 2.500 créditos via PIX) sem assinar um plano mensal recorrente (`Lite`, `Creator`, `Viral` ou `Business`), seus projetos continuam sujeitos à política de expiração curta caso não haja assinatura ativa, e os pacotes avulsos **não liberam** o ecossistema completo de retenção.
  * Além disso, cortes gerados no plano gratuito possuem marca d'água embutida (`should_show_watermark: true`, `has_watermark_removal_entitlement: false`). A assinatura de qualquer plano remove a marca d'água retroativamente dos projetos vivos, enquanto pacotes avulsos exigem reexportação manual de cada corte (`"Os pacotes removem a marca d'água, mas só dos cortes exportados de novo depois da compra"`).

### 1.2. Venda de Vagas Extras de Redes Sociais (`social_account_slots`)
Cada plano possui uma trava rígida de contas sociais conectadas (`max_social_accounts`):
* **Grátis**: `0` vagas
* **Lite (R$ 59,90/mês)**: `1` vaga (obriga o usuário a escolher entre TikTok, YouTube Shorts ou Instagram Reels, ou comprar vagas extras!)
* **Creator (R$ 99,90/mês)**: `3` vagas (cobre 1 canal em 3 redes: YouTube + TikTok + Instagram)
* **Viral (R$ 149,90/mês)**: `6` vagas (cobre 2 canais em 3 redes)
* **Business (R$ 2.000,00/mês)**: `100` vagas (operações em escala / fazendas de canais dark e cortes)

Quando o criador precisa conectar mais uma conta sem fazer upgrade de plano, a plataforma oferece o aluguel de **Vaga Extra (`CONTA EXTRA`)** em `/redes-sociais` via `POST /v1/social/accounts/slots/purchase`:

```json
{
  "social_account_slots": {
    "base_limit": 0,
    "active_extra_slots": 0,
    "total_limit": 0,
    "connected_accounts": 0,
    "remaining_slots": 0,
    "quota_free_platforms": [],
    "official_limits": [],
    "unit_cost_credits": 225,
    "list_cost_credits": 450,
    "promo_percent": 50,
    "duration_days": 30,
    "auto_renew": false,
    "purchase_eligible": true,
    "can_purchase": false,
    "slots": []
  }
}
```

* **Engenharia de Preço do Upsell**:
  * Cada vaga adicional custa **225 créditos por 30 dias** (ancorada com "50% OFF" sobre o preço de tabela de 450 créditos).
  * Ao valor base de R$ 0,04/crédito, cada conta social extra custa **R$ 9,00/mês** pagos diretamente com o saldo de créditos do usuário — drenando o saldo que seria usado para cortar vídeos e forçando recargas adicionais ou o upgrade do plano `Lite` (1 vaga) para o `Creator` (3 vagas).

### 1.3. Launchers e Autopilot (`autopilotLauncherId`)
O terceiro mecanismo de retenção são os **Launchers** (`/agendamento?view=launcher`, endpoint `/v1/launchers`). Em vez de agendar vídeo por vídeo escolhendo data e hora, o usuário cria uma **fila perpétua de autopostagem** (ex.: *"Canal de Cortes Negócios — Todos os dias às 12h, 18h e 21h no TikTok e Shorts"*).
* Ao criar um projeto de cortes em `/v1/createShorts`, o payload aceita o parâmetro `autopilotLauncherId`.
* Assim que a IA termina de gerar os cortes do vídeo longo, os clipes já entram automaticamente na esteira do Launcher para os próximos dias. Cancelar a assinatura significa interromper a fila de postagem automática de todos os canais.

---

## 2. Arquitetura do Brand Kit e Editor de Templates (`/brand-kit`, `/templates`)

As rotas `/brand-kit` e `/templates` redirecionam para a central **Marca e Modelos**, apoiada pelos endpoints:
* `GET /v1/brand-kits` e `GET /v1/readonly/brand-kits` (autenticado via `read_only_token` para o worker de renderização Remotion ler o kit da marca durante o SSR).
* `POST /v1/templates`, `GET /v1/templates/mine`, `GET /v1/templates/public`.
* Ações de ciclo de vida do template:
  * `POST /v1/templates/{id}/use`
  * `POST /v1/templates/{id}/copy`
  * `POST /v1/templates/{id}/publish`
  * `POST /v1/templates/{id}/unpublish`

### 2.1. Schema JSON Composicional de Templates (`elements`)
Diferente de editores que salvam apenas um overlay PNG fixo, o Editor de Templates do Real Oficial armazena uma árvore de cena vetorial/composicional serializada em JSON dentro da propriedade `data`. Essa árvore é interpretada tanto pelo player no navegador (`@remotion/player`) quanto pelos workers de renderização (`Remotion SSR`).

As coordenadas no objeto `rect` (`x`, `y`, `width`, `height`) são expressas em **porcentagem da tela (`0` a `100`)**, permitindo valores negativos (sangria/bleed para fora do canvas, ex.: `x: -11`) e larguras superiores a 100% (`width: 118` ou `162` para dar zoom/crop em camadas de imagem ou vídeo).

| Propriedade | Tipo | Aplicável a (`kind`) | Descrição Técnica |
| :--- | :--- | :--- | :--- |
| `id` | `string` | Todos | Identificador único da camada no canvas (ex.: `video-slot-mtbenve7-5`, `shape-mtbesfqa-7`). |
| `kind` | `enum` | Todos | Tipo do elemento: `video-slot`, `image`, `shape` ou `text`. |
| `rect` | `object` | Todos | Caixa delimitadora percentual `{ x: number, y: number, width: number, height: number }`. |
| `zIndex` | `integer` | Todos | Ordem de empilhamento das camadas (`0` = fundo, crescente para o topo). |
| `opacity` | `float` | Todos | Transparência da camada (`0.0` a `1.0`). |
| `rotation` | `float` | Todos | Rotação em graus (`0` a `360` ou valores negativos). |
| `borderRadius` | `float` | Todos | Arredondamento dos cantos da caixa do elemento. |
| `lockAspectRatio` | `boolean` | `video-slot`, `image` | Trava a proporção original ao redimensionar no editor visual. |
| `crop` / `fit` | `string` | `video-slot`, `image` | Modo de preenchimento da mídia (`"cover"`, `"contain"`, `"fill"`). |
| `mask` | `string` | `video-slot` | Máscara geométrica aplicada ao slot de vídeo (`"none"`, círculo, arredondado). |
| `backgroundBlur` | `float` | `video-slot` | Nível de desfoque gaussiano aplicado ao fundo quando o vídeo não preenche o slot. |
| `src` | `string (URL)` | `image` | URL do ativo estático no CDN (`https://cdn.realoficial.com.br/templates/{id}/{uuid}.png`). |
| `shape` / `fill` | `string` | `shape` | Primitiva geométrica (`"rect"`, `"circle"`) e cor de preenchimento hexadecimal (ex.: `"#8441FF"`). |

### 2.2. Payload Real Capturado: `template-vicecentral` (`/v1/templates/public`)
Abaixo está o payload real retornado pela API `GET /v1/templates/public` para o template público `template-vicecentral` (ID `01m11dbx3s5b4b44wzdshvera5`), que implementa um layout estilo página de notícias/fofoca (similar a *Vice Central* / *Choquei*), com imagem superior, vídeo na metade inferior, tarja roxa `#8441FF` no meio e manchete de texto sobreposta:

```json
{
  "id": "01m11dbx3s5b4b44wzdshvera5",
  "user_id": "01m0gjz2q7zm73pf2ckk7afxef",
  "source_template_id": null,
  "forked_from_seed_id": null,
  "name": "template-vicecentral",
  "description": null,
  "data": {
    "meta": {
      "name": "template-vicecentral"
    },
    "format": "vertical",
    "elements": [
      {
        "id": "video-slot-mtbenve7-5",
        "crop": "cover",
        "kind": "video-slot",
        "mask": "none",
        "rect": {
          "x": -11,
          "y": 42,
          "width": 118,
          "height": 59
        },
        "zIndex": 0,
        "opacity": 1,
        "rotation": 0,
        "borderRadius": 0,
        "backgroundBlur": 0,
        "lockAspectRatio": true
      },
      {
        "id": "image-mtbehld2-1",
        "fit": "cover",
        "src": "https://cdn.realoficial.com.br/templates/01m11dbx3s5b4b44wzdshvera5/3c441061-27ab-4ef2-9045-7a8ce8e9afed.png",
        "kind": "image",
        "rect": {
          "x": 0,
          "y": 62,
          "width": 162,
          "height": 39.5
        },
        "zIndex": 1,
        "opacity": 1,
        "rotation": 0,
        "borderRadius": 0,
        "lockAspectRatio": false
      },
      {
        "id": "image-mtbers9k-6",
        "fit": "cover",
        "src": "https://cdn.realoficial.com.br/templates/01m11dbx3s5b4b44wzdshvera5/77e0971f-73c1-4df3-8fff-6768f34090ab.jpg",
        "kind": "image",
        "rect": {
          "x": 0,
          "y": 0,
          "width": 101,
          "height": 42
        },
        "zIndex": 2,
        "opacity": 1,
        "rotation": 0,
        "borderRadius": 0,
        "lockAspectRatio": false
      },
      {
        "id": "shape-mtbesfqa-7",
        "fill": "#8441FF",
        "kind": "shape",
        "rect": {
          "x": -2,
          "y": 31,
          "width": 106,
          "height": 11
        },
        "shape": "rect",
        "zIndex": 3,
        "opacity": 1,
        "rotation": 0,
        "borderRadius": 0
      },
      {
        "id": "text-mtbg6qms-8",
        "kind": "text",
        "rect": {
          "x": 1,
          "y": 33,
          "width": 98,
          "height": 8
        },
        "zIndex": 4,
        "opacity": 1,
        "rotation": 0
      }
    ]
  }
}
```

**Análise da Composição Visual (`zIndex 0 -> 4`)**:
1. **`zIndex: 0` (`video-slot`)**: Ocupa a metade inferior da tela (`y: 42%` até `101%`, `height: 59%`), com sangria horizontal (`x: -11%`, `width: 118%`) para preencher toda a largura sem bordas pretas.
2. **`zIndex: 1` (`image` PNG)**: Vinheta/gradiente sombreado (`3c441061...png`) sobre a parte inferior do vídeo (`y: 62%`, `height: 39.5%`) para dar contraste às legendas animadas e à marca da página.
3. **`zIndex: 2` (`image` JPG)**: Foto de contexto/notícia no topo (`y: 0%` a `42%`).
4. **`zIndex: 3` (`shape` rect `#8441FF`)**: Tarja roxa na transição entre a imagem do topo e o vídeo (`y: 31%`, `height: 11%`).
5. **`zIndex: 4` (`text`)**: Caixa de texto do gancho/manchete (`y: 33%`, `width: 98%`) exatamente dentro da tarja roxa.

---

## 3. Biblioteca Unificada de Ativos (`/renders` e `/v1/library/*`)

A rota `/renders` (chamada na navegação principal de **Biblioteca**) consolida todos os artefatos produzidos ou enviados pelo usuário no workspace, apoiada pelos endpoints `/v1/renders`, `/v1/library/folders`, `/v1/library/items` e `/v1/library/public/items`.

### 3.1. Sub-Visões (`?view=`) e Ações Rápidas Contextualizadas
A interface divide o acervo em 8 filtros (`views`), permitindo seleção múltipla com barra de ações em lote (*bulk actions bar*) no rodapé:

| Sub-visão (`/renders?view=...`) | Conteúdo Listado | Ações Diretas no Hover / Seleção em Lote |
| :--- | :--- | :--- |
| `Tudo` (`/renders`) | Visão agregada em carrosséis horizontais de todas as categorias abaixo. | Selecionar múltiplos, mover para pasta, excluir, agendar. |
| `Cortes` (`?view=cuts`) | Todos os cortes exportados a partir de projetos de vídeo longo ou lives. | Botões rápidos **Xablau** (manda o corte como vídeo-base para trocar o personagem no Real Xablau!) e **Usar** (abre no agendador/editor). |
| `Xablaus` (`?view=xablaus`) | Vídeos gerados pelo Real Xablau e Xablau Lite. | **Refazer com outro personagem** em 1 clique mantendo o mesmo vídeo-base. |
| `Fantasia` (`?view=fantasia`) | Vídeos narrados gerados pelo módulo Real Fantasia (`/v1/what-if`). | Baixar MP4, editar legendas, publicar agora ou enviar para Launcher/Agenda. |
| `Vídeos gerados` (`?view=ai-videos`) | Gerações do Estúdio de Vídeo IA (Apps, efeitos de câmera e Canvas livre). | Baixar, usar como B-roll no editor ou agendar. |
| `Imagens` (`?view=images`) | Projetos do Estúdio de Imagens IA e "Seu Personagem". | Usar como capa/thumbnail de corte, animar foto (`image-to-video`) ou baixar. |
| `Projetos` (`?view=projects`) | Vídeos brutos originais que deram origem aos cortes, do mais novo ao mais antigo. | Abrir lista de cortes do projeto, reprocessar com novo prompt. |
| `Arquivos` (`?view=files`) | Uploads brutos do usuário (`/v1/media-asset-uploads`: vídeos, imagens e áudios). | Organizar em pastas (`/v1/library/folders/{id}`) e reutilizar nos geradores. |

> [!TIP]
> **Conexão inteligente entre ferramentas ("Cortes -> Xablau"):** No card de qualquer corte na Biblioteca (`?view=cuts`), passar o mouse exibe um atalho direto para o **Xablau**. Isso permite que o usuário pegue um corte viral de terceiros recém-extraído e troque o rosto/corpo do apresentador pelo seu próprio Avatar IA antes de postar, evitando punições de "conteúdo reutilizado" no TikTok/Reels.

---

## 4. Arquitetura do Motor de Publicação (`publishing_v2`)

O sistema de agendamento e publicação em massa (`/schedule`, `/publish/bulk`, `/publicar/lote`) opera sobre a versão 2 do motor de publicação da plataforma (`publishing_v2`), composto por 5 endpoints centrais:
1. `GET /v1/publishing/policy` — Regras globais, janela temporal e prontidão dos subsistemas.
2. `POST /v1/publishing/preflight` — Validação prévia de formatos, duração, tokens OAuth e limites de cada rede social.
3. `POST /v1/publishing/plan` — Simulação e distribuição de horários para lotes de vídeos (*bulk scheduling*).
4. `GET / POST /v1/publishing/operations` — Criação, listagem e controle das operações de envio.
5. `GET /v1/publishing/events` — Log de eventos e transições de estado em tempo real.

### 4.1. Payload Real da Política de Publicação (`/v1/publishing/policy`)
```json
{
  "data": {
    "version": 2,
    "timezone": "America/Sao_Paulo",
    "horizon_days": 30,
    "server_now": "2026-11-16T19:07:11.212305Z",
    "min_scheduled_at": "2026-11-16T19:07:12.212455Z",
    "max_scheduled_at": "2026-12-16T19:07:11.212575Z",
    "max_batch_items": 100,
    "preflight_minutes": 10,
    "payload_retention_days": 30,
    "idempotency_retention_days": null,
    "can_publish": true,
    "readiness": {
      "operations": true,
      "launcher": true
    }
  }
}
```

**Parâmetros Arquiteturais Revelados pelo Payload**:
* **Horizonte Máximo (`horizon_days: 30`)**: O usuário pode agendar postagens para até **30 dias no futuro** (`max_scheduled_at` = `server_now + 30d`), valor intencionalmente alinhado com os **30 dias de retenção do arquivo de vídeo** no S3/R2 para assinantes (`payload_retention_days: 30`).
* **Agendamento em Massa (`max_batch_items: 100`)**: A rota `/publish/bulk` permite enfileirar até **100 publicações em uma única operação transacional**.
* **Janela de Preflight (`preflight_minutes: 10`)**: Exatamente **10 minutos antes** do horário agendado (`scheduled_at - 10min`), um worker executa o *preflight*: verifica se o token OAuth da conta social ainda é válido (renovando o `refresh_token` se necessário), confere se o arquivo MP4 já está renderizado no S3/R2 e inicia a transferência antecipada para os servidores da rede social.

### 4.2. Máquina de 9 Estados da Publicação (`/schedule`)
A inspeção da árvore de filtros em `/schedule` revelou todos os **9 estados possíveis** de uma operação no `publishing_v2`:

```mermaid
stateDiagram-v2
    [*] --> Rascunho: Criado sem horário confirmado
    [*] --> Agendado: Agendado (individual, lote ou Launcher)
    Rascunho --> Agendado: Usuário define data/hora
    Agendado --> FilaPausada: Usuário pausa Launcher ou conta perde vaga
    FilaPausada --> Agendado: Fila retomada
    Agendado --> PreparandoVideo: T - 10 min (Preflight Trigger)
    PreparandoVideo --> Enviando: Vídeo validado / Render SSR concluído
    Enviando --> AguardandoRede: Upload binário concluído (processamento no TikTok/IG/YT)
    AguardandoRede --> Publicado: Todas as redes confirmaram publicação
    AguardandoRede --> PublicadoParcialmente: Sucesso em >=1 rede, falha em outra(s)
    PreparandoVideo --> PrecisaDeAtencao: Erro de render ou arquivo expirado
    Enviando --> PrecisaDeAtencao: Token OAuth expirado / Rate limit da API
    AguardandoRede --> PrecisaDeAtencao: Vídeo rejeitado pela plataforma
    PublicadoParcialmente --> Enviando: Retry manual (/items/{id}/retry)
    PrecisaDeAtencao --> Enviando: Reconexão OAuth + Retry em lote (/retry-failed)
    Publicado --> [*]
```

| # | Estado na Interface | Significado Técnico no Backend (`publishing_v2`) |
| :--- | :--- | :--- |
| 1 | **`Rascunho`** | Registro de post criado com corte e copy definidos, mas aguardando confirmação de horário ou aprovação. |
| 2 | **`Agendado`** | Aguardando na fila temporal do banco/Redis até atingir a janela de `preflight_minutes` (T − 10 min). |
| 3 | **`Preparando vídeo`** | Worker de *preflight* acionado: garante que o MP4 final está renderizado e acessível no bucket S3/R2 e faz o *refresh* do token OAuth. |
| 4 | **`Enviando`** | Transferência ativa do stream binário de vídeo para a API de upload da plataforma (ex.: *Resumable Upload* do YouTube ou *Chunked Upload* do TikTok/Instagram Graph API). |
| 5 | **`Aguardando a rede`** | O binário já foi recebido pela rede social, mas o container de mídia ainda está em processamento assíncrono do lado da rede (muito comum no Instagram Reels e TikTok, onde o vídeo leva de 30s a 3min para virar público após o upload). |
| 6 | **`Publicado parcialmente`** | Quando um post é disparado simultaneamente para múltiplas redes (ex.: TikTok + Shorts + Reels) e obtém sucesso em parte delas, mas falha em ao menos uma. |
| 7 | **`Publicado`** | Estado terminal de sucesso: todas as redes retornaram o `post_id` / permalink público, que passa a ser monitorado pelo **Viralytics**. |
| 8 | **`Precisa de atenção`** | Estado de erro acionável (token revogado, limite diário da API atingido, vídeo fora de especificação). Habilita os endpoints `POST /v1/launchers/{id}/items/{itemId}/retry` e `POST /v1/launchers/{id}/items/retry-failed`. |
| 9 | **`Fila pausada`** | O item pertence a um **Launcher** pausado pelo usuário ou cuja conta social teve a vaga extra (`social_account_slots`) expirada. |

### 4.3. As 10 Redes Sociais Suportadas (`/redes-sociais`)
Na página `/redes-sociais` (endpoints `/v1/social/accounts`, `/v1/social/connect`), a plataforma suporta conexão OAuth2 direta para publicação em **10 redes**:
1. **YouTube** (YouTube Data API v3 — Shorts e vídeos longos)
2. **TikTok** (TikTok Content Posting API — Direct Post)
3. **Instagram** (Instagram Graph API — Reels e Carrosséis)
4. **Facebook** (Meta Graph API — Facebook Reels / Pages)
5. **X / Twitter** (X API v2 + Media Upload v1.1)
6. **LinkedIn** (LinkedIn Posts / Videos API)
7. **Threads** (Threads API da Meta)
8. **Reddit** (Reddit OAuth API — postagem em subreddits)
9. **Pinterest** (Pinterest API v5 — Video Pins)
10. **Bluesky** (AT Protocol — `app.bsky.feed.post` com blob de vídeo)

> [!NOTE]
> **Separação entre "Contas para Publicação" e "Contas para Campeonatos":** Na página `/redes-sociais`, há um banner específico: *"Vai enviar vídeos para um campeonato? Conectar conta para campeonatos"*. Enquanto contas de publicação consomem **Vagas (`social_account_slots`)** pagas, contas conectadas exclusivamente para auditar views de campeonatos (incluindo verificação manual por código na bio via `/v1/social-accounts/manual/verify`) não consomem vagas de agendamento.

---

## 5. Monitor de Trends (`/trends`) e Viralytics (`/analytics`)

### 5.1. Painel de Tendências (`/trends`, `/trends/hashtags`, `/trends/audios`, `/trends/videos`)
Diferente de `/ai-studio/trends` (que lista templates para o Xablau), a rota `/trends` é um **radar diário de tendências virais do TikTok e do YouTube** no Brasil, permitindo salvar itens em `/v1/trends/favorites`. O painel é atualizado diariamente e apresenta três rankings:

#### A. Top 20 Hashtags em Alta (`/trends/hashtags`)
Amostra real capturada em `/trends`:

| Posição | Hashtag | Plataforma | Visualizações Acumuladas | Volume de Vídeos | Variação Diária (Crescimento) |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **#1** | `#carnaval` | TikTok | `2.9B` | `365.3K vídeos` | `-66.7%` |
| **#2** | `#domingo` | TikTok | `31.1M` | `10.3K vídeos` | `-89.0%` |
| **#3** | `#onepiece` | TikTok | `172.7M` | `20.2K vídeos` | **`+127.3%`** |
| **#4** | `#sextafeira13` | TikTok | `9.0M` | `5.8K vídeos` | **`+733.3%`** |
| **#5** | `#luansantana` | TikTok | `91.1M` | `16.3K vídeos` | **`+88.7%`** |

#### B. Top 10 Músicas / Áudios em Alta (`/trends/audios`)
Amostra real capturada em `/trends`:

| Posição | Faixa / Áudio | Artista / Criador | Duração | Plataforma | Taxa de Crescimento |
| :---: | :--- | :--- | :---: | :---: | :---: |
| **#1** | *One Hit Wonder* | `@Se'Kret` | `1:00` | TikTok | **`+120.0%`** |
| **#2** | *DtMF* | `@Bad Bunny` | `1:00` | TikTok | **`+372.2%`** |
| **#3** | *Opalite* | `@Taylor Swift` | `0:42` | TikTok | `0.0%` |
| **#4** | *CARNAVAL* | `@Marina Sena` | `1:00` | TikTok | **`+3233.3%`** |
| **#5** | *Suspense, horror, piano and music box* | `@takaya` | `3:09` | TikTok | **`+69.5%`** |

*(Nota: a presença da trilha "Suspense, horror, piano and music box" com +69,5% no Top 5 do TikTok comprova a explosão de canais dark de mistério/curiosidades usando fundos tensos de piano).*

#### C. Top 20 Vídeos Virais (`/trends/videos`)
Lista vídeos em explosão no TikTok e YouTube exibindo:
* **Views totais**, **Likes**, **Comentários** e **Compartilhamentos**.
* **Taxa de Engajamento Calculada**: $(\text{Likes} + \text{Comentários} + \text{Shares}) / \text{Views} \times 100$ (ex.: `@flamengo` com `397.5K views` e `10.5% engajamento`; `@hilmasantos1` com `38.5M views`, `4.8M likes`, `1.0M shares` e `15.2% engajamento`).
* **Hashtags extraídas** da legenda e botão **Abrir** para inspecionar o vídeo original.

### 5.2. Viralytics (`/analytics`)
O módulo **Viralytics** é o painel de inteligência pós-publicação (bloqueado por *paywall* para contas gratuitas: `"O Analytics requer um plano ativo"`). A análise dos endpoints nos bundles JS revelou duas rotas técnicas de destaque:
1. `GET /v1/dashboard/analytics/youtube/post/{postId}/daily?range=30`: Coleta a série temporal diária de visualizações, likes e retenção dos últimos 30 dias de cada vídeo publicado via plataforma.
2. `GET /v1/dashboard/analytics/posts/{postId}/sentiment`: Executa **análise de sentimento por IA sobre os comentários** do post publicado, classificando a recepção da audiência (positivo, neutro, negativo/polêmico) e alimentando o resumo semanal por e-mail (`analytics_digest_enabled: 1`).

---

## 6. Como Adaptar para o AutoClips (`Postar`, `Resultados` e `edit.py`)

O **AutoClips** já possui as abas **Postar** (`publish.py`, `agendamento.py`, `vagas.py`) e **Resultados** (`metricas.py`), operando localmente com custo zero. Abaixo estão as 4 melhores ideias deste módulo do Real Oficial para portar diretamente para o AutoClips:

### 6.1. Máquina de Estados com *Preflight* de 10 Minutos no `agendamento.py`
* **Hoje no AutoClips**: Quando um corte está agendado em `modo: api` (ou quando o usuário usa postagem manual), uma falha de token OAuth do YouTube só é descoberta na hora exata de publicar (mudando o status para `falhou`).
* **Melhoria inspirada no `publishing_v2`**:
  * Adicionar uma checagem de **Preflight (`T - 10 min`)** no `agendamento.py`: 10 minutos antes do horário agendado, verificar se o arquivo `.mp4` e a miniatura existem em disco e se o token OAuth2 do Google (`token.json`) está válido e renovável. Se houver problema, disparar um alerta imediato no topo da aba **Revisar/Postar** (`alertas.py`) antes de perder a janela do algoritmo.

### 6.2. Sistema de Templates JSON Leve para `edit.py`
* **Hoje no AutoClips**: As geometrias de tela (curto 9:16 simples, tela dividida com 2 pessoas, longo 16:9, tarja de quem fala e cartões amarelos) estão codificadas diretamente no Python/FFmpeg dentro de `edit.py`.
* **Melhoria inspirada em `/v1/templates`**:
  * Permitir definir **Layouts Visuais (`marca/layouts/*.json`)** usando coordenadas percentuais `{x, y, width, height, zIndex}` idênticas ao `template-vicecentral`. Assim, criar um novo visual para um canal novo (como o estilo *Branco Podpah* ou *Choquei/Notícia*) passa a ser apenas adicionar um JSON de 30 linhas, sem alterar o código de renderização.

### 6.3. Taxa de Engajamento e Sentimento dos Comentários na Aba `Resultados` (`metricas.py`)
* **Hoje no AutoClips**: O comando `uv run autoclips coletar` (`metricas.py`) coleta views, metas de monetização e sugere horários na aba **Resultados**.
* **Melhoria inspirada no `/trends` e `/analytics`**:
  * Exibir na tabela de **Resultados** do AutoClips a **Taxa de Engajamento** $(\text{Likes} + \text{Comentários}) / \text{Views}$ de cada corte publicado no canal **Papo de Dono** (@papodedonocortes) e no canal dark **Ruptura** (@OCanalARuptura).
  * Usar o `claude -p` local para analisar os 20 principais comentários dos vídeos que mais performaram, alimentando o módulo `aprendizado.py` não apenas com o que você aprovou/rejeitou na revisão, mas também com **o que o público real mais elogiou ou debateu nos comentários**!
