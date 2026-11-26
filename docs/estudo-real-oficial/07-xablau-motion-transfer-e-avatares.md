# 07 — Real Xablau, Xablau Lite, Trends e Avatares Consistentes (`Motion Transfer` & `Character Replacement`)

> **Escopo deste documento:** Análise de engenharia reversa, arquitetura de IA, modelagem de dados e estratégia de *Product-Led Growth* (PLG) da suíte **Xablau** (`/ai-studio/real-xablau`, `/ai-studio/xablau-lite`), **Catálogo de Trends** (`/ai-studio/trends`) e **Avatares Consistentes** (`/ai-studio/avatars`) da plataforma Real Oficial (`app.realoficial.com.br`), seguida do plano de implementação prática para o **AutoClips**.

---

## 1. Visão Executiva e Posicionamento de Produto

Enquanto ferramentas tradicionais de *clipping* se limitam a recortar trechos de vídeos existentes, o **Real Oficial** criou a marca própria **"Xablau"** para batizar sua suíte de **transferência de movimento (*Motion Transfer*), substituição de personagens em vídeo (*Video Character Swap / Video Inpainting*) e *Face Swap* sincronizado**.

No ecossistema brasileiro de vídeos curtos (TikTok, Reels e Shorts), o termo coloquial *"Xablau"* comunica instantaneamente uma transformação mágica ("trocou, tá pronto"). A suíte é dividida em quatro pilares integrados:
1. **Real Xablau (`/ai-studio/real-xablau`)**: Motor principal de alta fidelidade (até 30 segundos, até 1080p, 17 créditos/s), capaz de substituir corpo inteiro, apenas a cabeça, mudar o estilo visual da cena ou substituir veículos/objetos mantendo a física, iluminação e trajetória de câmera.
2. **Xablau Lite (`/ai-studio/xablau-lite`)**: Motor rápido de entrada (2 a 10 segundos, até 3 pessoas simultâneas, "sem censura"), subsidiado por uma fila comunitária diária gratuita de 20.000 unidades (`/v1/ai-usage/video/lite-queue`) ou tarifado a 8 créditos/s (R$ 0,30/s).
3. **Trends do Xablau (`/ai-studio/trends`)**: Catálogo curado e multilíngue (`PT`, `EN`, `ES`, `FR`) de vídeos virais pré-processados que elimina a "síndrome da tela em branco" e permite recriar memes e cenas cinematográficas em 1 clique.
4. **Avatares Consistentes (`/ai-studio/avatars`)**: Sistema de identidade persistente que transforma uma única foto frontal em um retrato (`portrait_url`) + uma folha de personagem multi-ângulo (`sheet_url`: frente, 3/4, perfil e corpo inteiro) por 5 créditos, além de fornecer 20 presets gratuitos prontos para uso.

---

## 2. Estratégia de Vendas, Viralidade e Isca Gratuita (PLG)

A arquitetura comercial do Xablau é um caso clássico de **Product-Led Growth (PLG) com escassez programada** e travas de conversão (*paywalls* progressivos).

```mermaid
flowchart LR
    subgraph TopFunnel["1. Aquisição Viral (Topo de Funil)"]
        Trends["Vitrine de Trends Virais\n(/ai-studio/trends)"]
        Presets["20 Avatares Presets Grátis\n(/ai-studio/avatars)"]
        LitePool["Xablau Lite Grátis\nPool Diário: 20.000 unidades\n(/v1/ai-usage/video/lite-queue)"]
    end

    subgraph Friction["2. Gatilhos de Fricção & Escassez"]
        PoolEmpty["Pool Diário Esgotado\n(remaining: 0 / open: false)"]
        UploadLock["Bloqueio de Upload Próprio no Real Xablau\n(Exige plano ativo ou compra anterior)"]
        DurationLock["Limite de 10s no Lite\n(Trends de 15s a 30s exigem Real Xablau)"]
    end

    subgraph Conversion["3. Monetização & Upsell"]
        LitePaid["Xablau Lite Pago\n8 créditos/s (R$ 0,30/s)"]
        RealPromo["Real Xablau c/ 33% OFF\n17 créditos/s (até 30s · 1080p)"]
        PlanSub["Assinatura Lite/Creator/Viral\nou Pacote Avulso (R$ 12+)"]
        Rewards["Campeonato Real Creators\n(30.000 créd/dia p/ Reels c/ @realoficial.ia)"]
    end

    Trends --> LitePool
    Presets --> LitePool
    LitePool --> PoolEmpty
    LitePool --> DurationLock
    Trends --> UploadLock
    PoolEmpty --> LitePaid
    PoolEmpty --> RealPromo
    DurationLock --> RealPromo
    UploadLock --> PlanSub
    RealPromo --> PlanSub
    PlanSub --> Rewards
    Rewards -. "Loop Viral no Instagram" .-> Trends
```

### 2.1. A Mecânica do Pool Comunitário Diário (`20.000 unidades`)
Na rota `GET /api/v1/ai-usage/video/lite-queue`, o backend expõe em tempo real o estado da fila gratuita do **Xablau Lite**:

```json
{
  "queue": {
    "running": 0,
    "waiting": 0
  },
  "pool": {
    "total": 20000,
    "remaining": 0
  },
  "open": false,
  "swap_promo": {
    "percent": 33,
    "until": "2026-11-30T23:59:59-03:00"
  },
  "price": {
    "credits_per_second": 8,
    "brl_per_second": 0.3,
    "max_secs": 10
  }
}
```

**Por que essa engenharia comercial é tão eficiente?**
1. **Custo de Aquisição de Clientes (CAC) Controlado no Centavo**: Em vez de dar créditos gratuitos infinitos para contas novas (o que atrai abuso de bots e *multi-accounting*), a plataforma define um **teto global fixo de GPU por dia (`pool.total = 20000`)**. Quando a cota comunitária diária zera (`remaining: 0`, `open: false`), a empresa não gasta nem mais um centavo com usuários gratuitos naquele dia.
2. **Gatilho de Urgência e Hábito Diário**: O usuário gratuito aprende que precisa entrar cedo na plataforma se quiser usar o pool gratuito antes que acabe, ou pagar **8 créditos/s (R$ 0,30/s)** para gerar imediatamente ("Em créditos").
3. **Ancoragem Promocional Cruzada (`swap_promo`)**: O próprio endpoint da fila Lite retorna o objeto `swap_promo: { "percent": 33, "until": "2026-11-30T23:59:59-03:00" }`. No topo do menu lateral e na página do Real Xablau, um badge destacado anuncia **`33% OFF até 30/11`**, reduzindo o preço percebido do modelo completo para **17 créditos/s** (cujo preço cheio original é ~25 créditos/s).
4. **Trava de Upload Próprio (*Paywall* de Personalização)**:
   * No **Real Xablau**, o botão `Enviar vídeo (MP4 · MOV)` exibe a trava explícita: *"Exclusivo para quem tem um plano ativo ou já fez alguma compra."*
   * Isso significa que contas gratuitas (`is_free_tier: true` e `has_purchased_credit_package: false` no `/v1/user`) só podem testar a ferramenta com vídeos do catálogo de Trends, e qualquer tentativa de subir um vídeo próprio exige a conversão financeira mínima (um pacote avulso de R$ 12,00 no PIX ou assinatura de R$ 59,90/mês).
5. **Loop Viral via Campeonato "Real Creators"**:
   * Vídeos gerados no Xablau alimentam diretamente o campeonato **Real Creators** (`/v1/championships`), que distribui **30.000 créditos todos os dias** para os 20 criadores com mais views no Instagram Reels, exigindo na legenda a marcação `@realoficial.creators` e a frase `"feito com @realoficial.ia"`. Cada vídeo viral de um usuário se torna um anúncio orgânico gratuito da ferramenta.

---

## 3. Comparativo Técnico: Real Xablau vs. Xablau Lite

Embora compartilhem a mesma interface base e o mesmo catálogo de Trends, **Real Xablau** (`id: "real-xablau"`) e **Xablau Lite** (`id: "real-xablau-lite"`) operam com pipelines de inferência e regras de negócio distintas:

| Característica / Parâmetro | Real Xablau (`/ai-studio/real-xablau`) | Xablau Lite (`/ai-studio/xablau-lite`) |
| :--- | :--- | :--- |
| **ID Interno em `/v1/ai-usage/video/models`** | `real-xablau` | `real-xablau-lite` |
| **Custo em Créditos** | **17 créditos/segundo** (com 33% OFF; ~R$ 0,68/s) | **0 créditos/s** (no pool diário de 20k) ou **8 créditos/s** (~R$ 0,30/s) |
| **Duração Suportada** | Até **30 segundos** | **2 a 10 segundos** (`max_secs: 10`) |
| **Resoluções de Saída (`_r_u_`)** | Seletor explícito: **`480p`**, **`720p`** ou **`1080p`** | Resolução fixa otimizada (480p/720p) |
| **Modos de Operação** | 3 modos: **`Trocar personagem`**, **`Mudar estilo`**, **`Editar cena`** | 1 modo direto: **`Trocar personagens`** |
| **Escopo Anatômico da Troca** | **`Corpo todo`** ou **`Só a cabeça`** | **`Corpo todo`** ou **`Só a cabeça`** |
| **Múltiplas Pessoas na Cena** | Seleção semântica por texto + cenas de grupo complexas | Até **3 pessoas simultâneas** num mesmo vídeo |
| **Seletor Textual de Alvo (`placeholder`)** | Sim: *"Ex.: o homem de camisa amarela e cabelo curto"* | Sim: *"Ex.: o homem de camisa amarela e cabelo curto"* |
| **Prompt de Preservação/Edição de Cena** | Sim: *"Ex.: manter o mesmo cenário e a mesma luz"* | Não possui campo de edição de cena |
| **Política de Moderação / Filtro** | Moderação padrão dos provedores cloud | Destaque explícito na UI: **"sem censura"** (pipeline self-hosted) |
| **Sincronia Labial e Áudio** | Mantém áudio original e reanima boca/expressões (incluindo pets) | Mantém a voz e o movimento da boca originais do vídeo |
| **Requisito para Upload de Vídeo Próprio** | Exige **plano ativo** ou **compra anterior de pacote** | Liberado para trechos curtos de 2 a 10 s |

### 3.1. Anatomia dos Controles do Real Xablau (`/ai-studio/real-xablau`)
A inspeção do DOM e dos inputs de `/ai-studio/real-xablau` revela os 7 controles principais enviados ao fluxo `/v1/ai-usage/video-flows`:
1. **Fonte do Vídeo (`input[type=file]` ou `trend_id`)**: Aceita arquivos `.mp4` e `.mov` (para pagantes) ou seleção de qualquer item de `/v1/ai-usage/video/xablau-trends`. Também é possível acionar o Xablau diretamente a partir de um corte exportado na Biblioteca (`/renders`), onde cada corte possui o botão de ação rápida **"Xablau"**.
2. **Modo de Transformação**:
   * `Trocar personagem`: Substitui o ator/animal/objeto do vídeo pela imagem de referência ou Avatar selecionado.
   * `Mudar estilo`: Aplica transferência de estilo guiada por vídeo (*Video-to-Video Style Transfer*), mantendo a blocagem e o movimento original.
   * `Editar cena`: Altera elementos do ambiente ou iluminação mantendo a ação principal.
3. **Recorte de Substituição (`Corpo todo` vs. `Só a cabeça`)**:
   * `Corpo todo`: Usa *pose estimation* (DWpose/OpenPose) + máscara de segmentação corporal completa + *inpainting* temporal, vestindo o personagem de referência na estrutura de movimento do vídeo original.
   * `Só a cabeça`: Restringe a máscara à região craniana/facial e pescoço, preservando o figurino original do vídeo base.
4. **Identidade de Entrada ("Quem entra")**:
   * `Enviar foto` (`input[type=file]`): Upload de imagem avulsa.
   * `Escolher avatar`: Abre o seletor conectado à API `/v1/ai-avatars` (meus avatares + 20 presets).
   * `Outro personagem`: Permite mapear múltiplos personagens na mesma cena.
5. **Desambiguação Semântica por Texto (`placeholder: "Ex.: o homem de camisa amarela e cabelo curto"`)**:
   * Em vídeos com várias pessoas, em vez de exigir que o usuário desenhe máscaras ou *bounding boxes* manualmente quadro a quadro, o backend utiliza um modelo de **Grounding / Segmentação Guiada por Texto** (como *Grounded-SAM 2* / *Florence-2 + SAM 2*) para localizar e rastrear automaticamente o indivíduo descrito pelo texto ao longo de todos os frames.
6. **Instrução de Cena (`placeholder: "Ex.: manter o mesmo cenário e a mesma luz"`)**: Condicionamento textual repassado ao modelo de difusão de vídeo para evitar *color shift* ou descaracterização do fundo.
7. **Seletor de Resolução (`name="_r_u_"`, valores `480`, `720`, `1080`)**: Controla a resolução de saída do worker de vídeo.

---

## 4. Catálogo de Trends (`/v1/ai-usage/video/xablau-trends`)

Para evitar que o usuário chegue na ferramenta sem ter um vídeo em mãos para testar, o Real Oficial mantém uma biblioteca de **Trends do Xablau** acessível em `/ai-studio/trends` e embutida diretamente nas páginas do Real Xablau e Xablau Lite.

### 4.1. Estrutura do Payload JSON (`/api/v1/ai-usage/video/xablau-trends?tool=all&page=1`)
Cada trend é armazenada no bucket `https://cdn.realoficial.com.br/xablau-trends/` (vídeo em `.mp4` + poster estático otimizado em `.webp`) com metadados estruturados e traduções nativas para 4 idiomas (`en`, `es`, `fr`, `pt`):

```json
{
  "trends": [
    {
      "id": "01m7jv42ypnvzteg0ph3zgweyb",
      "title": "Noir Syndicate Walk",
      "description": "A man in a sharp suit puts on sunglasses and walks through various urban settings accompanied by a security detail.",
      "translations": {
        "en": {
          "title": "Noir Syndicate Walk",
          "description": "A man in a sharp suit puts on sunglasses and walks through various urban settings accompanied by a security detail."
        },
        "es": {
          "title": "Caminata del Sindicato Noir",
          "description": "Un hombre con un traje elegante se pone gafas de sol y camina por varios entornos urbanos acompañado de un equipo de seguridad."
        },
        "fr": {
          "title": "Marche du Syndicat Noir",
          "description": "Un homme en costume élégant met des lunettes de soleil et marche à travers différents décors urbains accompagné d'un service de sécurité."
        },
        "pt": {
          "title": "Caminhada do Sindicato Noir",
          "description": "Um homem de terno elegante coloca óculos escuros e caminha por vários cenários urbanos acompanhado por uma equipe de segurança."
        }
      },
      "video_url": "https://cdn.realoficial.com.br/xablau-trends/01m7jv4216xw952dzfqwbejspc.mp4",
      "poster_url": "https://cdn.realoficial.com.br/xablau-trends/01m7jv42qcaesd1xbtsjdfzdra.webp",
      "duration_secs": 24.44,
      "width": 960,
      "height": 720,
      "source_url": null,
      "tools": ["real", "lite"],
      "category": "community",
      "created_at": "2026-11-16T18:50:13Z"
    }
  ]
}
```

### 4.2. Categorização e Amostra Completa das 47 Trends Mapeadas
O catálogo é filtrado na UI por 3 abas (`Todas`, `Originais` e `Comunidade`) e todas trazem dois botões de ação direta: **`Recriar no Real Xablau`** e **`Recriar no Lite`**. Abaixo está o mapeamento das trends extraídas da plataforma, agrupadas por arquétipo de caso de uso:

| Arquétipo / Caso de Uso | Exemplos de Trends Mapeadas (Título PT · Duração) | O que o Pipeline de IA Faz na Cena |
| :--- | :--- | :--- |
| **1. Pets Falantes & Antropomórficos** | • *Pet na Picape* (`30 s`)<br>• *Passeio Canino* (`23 s`)<br>• *Turno do Gato Barista* (`30 s`)<br>• *Dança Felina Enfeitada* (`15 s`)<br>• *Solo de Alma Felina* (`30 s`)<br>• *Monólogo de Felino Elegante* (`15 s`)<br>• *Maine Coon na Estrada* (`15 s`)<br>• *Pet Passageiro* (`10 s`)<br>• *Dança do Cachorrinho* (`23 s`) | Substitui o animal original pelo pet do usuário (ou transforma um animal falante em um personagem humano de terno), mantendo o uniforme, acessórios e a sincronização labial/vocal exata. |
| **2. Caminhadas de Poder, Mafia & Executivo** | • *Caminhada do Sindicato Noir* (`24 s`)<br>• *Encontro Executivo no Estacionamento* (`30 s`)<br>• *Troca de Terno Elegante* (`28 s`)<br>• *Desfile Industrial Vintage* (`4 s`)<br>• *Desfile no Grande Corredor* (`8 s`)<br>• *Diálogo Profissional Corporativo* (`20 s`) | Insere a pessoa ou avatar no centro de cenas de autoridade (ternos sob medida, escolta de seguranças, carros de luxo, tapete vermelho, época anos 1920 estilo *Peaky Blinders*). |
| **3. Danças Virais (Solo, Dupla e Grupo)** | • *Troca em Grupo Urbano* (`29 s`)<br>• *Dupla do Boombox no Fast-Food* (`24 s`)<br>• *Dança em Vestido de Gala* (`23 s`)<br>• *Dança do Manto Elegante* (`26 s`)<br>• *Midnight Station Groove* (`15 s`)<br>• *Dança Noturna no Beco* (`15 s`)<br>• *Dança da Estação em Dupla* (`15 s`)<br>• *Passo a Passo no Parque* (`12 s`)<br>• *Deslize na Sala* (`15 s`) | Mapeia coreografias complexas de rua, salão ou TikTok para 1, 2 ou múltiplos personagens simultaneamente, inclusive convertendo humanos em mascotes (ex.: coelho e pinguim dançando). |
| **4. Automotivo, Drift e Substituição de Objetos** | • *Sequência de Drift no Asfalto* (`30 s`)<br>• *Drift de Picape em Chamas* (`29 s`)<br>• *Troca Skyline Drive* (`18 s`)<br>• *Troca de Carro na Montanha* (`10 s`)<br>• *Troca de Carro em Movimento* (`14 s`)<br>• *Revelação de Veículo no Campo* (`8 s`) | Demonstra que o Real Xablau não é apenas para rostos humanos: substitui **veículos inteiros em movimento** mantendo a fumaça dos pneus, reflexos do pôr do sol e movimento de câmera. |
| **5. Esportes, Ação e Cenas Cinematográficas** | • *Troca de Personagem no Basquete* (`12 s`)<br>• *Mascote na Quadra* (`8 s`)<br>• *Safari com Leões* (`16 s`)<br>• *Show de Quadriciclo* (`30 s`)<br>• *Troca em Movimento no Metrô* (`30 s`)<br>• *Troca no Calçadão* (`30 s`)<br>• *Perseguição à Beira do Rio* (`27 s`) | Preserva interações físicas complexas com objetos (dribles com bola de basquete, pilotagem de quadriciclo, entrega de chaves) e oclusões de multidão no metrô. |
| **6. Lip-Sync, Memes e Transformações de Estilo** | • *Grito no Céu* (`22 s`)<br>• *Discurso Vibrante* (`18 s`)<br>• *Recriação de Retrato Persona* (`30 s`)<br>• *Troca Múltipla de Rostos* (`30 s`)<br>• *Baile de Esqueletos Gótico* (`14 s`)<br>• *Brilho no Balde de Tinta* (`10 s`)<br>• *Pesca do Monstro em Desenho* (`30 s`) | Reanima retratos estáticos com fala expressiva, troca múltiplos rostos em vídeos de grupo e aplica transformações de fantasia/cartoon. |

---

## 5. Sistema de Avatares Consistentes (`/ai-studio/avatars`)

Um problema recorrente em modelos de *Motion Transfer* e *Reference-to-Video* é que, quando o usuário envia apenas uma selfie frontal simples, a IA precisa "adivinhar" como é o perfil lateral, a nuca e o corpo inteiro da pessoa quando ela gira no vídeo — gerando deformações faciais.

O Real Oficial resolveu isso criando o módulo **Avatares** (`/ai-studio/avatars`, rotas `GET/POST /v1/ai-avatars` e `/v1/ai-avatars/designer`).

```mermaid
sequenceDiagram
    actor U as Usuário
    participant UI as /ai-studio/avatars
    participant API as POST /v1/ai-avatars/designer
    participant ImgAI as Motor de Imagem IA (Multi-View)
    participant CDN as cdn.realoficial.com.br
    participant Xablau as Real Xablau / Video Templates

    U->>UI: Envia 1 foto frontal nítida + Nome + Estilo (Realista/Anime/3D/Massinha/Desenho)
    U->>UI: Marca checkbox de consentimento ("Tenho autorização...")
    UI->>API: Envia foto + style + name (Debita 5 créditos)
    API->>ImgAI: Gera Retrato Principal (portrait) + Character Sheet 4 ângulos (sheet)
    ImgAI->>CDN: Salva {id}-portrait-v1.webp e {id}-sheet-v1.webp
    CDN-->>UI: Status "ready" (Retrato + Ficha Completa)
    U->>Xablau: Seleciona Avatar salvo em 1 clique
    Xablau->>CDN: Consome sheet_url (Frente, 3/4, Perfil e Corpo Inteiro) como referência multi-ângulo!
```

### 5.1. O Conceito Técnico de `portrait_url` + `sheet_url`
Quando o usuário gasta **5 créditos** (R$ 0,20) para criar um avatar a partir de uma foto (ou escolhe um dos 5 estilos: `Realista`, `Anime`, `3D`, `Massinha`, `Desenho`), o backend gera e armazena dois ativos WebP distintos:
1. **`portrait_url`**: Um retrato de busto/rosto usado como miniatura na interface e para *face swap* frontal (`Só a cabeça`).
2. **`sheet_url` (`image_url`)**: Uma **Ficha de Personagem (*Character Turnaround Sheet*)** contendo o personagem em **4 visões padronizadas**:
   * **Frente (Frontal)**
   * **3/4 (Três quartos)**
   * **Perfil (Lateral)**
   * **Corpo inteiro (Full body)**

Ao alimentar essa *Character Sheet* (`sheet_url`) nos modelos de vídeo que suportam múltiplas referências ou folha de personagem (como `Wan-Animate`, `Kling 3.0/4.0`, `Vidu Q3` e `MiniMax H3`), o modelo de vídeo mantém **100% de consistência anatômica e de figurino** mesmo quando o personagem dá um giro de 360° ou aparece de corpo inteiro!

### 5.2. Payload Real e os 20 Avatares Presets Gratuitos (`/api/v1/ai-avatars`)
A API `GET /api/v1/ai-avatars` retorna os avatares criados pelo usuário e uma lista de **20 presets gratuitos** (`preset: true`, `status: "ready"`):

```json
{
  "presets": [
    {
      "id": "xerife-arco-iris",
      "name": "Xerife Arco-Íris",
      "preset": true,
      "real_photo": false,
      "status": "ready",
      "style": null,
      "portrait_url": "https://cdn.realoficial.com.br/images/ai-avatar-presets/xerife-arco-iris-portrait-v1.webp",
      "sheet_url": "https://cdn.realoficial.com.br/images/ai-avatar-presets/xerife-arco-iris-sheet-v1.webp",
      "image_url": "https://cdn.realoficial.com.br/images/ai-avatar-presets/xerife-arco-iris-sheet-v1.webp",
      "error": null,
      "created_at": null
    }
  ]
}
```

**Lista completa dos 20 Avatares Presets Gratuitos mapeados:**
1. `xerife-arco-iris` (*Xerife Arco-Íris*)
2. `ze-olheira` (*Zé Olheira*)
3. `guerreira-cansada` (*Guerreira Cansada*)
4. `rei-do-cacho` (*Rei do Cacho*)
5. `dentuco-siberiano` (*Dentuço Siberiano*)
6. `elfa-de-aparelho` (*Elfa de Aparelho*)
7. `roqueiro-roxo` (*Roqueiro Roxo*)
8. `genio-do-topete` (*Gênio do Topete*)
9. `cacto-humano` (*Cacto Humano*)
10. `dj-do-gorrinho` (*DJ do Gorrinho*)
11. `dama-do-chapeu` (*Dama do Chapéu*)
12. `presilha-power` (*Presilha Power*)
13. `executivo-ovo` (*Executivo Ovo*)
14. `gaucha-de-chantilly` (*Gaúcha de Chantilly*)
15. `gotico-ourico` (*Gótico Ouriço*)
16. `mullet-do-baile` (*Mullet do Baile*)
17. `pirata-de-moicano` (*Pirata de Moicano*)
18. `professora-lampada` (*Professora Lâmpada*)
19. `surfista-cabecao` (*Surfista Cabeção*)
20. `vovo-punk` (*Vovó Punk*)

---

## 6. Arquitetura de IA Subjacente e Análise de Qualidade

A análise dos parâmetros de entrada, tempos de duração, resoluções (`480p`/`720p`/`1080p`) e capacidades descritas nas trends revela exatamente a combinação de modelos que compõe o backend do **Real Xablau** e do **Xablau Lite**:

### 6.1. Pipeline do Real Xablau (`real-xablau` · 17 créditos/s)
O Real Xablau opera como um fluxo de **Video-to-Video / Character Replacement guiado por máscara semântica e pose**:
1. **Detecção e Rastreamento Guiado por Texto (*Text-Prompted Video Segmentation*)**:
   * Quando o usuário preenche *"o homem de camisa amarela e cabelo curto"*, um estágio inicial roda **Florence-2 / GroundingDINO + SAM 2 (Segment Anything in Images and Videos)** para gerar o *tracklet* de máscara binária do alvo ao longo dos até 30 segundos de vídeo.
2. **Extração de Sinal de Controle (*Motion & Pose Extraction*)**:
   * Extrai esqueletos corporais e pontos faciais densos (**DWpose + MediaPipe FaceMesh / LivePortrait landmarks**) além de mapas de profundidade (**DepthAnything V2**) quando o modo é `Mudar estilo` ou `Editar cena`.
3. **Síntese Temporal de Vídeo (*Diffusion Video Inpainting / Motion Transfer*)**:
   * Baseado em arquiteturas da família **Wan 2.1 / Wan-Animate (Alibaba)**, **Kling Motion Control / Character Replace** ou **VACE (Video All-in-One Creation and Editing)** rodando em clusters de GPU:
   * Condiciona a geração simultaneamente no **vídeo mascarado** (fundo original intacto), na **sequência de pose/expressão** e na **Character Sheet (`sheet_url`)** do avatar.
   * No modo de troca de veículos (*Drift de Picape*, *Troca de Carro na Montanha*), o pipeline usa o modo de **Video Object Replacement (VACE / Wan-Inpaint)**, que substitui caixas delimitadoras não-humanas preservando a trajetória óptica e fumaça/iluminação ao redor.

### 6.2. Pipeline do Xablau Lite (`real-xablau-lite` · 0 ou 8 créditos/s)
Por que o Xablau Lite consegue ser oferecido gratuitamente em um pool de 20.000 unidades diárias, suportar até 3 pessoas e ser rotulado como **"sem censura"**?
* Porque ele roda em infraestrutura **self-hosted de menor custo computacional** (workflows otimizados em **ComfyUI / TensorRT** em GPUs próprias/alugadas, sem pagar pedágio por segundo para APIs proprietárias caras e sem passar pelos filtros de moderação da OpenAI/Google):
  * **Para o modo `Só a cabeça` (até 3 pessoas)**: Combina detecção multi-face (**InsightFace / RetinaFace**) com **LivePortrait + InSwapper / ReActor / FaceFusion** e restauração facial (**CodeFormer / GFPGAN**), mantendo o movimento labial original do vídeo base com custo de GPU até 10x menor que um modelo de difusão de vídeo completo.
  * **Para o modo `Corpo todo` (2 a 10s)**: Usa modelos destilados rápidos (4 a 8 passos de inferência com *LCM / Lightning / CausVid / Wan-1.3B-Inpaint* em resolução 480p/540p).

### 6.3. Qualidade Visual e Artefatos Típicos
* **Pontos Fortes**:
  * O uso do `sheet_url` (frente, 3/4, perfil e corpo inteiro) reduz drasticamente o efeito de "rosto chapado" quando o ator vira de lado.
  * Preservação de iluminação e sombras no chão no Real Xablau (graças ao condicionamento de *inpainting* com contexto do fundo).
* **Artefatos Observados e Limitações**:
  * **Oclusões rápidas de mãos**: Quando a mão passa rapidamente na frente do rosto no Xablau Lite (`Só a cabeça`), podem ocorrer breves *flickers* na máscara de oclusão.
  * **Diferença de proporção corporal (*Bounding Box Mismatch*)**: Quando um avatar cabeçudo/cartoon (como *Executivo Ovo* ou *Cacto Humano*) substitui um humano esguio no modo `Corpo todo`, a dilatação da máscara (`mask dilation`) precisa expandir a área recortada para não decepar extremidades do novo personagem.

---

## 7. Como Aplicar e Implementar no AutoClips

Embora o foco central do **AutoClips** seja o canal de cortes de negócios (**Papo de Dono**) e o canal dark documental (**Ruptura**), existem **3 oportunidades práticas de alto impacto** extraídas diretamente da engenharia do Xablau e dos Avatares:

### 7.1. Character Sheet Multi-Ângulo para Consistência Visual no Canal Dark (`autoclips dark`)
* **O Problema**: Em documentários dark sobre colapsos de empresas ou figuras históricas (ex.: fundador de uma startup que quebrou), gerar várias cenas em IA com o mesmo personagem frequentemente muda o rosto ou a roupa dele entre uma cena e outra.
* **A Solução Inspirada em `/v1/ai-avatars`**:
  * Antes de gerar as cenas do roteiro em `dark/imagens.py`, podemos criar um passo opcional de **"Ficha de Personagem" (`character_sheet.png`)** que gera 1 única imagem dividida em 4 quadros (Frente, 3/4, Perfil e Corpo Inteiro) do protagonista do episódio e usa essa imagem como referência visual constante para todas as cenas do vídeo.

### 7.2. Animação Expressiva de Retratos Históricos (`LivePortrait` Local na RTX 5060)
* **O Problema**: No canal **Ruptura**, muitas vezes só existem fotos estáticas antigas (Wikimedia Commons) de um CEO, político ou inventor citado na narração.
* **A Solução Local (Custo Zero na sua RTX 5060)**:
  * O modelo open-source **LivePortrait** (ou **Hallo2 / SadTalker / Sonic**) roda localmente em poucos segundos na sua **NVIDIA RTX 5060** com CUDA!
  * No módulo `dark/cenas.py`, quando uma cena do tipo `foto` tiver um retrato humano e uma citação direta narrada pela voz do `chatterbox_worker.py` (`voz/<codigo>.wav`), o AutoClips pode animar sutilmente o retrato estático (movimento natural de cabeça, piscar de olhos e sincronia labial com o trecho da locução), exatamente como a trend *"Discurso Vibrante"* do Xablau, mas 100% gratuito e local.

### 7.3. Botão "Xablau / Re-enquadrar com IA" para B-Rolls Curtos
* Na Biblioteca do Real Oficial (`/renders`), cada corte exportado tem um atalho para jogar um trecho no Xablau. No **AutoClips**, durante a revisão de um corte curto (`curto`), podemos permitir substituir 3 a 5 segundos de imagem monótona (quando os dois participantes do podcast ficam apenas ouvindo em silêncio ou quando há um corte seco) por um **B-roll visual de impacto** gerado localmente ou buscado automaticamente.
