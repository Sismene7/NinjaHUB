# Estratégias de Conteúdo, Curadoria por IA e Conformidade

Este documento detalha a estratégia editorial do **AutoClips**, os algoritmos matemáticos de pontuação e fila de episódios, a seleção de cortes pela IA com aprendizado contínuo, o sistema de vigia de regras e proteção contra derrubadas, os modelos de textos (com integração ao módulo **Garimpo**) e os princípios comportamentais de CTR e retenção aplicados no projeto.

---

## 1. Posicionamento de Marca, Nichos, Licenciamento e Vigia

- **Estratégia Central**: Construção de canais próprios temáticos por nicho (acumulando ativo próprio e monetização via YouTube Partner Program e TikTok Creator Rewards, descartando campanhas terceirizadas de baixo retorno como Whop/Clipay).
- **Canal Principal Ativo (`negocios`)**: **Papo de Dono** (`@papodedonocortes`).
  - **Identidade Visual** ([`marca/gerar.py`](file:///home/mateus/Documents/autoclips/autoClips/marca/gerar.py)): Paleta amarelo `#FFD400`, preto `#0E0E0E` e branco `#FFFFFF`, símbolo do balão de fala `"PD"`, marca d'água contínua (`marca/marca-dagua.png`) e vinheta de encerramento de 3 s (ou selo de loop nos Shorts).
  - **Podcasts Acompanhados e Confirmados como `liberado`**:
    1. **PrimoCast** (`UCfMA8s_QXPPcuOTjTDFb4vA`)
    2. **Os Sócios Podcast** (`UCzJPdSTGj7KPZLjaOatWS4A`)
    3. **Irmãos Dias Podcast** (`UChBtPExX9RjCdmpAizK7ccQ`)
    4. **G4 Podcasts** (`UCSjnBSU0AaeTwxyeeEjwwng`)
- **Outros Nichos Configurados (`historias` e `mercadofinanceiro`)**: Estruturas prontas em [`config.yaml`](file:///home/mateus/Documents/autoclips/autoClips/config.yaml#L241-L250) (relatos/histórias reais/*true crime* e mercado financeiro/macroeconomia), ainda sem podcasts acompanhados. Novos nichos podem ser criados e editados diretamente em **Ajustes → Nichos e horários** (`/ajustes/nichos`), com sugestão automática de buscas e hashtags pela IA ([`analyze.sugerir_nicho`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L378-L380)).

### 1.1. Política de Permissões e Hash de Sincronização ([`rules.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/rules.py) + [`discover.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py))
- Cada podcast possui `permissao_config` (definida pelo operador), `permissao_detectada` (inferida por regex na descrição do canal e dos últimos episódios em [`rules.detect`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/rules.py#L46-L53)) e um campo `prova` (link do print, e-mail ou DM com a autorização formal, editável em **Ajustes → Podcasts**).
- **Precedência**: Na detecção automática, `proibido` sempre vence `campanha` e `liberado`. Na regra efetiva ([`rules.effective`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/rules.py#L56-L61)), o valor confirmado pelo operador prevalece sobre o detectado.
- **Sincronização Não-Destrutiva (`permissao_yaml`)**: Em [`discover.sync_config_podcasts`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L30-L51), a permissão do `config.yaml` só sobrescreve o banco quando o valor escrito no YAML muda (a coluna `podcasts.permissao_yaml` guarda o último valor aplicado), preservando alterações feitas pelo operador na tela (como pausar ou ignorar um canal).
- **Filtro de Entrada**: Só entram no pipeline podcasts com status `acompanhando` e permissão efetiva em `{"liberado", "parceria", "campanha"}`.
- **Bloqueio por Episódio**: Mesmo em canais liberados, [`rules.episode_blocked`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/rules.py#L68-L71) verifica a descrição individual de cada vídeo e ignora episódios que proíbam cortes.
- **Filtro Anti-Canal de Cortes**: Durante a busca ([`discover._canal_de_cortes`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L22-L23)), canais cujo nome contenha `corte(s)`, `clipe(s)`, `clips` ou `melhores momentos` são descartados para garantir apenas fontes primárias.

### 1.2. Vigia Automática de Regras e Derrubadas ([`vigia.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vigia.py) + [`alertas.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/alertas.py))
1. **Releitura Periódica de Regras ([`vigia.checar_regras`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vigia.py#L39-L68))**:
   - Executada automaticamente a cada 3 dias pelo agendador, pelo comando `uv run autoclips vigiar` ou pelo botão **Reler as regras agora** em **Ajustes → Podcasts**.
   - Se a descrição do canal ou de seus episódios recentes passar a proibir cortes (`nova == "proibido"`), [`vigia.pausar_podcast`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vigia.py#L18-L36) muda imediatamente o status do podcast para **`pausado`**, devolve todos os cortes `aprovado` daquele podcast para **`revisar`** (cancelando o agendamento para evitar strikes) e cria um alerta crítico no topo da tela.
   - Se um canal `liberado` passar a mencionar `campanha`, gera um alerta informativo (`regra_campanha`).
2. **Detecção de Vídeos Derrubados ([`vigia.derrubado`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vigia.py#L71-L89))**:
   - Durante a coleta de métricas ([`metricas.coletar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/metricas.py#L139-L162)), se o YouTube reportar um vídeo publicado como `removido`, `rejected` ou bloqueado por direitos autorais (`copyright` / `direitos`), o sistema dispara um alerta crítico e pausa automaticamente o podcast de origem.

---

## 2. Os 3 Formatos de Vídeo do Pipeline

```mermaid
flowchart LR
    subgraph Curto ["1. Formato: curto (Vertical 9:16)"]
        C1["Resolução: 1080×1920 · Duração: 30s a 90s (pref. > 60s) · Até 8 por episódio"]
        C2["Pausa máx: 0.35s · Gancho: 3.5s · Câmera: rosto ou tela dividida 50/50 · Zoom + Palavras-chave verdes/emoji"]
        C3["Destino: YouTube Shorts + TikTok · Horários: 11:30, 18:00, 21:00"]
        C1 --> C2 --> C3
    end

    subgraph Longo ["2. Formato: longo (Horizontal 16:9)"]
        L1["Resolução: 1920×1080 · Duração: 8 a 12 min (480s a 720s) · Até 2 por episódio"]
        L2["Bloco contínuo OU Compilado (3 a 8 partes) · Pausa máx: 0.60s · Gancho: 5.0s · 3 opções de miniatura"]
        L3["Destino: YouTube Longo (19:00) · Mínimo 8:00 APÓS cortar pausas (mid-roll ads)"]
        L1 --> L2 --> L3
    end

    subgraph Compilado ["3. Formato: compilado (Estilo Ímpeto 16:9)"]
        M1["Resolução: 1920×1080 (30 fps fixo) · Duração: 18 a 28 min · 5 a 10 capítulos (60s-240s)"]
        M2["Multi-episódio de UMA pessoa · Até 4 fontes (máx. 10 min/fonte) · Cartela 'SEGREDO 02' (1.5s)"]
        M3["3 opções de miniatura (SFace + rembg + espelhar) · Verificação facial por capítulo · Capítulos no YouTube"]
        M1 --> M2 --> M3
    end
```

---

## 3. Descoberta, *Outlier Score* e Fila Inteligente ([`discover.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py))

Para escolher quais episódios merecem ser cortados, o AutoClips compara o desempenho de cada vídeo com a mediana histórica de episódios longos do próprio canal, busca tanto na aba de vídeos quanto na aba de transmissões ao vivo encerradas e aplica decaimento temporal na fila:

### 3.1. Busca em `/videos` e `/streams` e Correção Bilíngue de Views
1. **Aba Vídeos + Aba Ao Vivo ([`discover.descobrir_episodios`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py))**: Vários podcasts brasileiros (*PrimoCast*, *Os Sócios*, *Irmãos Dias*) transmitem o episódio completo ao vivo e o YouTube o arquiva na aba **Ao vivo** (`/streams`), deixando apenas cortes curtos na aba `/videos`. O AutoClips consulta ambas as abas (`yt.channel_videos(..., aba="streams")` além da aba padrão) e mescla os resultados sem duplicar IDs.
2. **Bug do `"10 mil"` no `yt-dlp`**: Quando o YouTube é consultado em português (`pt-BR`), a listagem rápida escreve `"10 mil visualizações"`, que o `yt-dlp` interpretava como `10`. Em [`yt.channel_videos`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/yt.py#L41-L63), o sistema faz a listagem em português (para preservar os títulos originais) e uma segunda listagem em inglês (`en-US`) para extrair o `view_count` exato.
3. **Fallback para Canais que Escondem Views na Listagem (ex.: G4 Podcasts)**: Em [`discover._mediana_canal`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L177-L186), se menos da metade dos vídeos listados trouxer `view_count`, a mediana é calculada a partir das views dos episódios já registrados no banco SQLite.

### 3.2. Fórmula da Nota do Episódio ([`discover._nota_episodio`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L156-L174))
Episódios acumulam views muito mais rápido nas primeiras horas do que após vários dias. O esperado para a idade $h$ (em horas, até 7 dias = $168\text{ h}$) usa uma curva de potência:

$$\text{esperado} = \max\left(1.0,\ \text{mediana} \times \min\left(1.0,\ \left(\frac{h}{168}\right)^{0.45}\right)\right)$$

$$\text{ratio} = \frac{\max(\text{views}, 1)}{\text{esperado}}$$

$$\text{nota\_base} = 5 + 1.5 \log_2(\text{ratio})$$

- **Escala calibrada**:
  - $1\times$ o esperado para a idade $\rightarrow$ **nota 5,0**
  - $2\times$ o esperado $\rightarrow$ **nota 6,5**
  - $4\times$ o esperado $\rightarrow$ **nota 8,0**
  - $\sim 10\times$ o esperado (*outlier* real) $\rightarrow$ **nota 10,0**
- **Bônus por Densidade de Comentários ($\text{taxa} = \text{comentários} / \text{views}$)**:
  - $\text{taxa} > 1{,}0\%$ ($0.01$): **$+1{,}5$ ponto** (debate intenso / polêmica forte)
  - $\text{taxa} > 0{,}5\%$ ($0.005$): **$+1{,}0$ ponto**
  - $\text{taxa} > 0{,}25\%$ ($0.0025$): **$+0{,}5$ ponto**

### 3.3. Carência no Banco (`aguardando`) e Fila com Decaimento ([`discover.fila`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L299-L308))
- **Status `aguardando`**: Episódios recém-lançados (`< 48h`, inclusive os colados manualmente pelo operador via link em `pipeline.enfileirar_url`) são gravados no banco com `status = 'aguardando'`. No início de cada rodada ou ao abrir a aba **Cortar**, [`discover.liberar_aguardando`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L268-L290) promove automaticamente para `novo` aqueles que já completaram `limites.carencia_horas` (recalculando a nota caso não fossem pedidos manuais).
- **Prioridade com Decaimento ([`discover.prioridade`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py))**:
  - Episódios pedidos pelo operador (`episodios.prioridade = 1`, por link ou pelo botão **Pôr na fila**) vão sempre na frente da fila e não contam no limite da rodada.
  - Para os demais, a nota conta inteira até 3 dias de publicado e depois cai linearmente até a metade na idade máxima ($\text{nota} \times (1 - 0.5 \times \min(1, \frac{\max(0,\ \text{dias} - 3)}{\text{idade\_max} - 3}))$, com `idade_max = limites.idade_maxima_episodio_dias = 21`), para que episódios novos e quentes passem à frente de episódios mornos acumulados.
- **Expiração da Fila ([`discover.expirar_antigos`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py))**: Episódios em `novo` que passaram da idade máxima (`21` dias de publicados) vão para `ignorado` (erro "episódio antigo"). Os pedidos pelo operador (`prioridade = 1`) ficam, qualquer que seja a idade.

---

## 4. Curadoria por IA, Aprendizado Contínuo e Elementos de Engajamento ([`analyze.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py) + [`aprendizado.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/aprendizado.py))

### 4.1. Rubrica Decomposta em 4 Pilares (`RUBRICA` + `PESOS`)
Em vez de pedir uma nota única subjetiva, o schema JSON obriga o Claude a pontuar 4 dimensões inteiras de `0` a `10`:

| Critério | Peso (`PESOS`) | Nota Mínima Obrigatória | O que avalia |
|---|---|---|---|
| **`gancho`** | **35%** (`0.35`) | **`>= 6`** | A primeira frase segura quem está rolando o feed nos primeiros 3 segundos? |
| **`autonomia`** | **25%** (`0.25`) | **`>= 6`** | O trecho se entende 100% sozinho, sem precisar do contexto anterior do episódio? |
| **`valor`** | **25%** (`0.25`) | — | Tem história real, dado concreto, conselho prático ou opinião forte bem defendida? |
| **`fechamento`** | **15%** (`0.15`) | — | Termina no auge da ideia, sem arrastar nem cortar a conclusão? |

A nota final é calculada no Python por [`nota_da_rubrica`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L91-L95):

$$\text{nota} = 0.35 \times \text{gancho} + 0.25 \times \text{autonomia} + 0.25 \times \text{valor} + 0.15 \times \text{fechamento}$$

Qualquer corte com `gancho < 6`, `autonomia < 6` ou `nota < limites.nota_minima` (`7.0`) é **descartado automaticamente**.

### 4.2. Alinhamento às Palavras Reais e Poda de Muletas ([`_snap`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L256-L272) e [`_pular_muletas`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L237-L253))
- Os tempos sugeridos pela IA são ajustados aos timestamps exatos das palavras do Whisper (`start_w["s"] - 0.15` até `end_w["e"] + 0.35`).
- Se o trecho ultrapassar `duracao_max_s`, `_snap` recua até o último fim de frase (`.`, `!`, `?`) dentro do limite.
- **Poda de Muletas de Abertura**: [`_pular_muletas`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L237-L253) analisa as 3 primeiras palavras do corte. Se pertencerem ao conjunto `MULETAS` (`"então"`, `"bom"`, `"cara"`, `"olha"`, `"olha só"`, `"assim"`, `"tipo"`, `"é"`, `"né"`, `"veja"`, `"basicamente"`, `"enfim"`, `"pois"`, `"bem"`, `"ah"`, `"eh"`, `"hum"`, `"aí"`, `"gente"`, `"galera"`) e vierem seguidas de vírgula, pausa `> 0.25s` ou outra muleta, o início do corte avança automaticamente para a primeira palavra substantiva.

### 4.3. Opções Alternativas de Título e Gancho, Palavras-Chave (`destaques`) e Comentário Fixado
Para cada corte ou compilado, o schema JSON retorna:
1. **Títulos Alternativos (`titulos_alternativos`)**: Além do `titulo_youtube` principal, gera opções em ângulos complementares (Curiosidade/Segredo, Erro/Alerta, Número/Direto ao ponto), exibidas como botões de 1 clique na aba **Revisar**.
2. **Ganchos Alternativos (`ganchos_alternativos`)**: 2 alternativas de gancho inicial (4–8 palavras em ângulos diferentes) como botões de 1 clique abaixo do campo de gancho.
3. **Palavras-Chave de Destaque com Emoji (`destaques`)**: Até 8 palavras substantivas de impacto que aparecem literalmente na fala (ex.: `{"palavra": "falência", "emoji": "💸"}`), usadas por `edit.py` para pintar a palavra de verde (`#3DDC84`), exibir o emoji colorido acima da legenda e aplicar zoom sutil.
4. **Comentário Fixado (`comentario_pergunta` + `comentario_opcoes`)**: Pergunta direta sobre o dilema do vídeo com 2 ou 3 opções curtas numeradas (`1️⃣ ...`, `2️⃣ ...`) para estimular respostas rápidas de um dígito nos comentários.
5. **Frase-Ponte por Parte (`partes[].ponte`)**: nos longos feitos de várias partes, uma frase curta que liga uma parte à outra, mostrada na cartela "PARTE 02" (`formatos.longo.cartela_s`).
6. **Quem Fala (`quem_fala` + `quem_fala_s`)**: nome de quem fala e o instante da 1ª frase dessa pessoa no trecho, usados na tarja dos longos. Sem certeza, a IA deixa vazio e não há tarja.
7. **Cartões de Número (`cartoes: [{texto, tempo}]`)**: nos curtos, até 2 números fortes ditos pelo convidado. O Python ([`cartoes.conferir`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/cartoes.py)) só aceita o cartão se cada número do texto foi dito na fala perto daquele instante.

### 4.4. Aprendizado Contínuo da IA ([`aprendizado.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/aprendizado.py))
- Todo corte guarda os textos originais da IA na coluna `textos_ia` (para comparar com o que o operador reescreveu).
- Quando o operador rejeita um corte na aba **Revisar**, escolhe com 1 clique (ou teclas `R` $\rightarrow$ `1..6`) um dos 6 motivos estruturados em [`aprendizado.MOTIVOS`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/aprendizado.py#L14-L22):
  1. `comeco` (*Começo fraco*)
  2. `final` (*Termina mal*)
  3. `contexto` (*Sem contexto*)
  4. `tema` (*Tema fraco*)
  5. `risco` (*Risco*)
  6. `video` (*Vídeo ruim*)
- A partir de **6 cortes decididos** (parâmetro `minimo=6`, olhando as últimas `80` decisões) naquele nicho e formato, [`aprendizado.resumo`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/aprendizado.py#L48-L86) monta um bloco injetado diretamente no prompt de `analyze.py` contendo:
  - Taxa histórica de aprovação do operador naquele canal/formato;
  - Contagem dos motivos de rejeição mais frequentes (com instruções explícitas do que evitar);
  - Até 5 títulos de exemplo: os de mais views quando já há métricas coletadas, senão os aprovados mais recentes;
  - Até 3 títulos que o operador reescreveu ("o seu → o dele") e, com 10+ decisões e mais rejeições que aprovações, um aviso para ser mais exigente.

---

## 5. Modelos de Texto, Módulo Garimpo e Regras de Conformidade

### 5.1. Modelos Configuráveis e Integração com o Garimpo ([`publish.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py))
- Os textos finais de YouTube (`descricao_curto`, `descricao_longo`), TikTok (`legenda_tiktok`) e comentário fixado (`comentario_fixado`) são montados por [`publish.montar_textos`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py#L39-L70) a partir dos templates em `publicacao.modelos` no `config.yaml`. Linhas cujas variáveis fiquem vazias são omitidas automaticamente sem deixar buracos em branco ([`_preencher`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py)).
- **Detecção de Livro/Produto Citado ([`publish.produto_citado`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py))**: Se a pasta `garimpo/` existir e o nicho tiver `garimpo_nicho`, o AutoClips roda uma vez por corte `uv run --project garimpo/ garimpo sugerir --nicho <garimpo_nicho>` passando a fala do corte. O Garimpo devolve (JSON) o produto validado do nicho **citado** na fala, ou `null`; nomes curtos ou comuns só contam com palavra de contexto por perto (livro, autor, li...). O resultado fica em `cortes.produto` (`"{}"` = já checado, nenhum) e preenche `{produto}` com o texto de `garimpo.texto` (ex.: `📚 Citado no vídeo: <nome> → <link>`). Falha do Garimpo nunca trava a revisão.

### 5.2. Regras de Conformidade e Proteção da Monetização
1. **Carência de 48 Horas (`limites.carencia_horas: 48`)**: Nenhum episódio é cortado antes de completar 48 horas de publicação no YouTube.
2. **Garantia de 8:00 Minutos Líquidos para Mid-Roll Ads ([`_duracao_sem_pausas`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L300-L311))**: No formato `longo`, a IA recebe um pedido com margem de `+15%` (`duracao_min_s * 1.15`) e o Python simula o corte de pausas antes de aprovar o trecho. Se a duração **depois de remover os silêncios** ficar abaixo de `480s` (8:00 min), o corte é descartado.
3. **Defesa contra "Conteúdo Reutilizado" (*Reused Content*)**:
   - Remoção dinâmica de pausas/hesitações (`edit.pausas`), tela dividida, zoom dinâmico, palavras-chave destacadas com emoji e tratamento de voz (`highpass` + `acompressor` + `loudnorm`).
   - Curadoria multi-episódio no `compilado` com limite máximo de 10 minutos por episódio fonte (`max_por_fonte_s: 600`), cartelas de capítulo (`SEGREDO 02 / no Podcast X`), capítulos numerados na descrição e miniatura original.
4. **Créditos Automáticos no Topo da Descrição**:
   - Em cortes `curto` e `longo`: `🎙️ Corte do {podcast}. Episódio completo: {link}` (sempre garantido no topo, mesmo que o operador personalize o modelo).
   - Em `compilado`: lista todos os podcasts e links das fontes na ordem em que aparecem (`🎙️ Trechos de: • Podcast: link`).
5. **Restrições Éticas e Anti-Strike no Prompt (`analyze.SYSTEM`)**:
   - Proibido atribuir falas não ditas, acusar pessoas de crimes/golpes/mentiras, diagnosticar doenças/transtornos, prometer ganho financeiro garantido, associar apresentadores a cripto/investimentos duvidosos, incentivar automedicação ou parecer o canal oficial do podcast.

---

## 6. Psicologia Comportamental e Status de Implementação dos Estudos Internos

Os três estudos comportamentais e técnicos na raiz do projeto tiveram a maior parte de suas recomendações **já incorporadas em produção** no pipeline atual:

| Estudo de Referência | Recomendação Técnica / Comportamental | Status no Código Atual |
|---|---|---|
| [**`estudo-thumbnails-titulos-cta.md`**](file:///home/mateus/Documents/autoclips/autoClips/estudo-thumbnails-titulos-cta.md) | **Tríade Complementar (Miniatura + Título + Gancho)** + 3 ângulos de título e gancho | **Em produção** (`analyze.py`: `titulos_alternativos`, `ganchos_alternativos`, `miniatura_texto`) |
| [**`estudo-thumbnails-titulos-cta.md`**](file:///home/mateus/Documents/autoclips/autoClips/estudo-thumbnails-titulos-cta.md) | **Gaze Cueing (Espelhar pessoa)** + acabamento de contraste/nitidez + *drop shadow* na miniatura | **Em produção** ([`miniatura.espelhar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L169-L174), [`_acabamento`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L149-L156), [`_sombra`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L159-L166) e botão **Espelhar pessoa** na revisão) |
| [**`estudo-thumbnails-titulos-cta.md`**](file:///home/mateus/Documents/autoclips/autoClips/estudo-thumbnails-titulos-cta.md) | **Selo nos Shorts para manter *Seamless Loop*** + **Comentário Fixado Numerado (`1️⃣`/`2️⃣`)** | **Em produção** (`edicao.vinheta.curto: selo` $\rightarrow$ [`edit.imagem_selo`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L717-L732) e `comentario_opcoes` em `analyze.py` / `publish.py`) |
| [**`tecnicas-edicao.md`**](file:///home/mateus/Documents/autoclips/autoClips/tecnicas-edicao.md) | **Layout *Split-Screen* 50/50** para 2 pessoas + detecção de corte de cena | **Em produção** ([`edit.plano_dividido`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L321-L340), [`trilhas_dupla`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L351-L376) e cortes de cena em `track_faces`) |
| [**`tecnicas-edicao.md`**](file:///home/mateus/Documents/autoclips/autoClips/tecnicas-edicao.md) | **Cores Semânticas na Legenda + Emoji + *Fake Multi-Cam* (Zoom nos cortes e palavras-chave)** | **Em produção** (`cor_palavra_chave: "#3DDC84"`, `_emoji_img`, [`edit.zoom_em`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L972-L986) no Python e FFmpeg) |
| [**`relatorio-boas-praticas-ia-youtube.md`**](file:///home/mateus/Documents/autoclips/autoClips/relatorio-boas-praticas-ia-youtube.md) | **Agendamento Anti-Canibalização** (espaçar cortes do mesmo episódio/podcast) e **Feedback Loop de Métricas** | **Em produção** ([`vagas.proxima_vaga`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vagas.py#L54-L74), [`vagas.reorganizar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vagas.py#L77-L103), [`metricas.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/metricas.py) e [`aprendizado.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/aprendizado.py)) |
| Estudos futuros / backlog | Marcadores acústicos `[🔥 ênfase vocal]` na transcrição, *Cold Open* de 15 s nos vídeos longos e bot YouTube Studio para *Related Video* | Documentados nos estudos como evoluções opcionais |
