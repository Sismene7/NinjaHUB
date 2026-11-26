# 01. Modelo de Negócios, Estratégia de Vendas, Precificação e Retenção

**Módulos analisados:** `/dashboard`, `/billing?tab=plans`, `/billing?tab=packages`, `/settings`  
**APIs mapeadas:** `/api/v1/user`, `/api/v1/payment/plans`, `/api/v1/billing/credit-recharge/quote`, `/api/v1/billing/pending-conversions`, `/api/v1/pendingDeposits`, `/api/v1/account/retention`, `/api/v1/survey/current`

---

## 1. Posicionamento de Mercado e Proposta de Valor

O **Real Oficial** começou posicionado como um concorrente brasileiro do *OpusClip*, *Vizard* e *Klap* (focado exclusivamente em recortar podcasts e lives em Shorts/Reels/TikToks com legenda dinâmica e enquadramento automático). No entanto, a análise da versão atual (`v6` / 2026) mostra uma mudança estratégica profunda para um **"Estúdio de Cinema com IA" (All-in-One Creator Suite)**.

### 1.1. Por que essa mudança estratégica ocorreu?
1. **Redução de Churn (Cancelamento)**: Ferramentas puras de cortes sofrem com alto *churn* de criadores iniciantes que testam cortar 2 ou 3 podcasts, não têm um canal próprio ou não sabem o que postar quando não há episódios novos.
2. **Expansão do TAM (*Total Addressable Market*)**: Ao adicionar **Real Xablau** (transferência de movimento/rosto em trends do TikTok), **Real Fantasia** (vídeos dark narrados estilo *"E se...?"*), **Estúdio de Vídeo IA** (25 modelos como Kling, Veo, Wan, Seedance, MiniMax), **Estúdio de Imagem IA** (14 modelos) e **Campeonatos de Cortes** (pagos por views), a plataforma passa a atender **4 perfis distintos de público**:
   * **O "Clipador" de Renda Extra**: Jovem que quer ganhar dinheiro postando cortes em campeonatos de CPM (Podpah, Prime Video, CBLOL, influenciadores) sem aparecer.
   * **O Criador de Canais Dark**: Produtor de conteúdo anônimo que cria vídeos estilo *"E se...?"*, curiosidades, histórias ou animações geradas por IA.
   * **O Criador / Influenciador / Dono de Negócio**: Profissional (como no caso do nicho de negócios) que corta seus próprios vídeos longos, palestras e podcasts, cria thumbnails com o próprio rosto (`/ai-studio/character`) e agenda posts em 10 redes.
   * **Agências e Operações em Escala (Plano Business)**: Equipes que operam dezenas de contas sociais (até 100 contas no plano Business) e múltiplos workspaces (`/v1/workspaces`).

---

## 2. Engenharia da Economia de Créditos (*Unit Economics*)

A plataforma unificou todas as suas ferramentas sob uma moeda virtual única: o **Crédito Real Oficial**.

### 2.1. Valor Base do Crédito e Margem Bruta
A API `/api/v1/ai-usage/video/models` revela explicitamente a cotação interna do crédito na plataforma:

```json
"credit_value": {
  "brl": 0.04,
  "source": "recharge",
  "usd": 0.008,
  "usd_source": "recharge"
}
```

* **Na recarga avulsa (Pacotes)**: `1 crédito = R$ 0,04` (ex.: pacote mínimo de 300 créditos custa exatamente **R$ 12,00** no PIX).
* **Nos Planos Mensais**:
  * **Lite (`R$ 59,90/mês` por `1.800 créditos`)**: `1 crédito = R$ 0,0332` (~17% de desconto sobre o avulso).
  * **Creator (`R$ 99,90/mês` por `3.000 créditos`)**: `1 crédito = R$ 0,0333`.
  * **Viral (`R$ 149,90/mês` por `5.400 créditos`)**: `1 crédito = R$ 0,0277` (~31% de desconto sobre o avulso).
  * **Business (`R$ 2.000,00/mês` por `30.000 créditos`)**: `1 crédito = R$ 0,0666` (aqui o foco deixa de ser o custo unitário do crédito e passa a ser a franquia de **100 contas sociais conectadas** + **1.000 vídeos IA, 1.000 imagens, 300 min de voz e 300 min de dublagem inclusos no mês**).

### 2.2. Tabela Completa de Planos Extraída da API (`/api/v1/payment/plans`)

| Atributo Técnico (`v6`) | Free (Teste Grátis) | Lite | Creator *(Mais Popular)* | Viral | Business |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Slug na API** | `free` | `lite-v6-monthly-usd` | `creator-v6-monthly-usd` | `viral-v6-monthly-usd` | `business-v6-monthly-brl` |
| **Preço Mensal (PIX / BRL)** | Grátis | **R$ 59,90** | **R$ 99,90** | **R$ 149,90** | **R$ 2.000,00** |
| **Preço Mensal (Stripe USD)** | $0 | **$9.99** | **$17.99** | **$29.99** | — |
| **Créditos por Ciclo** | 0 (até 3 cortes teste) | **1.800** | **3.000** | **5.400** | **30.000** |
| **Equivalência em Cortes** | Máx. 3 cortes | Até **30 h** de vídeo bruto | Até **50 h** de vídeo bruto | Até **90 h** de vídeo bruto | Até **500 h** de vídeo bruto |
| **Contas Sociais (`max_social_accounts`)** | 0 | **1** | **3** | **6** | **100** |
| **Lives Simultâneas (`max_concurrent_lives`)** | 0 | **1** | **2** | **3** | **3** |
| **Vídeos IA em Paralelo** | 1 (fila lenta) | **1** | **2** | **3** | **4** |
| **Imagens Inclusas/Mês** | 0 | **50** | **100** | **200** | **1.000** |
| **Vídeos IA Inclusos/Mês** | 0 | **50** | **100** | **200** | **1.000** |
| **Minutos Voz Clonada/Mês** | 0 | **20 min** | **40 min** | **60 min** | **300 min** |
| **Minutos Dublagem/Mês** | 0 | **20 min** | **40 min** | **60 min** | **300 min** |
| **Retenção de Projetos** | **3 dias** | **30 dias** | **30 dias** | **30 dias** | **30 dias** |
| **Marca d'água** | Sim (`should_show_watermark: true`) | Não | Não | Não | Não |

### 2.3. Como a Plataforma Lucra com a Moeda de Créditos (Arbitragem de API e *Breakage*)
1. **Arbitragem sobre APIs de IA de Terceiros**:
   * **Cortes de vídeo longo**: Cobram **1 crédito por minuto de vídeo original enviado** (`60 créditos/hora` = `R$ 2,00 a R$ 2,40` por hora de vídeo analisado). Transcrever 1 hora de áudio com Whisper em GPU cloud própria (ex.: `faster-whisper` ou `Groq`/`Deepgram`) + analisar com LLM (`GPT-4o-mini` / `Claude Haiku` / `Gemini Flash`) custa menos de **US$ 0,04 (~R$ 0,22)** por hora. A margem bruta no processamento de cortes supera **85%–90%**.
   * **Vídeos com IA**: Um vídeo de 5 segundos no `Kling 3.0` custa `33 créditos/s × 5s = 165 créditos` (`R$ 6,60` sem áudio) ou `49 créditos/s × 5s = 245 créditos` (`R$ 9,80` com áudio). No `Seedance 2.5`, 5 segundos custam `490 créditos` (`R$ 19,60`). Isso garante margem positiva sobre o custo de atacado das APIs (Fal.ai, Replicate, Kuaishou, MiniMax, Vertex AI).
   * **Imagens com IA**: Cobram de `5 créditos` (`R$ 0,20`) no `GPT Image 2` a `32 créditos` (`R$ 1,28`) no `Nano Banana 2`. Além disso, oferecem a opção **"Econômico (−40% até 24h)"** por `3 créditos` (`R$ 0,12`), que permite ao backend despachar o job pela **Batch API da OpenAI** (que tem exatamente 50% de desconto no custo de tokens/imagens com SLA de 24h!).
2. **Efeito *Breakage* (Créditos que Expiram)**:
   * O objeto `/api/v1/user` contém os campos `"credits_expiring": 0` e `"credits_expiring_breakdown": []`. Créditos de assinatura que não são consumidos dentro do ciclo expiram, aumentando a margem líquida efetiva da operação.

---

## 3. Estratégia de Vendas, Funil de Conversão e Psicologia de Preços

A análise do DOM e das chamadas de rede mostra um funil **Product-Led Growth (PLG)** extremamente agressivo e bem amarrado para o público brasileiro:

```mermaid
flowchart LR
    A["Tráfego Pago & Orgânico<br/>(Meta/TikTok/GA4/OpenAI Pixels + Marca d'água + Campeonatos)"] --> B["Cadastro Rápido<br/>(Google OAuth / Apple / WhatsApp)"]
    B --> C["Onboarding & Pesquisa<br/>(/v1/survey/current -> Recompensa)"]
    C --> D["Isca de Ativação<br/>(TTFC: 3 cortes grátis c/ marca d'água OU Xablau Lite grátis)"]
    D --> E["Fricção Programada<br/>(Fila de espera + Marca d'água + Expiração em 3 dias)"]
    E --> F1["Conversão Primária:<br/>Assinatura Lite/Creator (R$ 59,90 / R$ 99,90 via PIX Asaas)"]
    E --> F2["Downsell / Porta de Entrada:<br/>Recarga Avulsa (A partir de R$ 12,00 no PIX)"]
    F1 --> G["Upsell Contínuo:<br/>Vagas Sociais (+225 créd) + Modelos Vídeo IA + Gamificação"]
```

### 3.1. Gatilhos Psicológicos na Interface
1. **Banner de Escassez e Fricção no Topo (`/dashboard`)**:
   * Logo abaixo do menu principal, o usuário gratuito vê permanentemente:
     > *"TESTE GRÁTIS — Você está no grátis: marca d'água, fila e só 3 cortes. Assine por R$ 59,90/mês e libere tudo: 1.800 créditos, sem marca d'água, sem fila. [Assinar agora]"*
2. **Remoção Retroativa de Marca d'Água (Gatilho de Valor Imediato)**:
   * Na tela `/projects`, o aviso diz:
     > *"Seus projetos saem com marca d'água. Assine qualquer plano e ela é removida de todos os seus vídeos, inclusive os que você já criou."*
   * Ou seja: o usuário faz o trabalho de cortar o vídeo no plano grátis, gosta do corte, mas vê a marca d'água grande; ao assinar, ele não perde o corte que já fez.
3. **Diferenciação Estratégica entre "Assinatura" vs. "Pacote Avulso" (Ancoragem)**:
   * O pacote avulso começa em **R$ 12,00 (300 créditos)** — um valor de compra por impulso no Brasil.
   * Porém, a página `/billing?tab=packages` deixa claro o limite:
     * *"Créditos avulsos servem só para processar vídeos e gerar imagens. Qualquer outra funcionalidade exige um plano ativo."*
     * *"Só com pacote de créditos, você gera 1 vídeo com IA por vez."*
     * *"Os pacotes removem a marca d'água, mas só dos cortes exportados de novo depois da compra."*
     * *"Créditos não são armazenamento: sem plano, projetos expiram (3 dias). Com plano, ficam 30 dias."*
     * *"A compra de créditos avulsos não inclui o acesso às missões."*
   * Essa restrição transforma o pacote avulso em um *tripwire* (isca de baixo valor) que naturalmente empurra o usuário recorrente para o plano mensal de R$ 59,90 ou R$ 99,90.
4. **Priorização do PIX sobre Cartão no Brasil**:
   * Na tela de planos, o botão secundário destaca *"Prefere PIX?"* e avisa: *"Valor no PIX. No cartão pode haver encargos"*.
   * Tecnicamente, isso é implementado usando **dois gateways em paralelo**:
     * **Asaas** (`asaas_plan_id`, `/v1/pendingDeposits`): Processa PIX no Brasil com taxas próximas de 0,99% a R$ 1,99 por transação e liquidação instantânea.
     * **Stripe Internacional** (`stripe_account: "intl"`, `stripe_intl_customer_id`): Processa cartões de crédito e assinaturas internacionais em USD (`$9.99`, `$17.99`, `$29.99`).
5. **Atribuição Multi-Canal e Rastreamento de Conversão Pendente**:
   * A cada carregamento do dashboard, o frontend chama `/api/v1/billing/pending-conversions` e `/api/v1/track/claim` enviando `ro@vid` (Visitor ID UUID salvo no `localStorage`), `lastExternalReferrer` e cookies de campanha (`_gcl_ls`).
   * Eles rodam simultaneamente **4 pixels do TikTok**, **Meta Pixel (`fbevents.js`)**, **Google Ads Conversion (`AW-17457140758`)**, **GA4** e até o **OpenAI Ad/Conversion Pixel (`bzrcdn.openai.com/sdk/oaiq.min.js`)** — indicando aquisição paga inclusive dentro de buscadores/chatbots de IA!

---

## 4. Mecanismos de Retenção, Anti-Churn e Engajamento Diário

A plataforma implementa várias camadas técnicas para evitar que o assinante cancele no fim do mês:

1. **Expiração de Armazenamento (`3 dias` vs `30 dias`)**:
   * Ao cancelar o plano, os projetos voltam para a regra de expiração curta, criando aversão à perda do acervo de cortes e edições.
2. **Fluxo de Retenção no Cancelamento (`/api/v1/account/retention` e `/v1/payment/subscription/cancel`)**:
   * O endpoint `/api/v1/account/retention` é carregado preventivamente para oferecer ofertas de retenção, pausa ou downgrade antes que o usuário confirme o cancelamento da assinatura.
3. **Check-in Diário e Streaks exclusivas para Assinantes (`/v1/check-in/status`)**:
   * Assinantes ganham créditos extras apenas por abrir o app todos os dias:
     * **7 dias seguidos**: `+30 créditos`
     * **14 dias seguidos**: `+75 créditos`
     * **30 dias seguidos**: `+180 créditos` (equivalente a +3 horas de cortes grátis por mês só por manter o hábito diário!).
4. **Missões de Ativação (`/v1/quests`)**:
   * Guia o novo assinante pelas features que geram hábito (*Aha! moments*):
     * `onboarding_completed`: +15 créditos
     * `first_project` (*Primeiro projeto criado*): +15 créditos
     * `first_render` (*Primeiro corte gerado*): +30 créditos
     * `first_post` (*Primeira publicação agendada*): +45 créditos
     * `renders_10` (*10 cortes gerados*): +75 créditos
5. **Programa de Afiliados Duplo (`FirstPromoter` + Código Nativo)**:
   * Todo usuário já nasce com um `"referral_code"` no `/api/v1/user` (ex.: `"8TJGW8JT"` na conta Papo de Dono), além do rastreamento profissional via **FirstPromoter** (`fprmain.js`) para afiliados profissionais e influenciadores divulgarem a plataforma em troca de comissão recorrente.

---

## 5. Lições Estratégicas para o Seu Ecossistema (AutoClips)

Mesmo que o **AutoClips** seja uma ferramenta proprietária de uso interno para os seus canais (**Papo de Dono** e **Ruptura**), a análise comercial do Real Oficial traz aprendizados diretos:
1. **Economia Real do AutoClips**:
   * No Real Oficial, processar **1 episódio de podcast de 2 horas (120 minutos)** consome **120 créditos** (~R$ 4,00 a R$ 4,80), sem contar geração de vídeos dark ou dublagem. Cortar 30 episódios de 2h por mês consumiria **3.600 créditos/mês** (exigindo o plano **Viral de R$ 149,90/mês**), e ainda apagaria seus projetos após 30 dias.
   * No **AutoClips**, rodando localmente na sua **RTX 5060** (`faster-whisper` + `NVENC`), cada episódio de 2h leva ~7 minutos de máquina a **custo marginal próximo de zero**, sem expiração de arquivos e com controle total sobre o banco de dados (`estado`/`cortes`) para a IA não repetir cortes.
2. **Caso Você Decida Comercializar o AutoClips no Futuro (SaaS ou Produto)**:
   * O modelo híbrido **PIX via Asaas + Cartão via Stripe**, combinado com **1 crédito = 1 minuto de vídeo bruto** e **expiração de vídeos em 3 dias no plano grátis**, é comprovadamente o formato que fecha a conta financeira (evitando que o custo de armazenamento S3/R2 de vídeos brutos de 2h destrua a margem do SaaS).
