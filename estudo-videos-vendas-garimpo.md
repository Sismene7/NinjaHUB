# Estudo Comportamental e Técnico: Vídeos de Vendas Dopaminérgicos, Edição de Alta Retenção e FOMO para o Garimpo

Este relatório consolida a ciência comportamental de **Direct Response (Resposta Direta)**, **TikTok Shop Affiliate**, **Reels de Achadinhos (Amazon/Shopee)** e **UGC de Alta Conversão**, traduzindo-a em regras práticas para evoluir a geração de roteiros e vídeos no **Garimpo** (`../garimpo/src/garimpo/ia.py`, `../garimpo/src/garimpo/video.py` e `../garimpo/src/garimpo/carrossel.py`).

---

## 1. A Neurociência da Compra por Impulso em Vídeo Curto (Os 3 Sistemas)

No TikTok, Instagram Reels e YouTube Shorts, um vídeo de venda de 20 a 26 segundos precisa vencer **três barreiras neurológicas** em sequência:

```
[0,0 a 2,0 s]                  [2,0 a 15,0 s]                    [15,0 a 24,0 s]
1. INTERRUPÇÃO DE PADRÃO   ➔   2. LOOP DOPAMINÉRGICO         ➔   3. PICO DE FOMO + AÇÃO
• Parar o polegar (Thumbstop)  • Troca de estímulo a cada 1,5s   • Ancoragem (Preço por unidade)
• Tarja fixa no topo (mudo)    • Palavra ativa saltando (Pop)    • Prova de manada (+1 mil vendas)
• Dor visceral ou Choque       • Vídeo em ação + SFX sutis       • Urgência real + Comando único
```

1. **0 a 2 s — Interrupção de Padrão (*Thumbstop Rate*):** Mais de **65% das pessoas assistem os primeiros 2 segundos sem som** ou com volume baixo enquanto rolam o feed. Se o quadro `0:00` não tiver **(a) movimento imediato do produto** + **(b) uma tarja fixa no topo** + **(c) uma frase que ataque uma dor ou quebre uma expectativa de preço**, o usuário passa direto.
2. **2 a 15 s — Ciclo Dopaminérgico (*Hold Rate*):** O cérebro no feed vertical sofre de habituação visual rápida: se a mesma imagem estática ficar na tela por mais de **2,0 segundos**, a dopamina cai e o dedo desliza. Vídeos campeões usam **micro-cortes (1,2 s a 1,8 s)**, **tela dividida (Split-Screen)**, **mudança de cor nas palavras-chave** e **efeitos sonoros sutis (SFX)** para "resetar" a atenção.
3. **15 a 24 s — Ancoragem de Preço + FOMO (*Conversion Rate*):** O espectador gostou do produto, mas o cérebro racional tenta adiar a compra (*"depois eu vejo"*). Só dois gatilhos vencem a procrastinação:
   - **Ancoragem (*Price Anchoring*):** Fazer o preço parecer ridículo de barato dividindo pelo número de peças (*"R$ 16 cada pote"*) ou pelo uso diário.
   - **FOMO (*Fear Of Missing Out*):** Mostrar que **milhares de pessoas estão comprando agora** (`Mais de 1 mil compras no mês passado`, `#4 mais vendido`) e que o preço promocional pode subir a qualquer momento.

---

## 2. Diagnóstico Real: O Vídeo Atual do Garimpo vs. Vídeos Campeões de Venda

Analisando os 3 vídeos reais gerados pelo Garimpo para o produto **`#321` (Potes Herméticos com Tampa de Bambu Electrolux — 4 unidades, R$ 66,40)**, identificamos exatamente onde a conversão está vazando:

| Dimensão | Como o Garimpo faz hoje (`ia.py` + `video.py`) | Como fazem os vídeos campeões de vendas |
|---|---|---|
| **Fala 3 (Prova/Objeção)** | *"Será que veda de verdade? **As avaliações citam** vedação excelente e proteção contra umidade."* (Repete igual nos 3 vídeos; tom de relatório escolar/IA). | **Linguagem falada visceral + Número:** *"Veda mesmo ou é só bonito? Tem **quase 6 mil avaliações nota 4,8**! Essa borracha trava no vácuo e não entra uma gota de umidade."* |
| **Fala 4 (Preço + CTA)** | *"Tá sessenta e seis e quarenta o kit. Comenta LINK que eu te mando o link no Direct agora."* (Preço seco, sem ancoragem nem urgência). | **Ancoragem por unidade + FOMO:** *"O kit com 4 tá 66 e 40 — **sai 16 reais cada pote de vidro!** Mais de mil pessoas levaram esse mês, comenta LINK antes que suba."* |
| **Variação entre os 3 Vídeos** | Os 3 vídeos têm **exatamente o mesmo ritmo, o mesmo começo (`2.4s` do anúncio) e a mesma fala 3**. Só muda a primeira frase. | **3 Arquétipos de Vídeo distintos:** Vídeo 1 (Dor/Solução), Vídeo 2 (Choque de Preço + Split-Screen), Vídeo 3 (Prova Social Massiva / Mais Vendido). |
| **Ritmo da Locução (`edge-tts`)** | Velocidade `+8%` + `pausa = 0.25s` adicionada manualmente entre falas + silêncio natural que o `edge-tts` deixa nas pontas (~0,45 s mortos entre frases). | **Remoção de silêncio nas pontas (`silenceremove`)** + pausa de apenas `0.06s–0.08s` + velocidade **`+12%` a `+14%`** (zero buraco de respiração). |
| **Estilo da Legenda (`legenda_ass`)** | Usa `{\kf}` (efeito karaokê antigo que preenche a linha devagar da esquerda para a direita) sempre na mesma cor amarela (`#FFD700`). | **Pop-in palavra a palavra** (a palavra falada cresce `115%` na hora exata) + **Cores Semânticas** (Verde para preço/benefício, Vermelho para dor/FOMO, Amarelo para atenção). |
| **Elementos Visuais de Tela** | Apenas a legenda e, nos últimos 5 s, a placa de preço (`R$ 66,40`). Sem tarja de gancho no topo e sem selo de avaliações. | **1. Tarja de Gancho no topo (0–3,5 s)** · **2. Card `★★★★★ 4,8 (5.907 avaliações)` na Fala 3** · **3. Placa de Preço + Sub-selo `SAI R$ 16,60 CADA!` no final**. |
| **Design de Som (SFX)** | Apenas a voz seca (e música opcional fixa a 10%). | **3 gatilhos sonoros sincronizados:** *Whoosh/Pop* no segundo `0.0`, *Pop/Ding* quando entram as estrelas e *Caixa Registradora/Chime* quando salta o preço. |

---

## 3. Engenharia das Falas: Ganchos, Roteiro Falado e Gatilhos de FOMO (`ia.py`)

### 3.1. Os 5 Arquétipos de Gancho (0 a 2,5 segundos)
Para parar o dedo no feed, o gancho precisa ativar **curiosidade, aversão à perda ou choque de valor**. Abaixo estão as 5 estruturas comprovadas (a IA deve gerar 3 ganchos de arquétipos **diferentes** para cada produto):

| Arquétipo de Gancho | Fórmula Psicológica | Exemplo Real (Potes Herméticos `#321`) | Exemplo Real (Organizador/Utensílio) |
|---|---|---|---|
| **1. Erro Comum / Inimigo** (*Stop Doing This*) | Ataca um hábito ruim que o espectador faz todo dia em casa. | *"Para de guardar arroz e farinha em saco aberto com pregador!"* | *"Se você ainda empilha tampa de panela dentro do armário, olha isso."* |
| **2. Choque de Preço por Unidade** (*Price Shock*) | Começa pelo valor unitário baixo + material nobre do produto. | *"16 reais cada pote de vidro com tampa de bambu?! Olha esse kit da Amazon."* | *"Menos de 25 reais pra dobrar o espaço do seu armário da cozinha."* |
| **3. Efeito Manada / FOMO** (*Bandwagon*) | Usa o selo real de vendas da Amazon para gerar curiosidade imediata. | *"Por que mais de mil pessoas compraram esse kit de potes só no último mês?"* | *"Descobri por que esse organizador bateu 4 mil vendas esse mês na Amazon."* |
| **4. Dor Visceral + Solução Visual** (*Pain to Relief*) | Descreve o incômodo visual/prático e mostra o alívio em 1 segundo. | *"Farinha pegando umidade e armário bagunçado? Olha a trava desse pote."* | *"Sua gaveta vive travando de tanta bagunça? Isso aqui resolve em 1 minuto."* |
| **5. Cético Convertido** (*Skeptic Review*) | Começa com uma dúvida honesta e quebra com a prova real. | *"Eu achei que era só pote bonito de internet, até testar essa vedação."* | *"Jurava que não ia aguentar peso, mas olha o que quase 3 mil avaliações dizem."* |

---

### 3.2. Regras de Ouro da Locução Natural (`SYSTEM_FALA` em `ia.py`)

Para que o texto gerado pelo Claude e lido pela voz neural (`pt-BR-FranciscaNeural` / `pt-BR-ThalitaMultilingualNeural`) pareça uma criadora real de TikTok/Reels e nunca um robô:

1. **Lista Negra de Frases Robóticas (PROIBIR no Prompt):**
   - ❌ *"As avaliações citam..."* / *"Os compradores relatam..."* / *"De acordo com os comentários..."*
   - ❌ *"A descrição informa..."* / *"O produto conta com..."* / *"Possui alta qualidade..."*
   - ❌ *"Adquira já o seu..."* / *"Não perca esta oportunidade..."*
2. **Como Traduzir Dados Técnicos em Fala Humana:**
   - Em vez de *"As avaliações citam vedação excelente"* ➔ **"Tem quase 6 mil avaliações nota 4,8 elogiando como o silicone trava de verdade."**
   - Em vez de *"Kit com 4 potes de 0,5L a 2L"* ➔ **"Vêm 4 tamanhos, desde o pequenininho pra castanha até o grandão de 2 litros pro arroz."**
3. **A Matemática da Ancoragem de Preço (Obrigatória em Kits):**
   - Sempre que o título ou tópico indicar quantidade (`"4 unidades"`, `"kit com 6"`, `"12 peças"`, `"par"`), calcular no Python `preco_unitario = preco / qtd` e entregar pronto no prompt da IA:
     - *"O kit com 4 sai 66 e 40 — dá 16 reais cada pote!"*
   - Quando for peça única, ancorar pela **durabilidade ou praticidade** (*"Custa 39 e 90 e resolve de vez a bagunça da pia"*).
4. **Injeção de FOMO com Dados Reais do Banco (`detalhes.selo`, `snapshot.nota`, `posicao_rank`):**
   - Hoje o `ia.roteiro_falado` em `src/garimpo/ia.py` (linhas 85–93) **não recebe** o `selo` (*"Mais de 1 mil compras no mês passado"*), nem a `nota` (`4.8`), nem o número de avaliações (`5907`)! Ele só recebe `titulo`, `preco`, `resumo`, `beneficios`, `dores` e `objecoes`.
   - **Correção crítica:** Passar `selo`, `nota`, `n_avaliacoes`, `posicao_rank` e `preco_por_unidade` para `roteiro_falado()`, exigindo que a IA use esses números reais nas falas 3 e 4!

---

## 4. Várias Formas de Editar os Vídeos (4 Modos de Montagem no `video.py`)

Um dos maiores segredos de contas de achadinhos que postam 3 a 5 vezes por dia sem cair no filtro de "conteúdo repetitivo" do TikTok/Reels é variar a **arquitetura visual da edição**.

Abaixo estão **4 modos de edição comprovados** que o `video.py` pode gerar automaticamente a partir do mesmo material exportado (`video_anuncio.mp4` + `fotos/`):

### Modo 1: "Direct Response Clássico (Frenético)" — Ideal para Gancho de Dor/Problema
```
[0–3s: Gancho]              [3–10s: Demonstração]        [10–17s: Prova Social]       [17–23s: Preço + FOMO]
• Cortes de 1,0s do vídeo   • Vídeo tela cheia (9:16)    • Alterna Foto + Vídeo       • Foto principal com Zoom
• Zoom Punch-in (1.12x)     • Troca de cena a cada 1,5s  • Card ★★★★★ 4,8 no topo     • Placa R$ 66,40 + R$ 16 cada
• Tarja Vermelha no topo    • Legenda Pop no centro      • Texto de review real       • Botão CTA + Urgência
```
- **Diferencial:** Ritmo acelerado nos primeiros 3 segundos (`alvo = 1.0s` por corte) para travar a atenção imediatamente.

### Modo 2: "Split-Screen Dopaminérgico (Tela Dividida 50/50)" — Ideal para Gancho de Choque de Preço
```
┌──────────────────────────────┐
│   METADE SUPERIOR (1080×960) │  ◄── Vídeo do anúncio rodando em ação contínua
│     [Tarja: 🔥 +1 MIL/MÊS]   │      (mostra o produto funcionando sem parar)
├──────────────────────────────┤
│  [LEGENDA POP CENTRALIZADA]  │  ◄── Legenda na divisória (y = 960): zero obstrução!
├──────────────────────────────┤
│   METADE INFERIOR (1080×960) │  ◄── Fotos de alta resolução trocando a cada 1,5s
│   [Placa: R$ 16,60 CADA!]    │      com Ken Burns (mostra detalhes, kit completo, cores)
└──────────────────────────────┘
```
- **Por que é hiper-dopaminérgico:** O olho humano recebe **dois fluxos visuais simultâneos** (em cima a mão usando o produto em vídeo; embaixo a foto nítida do kit completo). Além disso, se o vídeo do anúncio for horizontal (`16:9`) ou quadrado (`1:1`), na metade `1080×960` ele cabe **sem cortar as laterais do produto**!
- **Implementação limpa no FFmpeg:** `[v_top][v_bot]vstack=inputs=2` + linha divisória de `6 px`.

### Modo 3: "Vitrine de Prova Social (Bestseller / Review)" — Ideal para Gancho de Efeito Manada
- **0–3 s:** Abre com um **Card Flutuante de Avaliação da Amazon** no terço superior (`🏆 #4 MAIS VENDIDO · ★★★★★ 4,8 (5.907 avaliações)`) enquanto o vídeo mostra o resultado final do produto (começando no meio do `video_anuncio.mp4`, ex.: em `40%` da duração, para não repetir a mesma cena inicial do Modo 1).
- **10–17 s:** Exibe um **balão de comentário real** extraído de `detalhes.reviews` (ex.: *"“Vedação excelente, deixou minha bancada linda!” — Compra verificada"*).

### Modo 4: "Catálogo Rápido / Unboxing Visual (Quando não há vídeo ou vídeo é curto)"
- Alterna fotos com **3 movimentos de câmera diferentes** (em vez de apenas zoom central lento):
  1. *Punch-in rápido* (`1.18x → 1.00x` nos primeiros 0,3 s com desaceleração suave);
  2. *Pan horizontal* (deslizando pelos itens do kit);
  3. *Destaque em quadro duplo* (foto de uso no fundo + foto do kit recortada/em moldura arredondada).

---

## 5. Psicologia das Cores, Tipografia Cinética e Safe Zones (`legenda_ass`)

### 5.1. Tabela Oficial de Cores Semânticas para Vídeos de Venda
O cérebro processa cores **antes** de ler as palavras. Em vendas diretas, cada cor tem um papel neuroquímico específico:

| Gatilho | Cor | Hex RGB | Código ASS (`&HBBGGRR&`) | Quando ativar automaticamente na legenda/tela |
|---|---|---|---|---|
| **Dinheiro / Pechincha / Sim** | **Verde Neon** | `#00E676` | `&H0076E600&` | Números de preço, `"R$"`, `"reais"`, `"barato"`, `"kit"`, `"unidades"`, `"fácil"`, `"organizada"`, `"compensa"`. |
| **Perigo / Dor / Escassez (FOMO)** | **Vermelho Vivo** | `#FF3B30` | `&H00303BFF&` | Palavras de dor/erro (`"bagunça"`, `"umidade"`, `"pare"`, `"erro"`, `"estraga"`) e urgência (`"acabar"`, `"esgotando"`, `"agora"`, `"últimas"`). |
| **Dopamina / Atenção / Destaque** | **Amarelo Ouro** | `#FFD600` | `&H0000D6FF&` | Palavras de chamada e prova (`"olha"`, `"segredo"`, `"mil"`, `"avaliações"`, `"estrelas"`, `"verdade"`, `"incrível"`). |
| **Gatilho de Compra (E-commerce)** | **Laranja Shop** | `#FF6B00` | `&H00006BFF&` | Fundo da etiqueta de preço final, botão de CTA e tarja de `"MAIS VENDIDO"`. |
| **Leitura Base Instantânea** | **Branco + Preto** | `#FFFFFF` | `&H00FFFFFF&` | Palavras do bloco que não estão sendo faladas no exato instante (borda preta `Outline: 8`, sombra `Shadow: 3`). |

---

### 5.2. Legenda "Pop-in" Palavra por Palavra (Substituindo o `\kf` atual)

No `video.py` atual (linha 97), a legenda usa `{\kf...}` (efeito videokê que pinta as letras devagar). Nos testes de retenção de TikTok/Reels, a legenda que mais retém é a **Destaque Instantâneo com Pop (`115%`)**:

- **Como funciona:**
  - As palavras são agrupadas em blocos curtos de **2 a 3 palavras** (ex.: `QUATRO POTES DE`).
  - Enquanto a 1ª palavra (`QUATRO`) é falada (`t = 0.00 → 0.25s`), ela fica **Verde Neon e 15% maior (`\fscx115\fscy115`)**, enquanto `POTES DE` ficam brancas em tamanho `100%`.
  - No instante `t = 0.25s`, `QUATRO` volta para branco `100%` e `POTES` salta para `115%` na cor de destaque!
- **Por que é altamente dopaminérgica:** O movimento rítmico da palavra saltando em sincronia exata com a voz cria um "hipnotismo visual" (*kinetic typography*) que impede o espectador de desviar o olho da tela.

---

### 5.3. Mapa de Zonas Seguras (Safe Zones `1080×1920`) para TikTok, Reels e Shorts

Para que nenhum texto importante seja tapado pelos botões das redes sociais:

```
┌──────────────────────────────────────┐ y = 0
│  [Zona Morta Superior: 0 a 190 px]   │ ◄── Busca, abas "Para Você", hora do celular
├──────────────────────────────────────┤ y = 190
│   🔥 TARJA DE GANCHO / PROVA SOCIAL  │ ◄── ZONA NOBRE SUPERIOR (y = 210 a 410 px)
│   "★ 4,8 (5.907) · +1 MIL NO MÊS"    │     Visível em 100% das plataformas!
├──────────────────────────────────────┤ y = 410
│                                      │
│         ÁREA LIMPA DO PRODUTO        │
│        (Vídeo em ação / Fotos)       │ ◄── Centro da tela (y = 410 a 1180 px)
│                                      │     O produto brilha sem texto em cima!
│                                 ┌────┤
├─────────────────────────────────┤ ❤️ │ y = 1180
│      [LEGENDA POP 2-3 PALAVRAS] │ 💬 │ ◄── ZONA DA LEGENDA E PREÇO (y = 1180 a 1480 px)
│      [PLACA: R$ 66,40 (R$ 16/un)]│ 🔖 │     Margem direita maior para fugir dos ícones
├─────────────────────────────────┴────┤ y = 1500
│  [Zona Morta Inferior: 1500 a 1920]  │ ◄── Nome do @canal, legenda do post, áudio, barra
└──────────────────────────────────────┘ y = 1920
```

---

## 6. Arquitetura de FOMO Visual e Sonoro (Tudo Automatizável no `video.py`)

### 6.1. Os 4 Elementos Gráficos de FOMO na Tela
Usando apenas os dados que o Garimpo já salva em `ficha.json`, o gerador de vídeo pode desenhar automaticamente:

1. **Tarja Fixa de Gancho (0,0 s a 3,8 s no topo — `y = 260`):**
   - Pílula arredondada escura/vermelha com texto curto de impacto extraído do gancho ou do selo:
   - Ex.: `🚨 +1 MIL COMPRADOS NO MÊS` ou `🏆 TOP 4 MAIS VENDIDOS DA AMAZON`.
2. **Badge de Prova Social Verificada (entra na Fala 3 — ~10 s a 17 s no topo):**
   - Quando a locução responde à dúvida do cliente, aparece no topo:
   - `★★★★★ 4,8 · 5.907 AVALIAÇÕES REAIS`
3. **Placa Dupla de Preço + Ancoragem Unitária (entra na Fala 4 — últimos 5,5 s):**
   - Linha principal grande em destaque laranja/vermelho: **`R$ 66,40`**
   - Sub-etiqueta colada embaixo em verde neon (quando o regex detectar kit de $N$ unidades no título): **`🔥 SAI R$ 16,60 CADA!`** (ou, quando for 1 unidade, **`⚡ PREÇO DE OFERTA HOJE`**).
4. **Banner de Comando Único (CTA nos últimos 3,5 s):**
   - Caixa destacada na parte inferior segura: **`💬 COMENTA "LINK" QUE EU TE MANDO AGORA`**.

---

### 6.2. Engenharia de Áudio e SFX Dopaminérgicos (Sem Depender de Arquivos Externos)

O som é metade da dopamina de um vídeo curto. Podemos aplicar **3 melhorias diretas no pipeline de áudio do `video.py`**:

1. **Remoção de Silêncios Mortos da Voz (`silenceremove`):**
   - Em `sintetizar()`, limpar cada frase gerada pelo `edge-tts` com:
     `silenceremove=start_periods=1:start_silence=0.02:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_silence=0.02:start_threshold=-42dB,areverse`
   - Reduzir `pausa` entre frases de `0.25s` para **`0.07s`** e subir a velocidade padrão de `+8%` para **`+12%`**.
2. **Compressão e Presença Vocal ("Voz na Cara"):**
   - Aplicar `highpass=f=80,acompressor=threshold=-16dB:ratio=2.5:attack=10:release=120,loudnorm=I=-14:TP=-1.5:LRA=9` para que a voz soe encorpada e presente em qualquer alto-falante de celular.
3. **Efeitos Sonoros Sintetizados no Próprio FFmpeg (Zero Dependência Externa):**
   - Usando o filtro `aevalsrc` do próprio FFmpeg, podemos gerar na hora 3 micro-sons sutis (`-16 dB`) sincronizados com os elementos visuais:
     - **`t = 0.0s` (Entrada do Gancho):** *Pop/Swoosh* curto de 0,12 s;
     - **`t = inicio_fala_3` (Entrada das Estrelas `★★★★★`):** *Pop* agudo duplo de notificação (0,15 s);
     - **`t = inicio_preco` (Entrada da Placa de Preço):** *Chime / Ding* brilhante (acorde curto em 1200 Hz + 1800 Hz com decaimento exponencial de 0,35 s) que desperta o cérebro na hora do preço!

---

## 7. Matriz de Priorização para Implementação no Garimpo

Todas as melhorias abaixo cabem diretamente em `../garimpo/src/garimpo/ia.py`, `../garimpo/src/garimpo/video.py` e `../garimpo/config.yaml`:

| Prioridade | Melhoria | Impacto na Conversão | Esforço | Arquivo no Garimpo |
|---|---|---|---|---|
| **1 (Crítica)** | **Reformular `SYSTEM_FALA` e `roteiro_falado`:** passar `selo`, `nota`, `n_avaliacoes` e `preco_unitario`; proibir frases robóticas (*"as avaliações citam"*); exigir ancoragem por unidade e FOMO real. | **Altíssimo** (elimina o tom de IA e cria desejo real) | Baixo | `src/garimpo/ia.py`, `src/garimpo/__init__.py` |
| **2 (Crítica)** | **3 Ângulos Psicológicos nos Ganchos (`SYSTEM`):** forçar que os 3 ganchos sejam de arquétipos diferentes (1: Dor/Erro, 2: Choque de Preço/Benefício, 3: Prova Social/FOMO). | **Muito Alto** (testa 3 gatilhos reais por produto) | Muito Baixo | `src/garimpo/ia.py` |
| **3 (Alta)** | **Legenda Pop-in Palavra a Palavra + Cores Semânticas (Verde/Vermelho/Amarelo):** substituir o karaokê `\kf` por destaque ativo com escala `115%` e cor automática por sentido da palavra. | **Muito Alto** (prende a visão no mudo e destaca preço/dor) | Baixo/Médio | `src/garimpo/video.py` (`legenda_ass`) |
| **4 (Alta)** | **Tarjas Visuais de FOMO e Ancoragem na Tela:** Tarja de Gancho no topo (0–3,5 s), Card `★★★★★ 4,8 (5.907 avaliações)` na Fala 3 e Sub-placa `SAI R$ X CADA!` embaixo do preço. | **Muito Alto** (ativa FOMO e prova social visual) | Baixo/Médio | `src/garimpo/video.py` (`legenda_ass`) |
| **5 (Alta)** | **Ritmo de Voz Dopaminérgico + SFX:** `silenceremove` nas pontas do TTS, pausa de `0.07s`, velocidade `+12%` e efeitos sonoros sutis (*pop* e *chime*) na entrada das tarjas e do preço. | **Alto** (elimina pausas mortas e acorda o espectador) | Baixo | `src/garimpo/video.py`, `config.yaml` |
| **6 (Média/Alta)** | **3 Modos de Edição (1 para cada gancho):** Vídeo 1 em Corte Frenético 9:16, Vídeo 2 em **Split-Screen 50/50** (vídeo em cima + fotos embaixo), Vídeo 3 começando em outro ponto do anúncio. | **Alto** (gera 3 criativos realmente diferentes por produto) | Médio | `src/garimpo/video.py` |
