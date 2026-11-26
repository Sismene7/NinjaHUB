# Relatório: Boas Práticas de YouTube e Pipelines de IA Validados para Retenção e Cortes Automáticos

Este relatório consolida as práticas de mercado já testadas e validadas em **canais de cortes/compilados de alta performance no YouTube** e nas **arquiteturas modernas de IA para vídeo** (como *OpusClip / ClipAnything*, *WhisperX*, *Pyannote*, *TalkNet-ASD* e fluxos multimodais com LLMs), mapeando exatamente **o que pode ser implementado no AutoClips** módulo por módulo.

---

## Parte 1: Arquiteturas de IA Validadas vs. Pipeline Atual do AutoClips

Os sistemas comerciais e open-source de maior sucesso evoluíram de "pipelines puramente textuais" (que olham só para a transcrição) para **pipelines multimodais em múltiplos estágios**.

```
ARQUITETURA ATUAL DO AUTOCLIPS:
[YouTube] ➔ [Whisper (Texto)] ➔ [Claude (Nota única 0-10)] ➔ [YuNet (Maior rosto)] ➔ [FFmpeg]

ARQUITETURA VALIDADA (MULTIMODAL + ALGORÍTMICA):
[YouTube + Métricas de Engajamento]
   │
   ├─► 1. Descoberta por Outlier Score Real (Velocidade decaída + Densidade de Comentários)
   ├─► 2. Transcrição + Extração Acústica (Whisper + Energia RMS/Prosódia por frase)
   ├─► 3. Seleção Multimodal com Rubrica Decomposta (Gancho + Autonomia + Emoção + Fechamento)
   ├─► 4. Verificação Visual de Identidade e Orador Ativo (SFace + Movimento Labial YuNet)
   ├─► 5. Edição Adaptativa por Formato (Curto 9:16 vs. Longo/Compilado 16:9 com Trailer)
   └─► 6. Agendamento Anti-Canibalização (Intercalação de episódios + Funil Curto ➔ Longo)
```

---

## Parte 2: Boas Práticas do Algoritmo do YouTube (Testadas e Validadas)

### 1. Dois Algoritmos Separados: Shorts vs. Vídeos Longos (8–20 min)
O YouTube opera com dois motores de recomendação independentes:

| Métrica Principal | YouTube Shorts (`curto`) | YouTube Longo (`longo` e `compilado`) |
|---|---|---|
| **Gatilho #1 de Distribuição** | **Taxa de *Viewed vs. Swiped Away*** nos primeiros 3 s (meta: **> 70% ficaram**) | **CTR (Taxa de Clique)** da Miniatura + Título (meta: **5% a 9%**) |
| **Gatilho #2 de Retenção** | **APV (Retenção Média Percentual)**: **> 80%** para vídeos de 35–60 s; *loop* no final | **AVD (Tempo Médio de Visualização)** + retenção acima de **65% nos primeiros 30 s** |
| **Inimigo mortal** | Começar com saudação, silêncio (> 0,4 s) ou terminar com vinheta longa que mata o *loop* | Miniatura/título prometendo algo que só aparece no meio do vídeo; cortes secos sem contexto |
| **Monetização (RPM)** | Baixo (centavos por mil views; serve para alcance e descoberta) | Alto — especialmente **acima de 8:00 min (`480 s`)**, onde entram os *mid-roll ads* |

### 2. Seleção por *Outlier Score* e Densidade de Polêmica/Debate
Canais de cortes que crescem rápido não escolhem apenas "o último vídeo do canal": eles buscam **Outliers** (vídeos que performam acima da curva histórica do próprio podcast para a mesma idade) e **densidade de comentários** (`comment_count / view_count`).
- Um episódio com 2× a média de comentários por visualização quase sempre contém um debate quente, opinião contraintuitiva ou história forte — matéria-prima ideal para cortes.

### 3. Regra Anti-Canibalização (Espaçamento de Episódios e Temas)
Postar 3 ou 4 cortes do **mesmo episódio/convidado no mesmo dia** faz o algoritmo mostrar vídeos quase idênticos para a mesma audiência de teste, gerando fadiga ("já vi esse convidado hoje") e derrubando a taxa de clique/retenção do 2º e 3º cortes.
- **Prática validada:** Nunca publicar dois cortes do mesmo episódio no mesmo dia; intercalar convidados/episódios diferentes com intervalo mínimo de **24 a 48 horas**.

### 4. Funil Shorts ➔ Vídeo Longo (`Related Video`)
Inscritos vindos de Shorts raramente assistem vídeos longos sozinhos, **a menos** que o Short seja usado como "trailer" do vídeo longo/compilado do próprio canal através do campo nativo **Vídeo Relacionado (*Related Video*)** do YouTube Studio.

---

## Parte 3: O Que Implementar no AutoClips (Diagnóstico + Solução Técnica)

Abaixo estão as **8 implementações concretas** para o AutoClips, ligadas diretamente aos arquivos do projeto.

---

### 1. Corrigir o Cálculo de Nota do Episódio (*Outlier Score* + Engajamento)
- **Onde fica:** `src/autoclips/discover.py` (`_nota_episodio` e `descobrir_episodios`)
- **Problema atual (já registrado no `CLAUDE.md`):**
  ```python
  horas = max(1.0, (datetime.now() - publicado).total_seconds() / 3600)
  esperado = max(1.0, (mediana or 1) * min(1.0, horas / 72))
  ratio = max(views, 1) / esperado
  return round(max(0.0, min(10.0, 5 + 2.5 * math.log2(ratio))), 1)
  ```
  Essa fórmula satura em `10.0` sempre que `ratio >= 4.0`. Como `mediana` é calculada sobre a listagem rápida do canal (que mistura vídeos curtos de pílula com episódios completos) e a rampa linear `horas / 72` subestima o fato de que podcasts ganham 70% das views nas primeiras 48h, quase todo episódio recente recebe nota `10.0`.
- **Solução validada para implementar:**
  1. **Curva de potência para a idade:** usar `fator_idade = min(1.0, (horas / 168) ** 0.45)` (curva real de acumulação de views no YouTube ao longo de 7 dias).
  2. **Escala logarítmica calibrada:** `base = 5.0 + 1.5 * math.log2(ratio)` (assim, `1× a mediana = 5.0`, `2× = 6.5`, `4× = 8.0`, e só um verdadeiro *outlier* de `10×` chega a `10.0`).
  3. **Bônus de engajamento (Likes + Comentários):** como `yt.video_info(url)` já retorna `like_count` e `comment_count`, somar até `+1.5` ponto quando a taxa de comentários (`comment_count / views`) ou likes passar da média (ex.: `> 0.25%` de comentários indica forte debate nos comentários).

---

### 2. Tornar a Transcrição "Multimodal" com Marcadores de Energia Vocal (Custo Zero)
- **Onde fica:** `src/autoclips/transcribe.py` e `src/autoclips/analyze.py` (`_transcript_text`)
- **Problema atual:** O Claude lê apenas o texto plano `[início-fim] frase`. Ele não sabe se o convidado falou aquela frase bocejando em tom monótono ou batendo na mesa com entusiasmo, risadas ou ênfase vocal.
- **Solução validada (usada em pipelines como *OpusClip*):**
  - Em `transcribe.py`, o áudio já está decodificado em memória (`pcm` em `float32` a 16 kHz) ou pode ser lido rapidamente com `ffmpeg`.
  - Para cada segmento da transcrição (`s["start"]` a `s["end"]`), calcular:
    - **Energia RMS em dB** em relação à mediana do episódio.
    - **Velocidade de fala** (palavras por segundo).
  - Quando um segmento tiver energia vocal muito acima da média do episódio (`> +3.5 dB` acima da mediana), incluir o marcador `[🔥 ênfase vocal]` em `_transcript_text(tr)`.
  - **Ganho:** A IA passa a enxergar a **emoção e prosódia do áudio** diretamente no texto, escolhendo trechos com entrega vocal magnética sem gastar 1 centavo a mais de tokens.

---

### 3. Substituir a Nota Única da IA por uma "Rubrica de Viralidade" Decomposta
- **Onde fica:** `src/autoclips/analyze.py` (`SCHEMA`, `SCHEMA_COMPILADO`, `analisar`)
- **Problema atual:** Pedir um único campo `"nota": integer` faz o modelo sofrer de *score inflation* (quase tudo recebe 7, 8 ou 9).
- **Solução validada (*LLM-as-a-Judge Rubric*):**
  - Pedir no JSON Schema 4 sub-notas inteiras de 0 a 10:
    - `nota_gancho`: força da primeira frase nos primeiros 3 segundos (interrompe o scroll?).
    - `nota_autonomia`: o trecho faz sentido 100% sozinho sem precisar do contexto anterior?
    - `nota_valor`: tem história real, dado concreto, conselho acionável ou opinião forte?
    - `nota_fechamento`: termina no auge da ideia sem arrastar?
  - Calcular a `nota` final no Python:
    $$\text{nota} = 0.35 \times \text{gancho} + 0.25 \times \text{autonomia} + 0.25 \times \text{valor} + 0.15 \times \text{fechamento}$$
  - Descartar automaticamente qualquer corte com `nota_autonomia < 6` ou `nota_gancho < 6`.

---

### 4. Podador Automático de "Muletas de Início" no `_snap` (`analyze.py`)
- **Onde fica:** `src/autoclips/analyze.py` (`_snap`)
- **Problema atual:** Mesmo instruindo no prompt para não começar com `"então"`, `"é isso aí"`, `"cara"`, às vezes o timestamp inicial da frase no Whisper começa com `"Bom, então, olha só, quando eu quebrei..."`. Esses primeiros `1,2 s` de muleta derrubam a retenção dos 3 primeiros segundos no Shorts/TikTok.
- **Solução validada:**
  - No início de `_snap`, verificar se as primeiras 1 a 3 palavras pertencem a uma lista de muletas de abertura (`{"então", "bom", "cara", "olha", "assim", "tipo", "é", "né", "veja", "basicamente"}`) seguidas de pausa ou vírgula.
  - Se a frase continuar forte logo depois, avançar automaticamente `start_w` para a primeira palavra substantiva!

---

### 5. Verificação Visual do Convidado com `SFace` Antes de Renderizar Compilados
- **Onde fica:** `src/autoclips/compilado.py` e `src/autoclips/miniatura.py`
- **Problema atual:** Nos compilados de uma pessoa (`compilado.py`), a IA deduz quem está falando apenas pelo texto. Se o apresentador contar uma história em primeira pessoa, a IA pode incluí-la achando que é o convidado. Além disso, o `miniatura.py` já tem o código pronto com `SFace` (`_melhor_quadro`) que descobre qual é o rosto que se repete em todos os episódios!
- **Solução validada:**
  - Usar a assinatura `SFace` da pessoa do compilado para:
    1. **Alertar na revisão (`analise.alertas`)** se algum capítulo do compilado não tiver o rosto da pessoa principal em nenhum quadro amostrado (indicando que pode ser o apresentador falando).
    2. **Guiar a câmera virtual (`edit.py`)** quando houver 2 rostos em cena, dando prioridade ao rosto cuja assinatura `SFace` bate com o convidado principal.

---

### 6. Agendamento Inteligente Anti-Canibalização (`pipeline.proxima_vaga`)
- **Onde fica:** `src/autoclips/pipeline.py` (`proxima_vaga`) e `src/autoclips/app.py` (`acao_corte`)
- **Problema atual:** `proxima_vaga(nicho, cfg, formato)` pega o próximo horário livre (`11:30`, `18:00`, `21:00` do mesmo dia), sem olhar de qual episódio veio o corte. Se você aprovar 4 cortes do mesmo episódio de uma vez na tela de revisão, todos serão agendados em sequência no mesmo dia.
- **Solução validada:**
  - Passar `episodio_id` para `proxima_vaga(nicho, cfg, formato, episodio_id=c["episodio_id"])`.
  - Verificar em quais dias já existe corte aprovado/publicado daquele mesmo `episodio_id`.
  - Se o dia já tiver um corte daquele episódio (para o mesmo formato), pular para o dia seguinte — garantindo que um mesmo episódio seja distribuído ao longo da semana e intercalado com outros episódios automaticamente!

---

### 7. Geração de 3 Opções de Título para Teste de CTR na Tela de Revisão
- **Onde fica:** `src/autoclips/analyze.py` e `src/autoclips/app.py`
- **Problema atual:** A IA gera apenas 1 `titulo_youtube`. Se o título não ficar com o ângulo ideal de clique, você precisa reescrever do zero na tela de revisão.
- **Solução validada:**
  - Pedir à IA `titulos_alternativos` (3 ângulos testados no YouTube: **1. Curiosidade/Segredo**, **2. Erro/Alerta**, **3. Número/Direto**).
  - Na tela de revisão (`app.py`), exibir os 3 títulos como botões clicáveis abaixo do campo `Título do YouTube`: com 1 clique você troca o título antes de aprovar.

---

### 8. *Cold Open* (Trailer de 15 s) + Cartelas de Capítulo para Vídeos de 8–20 min
- **Onde fica:** `src/autoclips/analyze.py`, `src/autoclips/pipeline.py` e `src/autoclips/edit.py`
- **Problema atual:** Os vídeos longos (`longo` e `compilado`) começam direto na Parte 1 e trocam de parte em corte seco.
- **Solução validada:**
  - **Cold Open automático:** Nos vídeos com 3+ partes (`longo` compilado ou `compilado` de pessoa), abrir os primeiros 10–15 segundos com as 2 frases mais explosivas do vídeo (`gancho` visual `"NESTE VÍDEO..."`), seguido da primeira cartela de capítulo.
  - **Cartela de capítulo (`1.5 s`) + `afade` de áudio (`0.15 s`):** Separa visual e acusticamente cada capítulo, segurando a retenção no meio do vídeo (minutos 4 a 10) e criando pontos naturais para anúncios *mid-roll*.

---

## Parte 4: Resumo Executivo — Plano de Ação Sugerido

Se dividirmos a evolução do **AutoClips** em 3 pacotes rápidos de implementação:

### Pacote 1: Inteligência de Seleção e Descoberta (`discover.py` + `transcribe.py` + `analyze.py`)
1. Novo cálculo de `_nota_episodio` (Outlier Score real com decaimento por idade + bônus por taxa de comentários/likes, acabando com a saturação em 10).
2. Marcadores acústicos `[🔥 ênfase vocal]` extraídos do áudio na transcrição para guiar o Claude.
3. Rubrica decomposta em 4 notas (`gancho`, `autonomia`, `valor`, `fechamento`) + poda automática de muletas no início do corte (`_snap`).
4. 3 sugestões de título por corte com botões de 1 clique na tela de revisão.

### Pacote 2: Qualidade de Áudio e Edição Adaptativa (`edit.py` + `config.yaml`)
1. Cadeia de voz de estúdio no FFmpeg (`highpass=f=80` + `acompressor` + `loudnorm` + `afade` nas pontas).
2. Separação do ritmo por formato: `pausa_maxima_s` de `0.35 s` nos curtos vs. `0.60 s` nos longos/compilados, e legendas mais limpas no 16:9.
3. Efeito *Pop* (`+12%`) e cores semânticas (amarelo/verde/vermelho) na palavra ativa dos Shorts.
4. *Micro-zooms* (`100% ↔ 112%`) nos cortes de pausa longa para disfarçar *jump cuts*.

### Pacote 3: Retenção de Longos (8–20 min) e Distribuição (`pipeline.py` + `edit.py` + `app.py`)
1. Cartelas de transição de capítulo (`1.5 s`) + *Cold Open* nos compilados e vídeos longos.
2. Duração mínima de `480 s` (8 min) para o formato `longo` (habilitando *mid-roll ads*).
3. Agendamento anti-canibalização em `proxima_vaga` (nunca agendar 2 cortes do mesmo episódio no mesmo dia).
