# 19 — Engenharia Comercial da Landing Page, Métricas Abertas (`/pt/stats`), Cases Podpah & G4, Comparativo OpusClip e Estrutura Corporativa

> **Escopo deste documento:** Análise estratégica, comercial e quantitativa das páginas públicas de alta conversão e transparência da Real Oficial (`https://realoficial.com.br`, `/pt/stats`, `/pt/cases/podpah`, `/pt/g4` e `/pt/alternatives/opus-clip-vs-real-oficial`), incluindo o inventário dos **26 vídeos de demonstração** da Landing Page, a auditoria matemática dos **4,88 bilhões de views** e **17,83 milhões de cortes**, o estudo de caso do **Podpah (1,23B+ views)**, os dados operacionais do **G4 Weekend** (canal acompanhado pelo AutoClips), o posicionamento competitivo contra o **OpusClip** e o mapeamento da holding internacional (**Real Oficial Ltda**, **Viral Day LLC**, **Clipero S. de R.L** e **ClipMap.gg**).

---

## 1. Dissecação da Landing Page (`https://realoficial.com.br`): Copywriting, Psicologia de Preço e Demos

A página inicial da Real Oficial deixou de ser a landing page de um simples "cortador de podcasts" para se posicionar como um **"Estúdio Completo de Conteúdo com IA"** (*"Todas as IAs de vídeo, imagem e cortes em um só lugar. Os melhores modelos do mundo em uma assinatura só, em reais e com Pix."*).

```mermaid
flowchart TB
    subgraph TopBar["1. Barra de Topo (Incentivo Financeiro Diário)"]
        RC["NOVO Real Creators: até R$ 1.000 em créditos por dia\npara os 20 creators de IA com mais views"]
    end

    subgraph Hero["2. Hero Tripartido por Intenção do Usuário"]
        H1["TENHO VÍDEO LONGO\nTransformar em cortes ->"]
        H2["QUERO GERAR UM VÍDEO\nGerar um vídeo com IA ->"]
        H3["QUERO UMA IMAGEM\nGerar uma imagem com IA ->"]
    end

    subgraph Demos["3. Prova Visual Imediata (26 Vídeos MP4 no CDN)"]
        D1["Real Xablau (p2-original.mp4 vs p2-final.mp4)"]
        D2["Xablau Lite (5 pares Antes/Depois: Influencer, 3D, Anime, Sapo)"]
        D3["Catálogo de 23 Modelos Vídeo IA (tella/ai-videos/*.mp4)"]
        D4["Real Prisma 9:16 (kosky1.mp4, kosky2.mp4, kosky3.mp4)"]
    end

    subgraph Anchor["4. Ancoragem Econômica no Plano Lite (R$ 59,90 = 1.800 cr)"]
        A1["1 crédito = R$ 0,03327 no Lite (vs R$ 0,04 avulso)\n= 30h de cortes OU 360 imagens OU 120 vídeos de 5s"]
    end

    TopBar --> Hero --> Demos --> Anchor
```

### 1.1. Inventário Completo dos 26 Vídeos de Demonstração da Landing Page
A inspeção do DOM de `https://realoficial.com.br` (`landing_page.videos` em `/tmp/ro_7_fronts.json`) revelou **26 elementos `<video>`** estrategicamente distribuídos em 4 blocos visuais para eliminar o ceticismo do visitante antes mesmo do cadastro:

| Bloco da Landing Page | Arquivos de Vídeo Carregados (`src`) | Papel na Conversão |
| :--- | :--- | :--- |
| **1. Comparador Principal `Real Xablau`** *(Antes vs. Depois)* | • `https://cdn.realoficial.com.br/p2-original.mp4`<br>• `https://cdn.realoficial.com.br/p2-final.mp4` | Demonstra a troca completa de personagem/cenário preservando voz, lábios e movimento de câmera. |
| **2. Carrossel `Xablau Lite`** *(5 Pares Antes/Depois = 10 vídeos)* | • `.../xablau-lite/lite2-influencer-ela-antes.mp4` & `...-depois.mp4`<br>• `.../xablau-lite/lite2-3d-antes.mp4` & `...-depois.mp4`<br>• `.../xablau-lite/lite2-anime-antes.mp4` & `...-depois.mp4`<br>• `.../xablau-lite/lite2-sapo-antes.mp4` & `...-depois.mp4`<br>• `.../xablau-lite/lite2-influencer-ele-antes.mp4` & `...-depois.mp4` | Promove a cota diária gratuita de dancinhas/personagens inclusa nos planos pagos (**20s/dia no Lite**, **40s/dia no Criador** e **80s/dia no Viral**, em vídeos de até 10s com 1 personagem). |
| **3. Vitrine Multi-Modelo (`tella/ai-videos/*`)** *(9 instâncias / 7 modelos)* | • `https://realoficial.com.br/tella/ai-videos/minimax-h3.mp4` *(2x)*<br>• `https://realoficial.com.br/tella/ai-videos/kling-3-0.mp4` *(2x)*<br>• `https://realoficial.com.br/tella/ai-videos/veo-3-1.mp4`<br>• `https://realoficial.com.br/tella/ai-videos/seedance-2-0.mp4`<br>• `https://realoficial.com.br/tella/ai-videos/wan-3-0.mp4`<br>• `https://realoficial.com.br/tella/ai-videos/grok-imagine.mp4`<br>• `https://realoficial.com.br/tella/ai-videos/ltx-2-3.mp4` | Exibe amostras oficiais lado a lado com o custo em créditos por segundo e a conversão exata em Reais no plano Lite. |
| **4. Reframe Proprietário `Real Prisma 9:16`** *(5 instâncias / 3 vídeos)* | • `https://cdn.realoficial.com.br/kosky1.mp4` *(2x)*<br>• `https://cdn.realoficial.com.br/kosky2.mp4` *(2x)*<br>• `https://cdn.realoficial.com.br/kosky3.mp4` | Demonstra a transformação automática de `16:9 -> 9:16` em 3 cenários: *Podcasts e entrevistas*, *Gameplays e reacts* e *Aulas e telas compartilhadas*. |

### 1.2. A Matemática de Ancoragem de Preço em Reais (Cálculo Baseado no Plano Lite)
Diferente da API interna (que precifica a recarga avulsa em `1 crédito = R$ 0,04`), a Landing Page calcula todos os preços em BRL dividindo o valor mensal do **Plano Lite (`R$ 59,90`)** pela franquia de **`1.800 créditos`**, resultando em um custo unitário ancorado de **`R$ 0,033277 por crédito`**:

| Item Exibido na Vitrine da Landing Page | Custo em Créditos | Preço Ancorado Exibido na Landing Page (`Lite`) | Preço na Recarga Avulsa (`R$ 0,04/cr`) |
| :--- | :---: | :---: | :---: |
| **Vídeo 5s no `MiniMax Real H3 Ultra`** (`3 cr/s`) | `15 cr` | **`≈ R$ 0,50`** | R$ 0,60 |
| **Vídeo 6s no `LTX 2.3 Pro` 1080p** (`13 cr/s`) | `78 cr` | **`≈ R$ 2,60`** | R$ 3,12 |
| **Vídeo 5s no `MiniMax H3`** (`17 cr/s`) | `85 cr` | **`≈ R$ 2,83`** | R$ 3,40 |
| **Vídeo 5s no `Wan 3.0` Promo -50%** (`21 cr/s`) | `105 cr` | **`≈ R$ 3,49`** | R$ 4,20 |
| **Vídeo 5s no `Seedance 2.0 Fast`** (`25 cr/s`) | `125 cr` | **`≈ R$ 4,16`** | R$ 5,00 |
| **Vídeo 5s no `Kling 3.0` sem som** (`33 cr/s`) | `165 cr` | **`≈ R$ 5,49`** | R$ 6,60 |
| **Vídeo 5s no `Grok Imagine`** (`35 cr/s`) | `175 cr` | **`≈ R$ 5,82`** | R$ 7,00 |
| **Vídeo 4s no `Veo 3.1 Fast`** (`49 cr/s`) | `196 cr` | **`≈ R$ 6,52`** | R$ 7,84 |
| **Imagem no `GPT Image 2`** (Padrão) | `5 cr` | **`≈ R$ 0,17`** | R$ 0,20 |
| **Imagem no `FLUX.2 Klein 4B` / `Z-Image Turbo`** | `8 cr` | **`≈ R$ 0,27`** | R$ 0,32 |
| **Imagem no `Krea 2 Turbo`** | `10 cr` | **`≈ R$ 0,33`** | R$ 0,40 |
| **Imagem no `Nano Banana 2`** (Premium) | `32 cr` | **`≈ R$ 1,06`** | R$ 1,28 |

### 1.3. Descobertas de Retenção e Coleta de Metadados nos Probes de Backend (`/tmp/ro_7_fronts.json`)
Os probes de API realizados em paralelo à captura da Landing Page revelaram três detalhes operacionais importantes:
1. **Expiração de Arquivos em Contas Grátis (`GET /api/v1/account/retention`)**:
   ```json
   {
     "success": true,
     "data": {
       "has_plan": false,
       "retention_days": 3,
       "protected_until": null
     }
   }
   ```
   Enquanto os **créditos não expiram**, os **vídeos/projetos gerados no teste grátis têm retenção de apenas 3 dias (`retention_days: 3`)** caso o usuário não assine um plano pago — forte pressão de urgência para conversão pós-teste!
2. **Pool Limitado do FastPass (`GET /api/v1/fastpass/me`)**:
   ```json
   {
     "eligible": false,
     "reason": "event_ended",
     "entry": null,
     "slots": { "total": 100, "free": 0 }
   }
   ```
   O evento promocional *FastPass* opera com um limite estrito de **100 vagas (`total: 100`)** para furar a fila de renderização.
3. **Extração Instantânea de Metadados e Capítulos (`POST /api/v1/videoMetadata`)**:
   Ao testar o endpoint com o episódio **`PrimoCast 541`** (`https://www.youtube.com/watch?v=h7M61gcooHI` — *"POR QUE TANTAS EMPRESAS ESTÃO FECHANDO? (E COMO SALVAR A SUA)"*, duração `01:50:30`), a API retornou instantaneamente o JSON abaixo para alimentar o estimador de créditos antes mesmo de o usuário criar a conta:

```json
{
  "message": "Dados do vídeo obtidos com sucesso.",
  "data": {
    "url": "https://www.youtube.com/watch?v=h7M61gcooHI",
    "platform": "youtube",
    "video_id": "h7M61gcooHI",
    "published_at": "2026-10-23T04:57:30.000000Z",
    "title": "POR QUE TANTAS EMPRESAS ESTÃO FECHANDO? (E COMO SALVAR A SUA) | PrimoCast 541",
    "description": "FALE COM O TIME DO MARCOS PELOZATO: https://r.oprimorico.com.br/5a74c3b641\n\nPOR QUE TANTAS EMPRESAS ESTÃO FECHANDO? E COMO SALVAR A SUA | PrimoCast 541\n\nPor que tantas empresas estão fechando no Brasil? E o que fazer para salvar um negócio antes que seja tarde?\n\nNeste PrimoCast, recebemos Marcos Pelosato para entender como dívidas, juros e erros de gestão podem colocar uma empresa em risco — mesmo quando ela fatura milhões. Falamos sobre os sinais de alerta no fluxo de caixa, a diferença entre faturamento e lucro e como funciona a recuperação judicial.\n\nUma conversa para quem empreende, está enfrentando dificuldades ou quer preparar seu negócio para 2027.\n\nHosts: Kaique @kaique.editor e Lucão @lucaszafraa\n\nConvidado: Marcos Pelozato @marcospelozato.oficial\n\nSua marca no PrimoCast: publicidade@timeprimo.com\n\nPOR QUE TANTAS EMPRESAS ESTÃO FECHANDO? E COMO SALVAR A SUA | PrimoCast 541\n\n0:00 O cenário atual das empresas no Brasil\n2:01 Desmistificando a recuperação judicial\n5:09 O que acontece quando uma empresa pede socorro?\n7:53 O perigo de perder o timing do negócio\n13:01 O peso do psicológico na gestão empresarial\n15:52 A cultura de parecer em vez de ser\n19:12 Vender a empresa: fracasso ou estratégia?\n24:35 O impacto da nova reforma tributária\n29:06 Os problemas mais comuns que levam à crise",
    "thumbnail_url": "https://i.ytimg.com/vi/h7M61gcooHI/maxresdefault.jpg",
    "channel_title": "PrimoCast",
    "channel_id": "UCfMA8s_QXPPcuOTjTDFb4vA",
    "views": "25520",
    "comments": "8",
    "likes": "390",
    "duration": "01:50:30"
  }
}
```

### 1.4. Dissecação do FAQ de Quebra de Objeções da Landing Page (8 Perguntas)
O bloco final da Landing Page responde às **8 principais objeções de compra** identificadas pelo suporte da plataforma:

| # | Pergunta no FAQ (`https://realoficial.com.br`) | Resposta Oficial & Regra de Negócio Revelada |
| :---: | :--- | :--- |
| `01` | *O que está incluído no teste grátis?* | Gera **3 clipes gratuitos com marca d'água**, sem cadastrar cartão de crédito. Planos pagos liberam exportação sem marca d'água. |
| `02` | *Preciso saber editar vídeos?* | Não. A IA sugere trechos, ajusta o enquadramento (`Real Prisma 9:16`) e adiciona legendas automaticamente, mantendo o editor web disponível para ajustes finos. |
| `03` | *Posso publicar direto nas minhas redes?* | Sim. Todos os planos pagos incluem postagem automática e **acesso à API/MCP**. Limite de contas conectadas: **Lite = 1 rede**, **Creator = até 3 redes**, **Viral = até 6 redes**. |
| `04` | *Quanto tempo leva para gerar os cortes?* | Depende da duração do vídeo; o painel exibe progresso em tempo real e libera os primeiros cortes via *Time-To-First-Clip*. |
| `05` | *Como funciona a cobrança? Posso cancelar?* | Assinatura mensal ou anual (anual até **25% mais barato**, com **todos os créditos do ano liberados de uma só vez no ato da assinatura!**). Cancelamento livre a qualquer momento. |
| `06` | *Que vídeos posso usar?* | Links do **YouTube, Twitch, Kick ou Google Drive**, ou upload direto de arquivo local, suportando vídeos brutos de **até 10 horas de duração**. |
| `07` | *Quais modelos posso usar para gerar imagens?* | `GPT Image 2`, `Nano Banana 2`, `FLUX.2`, `Qwen Image`, `Z-Image` e `Krea`, debitando do mesmo saldo único de créditos dos cortes e vídeos. |
| `08` | *Tradução de legendas e dublagem são a mesma coisa?* | Não: a **tradução** muda o texto das legendas para outro idioma (grátis nos planos), enquanto a **dublagem** gera uma nova faixa de áudio falada com IA mantendo o timbre do locutor. |

---

## 2. Auditoria das Estatísticas Abertas (`https://realoficial.com.br/pt/stats`)

Seguindo a tendência de *Open Startups*, a Real Oficial mantém a página pública `/pt/stats` puxando dados diretamente do backend de hora em hora (*"Sem arredondamento pra cima, sem número de palco"*). Abaixo está a consolidação e a análise financeira/operacional dos números capturados em **16 de novembro de 2026 às 02:20**:

### 2.1. Painel Geral e Ecossistema de Campeonatos

| Métrica Oficial Auditada (`/pt/stats`) | Valor Exato Reportado | Insights e Derivadas Matemáticas Extraídas |
| :--- | :---: | :--- |
| **Views no Total (Plataforma Inteira)** | **`4.884.897.557`** (~4,9 bi) | Soma estrita sem dupla contagem: **Views de Campeonatos (`3,2 bi`) + Views de Contas Conectadas (`1,7 bi`)**. |
| **Cortes Gerados com IA (Total Histórico)** | **`17.833.760`** (~17,8 mi) | Considerando uma média de 25 cortes por hora de vídeo bruto, equivale a **~713.350 horas de vídeo longo processadas**. |
| **Campeonatos Realizados** | **`27`** | Média de **~300 clipadores participantes por campeonato** (considerando sobreposição) e **6.429 cortes publicados por edição**. |
| **Clipadores Participantes (Campeonatos)** | **`8.099`** | Força de trabalho distribuída de distribuição orgânica. |
| **Cortes Publicados em Campeonatos** | **`173.600`** | Representam ~0,97% de todos os 17,8M de cortes gerados na plataforma (apenas os melhores vão para campeonatos). |
| **Views Vindas de Campeonatos** | **`3,2 bilhões`** | Média exata de **`18.511 views por corte publicado`** e **~395.110 views geradas por clipador participante**. |
| **Engajamento Total nos Campeonatos** | **`244,5 mi`** curtidas<br>**`1.763.849`** comentários<br>**`43,1 mi`** compartilhamentos | Taxa de Like-to-View de **7,64%** e Share-to-View de **1,35%** (altíssima viralidade orgânica no TikTok/Reels/Shorts). |
| **Total Pago aos Clipadores** | **`R$ 135.510`** | **Dado estratégico crucial:** Dividindo `R$ 135.510` por `3.200.000.000 views`, o **custo efetivo pago aos clipadores foi de apenas R$ 0,042 por 1.000 views (CPM efetivo de 4,2 centavos de real!)**, pois muitos cortes continuam gerando centenas de milhões de views *após* o encerramento do teto de premiação do campeonato! |

### 2.2. Desempenho Agregado de Contas Conectadas (30 Dias vs. 12 Meses)

| Indicador de Contas Conectadas | Últimos 30 Dias | Últimos 12 Meses | Proporção 30d / 12m (Aceleração Recente) |
| :--- | :---: | :---: | :--- |
| **Visualizações (`views`)** | **`359,3 milhões`** | **`1,7 bilhão`** | **21,1%** de todas as views de 12 meses ocorreram apenas nos últimos 30 dias! |
| **Alcance (`reach`)** | **`115,4 milhões`** | **`815 milhões`** | Frequência média de ~3,11 views por usuário alcançado nos últimos 30 dias. |
| **Impressões (`impressions`)** | **`112,7 milhões`** | **`1,1 bilhão`** | Medido nas redes que separam impressões de views. |
| **Publicações (`posts`)** | **`121.825`** | **`294.826`** | **41,3% de todos os posts do ano foram publicados no último mês** (~4.060 posts/dia via plataforma!). |
| **Curtidas (`likes`)** | **`22,8 milhões`** | **`96 milhões`** | Média de 187 curtidas por post publicado nos últimos 30 dias. |
| **Comentários (`comments`)** | **`634.667`** | **`3.053.762`** | Média de 5,2 comentários por post nos últimos 30 dias. |
| **Compartilhamentos (`shares`)** | **`2 milhões`** | **`11,4 milhões`** | Média de 16,4 compartilhamentos por post nos últimos 30 dias. |
| **Salvamentos (`saves`)** | **`543,7 mil`** | **`3,5 milhões`** | Forte indicador de retenção algorítmica. |
| **Taxa de Engajamento Oficial** | **`31,5%`** | **`17,2%`** | Salto de +14,3 p.p. na taxa de engajamento recente. |

---

## 3. Estudo de Caso Podpah (`/pt/cases/podpah`): 1,23 Bilhão de Views e "O Tempo Composto"

O case comercial mais forte da Real Oficial é a parceria com o **Grupo Podpah** (documentada em `https://realoficial.com.br/pt/cases/podpah`). Ele ilustra como a plataforma vende **Campeonatos de Clipadores B2B** (contato direto no rodapé: `paulo@realoficial.com.br`) para grandes podcasts e marcas:

```mermaid
flowchart LR
    M0["Dia 1 (17/11/2025)\nInício da 1ª Edição\nMeta: 100M views"] --> M1["Dia 25 (12/12/2025)\n100M views\n(Meta original batida!)"]
    M1 --> M2["Dia 104 (01/03/2026)\n345M views · 10.126 cortes\n(Fim da 1ª Edição: 3,5x a meta)"]
    M2 --> M3["Dia 165 (01/05/2026)\n520M views acumuladas\n(Cauda longa + 2ª Edição)"]
    M3 --> M4["Dia 218 (23/06/2026)\n675M+ views · 14.785 cortes\n(Fim da 2ª Edição: 6,7x a meta)"]
    M4 --> M5["Dia 296 (09/09/2026)\n1,23B+ views · 38.627 cortes\n(3ª Edição 3.0 com 659 clipadores)"]
```

### 3.1. Raio-X das 3 Edições do Campeonato Podpah

| Fase / Edição | Período Oficial | Cortes Publicados | Views Orgânicas Entregues | Média de Views por Corte | Performance vs. Meta Original (`100M`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Meta de Briefing** | Definida no contrato inicial | — | `100.000.000` | — | `1,0x` (Batida em **25 dias**) |
| **1ª Edição** | `17/11/2025 — 01/03/2026` (104 dias) | **`10.126`** | **`345.000.000`** | `34.070 views/corte` | **`3,5x acima da meta`** (Contrato renovado) |
| **2ª Edição** | `02/03/2026 — 23/06/2026` (113 dias) | **`14.785`** | **`675.000.000`** | `45.654 views/corte` | **`6,7x acima da meta`** |
| **3ª Edição (Podpah 3.0)** | `01/07/2026 — 30/09/2026` *(parcial 09/09)* | **`13.716`** | **`213.000.000+`** | `15.529 views/corte` *(em maturação)* | **659 clipadores ativos** |
| **TOTAL ACUMULADO** | **~10 meses de operação** | **`38.627 cortes`** | **`1.230.000.000+ views`** | **`~31.843 views/corte`** | **`12,3x a meta original`** |

### 3.2. Distribuição de Pareto do Top 25 Cortes do Podpah (`89 Milhões de Views`)
A página `/pt/cases/podpah` lista individualmente os **25 maiores cortes** produzidos pela comunidade para o Podpah, que juntos somam **89 milhões de views orgânicas**:
* **Top 1:** `15,0M views`
* **Top 2 a 6:** `5,9M`, `5,2M`, `4,4M`, `4,2M`, `4,2M views`
* **Top 7 a 15:** `3,8M`, `3,3M`, `3,3M`, `3,1M`, `3,0M`, `3,0M`, `2,9M`, `2,8M`, `2,7M views`
* **Top 16 a 25:** `2,6M`, `2,5M`, `2,5M`, `2,5M`, `2,2M`, `2,1M`, `2,0M`, `2,0M`, `2,0M`, `1,9M views`

> **Tese Comercial ("O Tempo Composto"):** O argumento central de vendas para marcas e podcasts é a comparação com tráfego pago: *"Diferente de mídia paga (que para de gerar view no segundo que você desliga o budget), corte orgânico continua viralizando. Cada corte publicado é um ativo que rende views por tempo indeterminado."* Como sintetizou **Victor Assis (CEO do Grupo Podpah)** no depoimento oficial: *"O campeonato de clipadores virou a nova página de fofoca: é onde o conteúdo realmente se espalha hoje."*

---

## 4. Análise do Evento "G4 Weekend" (`https://realoficial.com.br/pt/g4`)

A página `/pt/g4` documenta uma campanha de *Product-Led Growth (PLG)* e co-marketing realizada nos dias **04 e 05 de abril de 2026** em parceria com o **G4 Educação** (Tallis Gomes, Alfredo Soares e Bruno Nardon — **um dos 4 canais de negócios monitorados pelo seu AutoClips para o canal Papo de Dono!**).

### 4.1. Mecânica e Métricas Operacionais Reais do G4 Weekend
Durante os dois dias do fim de semana, a Real Oficial liberou **processamento 100% gratuito e sem limite de vídeos** (com a trava de concorrência de **1 vídeo por vez por usuário**) com a meta pública de processar **10.000 horas de vídeo**:

| Métrica do G4 Weekend (`/pt/g4`) | Valor Registrado | O que Revela sobre o Comportamento de Uso e Infraestrutura |
| :--- | :---: | :--- |
| **Horas de Vídeo Processadas** | **`2.123,2 horas`** | Atingiu **21,2% da meta** de 10.000h no fim de semana (~127.392 minutos de vídeo bruto analisados). |
| **Usuários Ativos no Evento** | **`1.572 usuários`** | Média de **1,35 hora de vídeo processada por usuário ativo** durante o fim de semana. |
| **Vídeos Longos Processados** | **`2.355 vídeos`** | Média de **1,50 vídeo longo enviado por usuário** e duração média de **54,1 minutos por vídeo longo** (`2.123,2h / 2.355`). |
| **Cortes Criados pela IA** | **`63.664 cortes`** | Média exata de **`27,03 cortes gerados por vídeo longo`** (ou **30,0 cortes por hora de vídeo bruto** — confirma a promessa da Landing Page de *"20 a 30 cortes por hora"*!). |
| **Cortes Efetivamente Baixados** | **`7.280 downloads`** | **Taxa de aproveitamento real (`Download-to-Generated Ratio`): `11,43%`!** De cada 27 cortes que a IA do Real Oficial gera por vídeo, o usuário humano aprova e baixa em média **3,09 cortes** (`7.280 / 2.355 vídeos`). |
| **Tempo Médio / Hora & Economia** | **`9,2 min`** / **`31.832h`** | A plataforma calcula 15 horas de edição manual economizadas para cada 1 hora de vídeo bruto processado (`2.123,2h × 15 = 31.848h`). |

> **Insight Direto para o AutoClips (`Papo de Dono`):** Os números do G4 Weekend provam empiricamente que gerar 27 cortes por episódio de 54 minutos produz **88,5% de descarte** (`63.664 gerados` vs `7.280 baixados`), forçando o criador a perder tempo assistindo dezenas de cortes medianos. A filosofia do **AutoClips** em `src/autoclips/analyze.py` — selecionar cirurgicamente apenas os **melhores cortes curtos de altíssimo impacto + 1 vídeo longo estruturado de 8–12 min** a partir dos episódios do **G4** e do **PrimoCast** — alinha-se exatamente com os ~3 cortes por vídeo que os usuários realmente aproveitam!

---

## 5. Posicionamento Competitivo: `Opus Clip vs Real Oficial` (`/pt/alternatives/opus-clip-vs-real-oficial`)

Na página de comparativo direto (revisada em 22/08/2026), a Real Oficial adota uma postura de **"Comparativo Transparente"** para capturar o tráfego de busca de criadores brasileiros pesquisando pelo líder global **OpusClip**:

| Critério Comparado | Real Oficial | OpusClip | Vantagem / Argumento de Venda |
| :--- | :--- | :--- | :--- |
| **Plano Pago de Entrada** | **Lite: R$ 59,90/mês** | **Starter: US$ 15/mês** (~R$ 85–90 + IOF) | Real Oficial é ~30% mais barato no ticket mensal e elimina variação cambial e cartão internacional. |
| **Volume no Plano Inicial** | **`1.800 minutos` (30 horas)** | **`150 minutos` (2,5 horas)** | **12x mais minutos de processamento** no plano de entrada! É o argumento matador para podcasts e streamers. |
| **Validade dos Créditos** | **Não expiram (`∞`)** | **Expiram em 60 dias** (no plano mensal) | Elimina a aversão à perda de saldo acumulado em meses de menor produção. |
| **Moeda e Pagamento** | **BRL, PIX e meios locais** (Asaas) | **USD e cartão internacional** (Stripe) | Aprovação instantânea via PIX para criadores jovens e agências brasileiras. |
| **Clipping de Live ao Vivo** | **Twitch e Kick em tempo real** | Não apresentado como clipping ao vivo | Diferencial para cortes de streamers durante a transmissão. |
| **Check-in Diário Gratuito** | **Até 30 min/dia no check-in** + 9 redes | Trial limitado | Gamificação diária para retenção de usuários gratuitos. |
| **Onde o OpusClip Vence** *(Admitido na página)* | Editor web, Brand Kit, Edição em Massa, API/MCP e Launchers | **AI B-Roll nativo + Exportação para Adobe Premiere Pro e DaVinci Resolve** (no plano Pro) | A Real Oficial reconhece abertamente que equipes internacionais dependentes de timelines XML do Premiere/DaVinci devem testar o OpusClip Pro. |

---

## 6. Estrutura Corporativa Internacional, Marcas e Ecossistema

A consolidação dos rodapés legais, termos, headers de rede e bundles JavaScript revela que o projeto opera sob uma estrutura societária multi-jurisdição e um ecossistema de produtos satélites:

```mermaid
flowchart TB
    subgraph Holding["Estrutura Societária e Jurisdições"]
        BR["Brasil:\nReal Oficial Ltda\n(CNPJ 62.303.021/0001-33)"]
        US["Estados Unidos:\nViral Day LLC\n(App Android: com.viralday.app)"]
        LATAM["América Latina / Espanhol:\nClipero S. de R.L"]
    end

    subgraph TechPartner["Engenharia e Operações"]
        Codari["Codari (codari.com.br)\nChatwoot: clientezza.codari.com.br\nComercial B2B: paulo@realoficial.com.br\nSuporte/Segurança: suporte@realoficial.com.br"]
    end

    subgraph Ecosystem["Produtos, Eventos e Canais Satélites"]
        ClipMap["ClipMap (clipmap.gg)\nDiretório Público de Lives e Cortes"]
        Social["Canais Oficiais:\n@dosilencioaoviral (YouTube / Instagram / TikTok)"]
        Events["Eventos Sazonais:\nG4 Weekend, Ney Day, Kick Week,\nCopa dos Cortes, Instituto O Grito, Real Creators"]
    end

    Holding --> TechPartner --> Ecosystem
```

1. **As 3 Entidades Legais e Marcas Globais (Mesmo Backend e Mesmo Servidor MCP)**:
   * **Brasil (`Real Oficial Ltda` — CNPJ `62.303.021/0001-33`)**: Opera a marca principal **Real Oficial** (`realoficial.com.br`), focada no público lusófono com cobrança em BRL via Asaas/PIX.
   * **Estados Unidos (`Viral Day LLC`)**: Opera a marca em inglês **Viral Day** (cujo identificador ainda batiza o aplicativo Android oficial na Google Play Store: `com.viralday.app`) com cobrança em USD via Stripe (`stripe_account: "intl"`).
   * **América Latina / Hispânico (`Clipero S. de R.L`)**: Sociedade de Responsabilidade Limitada (típica do México/Panamá) que opera a marca em espanhol **Clipero** para o mercado hispano-americano.
2. **Engenharia, Infraestrutura de Borda e Contatos Chave**:
   * **Codari (`codari.com.br`)**: Braço de engenharia de software identificado pelo servidor Chatwoot autohospedado em `https://clientezza.codari.com.br` com verificação HMAC.
   * **Proteção Anti-DDoS na Documentação (`docs.realoficial.com.br`)**: Hospedada na borda da **Railway** em São Paulo (`railway-hikari/gru1.jrt2`), protegida por challenge de tráfego pesado (*"Checking your browser — railway-hikari/gru1.jrt2"*).
   * **Dedicatória Pessoal dos Fundadores**: Em todas as páginas institucionais da plataforma consta a assinatura afetiva do fundador: *"Este projeto é dedicado ao amor da minha vida, Bia, e à nossa filha, Maria. Nossa maior inspiração para sonhar mais alto e seguir em frente todos os dias."*

---

## 7. Engenharia de SEO Programático, Atribuição Cross-Domain (`ro_vid` & `fbp`) e Sitemap Comercial

A análise dos hiperlinks extraídos da Landing Page (`landing_page.links` em `/tmp/ro_7_fronts.json`) revela duas estratégias avançadas de aquisição de tráfego pago e orgânico:

### 7.1. Propagação Determinística de Identidade entre Domínios e Lojas Mobile (`ro_vid` + `fbp`)
Como a página de marketing (`realoficial.com.br`) é separada do web app (`app.realoficial.com.br`) e das lojas mobile (Apple App Store e Google Play), um script client-side reescreve dinamicamente todos os links de conversão injetando dois parâmetros de rastreamento:
* **`ro_vid`** (*Real Oficial Visitor ID*): UUID v4 gerado na primeira visita (ex.: `ro_vid=da357315-4927-4300-96f2-9773266bf577`).
* **`fbp`** (*Meta/Facebook Browser Pixel ID*): Valor do cookie `_fbp` (ex.: `fbp=fb.2.1794858221622.147275093783106538`).

**Exemplos reais capturados nos links da página:**
* **Cadastro Web:** `https://app.realoficial.com.br/auth/sign-up?ro_vid=da357315-4927-4300-96f2-9773266bf577&fbp=fb.2.1794858221622.147275093783106538`
* **Google Play Store (`Install Referrer`):** `https://play.google.com/store/apps/details?id=com.viralday.app&referrer=ro_vid%3Dda357315-4927-4300-96f2-9773266bf577%26fbp%3Dfb.2.1794858221622.147275093783106538`
* **Apple App Store (iOS):** `https://apps.apple.com/br/app/real-oficial-cortes-virais/id6780959182`

Graças ao parâmetro `referrer=` da Google Play Store e à query string em `app.realoficial.com.br`, quando o usuário paga um PIX no backend (via Asaas), o servidor consegue disparar a **Conversions API (CAPI) da Meta, TikTok e Google** atribuindo a compra exatamente ao anúncio que trouxe o visitante, mesmo que ele tenha trocado do navegador para o aplicativo Android!

### 7.2. Mapa Completo das Landing Pages de SEO e Tráfego Pago (`/pt/*`)

| Cluster de Aquisição | URL Oficial Mapeada | Intenção de Busca / Tráfego Alvo |
| :--- | :--- | :--- |
| **Capturas de Fundo de Funil (Concorrentes)** | • `https://realoficial.com.br/pt/alternatives/opusclip`<br>• `https://realoficial.com.br/pt/alternatives/opus-clip-preco`<br>• `https://realoficial.com.br/pt/alternatives/opus-clip-vs-real-oficial` | Usuários brasileiros buscando *"alternativa ao Opus Clip"* ou assustados com o preço em dólar do OpusClip. |
| **SEO de Cauda Longa (`/pt/tools/*`)** | • `https://realoficial.com.br/pt/tools/editor-de-cortes-com-ia`<br>• `https://realoficial.com.br/pt/tools/ia-para-cortes-de-podcast`<br>• `https://realoficial.com.br/pt/tools/gerador-de-shorts-com-ia`<br>• `https://realoficial.com.br/pt/tools/gerador-de-reels-com-ia`<br>• `https://realoficial.com.br/pt/tools/ferramenta-para-cortes-de-video`<br>• `https://realoficial.com.br/pt/tools/melhores-ferramentas-para-cortes` | Captura orgânica no Google para todas as variações semânticas de ferramentas de cortes, Shorts e Reels com IA. |
| **Landing Pages Dedicadas de Ads (`/pt/ads/*`)** | • `https://realoficial.com.br/pt/ads/imagens-ia`<br>• `https://realoficial.com.br/pt/ads/traducao-legendas`<br>• `https://realoficial.com.br/pt/ads/dublagem-audio`<br>• `https://realoficial.com.br/pt/ads/templates`<br>• `https://realoficial.com.br/pt/ads/launcher` | Páginas de destino específicas para campanhas de Google Ads / Meta Ads focadas em uma única funcionalidade. |
| **Páginas de Features (`/pt/features/*`)** | • `https://realoficial.com.br/pt/features/viral-clips`<br>• `https://realoficial.com.br/pt/features/bulk-editing`<br>• `https://realoficial.com.br/pt/features/live-monitoring`<br>• `https://realoficial.com.br/pt/features/brand-kit`<br>• `https://realoficial.com.br/pt/features/xablau` | Explicação aprofundada dos pilares tecnológicos do produto. |
| **Verticais por Persona (`/pt/use-cases/*`)** | • `https://realoficial.com.br/pt/use-cases/agencies` *(Agências)*<br>• `https://realoficial.com.br/pt/use-cases/content-creators` *(Criadores)*<br>• `https://realoficial.com.br/pt/use-cases/social-media` *(Social Media)*<br>• `https://realoficial.com.br/pt/use-cases/churches` *(Igrejas — nicho fortíssimo no Brasil, vide template `PR TIAGO1`!)* | Segmentação de discurso comercial por vertical de cliente. |
| **Cases, Comunidade e Eventos Virais** | • `https://realoficial.com.br/pt/cases/podpah`<br>• `https://realoficial.com.br/pt/cases/instituto-o-grito`<br>• `https://realoficial.com.br/pt/creators` *(Real Creators — até R$ 1.000/dia)*<br>• `https://realoficial.com.br/pt/real-rewards` & `/pt/championships`<br>• `https://realoficial.com.br/pt/kick-week` & `/pt/g4` | Prova social, gamificação e aquisição massiva via eventos de fim de semana e campeonatos. |

