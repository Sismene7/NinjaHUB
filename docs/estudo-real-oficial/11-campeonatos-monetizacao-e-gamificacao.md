# 11. Campeonatos de Cortes ("Ganhar"), Monetização via PIX e Gamificação

**Escopo deste documento:** Engenharia reversa completa do ecossistema de monetização comunitária e retenção gamificada da plataforma Real Oficial (`app.realoficial.com.br`), cobrindo as rotas `/ganhar`, `/campeonatos`, `/campeonatos?view=earnings`, `/forum`, `/quests` e `/corte-ninja`, além dos 27 campeonatos mapeados na API `/v1/championships?active=true&limit=100`.

---

## 1. Estratégia de Crescimento Viral B2B2C (O "Whop / Clipay Brasileiro")

O maior motor de aquisição orgânica (*Product-Led Growth*) do Real Oficial é a aba **Ganhar** (`/ganhar` e `/campeonatos`). A empresa tropicalizou o modelo norte-americano das *Clipping Bounties* (popularizado pelo **Whop Content Rewards** e **Clipay**) para o mercado brasileiro, criando um **marketplace B2B2C de distribuição massiva de vídeos curtos**:

```mermaid
flowchart TB
    subgraph B2B["Lado B2B (Patrocinadores & Criadores Gigantes)"]
        Brands["Marcas & Streamings\n(Prime Video, Riot Games / Wild Rift / CBLOL)"]
        Creators["Influenciadores, Podcasters & Artistas\n(Podpah, Yuri22, Marcos & Belutti, Paulinho o Loko)"]
        RealSelf["Próprio Real Oficial\n(Campanha Real Creators IA)"]
    end

    subgraph Platform["Plataforma Real Oficial (/v1/championships)"]
        Pool["Pool Garantido (Escrow em R$ ou Créditos)\nEx.: R$ 222k (Yuri22), R$ 28k (Prime Video)"]
        FastPass["FastPass (/v1/fastpass/me)\nProcessamento c/ Marca d'Água do Evento"]
        Audit["Motor de Auditoria & Scraper de Views\n(/submissions/scrape + OAuth / Bio Verify)"]
        SaaS["Consumo de Assinaturas & Créditos\n(Planos Lite, Creator, Viral)"]
    end

    subgraph Clippers["Lado B2C (Exército de 'Clipadores' / Canais de Cortes)"]
        Users["Milhares de Criadores de Cortes\n(ex.: 3.800 participantes no Yuri22)"]
        Socials["Redes Sociais (TikTok, Reels, Shorts)\nCentenas de milhões de views orgânicas"]
        Pix["Saque via PIX (/withdraw-ended)\nou Reinvestimento em Créditos"]
    end

    Brands & Creators & RealSelf -->|"Aportam Orçamento (Pool)"| Pool
    Pool --> Audit
    Users -->|"Pagam assinatura ou usam FastPass"| SaaS & FastPass
    Users -->|"Publicam dezenas de milhares de cortes"| Socials
    Socials -->|"Geram >2 Bilhões de Views c/ @ e Hashtags"| Brands & Creators & RealSelf
    Socials -->|"Scraping diário de métricas"| Audit
    Audit -->|"Paga CPM (R$ 0,50 a R$ 3,50/1k) ou Ranking"| Pix
```

### 1.1. Por que esse Modelo é uma Máquina de Dinheiro para a Plataforma?
1. **Subsídio Cruzado do CAC (Custo de Aquisição de Clientes)**: Quando o streamer *Yuri22* lança um campeonato de **R$ 222.000 em prêmios** (que atraiu **3.800 clipadores**, **44.900 vídeos postados** e **937,4 milhões de visualizações**) ou a *Prime Video* aporta **R$ 48.000** para divulgar *Invincible* e *Hazbin Hotel*, são os próprios influenciadores e marcas que trazem milhares de jovens para dentro do Real Oficial tentando ganhar dinheiro com cortes.
2. **Venda de "Pás na Corrida do Ouro"**: Para competir em alto nível nos campeonatos (cortar lives rápido, remover marcas d'água, legendar com estilos virais, usar várias contas), o participante acaba assinando os planos **Lite (R$ 59,90)**, **Creator (R$ 99,90)** ou **Viral (R$ 149,90)** e alugando vagas extras de redes sociais.
3. **O Loop Viral Infinito da Campanha *Real Creators***:
   * Na campanha própria **Real Creators** (`id: 01m7ekxyxg9jpc4pcsanxj4nrn`, categoria `ia`), o Real Oficial não precisa desembolsar caixa imediato todos os dias: ele distribui **30.000 créditos por dia** (custo marginal de GPU baixíssimo para a empresa, mas valor percebido de **R$ 1.200/dia** para os usuários) entre os 20 criadores com mais views no Instagram Reels, além de R$ 10.000 em dinheiro no final de 30 dias.
   * **Regra de ouro da campanha**:
     > *"Crie um vídeo com IA no Real Oficial, publique como Reel no seu Instagram e, na legenda, marque `@realoficial.creators` e escreva `'made by @realoficial.ia'` ou `'feito com @realoficial.ia'`. As duas coisas são obrigatórias: vídeo sem uma dessas frases na legenda pode ser desclassificado."*
   * **Resultado**: Em apenas parte da campanha já havia **49,5 milhões de visualizações** no Instagram Reels com a frase `"feito com @realoficial.ia"` na legenda — publicidade nativa gratuita em escala de dezenas de milhões de impressões.

---

## 2. Catálogo Completo dos 27 Campeonatos Mapeados (`/v1/championships`)

A inspeção da API `GET /v1/championships?active=true&limit=100` e da listagem de campanhas ativas e encerradas em `/campeonatos` (2 ativas por CPM, 3 ativas por ranking e 22 encerradas/orçamento esgotado, totalizando **27 campeonatos**) revelou duas modalidades distintas de remuneração:

### 2.1. Campeonatos Pagos por CPM (`payment_type: "cpm"` — Pagos por 1.000 Views)
Nestes campeonatos, qualquer participante que atingir o mínimo de visualizações recebe proporcionalmente ao número de views geradas até o orçamento total (*pool* garantido) se esgotar:

| # | Nome do Campeonato | Categoria / Patrocinador | CPM (por 1.000 views) | Pool Garantido (Orçamento) | Consumo do Pool | Participantes | Cortes Enviados | Views Geradas | Status |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | **Campeonato Prime Video 1 (Invincible, Helluva Boss e Hazbin Hotel)** | Streaming (Amazon Prime Video) | **R$ 3,50** | R$ 28.000,00 | 100% | 651 | 3.200 | **9,3M** | Orçamento esgotado |
| 2 | **Campeonato Prime Video 2 (Invincible, Helluva Boss e Hazbin Hotel)** | Streaming (Amazon Prime Video) | **R$ 2,00** | R$ 20.000,00 | 100% | 199 | 1.400 | **14,0M** | Orçamento esgotado |
| 3 | **Campeonato Rota do Enem** | Educação / Vestibular | **R$ 1,75** | R$ 5.000,00 | 100% | 245 | 7.300 | **2,9M** | Finalizado |
| 4 | **Campeonato Wild Rift (Wild Rounds 2026)** | E-sports (Riot Games) | **R$ 1,25** | ~R$ 14.900 (R$ 7,9K rest.) | 53% | 559 | 9.900 | **8,2M** | **Ativo (14d rest.)** |
| 5 | **Campeonato Cacheta League** | Jogos / Entretenimento | **R$ 1,20** | ~R$ 170 (R$ 167,22 rest.) | 2% | 104 | 690 | **144,1K** | **Ativo (76d rest.)** |
| 6 | **Campeonato CBLOL 2026** | E-sports (League of Legends) | **R$ 1,00** | R$ 15.000,00 | 100% | 923 | 9.500 | **15,0M** | Orçamento esgotado |
| 7 | **Campeonato Danilo e Davi** | Música Sertaneja | **R$ 1,00** | R$ 20.000,00 | 100% | 72 | 1.400 | **24,3M** | Orçamento esgotado |
| 8 | **Campeonato - Stream Gabriel Morais** | Streamer / Criador | **R$ 1,00** | ~R$ 8.100 (R$ 3,4K gar.) | 42% | 597 | 3.000 | **2,8M** | Finalizado |
| 9 | **Campeonato Marcos & Belutti** | Música Sertaneja | **R$ 0,75** | R$ 12.800,00 | 100% | 217 | 1.700 | **25,8M** | Orçamento esgotado |
| 10 | **Campeonato Blackoutz (Mundial de Fortnite)** | Gaming / E-sports | **R$ 0,75** | R$ 11.300,00 | 100% | 248 | 4.900 | **15,5M** | Orçamento esgotado |
| 11 | **Campeonato Moço do Te Amo 2.0** | Influenciador / Viral | **R$ 0,50** | R$ 10.000,00 | 100% | 79 | 2.300 | **51,2M** | Orçamento esgotado |
| 12 | **Academia Rafael Toro** | Finanças / Trading | **R$ 0,50** | ~R$ 9.800 (R$ 392,40) | 4% | 265 | 2.300 | **660,8K** | Finalizado |

### 2.2. Campeonatos Pagos por Ranking e Créditos Diários (`payment_type: "ranking" | "credits"`)
Nestes campeonatos, os prêmios são fixos para os primeiros colocados do leaderboard (Top 10, Top 20, etc.) ao final da temporada ou diariamente:

| # | Nome do Campeonato | Categoria / Organizador | Premiação Total | Participantes | Cortes Enviados | Views Totais | Status |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 13 | **Campeonato Yuri22** | Streamer / Cassino / IRL | **R$ 222.000,00** | **3.800** | **44.900** | **937,4M** | Finalizado |
| 14 | **Campeonato Podpah 4.0** | Podcast (Podpah) | Prêmios por Ranking | **982** | **33.500** | **535,0M** | **Ativo (14d rest.)** |
| 15 | **Campeonato Kosky V2** | Streamer / Criador | **R$ 15.000,00** | 440 | 7.800 | **365,5M** | Finalizado |
| 16 | **Campeonato Kosky (V1)** | Streamer / Criador | **R$ 10.000,00** | 537 | 7.200 | **299,4M** | Finalizado |
| 17 | **Campeonato Fontinnele RJ** | Influenciador / Criador | **R$ 10.000,00** | 475 | 5.600 | **241,0M** | Finalizado |
| 18 | **Campeonato Podpah 2.0** | Podcast (Podpah) | Prêmios por Ranking | 228 | 8.100 | **239,5M** | Finalizado |
| 19 | **Campeonato Vídeos com IA \| Real Oficial** | Real Oficial (IA) | **R$ 10.000,00** | 459 | 1.300 | **121,0M** | Finalizado |
| 20 | **Real Creators** | Real Oficial (`category: "ia"`) | **30.000 créd/dia** (~R$ 36k/mês) + **R$ 10.000** | 42 | 120 | **49,5M** | **Ativo (29d rest.)** |
| 21 | **Campeonato Paulinho o Loko** | GTA RP / Streamer | **R$ 8.000,00** | 148 | 3.900 | **15,6M** | Finalizado |
| 22 | **Campeonato CHASE** | Criador / Música / Gaming | **R$ 8.500,00** | 24 | 135 | **15,6K** | **Ativo (27d rest.)** |
| 23 | **Celso Athayde** | Empreendedorismo Social / Podcast | Ranking / Campanha | 124 | 1.900 | **726,6K** | Finalizado |
| 24–27 | **Demais edições anteriores (Podpah 1.0/3.0, Moço do Te Amo 1.0, etc.)** | Podcasts & Criadores | Pools de R$ 5k a R$ 50k | Centenas | Milhares | **>100M** | Finalizados |

> [!IMPORTANT]
> **Escala Comprovada pelos Números da API:** Somando apenas os campeonatos listados acima, os usuários do Real Oficial geraram **mais de 2,7 bilhões de visualizações** (`937,4M` no Yuri22 + `535M` no Podpah 4.0 + `365,5M` no Kosky V2 + `299,4M` no Kosky V1 + `241M` no Fontinnele + `239,5M` no Podpah 2.0 + `121M` no Vídeos IA + demais). Isso explica como o Real Oficial se tornou a plataforma dominante entre "clipadores" no Brasil.

---

## 3. Arquitetura de Auditoria de Views, Antifraude e Pagamentos PIX

### 3.1. Payload Real e Estrutura da Escada de Premiação (`credit_ranking.ladder` e `ranking_prizes`)
O objeto JSON retornado por `GET /v1/championships?active=true&limit=100` para a campanha `Real Creators` demonstra como o backend modela regras híbridas (créditos diários + prêmio em dinheiro em centavos no final):

```json
{
  "id": "01m7ekxyxg9jpc4pcsanxj4nrn",
  "name": "Real Creators",
  "organizer_name": "REALOFICIAL",
  "slug": "real-creators",
  "category": "ia",
  "thumbnail_url": "https://cdn.realoficial.com.br/championship-uploads/real-creators-capa-ksiufcai.jpg",
  "rules": "https://cdn.realoficial.com.br/championship-uploads/regulamento-real-rewards-v2-lqmiignf.pdf",
  "auto_approve": true,
  "is_active": true,
  "publication_status": "published",
  "submissions_paused": false,
  "start_date": "2026-11-16T03:00:00.000000Z",
  "end_date": "2026-12-16T02:59:59.000000Z",
  "payment_type": "credits",
  "ranking_prizes": [
    250000,
    180000,
    140000,
    110000,
    90000,
    75000,
    60000,
    45000,
    30000,
    20000
  ],
  "ranking_pool_cents": null,
  "ranking_pool_min_views": 50000,
  "settings": {
    "credit_ranking": {
      "ladder": [
        { "from": 1, "to": 1, "credits": 3000 },
        { "from": 2, "to": 2, "credits": 2500 },
        { "from": 3, "to": 3, "credits": 2000 },
        { "from": 4, "to": 5, "credits": 1750 },
        { "from": 6, "to": 10, "credits": 1500 },
        { "from": 11, "to": 20, "credits": 1150 }
      ]
    }
  }
}
```

**Matemática da Escada Diária (`credit_ranking.ladder`)**:
* **1º lugar**: `3.000 créditos`
* **2º lugar**: `2.500 créditos`
* **3º lugar**: `2.000 créditos`
* **4º e 5º lugares (2 × 1.750)**: `3.500 créditos`
* **6º ao 10º lugares (5 × 1.500)**: `7.500 créditos`
* **11º ao 20º lugares (10 × 1.150)**: `11.500 créditos`
* **Soma exata diária**: $3000 + 2500 + 2000 + 3500 + 7500 + 11500 = 30.000\text{ créditos/dia}$.

**Matemática do Prêmio em Dinheiro (`ranking_prizes` em centavos de BRL)**:
* `[250000, 180000, 140000, 110000, 90000, 75000, 60000, 45000, 30000, 20000]` = R$ 2.500 + R$ 1.800 + R$ 1.400 + R$ 1.100 + R$ 900 + R$ 750 + R$ 600 + R$ 450 + R$ 300 + R$ 200 = **R$ 10.000,00**.

### 3.2. Verificação de Propriedade da Conta Social e Scraping de Views
Para impedir que um usuário submeta links de vídeos virais de terceiros como se fossem seus, o Real Oficial opera uma arquitetura de verificação e coleta em 3 camadas:

1. **Verificação de Propriedade da Conta (`/v1/social-accounts/manual/verify`)**:
   * **Via OAuth (`/v1/social/connect`)**: Com a conta conectada via OAuth, os Reels/Shorts/TikToks que contêm a hashtag ou menção obrigatória da campanha entram **sozinhos** no ranking.
   * **Via Verificação Manual (`/v1/social-accounts/manual` + `/v1/social-accounts/manual/verify`)**: Como muitos "clipadores" possuem dezenas de contas secundárias no TikTok/Instagram e não querem (ou não podem) pagar vagas OAuth para todas, o sistema gera um **código alfanumérico único** que o usuário cola temporariamente na **Bio do perfil** do TikTok/Instagram/YouTube. O backend faz um scrape do perfil público, valida a presença do token na bio e vincula o `@handle` ao `user_id` do criador.
2. **Submissão e Coleta de Métricas (`/v1/championships/{id}/submissions/scrape/{subId}`)**:
   * Endpoints mapeados:
     * `POST /v1/championships/{id}/register` (inscrição no campeonato)
     * `POST /v1/championships/{id}/submissions` (envio manual de link do post)
     * `GET /v1/championships/{id}/submissions/my` (acompanhamento das próprias submissões)
     * `POST /v1/championships/{id}/submissions/scrape/{subId}` (disparo de atualização de métricas da publicação)
3. **Travas Antifraude e Gatilhos Mínimos (*Minimum View Thresholds*)**:
   * **Gatilho de Entrada do Vídeo (`10.000 views`)**: Um vídeo submetido só começa a pontuar depois de ultrapassar **10.000 visualizações reais**. Isso elimina *spam* de milhares de vídeos com 200 views e reduz drasticamente o custo de *scraping* contínuo de vídeos mortos. No dia em que o vídeo cruza a barreira de 10.000 views, todas as views acumuladas até aquele momento são creditadas retroativamente no delta do dia (`00h00` às `23h59 BRT`).
   * **Gatilho de Elegibilidade para Dinheiro (`ranking_pool_min_views: 50000`)**: Para receber prêmios em dinheiro, o participante precisa acumular no mínimo **50.000 views** válidas na campanha.
   * **Flag de Bloqueio (`championships_blocked: false`)**: No objeto `/v1/user`, existe a coluna dedicada `championships_blocked` (separada de `blocked` geral da conta), usada para banir de campeonatos usuários flagrados comprando *bots* de visualização, sem impedi-los de continuar pagando assinatura do SaaS.

### 3.3. Carteira de Ganhos e Saque via PIX
Os ganhos de campanhas por CPM são gerenciados pelos endpoints:
* `GET /v1/championships/my-cpm-earnings` (saldo consolidado de todos os campeonatos)
* `GET /v1/championships/{id}/my-cpm-earnings` (extrato por campeonato)
* `POST /v1/championships/{id}/cpm/request-payout` (solicitação de pagamento de campanha específica)
* `POST /v1/championships/my-cpm-earnings/withdraw-ended` (resgate consolidado de campanhas encerradas)

Para liberar o saque, o usuário deve preencher em `/settings` (`PUT /v1/profile`):
* `tax_id` (CPF ou CNPJ validado)
* `pix_key` (Chave PIX vinculada ao mesmo titular)
* `is_phone_confirmed: 1` (confirmação via WhatsApp/SMS com `phone_confirmation_code`)

---

## 4. Gamificação e Psicologia de Engajamento Diário (`/forum`, `/quests`, `/corte-ninja`)

Além dos campeonatos monetários, o Real Oficial utiliza quatro mecânicas clássicas de jogos mobile (*gacha / daily retention loops*) para viciar o usuário no acesso diário e forçar a conversão do *Free Trial* para planos pagos.

### 4.1. O "Truque Psicológico" das Missões e Check-in (`subscription_required: true`)
Ao inspecionar as respostas das APIs `GET /v1/quests` e `GET /v1/check-in/status`, descobrimos uma decisão de produto brilhante para conversão de assinaturas:

```json
// GET /api/v1/quests
{
  "rewards_enabled": false,
  "subscription_required": true,
  "quests": [
    {
      "key": "onboarding_completed",
      "type": "one_shot",
      "name": "Boas-vindas concluídas",
      "target": 1,
      "reward_credits": 15,
      "claimed": false,
      "claimed_at": null
    },
    {
      "key": "first_project",
      "type": "one_shot",
      "name": "Primeiro projeto criado",
      "target": 1,
      "reward_credits": 15,
      "claimed": false,
      "claimed_at": null
    },
    {
      "key": "first_render",
      "type": "one_shot",
      "name": "Primeiro corte gerado",
      "target": 1,
      "reward_credits": 30,
      "claimed": false,
      "claimed_at": null
    },
    {
      "key": "first_post",
      "type": "one_shot",
      "name": "Primeira publicação",
      "target": 1,
      "reward_credits": 45,
      "claimed": false,
      "claimed_at": null
    },
    {
      "key": "renders_10",
      "type": "milestone",
      "name": "10 cortes gerados",
      "target": 10,
      "reward_credits": 75,
      "claimed": false,
      "claimed_at": null
    }
  ]
}
```

* **Como funciona o gatilho de conversão (Efeito Zeigarnik + Aversão à Perda)**:
  * Durante o teste gratuito, o usuário conclui o onboarding, cria seu primeiro projeto e gera seu primeiro corte. Ele vê que tem **180 créditos em missões iniciais** (`15 + 15 + 30 + 45 + 75`) prontos para serem resgatados, mas o botão de resgate exige **uma assinatura ativa** (`subscription_required: true`, `"A compra de créditos avulsos não inclui o acesso às missões"`).
  * Isso reduz a barreira psicológica do plano `Lite` (R$ 59,90): o usuário sente que já tem créditos "ganhos" esperando para serem destravados.

### 4.2. Check-in Diário e Ofensiva (*Streaks* de 7, 14 e 30 Dias)
O endpoint `GET /v1/check-in/status` (`POST /v1/check-in`) recompensa o hábito de abrir o aplicativo todos os dias:

```json
// GET /api/v1/check-in/status
{
  "rewards_enabled": false,
  "subscription_required": true,
  "streak": 0,
  "checked_in_today": false,
  "cooldown": 0,
  "milestones": [
    {
      "days": 7,
      "reward_credits": 30,
      "claimed": false,
      "unreachable": false,
      "days_remaining": 7
    },
    {
      "days": 14,
      "reward_credits": 75,
      "claimed": false,
      "unreachable": false,
      "days_remaining": 14
    },
    {
      "days": 30,
      "reward_credits": 180,
      "claimed": false,
      "unreachable": false,
      "days_remaining": 30
    }
  ]
}
```
* Ao completar os 3 marcos no mês (7 + 14 + 30 dias consecutivos), o assinante acumula **285 créditos extras por mês** (`30 + 75 + 180`, equivalentes a quase 5 horas adicionais de processamento de cortes).

### 4.3. Roleta de Recompensas (`/v1/roulette/spin`) e Pesquisas Premiadas (`/v1/survey/*`)
* **Roleta (`POST /v1/roulette/spin`)**: Controlada pelas flags `eligible_for_roulette` e `roulette_cooldown` no objeto `/v1/user`, libera giros periódicos de créditos bônus para assinantes.
* **Pesquisas Premiadas (`/v1/survey/current`, `/v1/survey/start`, `/v1/survey/answers`, `/v1/survey/complete`, `/v1/survey/prize/ack`)**: Micro-questionários de pesquisa de produto dentro do app que concedem recompensas imediatas ao serem respondidos.

### 4.4. Minigame Interativo "Corte Ninja" (`/corte-ninja`, API `/v1/corte-ninja`)
Um detalhe curioso e criativo da plataforma é a rota `/corte-ninja`: um minigame completo estilo *Fruit Ninja* (usando os assets `https://cdn.realoficial.com.br/katana.png` e `sandstorm.mp3`), com placar e leaderboard próprio (` nickname` do usuário):
* **Mecânica do Jogo**:
  * 🎞️ **Trechos normais**: O jogador desliza a katana na tela para fatiar os trechos do vídeo e transformá-los em clipes (+pontos).
  * 💎 **Momento de Ouro**: Vale **3x pontos** e ativa efeito de câmera lenta (*Bullet Time*).
  * 💤 **Partes Chatas**: Funciona como a "bomba" do *Fruit Ninja* — se o usuário cortar uma parte chata, perde 1 das 3 vidas (`❤ ❤ ❤`).
* **Propósito no Produto**: Serve tanto como *easter egg* viral compartilhável nas redes sociais (botão `Compartilhar` ao final da partida) quanto para entreter o usuário na aba enquanto ele aguarda o processamento pesado de um vídeo longo em segundo plano.

---

## 5. Comparativo Estratégico: Campeonatos de Terceiros vs. Estratégia do AutoClips

No documento `CLAUDE.md` do **AutoClips**, está registrada uma decisão estratégica fundamental do projeto:
> *"Estratégia: canal próprio por nicho (o usuário descartou campanhas pagas tipo Whop/Clipay)."*

A análise profunda dos números reais dos 27 campeonatos do Real Oficial **valida 100% a sua decisão estratégica no AutoClips**. Veja o porquê na matemática real dos campeonatos:

| Métrica Econômica Real | Campeonatos de Cortes (Real Oficial / Whop) | Canais Próprios por Nicho (Estratégia AutoClips: `Papo de Dono` & `Ruptura`) |
| :--- | :--- | :--- |
| **Receita Média por Participante** | No *Campeonato CBLOL* (R$ 15.000 para 923 participantes), a média foi de apenas **R$ 16,25 por participante**. No *Wild Rift* (R$ 14.900 para 559 participantes), **~R$ 26,65 por participante**. | **100% da receita de AdSense (longos 8–12 min + Shorts)** + **100% das comissões de afiliados/produtos (`Garimpo`)** ficam com você. |
| **Risco de Orçamento Esgotado** | Nos campeonatos de CPM (ex.: *Prime Video*, *Marcos & Belutti*, *Danilo e Davi*), o pool esgota (`100%`) em poucos dias. Se um vídeo seu viralizar **depois** que o pool fechou, você ganha **R$ 0,00** pelas views excedentes. | Um vídeo longo de 8–12 min ou compilado de 20 min no YouTube continua gerando AdSense e vendas no **Garimpo** por meses ou anos (*evergreen*). |
| **Propriedade do Ativo (Equity)** | O canal do clipador fica poluído com hashtags obrigatórias (`@realoficial.creators`), marcas d'água de eventos (`FastPass`) e temas aleatórios (hoje sertanejo, amanhã LoL, depois desenho animado), destruindo o algoritmo do canal. | Canal hiper-segmentado por nicho (`negocios` no **Papo de Dono** com PrimoCast, Os Sócios, Irmãos Dias e G4; colapsos corporativos no **Ruptura**), construindo audiência fiel e alto RPM. |
| **Conformidade e Segurança** | Incentiva a corrida desenfreada sem curadoria, gerando strikes frequentes. | O **AutoClips** respeita carência de 48h (`limites.carencia_horas`), monitora mudanças de regras automaticamente (`vigia.py`), guarda prova da liberação (`podcasts.prova`) e foca em vídeos longos editados de 8–12 min e compilados que monetizam de verdade no YouTube Partner Program. |
