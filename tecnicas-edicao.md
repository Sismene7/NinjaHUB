# Técnicas de Edição e Montagem para Evoluir o Pipeline do AutoClips

Este documento reúne as principais técnicas de edição, retenção e montagem usadas por canais profissionais de cortes (estilo *Alex Hormozi*, *The Diary of a CEO*, *Ímpeto*) e ferramentas de ponta (*OpusClip*, *Munch*, *Klap*), cruzando-as com o que o **AutoClips** já faz hoje e detalhando como implementar cada evolução em `src/autoclips/`.

---

## 1. Diagnóstico: O que o AutoClips já faz hoje

| Área | Como está implementado hoje | Onde fica |
|---|---|---|
| **Enquadramento vertical (9:16)** | Rastreia rostos a 4 fps com `YuNet` (`track_faces`) e move a câmera horizontalmente com suavidade ou corte seco (`camera_path`). Sem rosto em ≥60% do tempo, usa fundo desfocado (`_fundo_desfocado`). | `src/autoclips/edit.py` |
| **Remoção de pausas (Jump Cuts)** | Encurta silêncios maiores que `0.35 s` (`pausas`) na mesma passada do render usando `select`/`aselect` no FFmpeg, recalculando os tempos das palavras. | `src/autoclips/edit.py` |
| **Legendas dinâmicas** | Grupos de até 3 palavras em caixa alta com borda preta, destacando a palavra atual na cor do canal (`#FFD400`). | `src/autoclips/edit.py` (`Captions`) |
| **Gancho inicial (Hook)** | Caixa branca arredondada no topo nos primeiros `3.5 s` (curto) ou `5.0 s` (longo/capítulo de compilado). | `src/autoclips/edit.py` (`imagem_gancho`) |
| **Identidade e encerramento** | Marca d'água contínua (`imagem_logo`) e vinheta de 3 s no final com fade-in (`imagem_vinheta`). | `src/autoclips/edit.py` |
| **Áudio** | Normalização de volume padrão de plataformas (`loudnorm=I=-14:TP=-1.5:LRA=11`). | `src/autoclips/edit.py` (`_filtro_audio`) |
| **Miniaturas** | Curtos/longos: melhor quadro com rosto nítido e centralizado (`escolher_miniatura`). Compilados: identifica a pessoa recorrente com `SFace`, recorta com `rembg` e aplica 3 linhas de texto (`miniatura.py`). | `src/autoclips/edit.py`, `src/autoclips/miniatura.py` |

---

## 2. Técnicas de Edição e Montagem para Incrementar o Pipeline

### 2.1. Enquadramento e Câmera Virtual

#### A. Detecção de Orador Ativo (*Active Speaker Detection*)
- **Problema atual:** Em planos abertos com 2 ou mais pessoas na mesa, `camera_path` escolhe o maior rosto ou o mais próximo da posição anterior. Se duas pessoas aparecem juntas na mesma câmera, a câmera virtual não sabe quem está com a boca mexendo e pode focar em quem está apenas ouvindo.
- **Técnica:** Usar os 5 pontos faciais (*landmarks*: olhos, nariz e cantos da boca) que o próprio `YuNet` já retorna nas posições `f[4:14]`, somados à variação de pixels na região da boca entre quadros consecutivos, para pontuar quem está falando naquele segundo.
- **Como implementar no `edit.py`:**
  - Em `track_faces`, além de `(cx_norm, area)`, calcular a atividade na região da boca (diferença absoluta entre o quadro atual e o anterior ao redor dos *landmarks* da boca).
  - Em `camera_path`, priorizar o rosto cuja atividade labial é maior na janela de 0,5 s.

#### B. Layout *Split-Screen* (Tela Dividida 50/50 Vertical)
- **Problema atual:** Quando dois participantes conversam num plano aberto (16:9) com um em cada canto da mesa, o corte vertical 9:16 ou fica pulando de um lado para o outro em diálogos rápidos, ou cai no layout `desfocado` (que deixa o vídeo pequeno no centro).
- **Técnica:** Empilhar os dois rostos verticalmente: metade superior (`1080×960`) com a pessoa da esquerda e metade inferior (`1080×960`) com a pessoa da direita, separadas por uma linha fina de `4 px` e com a legenda centralizada exatamente na divisória (`y = 960`).
- **Como implementar no `edit.py`:**
  - Quando `track_faces` detectar consistentemente 2 rostos afastados horizontalmente (`|cx1 - cx2| > 0.35`) em mais de 50% dos quadros, ativar o layout `duplo`:
    - No `render: ffmpeg`: `split[top][bot]; [top]crop=...,scale=1080:960[t]; [bot]crop=...,scale=1080:960[b]; [t][b]vstack=inputs=2`.
    - Posicionar a legenda no centro da tela (`y = H // 2 - alt // 2`), onde não cobre nenhum dos dois rostos.

#### C. *Micro-Zooms* (*Punch-in* / *Zoom* de Retenção e Disfarce de *Jump Cut*)
- **Problema atual:** Quando `edit.pausas` corta um silêncio de 1 segundo no meio da fala, o rosto da pessoa dá um "pulo" seco (*jump cut*) no mesmo enquadramento, o que parece um erro de gravação. Além disso, planos longos sem corte de câmera ficam visualmente estáticos.
- **Técnica:**
  1. **Zoom no Jump Cut:** Alternar a escala entre `100%` (plano normal) e `112%` (plano fechado, focado nos olhos/rosto) a cada corte de pausa maior ou a cada frase de impacto. Isso transforma um *jump cut* seco em uma troca intencional de câmera.
  2. **Zoom Lento Progressivo (*Creep Zoom*):** Nos capítulos de compilados ou trechos reflexivos, aplicar um zoom lento de `1.00x` para `1.08x` ao longo de 8–10 segundos.
- **Como implementar:**
  - O `edit.pausas` já devolve os segmentos `segs`. Basta marcar quais segmentos alternam para zoom `1.12x` (recorte 12% menor antes do `scale` em `camera.cmd` no FFmpeg ou no `cv2.resize` do Python).

---

### 2.2. Montagem Narrativa e Ritmo

#### A. *Cold Open* (Teaser de 5–8 s no início de Vídeos Longos e Compilados)
- **Problema atual:** Vídeos longos (`6–12 min`) e compilados (`18–28 min`) começam direto no Capítulo 1. Se os primeiros 15 segundos do Capítulo 1 forem de contextualização lenta, o espectador abandona o vídeo antes de engajar.
- **Técnica:** Abrir o vídeo no segundo `0:00` com a frase mais impactante/polêmica de todo o vídeo (5 a 8 segundos), seguida de uma transição curta (1 s com título/vinheta rápida) antes de entrar no Capítulo 1.
- **Como implementar em `analyze.py` e `pipeline.py`:**
  - Pedir à IA no `SCHEMA` de `longo` e `compilado` um campo `teaser: {fonte, inicio, fim}` de 5 a 8 segundos com o momento de maior tensão do vídeo, ou extrair automaticamente os primeiros 6 segundos do capítulo de maior nota.
  - Em `pipeline.renderizar_corte`, renderizar o teaser primeiro com uma tarja `"NESTE VÍDEO..."` antes das partes normais.

#### B. Cartelas de Transição de Capítulo (*Chapter Cards*) nos Compilados
- **Problema atual:** Nos compilados (`compilado.py`), um capítulo termina e o próximo começa imediatamente no quadro seguinte, apenas trocando o texto do gancho no topo. Como são episódios e cenários diferentes, o corte seco causa estranhamento.
- **Técnica:** Inserir uma cartela visual de `1.2 s` a `1.5 s` entre capítulos (ou sobrepor uma animação estilo *lower-third* / tela escura translúcida) mostrando:
  - Número do capítulo (`SEGREDO 02`) em amarelo `#FFD400`
  - Título do capítulo (`Foque onde ninguém quer olhar`)
  - Nome do podcast de origem no rodapé
- **Como implementar em `edit.py`:**
  - Criar `imagem_capitulo(numero, titulo, cfg)` (similar a `imagem_vinheta`) de `1.2 s` com fade-in/fade-out rápido no início de cada parte quando `formato == "compilado"`.

#### C. Suavização de Cortes de Áudio (*Audio Crossfade* / *J-Cut* nos Jump Cuts)
- **Problema atual:** O filtro `aselect` corta as pausas em seco no áudio. Quando a pessoa respira ou há ruído de fundo no estúdio, o corte seco gera um pequeno estalo (*click*) ou mudança brusca na ambiência.
- **Técnica:** Deixar uma margem de `40–60 ms` de cruzamento suave (*micro-fade*) entre os segmentos de áudio ou usar `afade` / suavização de borda para que os cortes de silêncio soem naturais como edição humana em Premiere/DaVinci.

#### D. *Seamless Loop* (Final em Gancho para Shorts/TikTok)
- **Problema atual:** Muitos cortes curtos terminam com a vinheta de 3 segundos. No Shorts e no TikTok, a vinheta no fim avisa o usuário que o vídeo acabou, fazendo-o deslizar imediatamente para o próximo vídeo (reduzindo a taxa de *rewatch* / *loop*).
- **Técnica:**
  - Em cortes **curtos verticais**, desativar a vinheta final de 3 s (mantendo apenas o logo/marca d'água durante o vídeo) e cortar imediatamente após a última palavra de impacto (`+0.2 s`).
  - Manter a vinheta de 3 s apenas para vídeos **longos e compilados** horizontais no YouTube, onde o espectador espera um encerramento de programa.

---

### 2.3. Tipografia Cinética, Cores Semânticas e Elementos de Tela

#### A. Palavras de Impacto com Cores Semânticas e *Pop Animation*
- **Problema atual:** Todas as palavras ativas na legenda ficam amarelas (`#FFD400`) e no mesmo tamanho da frase.
- **Técnica:**
  1. **Escala na palavra ativa (*Pop-in*):** Desenhar a palavra ativa `12%` maior que as demais palavras da linha (`es["leg_fonte"] * 1.12`), criando o efeito de "pulo" clássico de retenção sem precisar de mais quadros por segundo.
  2. **Cores semânticas automáticas:**
     - **Verde (`#2ECC71`):** valores em dinheiro (`R$`, `milhões`, `bilhões`, `lucro`, `%`), palavras positivas.
     - **Vermelho (`#FF4757`):** palavras de alerta/negativas (`quebrar`, `prejuízo`, `erro`, `dívida`, `nunca`, `mentira`).
     - **Amarelo (`#FFD400`):** demais palavras em destaque.
- **Como implementar em `edit.py` (`Captions.imagem`):**
  - Classificar a palavra ativa por uma lista enxuta de radicais/símbolos financeiros e de alerta para escolher entre amarelo, verde ou vermelho, e usar uma fonte ligeiramente maior na palavra `i == active`.

#### B. Barra de Progresso Discreta e Indicador de Capítulo
- **Problema atual:** O espectador não sabe quanto falta para o argumento fechar num corte curto nem em qual ponto do capítulo está num compilado.
- **Técnica:**
  - **Nos curtos:** Uma barra fina de `6 px` em `#FFD400` no topo ou logo abaixo da área central (rápida nos primeiros 30% e linear no resto).
  - **Nos longos/compilados:** Uma etiqueta discreta no canto superior esquerdo mostrando o capítulo atual durante todo o trecho (ex.: `02/07 · A regra do fluxo de caixa`).

#### C. *Callouts* Visuais (Cards de Números / Frases-Chave)
- **Problema atual:** Quando o convidado cita um dado forte ("90% das empresas fecham em 5 anos", "faturei R$ 100 milhões"), a informação passa apenas na legenda comum.
- **Técnica:** A IA identifica de 1 a 2 momentos por corte onde há um número, regra ou comparação forte e define um `callout` curto (ex.: `📉 90% quebram em 5 anos`). O `edit.py` exibe um card visual limpio no terço superior por `2.5 s` naquele exato segundo.

---

### 2.4. Design de Áudio (*Sound Design*) e Tratamento de Voz

#### A. Limpeza e Presença de Voz na Cadeia do FFmpeg
- **Problema atual:** `_filtro_audio` aplica apenas `loudnorm=I=-14:TP=-1.5:LRA=11`. Podcasts gravados em salas grandes ou com microfones distantes têm sobra de grave (*rumble* de mesa/ar-condicionado) e grande variação entre sussurros e risadas altas.
- **Técnica:** Adicionar filtros nativos do FFmpeg antes do `loudnorm`:
  1. `highpass=f=80`: remove ruídos graves abaixo de 80 Hz (batidas na mesa, vento, ar-condicionado).
  2. `acompressor=threshold=-18dB:ratio=3:attack=15:release=150`: nivela as palavras baixas com as altas, deixando a voz "na cara" (estilo rádio/podcast de estúdio) antes da normalização final.

#### B. Efeitos Sonoros Sutis (*SFX*: *Whoosh* e *Hit*)
- **Problema atual:** O gancho inicial e as trocas de capítulo entram em silêncio absoluto (apenas com a voz do podcast).
- **Técnica:**
  - Um *whoosh* suave (`-18 dB`) quando o card de gancho entra no segundo `0.0` ou quando muda de capítulo no compilado.
  - Um *sub-bass hit* sutil na transição do *Cold Open* para o vídeo principal.
- **Como implementar:** Guardar 2 arquivos `.wav` leves em `marca/sfx/` e misturá-los no grafo de áudio do FFmpeg com `adelay` e `amix`.

#### C. Trilha de Fundo Sutil (*Background Bed*) com *Audio Ducking* (Opcional por Formato)
- **Problema atual:** Nos compilados estilo *Ímpeto*, a ausência de uma cama musical sutil deixa as transições entre podcasts diferentes (com acústicas diferentes) muito perceptíveis.
- **Técnica:** Uma trilha instrumental *royalty-free* contínua bem baixa (`-26 dB` durante a fala, subindo para `-14 dB` nas cartelas de capítulo via `sidechaincompress` ou volume automatizado), que unifica a acústica de todos os capítulos do compilado.

---

### 2.5. Conformidade com o YouTube: "Conteúdo Reutilizado" (*Reused Content*)

Para a **monetização no YouTube Partner Program (YPP)**, o YouTube diferencia **embalagem estética** de **transformação editorial**:

- **O que o YouTube considera apenas "embalagem" (não garante monetização sozinho):**
  - Apenas cortar um trecho contínuo de um podcast, colocar legenda, marca d'água e vinheta.
- **O que o YouTube reconhece como "transformação e valor original adicionado":**
  1. **Curadoria multi-fonte com tese própria (já iniciada em `compilado.py`):** Juntar trechos de vários episódios diferentes para construir uma linha de raciocínio original que não existia em nenhum episódio isolado.
  2. **Contextualização entre capítulos (Cartelas de Análise / Contexto):** Antes de cada capítulo do compilado, exibir (e opcionalmente narrar ou apresentar em texto na tela por 3–4 segundos) a **tese / contexto** daquele trecho (ex.: *"Em 2024, ao falar sobre crédito, Flávio Augusto explicou por que o caixa engana o empresário:"*).
  3. **Comparação / Contraponto:** Um formato de compilado temático ("O que 3 bilionários pensam sobre Dívida") juntando convidados diferentes dos podcasts liberados do nicho sobre a mesma pergunta.
  4. **Enriquecimento visual (Callouts, gráficos simples de dados citados e cortes de ritmo):** Reforça na revisão manual do YouTube que há trabalho editorial em cada trecho.

---

## 3. Pesquisa Específica: Vídeos Longos de 8 a 20 Minutos (`longo` e `compilado`)

Vídeos horizontais (16:9) de **8 a 20 minutos** no YouTube obedecem a uma lógica totalmente diferente dos Shorts de 60 segundos. Aplicar a mesma edição frenética de um Short num vídeo de 15 minutos gera **fadiga cognitiva e abandono após o minuto 3**; por outro lado, deixar o quadro estático sem ritmo derruba a retenção antes da metade.

Abaixo estão as técnicas específicas usadas por canais como *The Diary of a CEO*, *Ímpeto*, *Alex Hormozi* e canais de compilados de negócios para sustentar a audiência dos 8 aos 20 minutos.

---

### 3.1. A Regra dos 8 Minutos e o Ritmo de Pausas (Diferença Crítica para Shorts)

#### A. A Barreira dos 8:00 Minutos (*Mid-Roll Ads*)
- **Como funciona no YouTube:** O YouTube só habilita anúncios intermediários (*mid-roll ads*) em vídeos com **8 minutos ou mais (`≥ 480 s`)**. Um vídeo de 8:05 pode gerar de **2× a 3× mais receita (RPM)** que um vídeo de 7:50.
- **No AutoClips hoje:** Em `config.yaml`, `formatos.longo.duracao_min_s` está em `360` (6 min) e `formatos.compilado` vai de `1080` a `1680` (18–28 min).
- **Ajuste recomendado:**
  - Subir `formatos.longo.duracao_min_s` para **`480` (8 min)** (faixa de **8 a 12 min**).
  - Ajustar `formatos.compilado` para a faixa de **12 a 20 min (`720` a `1200 s`)**, onde a retenção média percentual (*APV*) costuma ser mais alta sem perder os *mid-rolls*.

#### B. Ritmo de Respiração: Pausas de `0.60 s` em vez de `0.35 s`
- **Problema atual:** O AutoClips usa `pausa_maxima_s: 0.35` para todos os formatos. Num Short de 45 s isso cria urgência; num vídeo de 12–20 min, cortar toda pausa acima de `0.35 s` faz o convidado parecer um robô sem fôlego e cansa o cérebro do espectador em poucos minutos.
- **Técnica de vídeo longo:**
  - **Nos curtos (30–90 s):** manter `0.35 s` (ritmo acelerado).
  - **Nos longos e compilados (8–20 min):** usar **`0.60 s` a `0.65 s`**, cortando apenas silêncios mortos, hesitações longas e enrolações, mas preservando as pausas dramáticas que dão peso a uma história ou conselho.

#### C. Legendas em Vídeos de 8–20 Minutos (Menos Poluição Visual)
- **Problema atual:** Em vídeos horizontais (`1920×1080`), o `edit.py` exibe blocos de 3 palavras grandes em caixa alta piscando palavra por palavra durante 15–20 minutos inteiros.
- **Como fazem os grandes canais de 8–20 min:**
  - No YouTube horizontal (assistido em computador e TV), o espectador quer **olhar para a expressão do convidado**. Legenda piscando de 3 em 3 palavras durante 15 minutos distrai e dá aspecto de "TikTok esticado".
  - **2 opções recomendadas para o formato horizontal (`longo` / `compilado`):**
    1. **Legenda só no *Cold Open* (primeiros 25 s) + momentos de destaque:** prende quem assiste no início (inclusive no *autoplay* sem som do YouTube) e depois limpa a tela para uma experiência de programa de TV/documentário; **ou**
    2. **Legenda estilo cinema/documentário:** frases de `6 a 8 palavras` na base da tela (`palavras_por_legenda: 7` no horizontal), fonte menor (`44 px`), sem piscar a cada 0,2 s.

---

### 3.2. Arquitetura de Retenção de 8–20 Minutos (Estrutura em 4 Atos)

```
[0:00 - 0:25]          [0:25 - 3:00]              [3:00 - 15:00]                [Últimos 15s]
COLD OPEN (TRAILER) ➔ CAPÍTULO 1 (VALIDA O CLIQUE) ➔ CAPÍTULOS 2..N + CARTELAS ➔ FECHAMENTO EM ALTA + VINHETA
```

#### Ato 1: *Cold Open* / Trailer Estilo *The Diary of a CEO* (0:00 – 0:25)
Nos primeiros 30 segundos, o espectador decide se vai assistir a um vídeo de 15 minutos ou voltar para a página inicial.
- **Estrutura de 20 segundos automatizável:**
  1. **0:00 – 0:06 (Choque imediato):** A frase mais forte/contraintuitiva do vídeo inteiro entra no quadro `0:00`, sem logo e sem "olá".
  2. **0:06 – 0:18 (Escalada com 2 *flashforwards*):** Mais 1 ou 2 frases curtas (5–6 s cada) dos melhores capítulos seguintes, cortadas **exatamente antes da resposta final** (*cliffhanger* / *open loop*).
  3. **0:18 – 0:20 (Queda sonora + Cartela de abertura):** Um corte seco com impacto sonoro + cartela rápida de `1.5 s` entrando no Capítulo 1.
- **Como automatizar no `analyze.py` + `pipeline.py`:**
  - A IA já lê toda a transcrição. No schema de `longo` e `compilado`, ela devolve um array `trailer` com 2 ou 3 micro-trechos de `5 a 8 s` (as frases mais fortes dos capítulos escolhidos). O `pipeline.renderizar_corte` renderiza esses micro-trechos com legenda rápida e zoom leve no início do vídeo antes do Capítulo 1.

#### Ato 2: O Capítulo 1 Precisa Entregar a Miniatura e o Título (0:25 – 3:00)
- **Erro comum em compilados:** A miniatura diz *"PARECE NEGÓCIO DE POBRE MAS DÁ MUITO DINHEIRO"*, o usuário clica, e essa fala só aparece no minuto 14 (Capítulo 5). O espectador acha que foi enganado (*clickbait*) e sai no minuto 2.
- **Regra no prompt (`analyze.FORMATO_COMPILADO` e `FORMATO_LONGO`):**
  - Instruir explicitamente a IA: **o Capítulo 1 deve ser obrigatoriamente o trecho que inspira o `titulo_youtube` e o texto da `miniatura`**, validando o clique logo nos primeiros 2 minutos.

#### Ato 3: Sobrevivendo ao "Vale dos 4 a 8 Minutos" (*Chapter Resets* e *Mid-Rolls*)
- **O problema:** Entre os minutos 4 e 8, a curva de retenção de vídeos longos costuma cair se o vídeo parecer uma conversa só sem divisão.
- **Técnica 1 — Cartelas de Capítulo (*Chapter Bumpers* de `1.5 s`):**
  - Em vez de emendar o fim da Parte 1 direto no primeiro frame da Parte 2, inserir uma cartela visual de `1.5 s` (fundo escuro com a identidade do canal, `SEGREDO 02` em amarelo e o título da lição).
  - **Vantagem dupla:**
    1. Funciona como um "reset mental" para quem está assistindo (sensação de progresso: *"já vi a Lição 1, deixa eu ver qual é a 2"*).
    2. Cria o **ponto exato e natural para o YouTube inserir anúncios *mid-roll*** sem cortar o convidado no meio de uma frase (o que derruba a retenção quando um anúncio entra no meio de um raciocínio).
- **Técnica 2 — *Lower-Third* de Contexto e Crédito no início de cada Capítulo (4 s):**
  - Quando começa um capítulo vindo de outro episódio no compilado, exibir no canto inferior esquerdo durante 4 segundos uma tarja discreta:
    - Linha 1 (amarelo): **FLÁVIO AUGUSTO**
    - Linha 2 (branco/cinza): **no PrimoCast · Lição 2 de 6**
  - Isso situa o espectador na troca de cenário e reforça a transformação editorial perante o YouTube.

#### Ato 4: Fechamento sem "Aviso de Saída" (Últimos 15 s)
- **Erro comum:** Terminar o último capítulo quando o apresentador diz *"bom, pra gente encerrar..."* ou *"muito obrigado por vir"*. Assim que o público ouve tom de despedida, 80% fecha o vídeo antes do fim.
- **Regra para a IA (`analyze.py`):** O último capítulo deve terminar exatamente na **frase de impacto final da lição**, entrando direto na vinheta de 3 s do canal.

---

### 3.3. Técnicas Visuais para o Quadro Horizontal 16:9 (`edit.py`)

Hoje, quando `orientacao == "horizontal"`, o `edit.py` usa `layout = "original"`, mantendo o vídeo 16:9 sem nenhum movimento de câmera do início ao fim. Em vídeos de 8 a 20 minutos, isso deixa os trechos de câmera fixa monótonos.

#### A. *Fake Multi-Cam* (Alternância de Plano 100% ↔ 114% no 16:9)
- **Como funciona:** Quando o podcast original fica muitos segundos na mesma câmera aberta ou média, o editor alterna entre:
  - **Plano A (100%):** Quadro original `1920×1080`.
  - **Plano B (114% — *Close-up*):** Recorte de `1684×946` reescalado para `1920×1080`, centralizado horizontalmente e verticalmente no rosto principal detectado pelo `YuNet`.
- **Quando alternar automaticamente:**
  - Sempre que houver um corte de pausa longa (`> 0.8 s`) feito pelo `edit.pausas` **e** o rosto estiver visível e nítido (evitando o "pulo" seco do *jump cut* no mesmo enquadramento).
  - Ou a cada 15–25 segundos em falas contínuas da mesma câmera.

#### B. *Slow Creep Zoom* (Zoom Progressivo de Tensão: `1.00x → 1.06x`)
- **Como funciona:** Nos momentos mais sérios ou no *Cold Open*, um zoom quase imperceptível de `1.00x` até `1.06x` ao longo de 10 segundos cria sensação de aproximação e atenção, voltando a `1.00x` no corte seguinte.

#### C. Barra Superior ou Rodapé de Progresso dos Capítulos
- Em vídeos de 8–20 min do estilo *Ímpeto* ou ensaios de negócios, exibir uma barra muito discreta no topo ou no canto superior esquerdo com o nome do capítulo atual (`03 · O erro que quebra empresas lucrativas`) ajuda quem avançou o vídeo ou chegou no meio a entender imediatamente o assunto.

---

### 3.4. Engenharia de Áudio para 8–20 Minutos (Qualidade de "Podcast de TV")

Em vídeos de 8 a 20 minutos, **mais da metade da retenção vem do conforto auditivo** (muitos usuários ouvem trabalhando, dirigindo ou na TV da sala).

1. **Uniformização entre Episódios Diferentes (Crucial nos Compilados):**
   - No compilado, o Capítulo 1 vem do *PrimoCast* (microfone Shure SM7B, grave forte) e o Capítulo 2 vem do *G4 Podcasts* (outro estúdio, outro ganho).
   - A cadeia `highpass=f=80,acompressor=threshold=-18dB:ratio=3:attack=15:release=150,loudnorm=I=-14:TP=-1.5:LRA=9` (com `LRA=9` mais controlado para vídeos longos) iguala a pressão sonora de todos os episódios.
2. **Transição Suave de Áudio entre Capítulos (*Audio Crossfade*):**
   - Aplicar `afade=t=in:st=0:d=0.15` no começo e `afade=t=out:st=...:d=0.20` no fim de cada capítulo antes do `juntar`, eliminando estalos secos na troca de episódio.
3. **Cama Musical Sutil (*Ambient Pad* / *Audio Ducking*):**
   - Nos primeiros 25 s (*Cold Open*) e nas cartelas de capítulo (1.5 s), uma trilha de tensão sutil a `-16 dB` que abaixa para `-28 dB` (ou some em fade-out) quando entra a explicação principal do capítulo.

---

## 4. Matriz de Priorização Atualizada (Curtos + Longos de 8–20 min)

| Prioridade | Melhoria | Formato Alvo | Impacto | Esforço | Arquivos afetados |
|---|---|---|---|---|---|
| **1 (Alta)** | **Separar ritmo de pausa e legenda por formato:** `pausa_maxima_s` (`0.35s` curto vs `0.60s` longo/compilado) e legenda discreta/7 palavras no 16:9 | `longo`, `compilado` | Muito Alto (elimina fadiga nos vídeos de 8–20 min) | Baixo | `config.yaml`, `src/autoclips/pipeline.py`, `src/autoclips/edit.py` |
| **2 (Alta)** | **Ajustar duração mínima do `longo` para 8 min (`480s`) e `compilado` para 12–20 min** + exigir no prompt que o Cap. 1 entregue o título/miniatura | `longo`, `compilado` | Muito Alto (habilita *mid-roll ads* e evita abandono no Cap. 1) | Muito Baixo | `config.yaml`, `src/autoclips/analyze.py` |
| **3 (Alta)** | **Cartelas de Transição de Capítulo (1.5 s) + Fade de Áudio entre partes** | `longo`, `compilado` | Alto (estrutura o vídeo de 8–20 min e cria pontos limpos para *mid-rolls*) | Baixo/Médio | `src/autoclips/edit.py`, `src/autoclips/pipeline.py` |
| **4 (Alta)** | **Cadeia de áudio profissional (`highpass` + `acompressor` + `loudnorm`)** | Todos (vital no `compilado`) | Alto (iguala a voz de diferentes podcasts) | Muito Baixo | `src/autoclips/edit.py` (`_filtro_audio`) |
| **5 (Alta)** | **Fake Multi-Cam (Zoom 100% ↔ 114% no rosto) nos Jump Cuts em 16:9 e 9:16** | Todos | Alto (disfarça cortes de pausa e tira o 16:9 da estática) | Médio | `src/autoclips/edit.py` |
| **6 (Média)** | ***Cold Open* / Trailer automático de 15–20 s** com os 2–3 melhores momentos antes do Cap. 1 | `longo`, `compilado` | Muito Alto (segura os primeiros 30 s estilo *Diary of a CEO*) | Médio | `src/autoclips/analyze.py`, `src/autoclips/pipeline.py` |
| **7 (Média)** | **Destaque da palavra ativa (Pop +12% + Cores Semânticas)** nas legendas | `curto` (e Trailer do `longo`) | Alto | Baixo | `src/autoclips/edit.py` (`Captions.imagem`) |
| **8 (Média)** | ***Lower-Third* de contexto no início de cada capítulo** (`Pessoa · Podcast · Lição X/Y`) | `compilado` | Médio/Alto (contexto + defesa contra "conteúdo reutilizado") | Baixo/Médio | `src/autoclips/edit.py`, `src/autoclips/pipeline.py` |
| **9 (Média)** | **Detecção de Orador Ativo por movimento da boca (*YuNet*) + Split-Screen 50/50** | `curto` | Médio/Alto | Médio/Alto | `src/autoclips/edit.py` |
