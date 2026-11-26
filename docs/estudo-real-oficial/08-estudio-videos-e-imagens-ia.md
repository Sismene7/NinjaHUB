# 08 — Estúdio de Vídeos e Imagens com IA, Seu Personagem, Carrossel e Capas (`AI Hub Multi-Modelo`)

> **Escopo deste documento:** Análise de engenharia reversa, precificação em créditos, psicologia de filas em lote (*Batch Queue*) e especificações técnicas completas do **Estúdio de Vídeos com IA** (`/ai-videos`, `/ai-videos/canvas/new`), **Estúdio de Imagens com IA** (`/ai-images`, `/ai-images/new`), **Seu Personagem** (`/ai-studio/character`), **Carrossel** (`/carousel`) e **Capas para YouTube** (`/yt-thumb`) do Real Oficial (`app.realoficial.com.br`), seguida do guia de implementação para o **AutoClips** (`miniatura.py` e módulo `dark`).

---

## 1. Estratégia de Agregação (AI Wrapper / Hub Multi-Modelo) e Economia de Créditos

O Real Oficial posiciona seus módulos de Vídeo e Imagem como um **Hub Agregador Multi-Modelo (*AI Wrapper*)**: em vez de o criador brasileiro precisar assinar separadamente **OpenAI Plus/API, Kling AI, MiniMax Hailuo, Google Gemini/Veo, Runware/FAL.ai, Vidu, Pixverse e Krea** (pagando em dólar com IOF no cartão internacional), ele acessa **25 modelos de vídeo** e **14 modelos de imagem** dentro de uma única carteira em reais (PIX via Asaas), unificada em **Créditos** (`1 crédito = R$ 0,04` ou `US$ 0,008` na recarga avulsa).

```mermaid
flowchart TB
    subgraph Plans["1. Franquia Mensal Inclusa nos Planos (/v1/payment/plans)"]
        Lite["Lite (R$ 59,90)\n1.800 créd + Bônus:\n50 vídeos + 50 imagens\n(1 vídeo por vez)"]
        Creator["Creator (R$ 99,90)\n3.000 créd + Bônus:\n100 vídeos + 100 imagens\n(2 vídeos em paralelo)"]
        Viral["Viral (R$ 149,90)\n5.400 créd + Bônus:\n200 vídeos + 200 imagens\n(3 vídeos em paralelo)"]
        Business["Business (R$ 2.000)\n30.000 créd + Bônus:\n1.000 vídeos + 1.000 imagens\n(4 vídeos em paralelo)"]
    end

    subgraph IncludedModels["2. Modelos Elegíveis à Cota Inclusa (included_in_plan: true)"]
        VidInc["Vídeo Base:\nMiniMax Real H3 Ultra (3 créd/s)"]
        ImgInc["Imagens Base:\nGPT Image 2 / 2.5 (5 créd)\nFLUX.2 Klein 4B (8 créd)\nZ-Image Turbo (8 créd)\nKrea 2 Turbo (10 créd)\nSeedream 5.5 (12 créd)\nQwen / LongCat Edit (16 créd)"]
    end

    subgraph UpsellModels["3. Dreno de Saldo via Modelos Premium (included_in_plan: false)"]
        VidPrem["Vídeos Premium (8 a 98 créd/s):\nWan 3.0 (21/s), Kling 3.0 (33/s),\nVeo 3.1 Fast (49/s), Kling 4.0 (63/s),\nFLUX 3 Max (68/s), Seedance 2.5 (98/s)"]
        ImgPrem["Imagens Premium (14 a 32 créd/img):\nGPT Image 2.6 Flare/Sunburst (14 créd)\nMiniMax-H3-Image (14 créd)\nNano Banana 2 Lite (16 créd)\nNano Banana 2 (32 créd)"]
    end

    Plans --> IncludedModels
    Plans --> UpsellModels
```

### 1.1. Engenhosidade Financeira: Cota Inclusa vs. Dreno Rápido de Créditos
A inspeção cruzada de `/api/v1/payment/plans`, `/api/v1/ai-usage/video/models` e `/api/v1/ai-usage/image/models` revela como a margem da plataforma é protegida:
1. **A "Cota Inclusa" (`included_videos_per_month` e `included_images_per_month`) é restrita a modelos baratos**:
   * Nos planos pagos (`Lite`: 50 vídeos/50 imgs; `Creator`: 100/100; `Viral`: 200/200; `Business`: 1.000/1.000), a propriedade `included_in_plan: true` nos vídeos **só está ativa em 1 único modelo entre os 25**: o **`MiniMax Real H3 Ultra` (`minimax-h3-turbo`)**, que custa apenas **3 créditos/s** (R$ 0,12/s, ou R$ 0,60 por um vídeo de 5s).
   * Mesmo no `minimax-h3-turbo`, a flag `"included_in_plan_references": false` garante que, se o usuário usar **vídeos ou múltiplas imagens de referência**, a geração deixa de abater da cota bônus e passa a descontar créditos reais do saldo!
2. **Upsell por Curiosidade e Qualidade (Até R$ 39,20 por um único vídeo de 10s!)**:
   * Quando o usuário troca o seletor de modelo para testar `Kling 4.0` (63 créd/s), `FLUX 3 Max` (68 créd/s) ou `Seedance 2.5` (98 créd/s), um único vídeo de 10 segundos consome **630 a 980 créditos** (34% a 54% de toda a franquia mensal do plano Lite de 1.800 créditos em uma única geração!).
3. **Limitação de Concorrência (`max_parallel_video_generations`)**:
   * O endpoint `/v1/ai-usage/video/models` retorna o objeto de fila:
     ```json
     "queue": {
       "slots": 1,
       "queue_limit": 10,
       "active": 0,
       "queued": 0,
       "upgrade": { "tier": "criador", "slots": 2 }
     }
     ```
   * Quem compra apenas pacotes avulsos de créditos (ou assina o plano `Lite`) só pode gerar **1 vídeo por vez** (`slots: 1`). Para destravar 2, 3 ou 4 gerações simultâneas, a própria resposta da API já injeta o gatilho de upgrade para o plano `Creator` (`slots: 2`), `Viral` (`slots: 3`) ou `Business` (`slots: 4`).

### 1.2. A Psicologia e Economia do Modo "Econômico (−40% até 24h)" vs. "Na Hora"
No Estúdio de Imagens (`/ai-images/new`), os modelos da família `GPT Image 2` e `GPT Image 2.5` oferecem dois preços no payload JSON:
* **`regular_credits_per_image: 5`** (R$ 0,20 — geração **Na hora** / síncrona).
* **`economy_credits_per_image: 3`** (R$ 0,12 — geração **Econômica**, com entrega prometida em **até 24 horas**).

**Por que isso existe?**
* A OpenAI (e provedores cloud equivalentes) oferece a **Batch API**, que processa requisições assíncronas em janelas de até 24h (geralmente concluídas em poucos minutos ou horas fora do horário de pico) com **50% de desconto na tarifa de API**.
* O Real Oficial repassa **40% de desconto** em créditos ao usuário (`de 5 por 3 créditos`), embolsa o *spread* adicional de margem e ainda reduz a pressão de *rate limit* síncrono nos horários de pico! Psicologicamente, o usuário sente que está fazendo um ótimo negócio ao planejar lotes de imagens no modo Econômico, enquanto usuários apressados pagam o preço cheio de 5 créditos no modo "Na hora".

---

## 2. Estúdio de Vídeos com IA (`/ai-videos` e `/ai-videos/canvas/new`)

O Estúdio de Vídeos é dividido em duas experiências:
1. **Painel Guiado & Apps (`/ai-videos` e `/ai-videos?pick=apps`)**: Combina o modo livre (prompt de até 2.000 caracteres + upload de imagem inicial opcional + seletor de modelo, duração e proporção) com **21 receitas prontas (Templates/Apps)**.
2. **Canvas Multi-Referência (`/ai-videos/canvas/new`)**: Interface avançada para fluxos `/v1/ai-usage/video-flows` que aceitam até **10 imagens de referência + 3 vídeos de referência** para controlar personagens, objetos, estilo e movimento.

### 2.1. Tabela Completa dos 25 Modelos de Vídeo (`/v1/ai-usage/video/models` & `/v1/landing/video-pricing`)

Abaixo está a consolidação técnica integral dos **25 modelos de vídeo** extraídos diretamente das APIs internas da plataforma (valores em créditos convertidos à base `R$ 0,04/crédito`):

| # | ID do Modelo (`id`) | Nome na Interface (`label`) | Custo Base (`créd/s`) | Custo BRL (`/s` e `p/ 5s`) | Durações (`s`) | Resolução Máx. | Áudio Nativo | Limite de Referências (`images` / `videos`) | Incluso no Plano? | Observações e Restrições Técnicas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `real-xablau-lite` | **Real Xablau Lite** | `0` (pool) / `8` | Grátis ou R$ 0,32/s | `2–10` | `720p` | Mantém original | 3 pessoas + 1 vídeo | Não (Pool 20k/dia) | Motor de troca rápida "sem censura" (`/ai-studio/xablau-lite`). |
| 2 | `minimax-h3-turbo` | **MiniMax Real H3 Ultra** | **`3`** | **R$ 0,12/s** (R$ 0,60/5s) | `5, 10` | `768p` | **Incluso** (`3/s`) | Até **9 imgs + 3 vídeos** (ref vídeo = `6 créd/s`) | **Sim (`default`)** | Modelo padrão recomendado (`Top`). Único que abate da franquia mensal de vídeos inclusos. |
| 3 | `seedance-1.0-pro-fast` | **Seedance 1.0 Pro Fast** | **`8`** (`4` em 480p) | R$ 0,32/s (R$ 1,60/5s) | `5, 10` | `480p / 720p` | Sem áudio | Imagem inicial (`supports_image: true`) | Não | ByteDance Seedance 1.0 rápido; possui opção 480p por metade do preço (`4 créd/s`). |
| 4 | `ltx-2.3-pro` | **LTX 2.3 Pro** | **`13`** | R$ 0,52/s (R$ 3,12/6s) | `6, 10` | **`1080p`** | **Incluso** | Imagem inicial | Não | Lightricks LTX-Video 2.3 Pro; alta resolução (1080p), restrito à proporção horizontal **`16:9`**. |
| 5 | `seedance-2.0-mini` | **Seedance 2.0 Mini** | **`13`** | R$ 0,52/s (R$ 2,60/5s) | `5, 10` | `720p` | **Incluso** | Até **9 imgs + vídeo** | Não | Possui trava de segurança facial: `rejects_real_faces: true` (*"Sem pessoa real"*). |
| 6 | `wan-2.2` | **Wan 2.2** | **`15`** | R$ 0,60/s (R$ 3,00/5s) | `5` | `720p` | Sem áudio | Imagem inicial | Não | Alibaba Wan 2.2 clássico; duração fixa de 5s e proporção **`16:9`**. |
| 7 | `real-xablau` | **Real Xablau** | **`17`** (33% OFF) | R$ 0,68/s (R$ 3,40/5s) | Até `30` | `480p/720p/1080p` | Mantém/Sincroniza | Avatar/Foto + Vídeo base | Não | Motor completo de Motion Transfer e edição de cena (`/ai-studio/real-xablau`). |
| 8 | `minimax-h3` | **MiniMax H3** | **`17`** | R$ 0,68/s (R$ 3,40/5s) | `5, 10` | `768p` | **Incluso** | Até **9 imgs + 3 vídeos** | Não | Versão não-destilada do MiniMax Hailuo H3, usada nos templates de maior fidelidade (`opening-hook`, `product-ad`). |
| 9 | `vidu-q3-turbo` | **Vidu Q3 Turbo** | **`17`** | R$ 0,68/s (R$ 3,40/5s) | `5, 10` | `720p` | **Incluso** | Até **7 imagens** | Não | ShengShu Vidu Q3 Turbo; excelente para consistência multi-referência. |
| 10 | `pixverse-v6` | **Pixverse V6** | **`18`** | R$ 0,72/s (R$ 3,60/5s) | `5, 10` | `720p` | Opcional (`+6 créd/s`) | Até **3 imagens** | Não | Com áudio ativado, o custo sobe para **24 créditos/s**. |
| 11 | `seedance-1.0-pro` | **Seedance 1.0 Pro** | **`20`** | R$ 0,80/s (R$ 4,00/5s) | `5, 10` | `720p` | Sem áudio | Imagem inicial | Não | Versão Pro completa da 1ª geração Seedance. |
| 12 | `pixverse-c1` | **Pixverse C1** | **`20`** | R$ 0,80/s (R$ 4,00/5s) | `5, 10` | `720p` | Opcional (`+6 créd/s`) | Até **3 imagens** | Não | Variante cinematográfica C1 da Pixverse (26 créd/s com áudio). |
| 13 | `wan-3.0` | **Wan 3.0** | **`21`** (Promo -50%) | R$ 0,84/s (Normal: 42/s) | **`5, 10, 15, 20, 30`** | **`1080p`** | **Incluso** | Até **10 imgs + vídeo** | Não | Promoção de 50% OFF até 30/11 (de 42 por 21 créd/s); gera vídeos longos de **até 30s em 1080p**. |
| 14 | `seedance-2.0-fast` | **Seedance 2.0 Fast** | **`25`** | R$ 1,00/s (R$ 5,00/5s) | `5, 10` | `720p` | **Incluso** | Até **9 imgs + vídeo** | Não | Rejeita rostos humanos reais (`rejects_real_faces: true`). |
| 15 | `kling-3.0` | **Kling 3.0** | **`33`** | R$ 1,32/s (R$ 6,60/5s) | `5, 10` | `720p / 1080p` | Opcional (`+16 créd/s`) | Imagem inicial / End frame | Não | Kuaishou Kling 3.0; com áudio sintético nativo sobe para **49 créd/s**. |
| 16 | `kling-3.0-omni` | **Kling 3.0 Omni** | **`33`** | R$ 1,32/s (R$ 6,60/5s) | `5, 10` | `720p / 1080p` | Opcional (`+16 créd/s`) | Multi-element / Referências | Não | Versão Omni com suporte a composição de múltiplos elementos. |
| 17 | `grok-imagine` | **Grok Imagine** | **`35`** | R$ 1,40/s (R$ 7,00/5s) | `5, 10` | `720p / 1080p` | Sem áudio | Imagem inicial | Não | Modelo de vídeo integrado via xAI Grok Imagine. |
| 18 | `vidu-q3-pro` | **Vidu Q3 Pro** | **`49`** | R$ 1,96/s (R$ 9,80/5s) | `5, 10` | `1080p` | **Incluso** | Até **7 imagens** | Não | Topo de linha da Vidu com máxima coerência temporal. |
| 19 | `veo-3.1-fast` | **Veo 3.1 Fast** | **`49`** | R$ 1,96/s (R$ 7,84/4s) | **`4, 8`** | `1080p` | **Incluso** | Imagem / Referência | Não | **Google DeepMind Veo 3.1 Fast** com geração conjunta de vídeo + áudio ambiente/fala. |
| 20 | `happyhorse-1.1` | **HappyHorse 1.1** | **`55`** | R$ 2,20/s (R$ 11,00/5s) | `5, 10` | `1080p` | **Incluso** | Imagem / Referência | Não | Modelo especializado em realismo estético e movimento fluido. |
| 21 | `seedance-2.0` | **Seedance 2.0** | **`61`** | R$ 2,44/s (R$ 12,20/5s) | `5, 10` | `1080p` | **Incluso** | Até **9 imgs + vídeo** | Não | Versão standard completa do Seedance 2.0. |
| 22 | `kling-4.0` | **Kling 4.0** | **`63`** | R$ 2,52/s (R$ 12,60/5s) | **`5, 10, 15, 20, 30`** | `1080p` | **Incluso** | Multi-referência | Não | Geração de até **30 segundos contínuos** (30s = 1.890 créditos = R$ 75,60). |
| 23 | `seedance-2.5-flash` | **Seedance 2.5 Flash** | **`64`** | R$ 2,56/s (R$ 12,80/5s) | `5, 10` | `1080p` | **Incluso** | Multi-referência | Não | Versão rápida da geração 2.5 da ByteDance. |
| 24 | `flux-3-max` | **FLUX 3 Max** | **`68`** | R$ 2,72/s (R$ 13,60/5s) | **`5, 10, 15, 20`** | `1080p` | **Incluso** | Multi-referência | Não | Black Forest Labs FLUX Video (até 20s contínuos). |
| 25 | `seedance-2.5` | **Seedance 2.5** | **`98`** | R$ 3,92/s (R$ 19,60/5s) | `5, 10` | `1080p` | **Incluso** | Multi-referência | Não | Modelo mais caro da plataforma (**980 créditos por 10s = R$ 39,20**). |

### 2.2. Detalhes do Payload de Referência (`reference`) nos Modelos de Vídeo
No JSON de `/v1/landing/video-pricing`, o objeto `reference` de modelos como o `minimax-h3-turbo` revela regras granulares de cobrança quando o usuário envia um vídeo de referência:
```json
"reference": {
  "images": 9,
  "videos": 3,
  "credits_per_second": 3,
  "audio_credits_per_second": 3,
  "video_credits_per_second": 6,
  "video_min_billed_secs": 0,
  "video_min_billed_is_output": false,
  "clip_min_secs": 2,
  "clip_max_secs": 15,
  "video_total_secs": 15,
  "video_max_mb": 50,
  "video_max_output_secs": 5,
  "video_bills_input": true
}
```
Observe a chave `"video_bills_input": true` e `"video_credits_per_second": 6`: quando o usuário envia clipes de vídeo como referência (de 2 a 15s, até 50 MB), a plataforma cobra **pelos segundos do vídeo de entrada** a uma tarifa dobrada (`6 créditos/s` em vez de `3 créditos/s`) e limita a saída a `5s` (`video_max_output_secs: 5`).

---

### 2.3. Catálogo Completo das 21 Receitas / Templates de Vídeo (`templates` em `/v1/ai-usage/video/models`)

Para usuários que não sabem escrever prompts cinematográficos complexos, a aba **Apps e efeitos** oferece **21 templates parametrizados** (todos com `duration_secs: 5`, `aspect_ratio: "9:16"` e `audio: true`).

| # | Slug (`slug`) | Categoria (`category`) | Modelo Usado (`model`) | Modo (`mode`) | Exige Foto? (`needs_image`) | Exige Consentimento? | Custo (`credits`) | Campos do Formulário (`fields`) & Funcionamento |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `opening-hook` | `creator` | `minimax-h3` | `text` | Não | Não | **85 créd** (R$ 3,40) | **Abertura do canal**: `channel` (texto até 30 chars) + `vibe` (`energetic`, `cinematic`, `neon`). Gera intro 3D com o nome do canal. |
| 2 | `themed-broll` | `creator` | `minimax-h3-turbo` | `text` | Não | Não | **15 créd** (R$ 0,60) | **B-roll temático**: `theme` (`money`, `city`, `gaming`, `gym`, `nature`, `technology`, `food`, `travel`) + `detail` (opcional até 120 chars). Ideal para cobrir cortes de podcast! |
| 3 | `animate-photo` | `photo` | `minimax-h3-turbo` | `image` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Anima sua foto**: `motion` (texto opcional até 120 chars descrevendo o movimento desejado). |
| 4 | `animated-poster` | `photo` | `minimax-h3-turbo` | `image` | Sim | Não | **15 créd** (R$ 0,60) | **Pôster animado**: Transforma uma foto em pôster cinematográfico vivo sem campos extras. |
| 5 | `product-ad` | `business` | `minimax-h3` | `image` | Sim | Não | **85 créd** (R$ 3,40) | **Comercial de produto**: `product` (texto até 60 chars). Coloca a foto do produto em cenário publicitário de estúdio. |
| 6 | `claymation` | `style` | `minimax-h3-turbo` | `reference` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Estilo massinha**: Usa a foto/avatar como referência (`mode: "reference"`) para animar em stop-motion de argila. |
| 7 | `anime` | `style` | `minimax-h3-turbo` | `reference` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Estilo anime**: Transforma a foto de referência em cena animada japonesa. |
| 8 | `k-drama` | `style` | `minimax-h3-turbo` | `reference` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Cena de K-Drama**: Coloca a pessoa da foto em uma cena dramática coreana com iluminação romântica. |
| 9 | `goal-celebration` | `fun` | `minimax-h3-turbo` | `reference` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Comemoração de gol**: Coloca o usuário comemorando um gol em estádio lotado. |
| 10 | `meme-reaction` | `fun` | `minimax-h3-turbo` | `reference` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Reação de meme**: Gera um clipe curto de reação exagerada com o rosto enviado. |
| 11 | `fruit-soap-opera` | `fun` | `minimax-h3-turbo` | `text` | Não | Não | **15 créd** (R$ 0,60) | **Novela de frutas**: Gera cenas virais de frutas antropomórficas brigando/chorando em novela mexicana. |
| 12 | `crash-zoom` | `camera` | `minimax-h3-turbo` | `image` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Crash Zoom**: Zoom rápido e dramático de cinema na direção do sujeito da foto. |
| 13 | `orbit-360` | `camera` | `minimax-h3-turbo` | `image` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Órbita 360°**: A câmera gira em torno do sujeito mantendo o ambiente coerente. |
| 14 | `dolly-in` | `camera` | `minimax-h3-turbo` | `image` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Dolly In**: Aproximação suave de trilho cinematográfico com paralaxe de fundo. |
| 15 | `bullet-time` | `camera` | `minimax-h3-turbo` | `image` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Bullet Time**: Efeito congelado estilo *Matrix* ao redor da foto enviada. |
| 16 | `explosion-behind` | `camera` | `minimax-h3-turbo` | `image` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Explosão atrás**: Sujeito caminha em câmera lenta enquanto uma explosão cinematográfica ocorre ao fundo. |
| 17 | `eyes-in` | `camera` | `minimax-h3-turbo` | `image` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Zoom nos olhos (`Eyes In`)**: Macro-zoom extremo em direção à íris do personagem. |
| 18 | `drone-rise` | `camera` | `minimax-h3-turbo` | `image` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Subida de Drone (`Drone Rise`)**: A câmera se afasta subindo como um drone e revelando a paisagem. |
| 19 | `handheld` | `camera` | `minimax-h3-turbo` | `image` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Câmera na mão (`Handheld`)**: Movimento orgânico documental com leve trepidação realista. |
| 20 | `slow-motion` | `camera` | `minimax-h3-turbo` | `image` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Câmera lenta (`Slow Motion`)**: Anima cabelos, partículas e expressões em *super slow-mo*. |
| 21 | `whip-pan` | `camera` | `minimax-h3-turbo` | `image` | Sim | **Sim** | **15 créd** (R$ 0,60) | **Whip Pan**: Chicote lateral rápido de câmera com *motion blur* de transição. |

---

## 3. Estúdio de Imagens com IA (`/ai-images` e `/ai-images/new`)

O Estúdio de Imagens organiza a produção em **Projetos de Imagem** (`/v1/ai-usage/image-flows`), permitindo iterar prompts, guardar variações na galeria, escolher entre **9 proporções** (`1:1`, `16:9`, `9:16`, `4:5`, `5:4`, `4:3`, `3:4`, `3:2`, `2:3`), gerar **1 a 4 imagens por vez** e acionar o botão **"Melhorar prompt"** (que reescreve prompts curtos adicionando direção de fotografia, lente e iluminação).

### 3.1. Tabela Completa dos 14 Modelos de Imagem (`/v1/ai-usage/image/models` & `/v1/landing/image-pricing`)

| # | ID do Modelo (`id`) | Nome (`label`) | Créditos ("Na Hora") | Créditos ("Econômico 24h") | Custo BRL ("Na Hora" / "Econ.") | Incluso no Plano? | Máx. Imagens de Referência (`max_reference_images`) | Exige Imagem Ref? (`requires_reference_image`) | Família / Arquitetura Provável |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `gpt-image-2` | **GPT Image 2** | **5 créd** | **3 créd** (−40%) | R$ 0,20 / R$ 0,12 | **Sim** | **16** (`1` por request padrão) | Não | OpenAI `gpt-image-1` / ImageGen v2 com excelente aderência a texto e preservação facial. |
| 2 | `gpt-image-2-5-flare` | **GPT Image 2.5 Flare** | **5 créd** | **3 créd** (−40%) | R$ 0,20 / R$ 0,12 | **Sim** | **16** | Não | Variante ajustada para iluminação quente/vibrante (*Flare*). |
| 3 | `gpt-image-2-5-sunburst` | **GPT Image 2.5 Sunburst** | **5 créd** | **3 créd** (−40%) | R$ 0,20 / R$ 0,12 | **Sim** | **16** | Não | Variante ajustada para alto contraste solar (*Sunburst*). |
| 4 | `flux-2-klein-4b` | **FLUX.2 Klein 4B** | **8 créd** | — | R$ 0,32 | **Sim** | **4** | Não | Black Forest Labs FLUX.2 destilado (4 bilhões de parâmetros), ultra-rápido. |
| 5 | `z-image-turbo` | **Z-Image Turbo** | **8 créd** | — | R$ 0,32 | **Sim** | **1** | Não | Modelo fotorealista rápido com suporte a 1 imagem guia. |
| 6 | `krea-2-turbo` | **Krea 2 Turbo** | **10 créd** | — | R$ 0,40 | **Sim** | **0** (`accepts_reference_image: false`) | Não | Modelo estético puro Text-to-Image (sem imagem de referência). |
| 7 | `seedream-5-5` | **Seedream 5.5** | **12 créd** | — | R$ 0,48 | **Sim** | **10** | Não | ByteDance Seedream; excelente para composição de múltiplas referências e tipografia. |
| 8 | `gpt-image-2-6-flare` | **GPT Image 2.6 Flare** | **14 créd** | — | R$ 0,56 | Não | **16** | Não | Tier superior de qualidade da linha GPT Image (*High Quality*). |
| 9 | `gpt-image-2-6-sunburst` | **GPT Image 2.6 Sunburst** | **14 créd** | — | R$ 0,56 | Não | **16** | Não | Tier superior de qualidade da linha GPT Image (*High Quality*). |
| 10 | `minimax-h3-image` | **MiniMax-H3-Image** | **14 créd** | — | R$ 0,56 | Não | **16** | Não | Motor de imagem nativo da MiniMax com forte consistência de personagem. |
| 11 | `nano-banana-2-lite` | **Nano Banana 2 Lite** | **16 créd** | — | R$ 0,64 | Não | **14** | Não | **Google Gemini 2.5 Flash Image** (codinome de comunidade *Nano Banana*). |
| 12 | `qwen-image-edit-2511` | **Qwen Image Edit** | **16 créd** | — | R$ 0,64 | **Sim** | **3** | **Sim (`true`)** | Alibaba **Qwen-Image-Edit** (checkpoint `2511`), especializado em edição instrucional precisa mantendo a foto base. |
| 13 | `longcat-image-edit-turbo` | **LongCat Image Edit Turbo** | **16 créd** | — | R$ 0,64 | **Sim** | **1** | **Sim (`true`)** | Meituan **LongCat-Image-Edit** Turbo, voltado a edição semântica rápida de objetos/roupas/fundo. |
| 14 | `nano-banana-2` | **Nano Banana 2** | **32 créd** | — | R$ 1,28 | Não | **14** | Não | **Google Imagen / Gemini Image Pro** topo de linha (até 14 imagens de referência). |

---

## 4. Módulo "Seu Personagem" (`/ai-studio/character`), Capas (`/yt-thumb`) e Carrossel (`/carousel`)

O módulo **Seu Personagem** (`/ai-studio/character`) é uma interface verticalizada sobre o modelo fixo **`GPT Image 2` (5 créditos por foto)** que resolve uma dor direta de criadores de conteúdo e canais de cortes: **gerar fotos e capas (thumbnails) mantendo exatamente o rosto da pessoa enviada**.

### 4.1. Categorias e os 19 Presets Mapeados em `/ai-studio/character`
O usuário sobe 1 selfie frontal bem iluminada, escolhe a quantidade (`1`, `2` ou `4` fotos) e clica em um dos **19 presets divididos em 5 categorias**:

| Categoria | Presets Disponíveis | Caso de Uso / Engenharia do Prompt Oculto |
| :--- | :--- | :--- |
| **1. Capa de corte** *(Alta Conversão)* | • **`Capa: cara de choque`**<br>• **`Capa: apontando`**<br>• **`Capa: no estádio`** | **Foco total em CTR de YouTube e Shorts**: Preserva a identidade facial da foto enviada, mas altera a expressão para choque extremo (mãos no rosto/boca aberta), gesto de apontar para o elemento principal da tela ou fundo de estádio iluminado com alto contraste e *rim light*. |
| **2. Foto de câmera** | • `Selfie no espelho`<br>• `Golden hour`<br>• `Flash direto`<br>• `Praia, câmera analógica`<br>• `P&B dramático` | Simula estética fotográfica real para posts de lifestyle no Instagram/Threads (granulação de filme 35mm, flash estourado de câmera compacta anos 2000, luz dourada de fim de tarde ou retrato P&B de estúdio). |
| **3. Estilos** | • `Y2K`<br>• `Filme anos 90`<br>• `Rua à noite`<br>• `Editorial roxo`<br>• `Estúdio branco`<br>• `Setup gamer` | Coloca a pessoa em cenários aspiracionais prontos (quarto com iluminação RGB de streamer/setup gamer, fundo infinito branco para foto de perfil profissional ou rua noturna com bokeh). |
| **4. Arte** | • `Anime`<br>• `Massinha`<br>• `Pôster de festa` | Estilização artística preservando traços fisionômicos e acessórios. |
| **5. Eleições 2026** *(Sazonal Brasil)* | • **`Foto com o Lula`**<br>• **`Foto com o Flávio Bolsonaro`** | Combina a foto do usuário com a foto de referência do político em um encontro realista. **Detalhe jurídico importante**: Quando selecionado, a UI exibe um alerta obrigatório de conformidade com o **TSE**: *"Conteúdo gerado por IA. Em propaganda eleitoral, a resolução do TSE exige aviso explícito de que a imagem é artificial e proíbe conteúdo que engane ou prejudique candidato."* |

### 4.2. Rotas Complementares: `/yt-thumb` e `/carousel`
* **Capas (`/yt-thumb`)**: Rota dedicada à criação de thumbnails para vídeos longos e Shorts, conectada ao fluxo de projetos de imagem e ao recurso `autoThumbnail` na criação de projetos de cortes.
* **Carrossel (`/carousel` e `/carousel/new`)**: Gera sequências de lâminas visuais coordenadas (4:5 ou 1:1) para publicação de carrosséis educativos/virais no Instagram, TikTok (Photo Mode) e LinkedIn.

---

## 5. Como Implementar no AutoClips (`miniatura.py` e Módulo `dark`)

O **AutoClips** já possui geração automática de miniaturas em `src/autoclips/miniatura.py` (recorte da pessoa com `rembg` + 3 linhas de impacto da IA) e busca/tratamento de imagens em `src/autoclips/dark/imagens.py`. Abaixo está o plano técnico para absorver o que há de melhor no Estúdio de Imagens e Vídeos do Real Oficial:

```mermaid
flowchart LR
    subgraph AutoClipsCut["Pipeline de Cortes (Papo de Dono)"]
        Frame["Melhor Quadro do Convidado\n(Detectado no Episódio)"]
        Rembg["Modo Atual (Local Grátis):\nrembg + LUT Contraste + 3 Linhas\n(miniatura.py)"]
        ReactionAI["Novo Modo Opcional (Capas de Corte):\nExpressão 'Choque' / 'Apontando'\nvia GPT-Image / PuLID-FLUX"]
    end

    subgraph AutoClipsDark["Pipeline Canal Dark (Ruptura)"]
        Script["Roteiro Cena a Cena\n(dark/roteiro.py)"]
        Wiki["Modo Atual:\nWikimedia Commons + Pexels\n(dark/imagens.py)"]
        BrollAI["Novo Fallback IA:\nGeração de Cena Documental\n+ Câmera (Dolly-in / Orbit / Slow-mo)"]
    end

    Frame --> Rembg
    Frame --> ReactionAI
    Script --> Wiki
    Wiki -. "Se não achar foto histórica exata" .-> BrollAI
```

### 5.1. Evolução do `miniatura.py`: Expressões de Alta CTR ("Cara de Choque" / "Apontando") e Rim Light
1. **Melhoria 100% Local e Gratuita no `miniatura.py`**:
   * Hoje o `miniatura.py` recorta a pessoa do frame do podcast com `rembg`. Durante a varredura dos frames do corte, em vez de pegar apenas o frame com maior nitidez facial, podemos pontuar os frames pela **abertura da boca (MAR — *Mouth Aspect Ratio*) e abertura dos olhos/sobrancelhas** (usando pontos faciais leves via MediaPipe/OpenCV), selecionando automaticamente o frame real onde o convidado (ex.: Flávio Augusto, Bruno Perini, Tallis Gomes) está com a **expressão mais intensa, indignada ou apontando o dedo**!
   * Além disso, podemos aplicar um efeito automático de **Rim Light (Contorno Luminoso Amarelo `#FFD43B` — cor oficial do Papo de Dono)** ao redor da máscara alfa gerada pelo `rembg` (dilatando a máscara em 6px, aplicando *Gaussian Blur* e compondo atrás do recorte da pessoa), destacando instantaneamente o convidado do fundo escuro da thumbnail.
2. **Modo Opcional com IA Generativa (`Capa: cara de choque` / `Capa: apontando`)**:
   * Caso você queira testar capas ultra-apelativas estilo MrBeast/ Cortes Virais, basta enviar o recorte do convidado como imagem de referência para um modelo local com **PuLID-FLUX / InstantID** (na RTX 5060 com quantização FP8/GGUF) ou via API barata (`gpt-image-1` custa centavos por miniatura) com o prompt fixo de expressão de choque + iluminação dramática de estúdio.

### 5.2. B-Rolls Temáticos (`themed-broll`) e Movimentos de Câmera no `edit.py` e `dark/cenas.py`
1. **Banco Local de B-Rolls Temáticos para o `Papo de Dono`**:
   * Inspirado no template `themed-broll` (que tem apenas 8 temas fixos: `money`, `city`, `gaming`, `gym`, `nature`, `technology`, `food`, `travel`), podemos criar uma pasta local `data/brolls/` para o nicho `negocios` (`dinheiro`, `escritorio`, `bolsa_valores`, `fabrica`, `reuniao`, `grafico_queda`). Quando a IA (`analyze.py`) detectar que um corte curto menciona um conceito visual forte nos primeiros 4 segundos, o `edit.py` pode cobrir 2,5 segundos da fala com esse B-roll mantendo o áudio e a legenda na frente.
2. **Movimentos de Câmera Cinematográficos em `dark/cenas.py`**:
   * Os 10 efeitos de câmera mais usados no Estúdio de Vídeos (`crash-zoom`, `dolly-in`, `handheld`, `whip-pan`) podem ser simulados com **custo zero em FFmpeg/OpenCV** sobre as fotos do canal **Ruptura**:
     * **`crash-zoom` na revelação do colapso**: Em vez de apenas um Ken Burns linear lento, aplicar uma curva exponencial rápida de escala (`1.0 -> 1.35` em `0.4s` acompanhada do efeito sonoro `impacto` de `data/sons/`).
     * **`handheld` em cenas de tensão**: Adicionar uma oscilação senoidal suave nos eixos `(x, y)` de `±6px` (`sin(t*4)*6`) nas cenas marcadas com clima `tensao` ou `queda`, dando vida orgânica às fotos estáticas sem gastar créditos com modelos de vídeo.
