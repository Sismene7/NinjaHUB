# Plano: canal dark dentro do AutoClips

Pedido em 11/11/2026: levar o protótipo (`src/autoclips/dark/`, comando `autoclips dark`) para dentro do
AutoClips, com banco, fila, tela, revisão e postagem — do mesmo jeito que os cortes funcionam hoje.
Base técnica e ideias: `estudo-video-fable-edicao.md`. Regra que não muda: **tudo local e sem assinatura**
(Claude Code que já usamos, Chatterbox, Pillow, ffmpeg).

**Status (11/11/2026):** fases 1 (base), 2 (aba Dark) e 4 (refazer só uma cena) implementadas e testadas
(testes automáticos + um vídeo pedido, revisado e produzido pela tela). Diferença do plano: os canais ficam
em `dark.canais` no `config.yaml` (não em `nichos`), para a busca de podcasts não tratar o canal dark como nicho
de cortes. Falta: fases 3 (Postar/Resultados integrados: hoje o aprovado mostra os textos e "Já postei"),
5 (pauta), 6 (vozes), 7 (som nos cortes) e 8 (docs).

## Visão geral

```
Ideias ──► Roteiro ──► (você revisa o roteiro) ──► Produção ──► Revisar vídeo ──► Postar ──► Resultados
 pauta      IA          editar cenas, conferir      voz, cenas     aprovar, refazer    mesma aba    mesmo painel
 outliers               fatos, aprovar              som, mix       só uma cena          Postar
```

Diferença principal para os cortes: aqui existe uma **revisão do roteiro antes de produzir**. Corrigir um fato
no texto custa um clique; corrigir depois do vídeo pronto custa refazer voz e cenas.

## Decisões de arquitetura

| Decisão | Escolha | Por quê |
|---|---|---|
| Onde guardar | tabela nova `videos_dark` (não reaproveitar `cortes`) | `cortes` exige episódio, podcast, carência, crédito do podcast; nada disso existe aqui |
| Canal | um **nicho** com `tipo: dark` no `config.yaml` (nome, @, cores, voz, conta do YouTube) | aproveita a conta por nicho, horários, metas e o painel que já existem |
| Fila | um trabalhador em segundo plano igual ao "refazer" (`_acordar_dark`) | mesmo padrão já testado; sobrevive à tela fechada se rodado pelo agendador |
| Placa de vídeo | trava `data/gpu.lock` em `estado.trava` usada pelo Whisper, pelo render NVENC e pelo Chatterbox | o Chatterbox usa ~5 GB dos 8 GB; não pode rodar junto com a transcrição de uma rodada |
| Refazer uma cena | guardar **por cena** a voz (`voz/NNN.wav`) e o vídeo (`cenas/NNN.mp4`), com um código do conteúdo | mudar a fala de uma cena refaz só ela (~10 s) e junta de novo, em vez de 5 min |
| Mac | voz `kokoro` (sem NVIDIA) e aviso na tela de que a voz é inferior | o Chatterbox precisa de CUDA para ficar rápido |

## Fases

### Fase 1 — Base (banco, config, fila) · ~1 dia
- `db.py`: tabela `videos_dark`:
  `id, nicho, tema, status, roteiro (JSON), fontes (texto), voz, minutos, pasta, duracao, titulo, descricao,
  titulos_alt, miniatura, conferencia, erro, criado_em, produzido_em, aprovado_em, agendado_para,
  publicado_em, resultado, youtube_id`.
- Status: `roteiro` (IA escrevendo) → `revisar_roteiro` → `produzindo` → `revisar` → `aprovado` →
  `publicando` → `publicado`; também `refazer_cenas`, `rejeitado`, `erro`.
- `config.yaml`: em `nichos.<nicho>`, `tipo: dark` e um bloco `dark:` com `canal`, `cores` (fundo,
  destaque, alerta), `voz` (`jeff` / caminho de um .wav), `motor_voz`, `minutos`, `estilo` (lista de
  modelos de cena permitidos). `cenas.Estilo` passa a ser lido daí.
- `dark/fila.py`: `escrever_roteiro(id)`, `produzir(id)`, `refazer_cenas(id, cenas)`; o trabalhador pega o
  próximo pedido, grava andamento em `estado` (`dark_andamento`: fase, cena atual, %).
- `montar.py` vira etapas separadas e com cache por cena (base da Fase 4).
- Trava da placa (`gpu.lock`) ligada no Whisper, no render NVENC e no Chatterbox.
- Testes: banco, transições de status, cache por cena (sem placa: motor de voz falso nos testes).

### Fase 2 — Tela: aba **Dark** · ~1,5 dia
Nova aba no `MENU` (só aparece se algum nicho tiver `tipo: dark`), com sub-abas em `SUBABAS`:

| Sub-aba | O que tem |
|---|---|
| **Novo vídeo** | campo do tema, minutos, nicho/canal, voz, caixa "pesquisa / fontes" (colar texto ou subir .txt/.pdf), botão "Escrever roteiro" |
| **Roteiros** | vídeos em `revisar_roteiro`: editor do roteiro (abaixo) |
| **Produção** | o que está na fila e produzindo, com barra de progresso (mesmo visual da Rodada: fase, cena 12/30, tempo) e botão parar |
| **Revisar** | vídeos prontos: player, miniatura, títulos, conferência, Aprovar / Refazer cenas / Rejeitar |

O contador da aba soma `revisar_roteiro` + `revisar`. No celular, a aba entra na barra de baixo como as outras.

**Editor do roteiro** (a peça mais importante da tela):
- No topo: contrato da premissa, título, 3 títulos alternativos, texto da miniatura (editáveis).
- Uma linha por cena, agrupadas por capítulo: fala (texto grande), modelo de cena (lista), campos da tela
  conforme o modelo (título, destaque, valor, itens, pontos…), e uma **prévia do quadro** gerada na hora
  (`/dark/<id>/previa/<cena>.jpg` desenha o quadro final da cena em ~30 ms).
- Fatos marcados em `checar` aparecem em amarelo com uma caixa "conferido"; o botão **Produzir** só libera
  com todos conferidos (ou com "produzir mesmo assim", que fica registrado).
- Por cena: "Reescrever com a IA" (com um pedido curto: "mais curto", "explique melhor"), "Ouvir" (gera a voz
  só desta cena), apagar, mover para cima/baixo, adicionar cena.
- Salvamento automático (htmx), como os campos de texto da revisão dos cortes.

**Revisar vídeo**: player; folha de quadros clicável (clicar numa miniatura pula o player para a cena);
conferência da voz com as palavras suspeitas como links para o instante; marcar cenas e "Refazer só estas"
(volta ao editor com elas destacadas e, ao salvar, refaz só elas).

### Fase 3 — Postar e Resultados · ~1 dia
- **Postar → Para postar** passa a listar também os vídeos dark aprovados (um adaptador em `publish.py`
  que monta os textos a partir de `videos_dark`: título, descrição, capítulos com tempo real, tags,
  aviso de voz sintética).
- Envio pela API do YouTube com a conta do nicho dark (`login-youtube <conta>` já existe), marcando
  "conteúdo alterado ou sintético" e subindo a miniatura; sem conta conectada, vai para "Para você postar"
  com os botões de copiar e o "Já postei".
- Upload das **3 miniaturas** para o teste A/B do YouTube ("Testar e comparar") quando a API permitir;
  senão, a tela mostra as 3 para você subir no Studio.
- **Resultados**: `metricas.py` coleta views/retenção dos vídeos dark como dos cortes, com um filtro
  "cortes / dark" no painel. Metas de monetização por canal (o canal dark tem as próprias).

### Fase 4 — Refazer só uma cena · ~0,5 dia
- Cada cena tem um código (`hash` da fala + voz + campos da tela + estilo). Ao produzir, só gera voz e vídeo
  das cenas cujo código mudou; as outras vêm de `voz/` e `cenas/`.
- A trilha, os efeitos e a mixagem são refeitos inteiros (rápido: ~5 s); o vídeo final é a junção das cenas
  (`ffmpeg concat`, sem recodificar).
- Resultado esperado: corrigir uma palavra mal pronunciada = ~15 s em vez de ~5 min.

### Fase 5 — Pauta: ideias com demanda comprovada · ~1 dia
- Em Ajustes → Nichos, o nicho dark tem uma lista de **canais de referência** do tema (como os podcasts
  acompanhados dos cortes).
- `discover` ganha `ideias_dark(nicho)`: lê os vídeos desses canais (`yt.channel_videos`, que já existe) e
  marca os **outliers**: views ≥ 5× a média do próprio canal, ou muito acima do número de inscritos.
- Sub-aba **Ideias** (antes de Novo vídeo): cartões com título, canal, views, "quantas vezes a média", e o
  botão "Fazer nossa versão" → a IA propõe 3 ângulos próprios (não copia o título) e cria o roteiro.
- A IA também lê os comentários mais curtidos desses vídeos para achar perguntas sem resposta.

### Fase 6 — Vozes · ~0,5 dia
- Ajustes → **Vozes**: vozes disponíveis (Jeff, Cadu, Faber, e as suas), botão "Ouvir amostra" com uma
  frase fixa, e "Adicionar minha voz": subir ou gravar pelo navegador 15–20 s → vira um `.wav` em
  `data/modelos/vozes-ref/`. Licença anotada em cada uma.
- `autoclips verificar` passa a checar o Chatterbox (ambiente instalado, placa, voz padrão presente) e
  mostra como instalar.
- Comando `autoclips instalar-voz` faz a instalação do Chatterbox e das vozes de referência (hoje manual).

### Fase 7 — Levar o som para os cortes · ~1 dia
O que o protótipo tem e os cortes não têm, como opções no nicho (desligadas por padrão até você aprovar):
- `edicao.efeitos: true` — pop no emoji, whoosh suave na emenda de pausa longa, impacto na cartela
  "SEGREDO 02" (usa `dark/som.py`).
- `edicao.trilha: true` nos longos e compilados — trilha sintetizada por capítulo, bem baixa, com ducking.
- Conferência automática antes da revisão: folha de quadros + legenda sobre o rosto + corte no meio de palavra.

### Fase 8 — Documentação e uso real · ~0,5 dia
- `LEIAME.md`, `docs/` e `CLAUDE.md` atualizados (aba Dark, comandos, status).
- Primeiro ciclo real: 3 vídeos de um tema, revisão, postagem manual, coleta de números depois de 7 dias.

## Ordem e esforço

| Ordem | Fase | Esforço | Depende de |
|---|---|---|---|
| 1 | Base | 1 dia | — |
| 2 | Tela: aba Dark | 1,5 dia | 1 |
| 3 | Refazer só uma cena | 0,5 dia | 1 |
| 4 | Postar e Resultados | 1 dia | 1, 2 |
| 5 | Vozes | 0,5 dia | 2 |
| 6 | Pauta (ideias) | 1 dia | 2 |
| 7 | Som nos cortes | 1 dia | — (independente) |
| 8 | Docs e uso real | 0,5 dia | tudo |

Total: ~7 dias de trabalho. As fases 1–3 já entregam o fluxo completo de ponta a ponta pela tela
(tema → roteiro revisado → vídeo → aprovar); 4–6 completam; 7 pode ser feita em paralelo.

## Riscos e cuidados

- **Conteúdo inautêntico**: o que protege é roteiro próprio com pesquisa e a sua revisão. A tela obriga a
  conferir os fatos marcados e mostra quantos vídeos saíram na semana (aviso se passar de um ritmo alto).
- **Fatos errados**: sem `fontes`, a IA escreve de memória. A sub-aba Novo vídeo deixa a caixa de pesquisa à vista,
  e o roteiro sem fontes recebe um selo "sem fontes".
- **Placa de vídeo**: a trava `gpu.lock` evita rodar Chatterbox e Whisper juntos; se a rodada de cortes estiver
  usando a placa, a produção dark espera (aparece "aguardando a placa" na barra).
- **Mac**: só Kokoro (sotaque). Recomendação: produzir dark só no PC.
- **Direitos**: trilha e efeitos são gerados por código; vozes de referência são CC0 ou suas; nada de imagem de
  terceiros nas cenas. Se no futuro entrar vídeo de banco (Pexels), guardar o crédito por cena.
- **Mudanças locais não commitadas** (CLAUDE.md, config.yaml, docs): a Fase 1 mexe no `config.yaml`; confirmar
  com você antes de juntar.
