# Relatório Comportamental: Otimização de Thumbnails, Títulos e CTAs para IA (Cliques e Retenção)

Este estudo compila a psicologia comportamental e os dados de *eye-tracking* (rastreamento ocular) aplicados ao YouTube e ao TikTok, traduzindo-os em **regras práticas para otimizar a escolha e a escrita da IA no AutoClips** (`analyze.py`, `miniatura.py`, `edit.py` e `config.yaml`).

---

## 1. A Ciência Comportamental do Clique (Os Primeiros 600 Milissegundos)

Estudos de *eye-tracking* no feed do YouTube (celular e computador) mostram que o cérebro humano **não lê títulos primeiro**. A decisão de clicar acontece em três estágios ultrarrápidos:

```
[0 a 250 ms]                    [250 a 600 ms]                     [0 a 5 segundos do vídeo]
1. MINIATURA (Sistema 1)     ➔  2. TÍTULO (Sistema 2)           ➔  3. GANCHO INICIAL (Validação)
• Rosto e expressão emocional   • Primeiras 4 palavras decidem     • Confirma que o clique valeu a pena
• Direção do olhar (Gaze Cue)   • Justifica racionalmente a        • Abre o loop sem entregar tudo
• 3 linhas curtas de contraste    curiosidade aberta na imagem       no segundo 1
```

1. **0–250 ms (Filtro Emocional — Miniatura):** O olho humano trava primeiro em **rostos expressivos** e **alto contraste** (amarelo/preto/branco). Se a expressão for neutra ou o texto for longo demais, o usuário passa direto sem ler o título.
2. **250–600 ms (Validação Racional — Título):** Se a miniatura gera um "pico de atenção", o olho desce para ler as **primeiras 3 a 5 palavras do título** para entender *sobre o que é* e *quem está falando*.
3. **0–5 s pós-clique (Ponte de Retenção):** Assim que o vídeo abre, o espectador procura a confirmação imediata de que o tema da miniatura/título começou. Se houver enrolação, ele volta para o feed.

---

## 2. A Regra de Ouro da Sinergia: Proibição de Duplicação de Texto

O erro mais comum em canais automatizados é **repetir as mesmas palavras na Miniatura, no Título e no Gancho na tela**. Quando o cérebro lê a mesma frase duas vezes, a curiosidade cai pela metade porque a segunda leitura não adiciona nova tensão.

### Como a IA deve dividir o trabalho (A Tríade Complementar):

| Elemento | Função Psicológica | Regra para a IA (`analyze.py`) | Exemplo Prático (Nicho `negocios`) |
|---|---|---|---|
| **Miniatura** (`miniatura_texto`) | **Choque / Contradição Emocional** (*"Como assim?!"*) | 3 linhas curtas (máx. 3–4 palavras por linha). **Proibido repetir mais de 1 palavra do título.** | `PARECE NEGÓCIO` / **`DE POBRE`** / `MAS DÁ MILHÕES!` |
| **Título do YouTube** (`titulo_youtube`) | **Contexto + Autoridade + Promessa/Risco** (*"Por que preciso ver isso?"*) | Até 85 caracteres. As 4 primeiras palavras trazem o tema forte; o nome da pessoa fecha com autoridade. | `Os Negócios Sem Glamour Que Mais Enriquecem em Silêncio \| Flávio Augusto` |
| **Gancho na Tela** (`gancho`) | **Ponte Pós-Clique** (*"Começou direto no ponto"*) | Até 7 palavras. Resume a **pergunta ou conflito** que o convidado vai responder nos primeiros segundos. | `ONDE ESTÁ O DINHEIRO QUE NINGUÉM VÊ?` |

> **Diagnóstico no AutoClips hoje:** Em `analyze.FORMATO_COMPILADO` (linha 283), o prompt pede: `gancho: o mesmo tema do título em até 8 palavras`. Mudar isso para que **Miniatura, Título e Gancho se complementem sem se repetir** aumenta tanto o CTR quanto a retenção dos primeiros 5 segundos.

---

## 3. Psicologia dos Títulos: 4 Gatilhos para a IA Escolher e Escrever Melhor

A escolha do corte pela IA (`analyze.py`) deve ser guiada pelo título: **se um trecho da transcrição não rende um título forte em um dos 4 arquétipos abaixo, ele não é um bom corte.**

### Gatilho 1: Aversão à Perda (*Loss Aversion* — Kahneman & Tversky)
A psicologia comportamental prova que **a dor de perder R$ 1.000 é sentida com o dobro da intensidade do prazer de ganhar R$ 1.000**. No nicho de negócios e finanças, títulos focados em **erros invisíveis, armadilhas e sinais de quebra** têm CTR consistentemente superior a títulos genéricos de "dicas de sucesso".
- **Fraco (Ganho genérico):** *"Dicas para administrar melhor o caixa da sua empresa"*
- **Forte (Aversão à perda):** *"O Erro Silencioso de Caixa Que Quebra Empresas Lucrativas"*
- **Palavras-gatilho para a IA (dentro das regras de conformidade):** *Erro, Armadilha, Ilusão, Quebrar, Prejuízo, Ignorar, Tarde Demais, Custo Invisível.*

### Gatilho 2: Verdade Contraintuitiva (*Contrarian / Quebra de Crença*)
O cérebro ignora o que ele acha que já sabe (*"Trabalhe duro para crescer"*). Ele clica quando uma frase **contradiz o senso comum** com um argumento lógico.
- **Fraco:** *"Como o crescimento da empresa exige gestão"*
- **Forte:** *"Quanto Mais Ele Vende, Mais Perto de Quebrar Ele Fica"*
- **Estrutura para a IA:** `[Ação que todos acham boa] + [Consequência oposta inesperada]`.

### Gatilho 3: Lacuna de Informação de Loewenstein (*The Curiosity Gap*)
A curiosidade nasce quando o título mostra **o resultado extremo ou a regra**, mas esconde **o mecanismo exato** (que só é revelado ao assistir).
- **Fraco (Entrega tudo no título):** *"Flávio Augusto explica que você deve vender antes de produzir"*
- **Forte (Abre a lacuna):** *"A Regra Simples Que Fez Flávio Augusto Nunca Depender de Banco"*

### Gatilho 4: *Front-Loading* (Força nas 4 Primeiras Palavras)
No celular (70%+ da audiência), o olho escaneia apenas o começo da linha e o YouTube corta títulos muito longos.
- **Regra para a IA:** Nunca começar o título com o nome do podcast, nem com *"Como o..."* ou *"Nesse episódio..."*. Começar sempre pelo **conflito, número ou afirmação forte**, deixando `| Nome do Convidado` para o final.

---

## 4. Psicologia Visual das Thumbnails (Como Evoluir o `miniatura.py` e `edit.py`)

Hoje o AutoClips já possui uma base excelente em `miniatura.py` (identifica o convidado recorrente com `SFace`, recorta o fundo com `rembg` e monta 3 linhas com faixa amarela). Porém, quatro ajustes comportamentais e de visão computacional multiplicam o impacto visual:

### 4.1. Expressão Emocional vs. Rosto Neutro (`miniatura._melhor_quadro` e `edit._nota_quadro`)
- **Comportamento humano:** Neurônios-espelho reagem a rostos em **ação emocional** (boca semiaberta falando com firmeza, sobrancelhas arqueadas, expressão intensa). Um quadro em que a pessoa está de boca fechada esperando a pergunta ou piscando parece "morto" no feed.
- **Como implementar com o `YuNet` (que já roda no projeto):**
  - O `YuNet` devolve 15 valores por rosto: `f[0:4]` é a caixa `(x, y, w, h)` e `f[4:14]` são os 5 *landmarks* (olho direito, olho esquerdo, ponta do nariz, canto direito da boca, canto esquerdo da boca).
  - Podemos premiar na nota do quadro:
    1. **Simetria frontal/3-quartos:** distância equilibrada entre os dois olhos em relação ao nariz (evita perfil extremo onde um olho some).
    2. **Expressividade:** evitar quadros no meio de um silêncio (priorizar quadros amostrados exatamente durante palavras com `[🔥 ênfase vocal]`).

### 4.2. Direção do Olhar (*Gaze Cueing*) — Fazer o Convidado "Olhar para o Texto"
- **Comportamento humano (*Eye-Tracking*):** Quando vemos um rosto numa imagem, nossos olhos seguem automaticamente a direção para onde aquela pessoa está olhando.
- **No layout do AutoClips (`miniatura.py`):** O texto fica na **esquerda** (`x = 48..640`) e a pessoa fica na **direita** (`x = 640..1280`).
  - Se no frame escolhido o convidado estiver virado para a **direita** (olhando para fora da borda direita da miniatura), ele guia o olho do espectador **para fora do vídeo**.
  - Se ele estiver virado para a **esquerda** (em direção ao texto), ele guia o olho do espectador **direto para a faixa amarela de texto**.
- **Como automatizar em `miniatura.py` (3 linhas de código):**
  - Usando os *landmarks* do `YuNet`, comparar a posição X da ponta do nariz (`f[8]`) com o ponto médio entre os dois olhos (`(f[4] + f[6]) / 2`).
  - Se `nariz_x > meio_olhos_x + 0.04 * fw` (rosto virado para a direita, de costas para o texto), aplicar `ImageOps.mirror(pessoa)` no recorte! O convidado passa a encarar o texto da esquerda automaticamente.

### 4.3. Contraste de Estúdio e Sombra Projetada no Recorte (`miniatura.py`)
- **Problema atual:** O quadro extraído de um vídeo do YouTube tem compressão e contraste lavado. Quando recortado com `rembg` e colado sobre o fundo branco puro (`#FFFFFF`), o recorte pode parecer chapado.
- **Solução visual:**
  1. Aplicar no busto recortado um leve realce de estúdio com `PIL.ImageEnhance`: `Contrast(1.12)`, `Sharpness(1.25)` e `Color(1.08)`.
  2. Desenhar uma sombra suave deslocada (`drop shadow` preta com 25% de opacidade e `GaussianBlur(18)`) atrás da silhueta da pessoa antes de colar no fundo, separando o convidado do fundo.

### 4.4. Gerar Miniatura Estilo Ímpeto Também para o Formato `longo` (6–12 min)
- **Problema atual:** Hoje, `miniatura.py` só roda para `formato == "compilado"`. Os vídeos do formato `longo` (6–12 min horizontais no YouTube) recebem apenas um print cru do vídeo (`edit.escolher_miniatura`), sem texto e sem recorte.
- **Impacto:** No YouTube, um vídeo de 10 minutos (`longo`) disputa o mesmo espaço na Home que um de 18 minutos (`compilado`). Gerar as 3 linhas de miniatura na IA e rodar `miniatura.gerar` para **todo vídeo horizontal (`longo` e `compilado`)** padroniza a identidade visual do canal e eleva o CTR dos vídeos de 8–12 minutos.

---

## 5. Estudo Comportamental de CTAs (Chamadas para Ação) sem Queda de Retenção

### 5.1. O Paradoxo do CTA no Final: Por que "Siga para mais cortes" Derruba Views nos Shorts
Quando o cérebro do espectador percebe qualquer sinal de encerramento ("então é isso", tela preta entrando, música parando ou cartela de *"Siga para mais cortes"*), ocorre o **Efeito de Fechamento Cognitivo**: o usuário desliza o dedo (*swipe*) em menos de `0,5 s`.
- **O impacto algorítmico no Shorts e TikTok:**
  - Uma vinheta de `3.0 s` no fim de um corte de `35 s` representa **8,5% da duração do vídeo**.
  - Se 80% das pessoas saem no primeiro segundo da vinheta, o vídeo perde o **Loop (Rewatch)** e perde quase 10% de retenção média (APV).

### 5.2. A Estratégia Certa de CTA para Cada Formato no AutoClips

#### A. Nos Cortes Curtos (`curto` — Shorts e TikTok): CTA Invisível + Gatilho de Comentário
1. **No Vídeo (Zero Vinheta Final / Loop Perfeito):**
   - Em vez de anexar 3 segundos de tela preta no fim dos cortes curtos, terminar o vídeo **0,2 s após a última palavra de impacto**, fazendo o vídeo recomeçar na frase de abertura (*Seamless Loop*).
   - Para manter o branding e o CTA sem matar o loop: exibir uma **pílula discreta animada na parte inferior/topo nos últimos 2,5 segundos *enquanto a pessoa ainda está falando a conclusão*** (`"Siga @papodedonocortes"`), sem interromper o vídeo.
2. **Na Legenda do TikTok / Comentário do Shorts (`legenda_tiktok` em `analyze.py`):**
   - Pedidos genéricos como *"Curta e comente o que achou"* são ignorados.
   - A IA deve escrever a `legenda_tiktok` usando **1 dos 3 Gatilhos Comportamentais de Comentário**:
     - **Dilema Binário (*Choose Your Side*):** divide a audiência em dois lados claros. Ex.: *"O erro aí foi do sócio ou do dono que não olhou o caixa? Você demitiria ou daria outra chance?"*
     - **Pergunta de Autoavaliação / Provocação:** faz o espectador medir a própria situação. Ex.: *"Sinceramente: hoje você sabe exatamente quanto sobra líquido na sua empresa ou só olha o faturamento?"*
     - **Contraponto Polêmico:** destaca a frase mais dura do corte e pergunta: *"Ele exagerou aqui ou falou a verdade que ninguém aceita?"*

#### B. Nos Vídeos Longos e Compilados (`longo` e `compilado` — 8 a 20 min): CTA de Identidade + Vinheta
Em vídeos horizontais de 8 a 20 minutos, o espectador **não** assiste em loop e **espera** um fechamento profissional:
1. **Manter a vinheta de 3 s no final** dos formatos `longo` e `compilado`.
2. **Trocar a chamada genérica por um CTA de Identidade:**
   - Em vez de `"Siga para mais cortes"` (que posiciona o canal como commodity), usar uma chamada ligada à identidade do público de negócios:
     - **`"Inscreva-se no Papo de Dono"`** ou **`"Negócios sem filtro todo dia · Inscreva-se"`**.
3. **CTA no Topo da Descrição / Comentário Fixado para o Funil:**
   - Quando um corte `curto` vier de um episódio que também gerou um corte `longo` no canal, adicionar automaticamente no texto de publicação (`publish.montar_textos`) a chamada para a análise completa.

---

## 6. Guia de Implementação Direta no Código do AutoClips

Abaixo está o resumo exato do que podemos atualizar nos arquivos do projeto com base neste estudo:

| Arquivo | Mudança Baseada no Estudo Comportamental | Ganho Esperado |
|---|---|---|
| **`src/autoclips/analyze.py`** | 1. Atualizar `SYSTEM`, `FORMATO_CURTO`, `FORMATO_LONGO` e `FORMATO_COMPILADO` com as regras da **Tríade sem Duplicação** (Miniatura ≠ Título ≠ Gancho), os **4 Gatilhos de Título** (Aversão à perda, Contraintuitivo, Lacuna de curiosidade, *Front-loading*) e o **Gatilho de Debate** na `legenda_tiktok`.<br>2. Incluir `miniatura` (3 linhas) também no `SCHEMA` de vídeos `longo`. | Títulos muito mais clicáveis, ganchos sem repetição e legendas que geram comentários reais. |
| **`src/autoclips/miniatura.py`** | 1. Detectar direção do olhar pelos *landmarks* do `YuNet` e **espelhar o convidado (`ImageOps.mirror`)** quando ele estiver olhando para fora da miniatura.<br>2. Aplicar **realce de contraste/nitidez (`ImageEnhance`) + sombra projetada (*drop shadow*)** no recorte da pessoa. | Miniaturas com acabamento profissional e olhar guiando o espectador para o texto. |
| **`src/autoclips/pipeline.py` & `edit.py`** | 1. Desativar a vinheta de 3 s no fim dos cortes `curto` (mantendo-a em `longo` e `compilado`) para criar **Loop Perfeito** no Shorts/TikTok.<br>2. Gerar miniatura automática também para o formato `longo`.<br>3. Em `escolher_miniatura`, premiar quadros com rosto expressivo/olhar frontal usando os *landmarks* do `YuNet`. | Maior retenção final (*rewatch*) nos Shorts e maior CTR nos vídeos longos de 8–12 min. |
| **`config.yaml`** | Atualizar `edicao.vinheta.chamada` para um CTA de identidade mais forte e ajustar exemplos de títulos/miniaturas. | Reforço da marca **Papo de Dono**. |
