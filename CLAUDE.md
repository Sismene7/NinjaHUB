# AutoClips

Sistema de cortes de podcast (YouTube Shorts, TikTok e vídeos longos no YouTube). O usuário opera
pelo chat em português; responda em português simples.

## Como operar pelo chat

Rode sempre a partir desta pasta com `uv run autoclips ...`. Rodadas demoram (download,
transcrição, edição: ~30–40 min por episódio de 2 h num Mac de 8 GB; ~7 min de máquina no PC Linux).
Rode em segundo plano gravando em `data/rodada.log` e avise quando terminar.

| Pedido do usuário | Comando |
|---|---|
| "roda", "busca episódios e corta" | `uv run autoclips rodar` (procura e corta os melhores; se a tela ou o agendamento já estiver rodando, ele avisa e sai). Pela tela, o normal é a aba **Cortar**: buscar, marcar os episódios e cortar |
| "só procura podcasts/episódios" | `uv run autoclips descobrir` |
| "corta este episódio <url>" | `uv run autoclips processar <url> --nicho <nicho>` (só se o podcast libera cortes; pergunte se não souber). Respeita a carência: episódio com menos de 48 h fica "aguardando" e é cortado depois. Com rodada em andamento, entra na frente da fila dela |
| "abre a tela de revisão" | `uv run autoclips iniciar` (em segundo plano) → http://localhost:8765 |
| "como está a rodada?", "previsão", "o que tem para revisar?" | `uv run autoclips status` |
| "pausa a rodada" / "continua" | `uv run autoclips pausar` / `uv run autoclips continuar` (vale no próximo ponto seguro) |
| "para depois deste episódio" | `uv run autoclips parar` (termina o episódio atual e para). Para "depois do episódio X", espere o `status` mostrar o X sendo cortado e então rode `parar`. Para parar já, guardando onde parou: botão "Parar agora" na aba Cortar (o episódio fica `pausado`) |
| "faz um compilado de <pessoa>" | **Cortar → Compilado** (http://localhost:8765/cortar/compilado): busca a pessoa nos podcasts liberados do nicho, você marca os episódios; código em `compilado.py` e `miniatura.py` |
| "limpa o disco" | `uv run autoclips limpar` |
| "está tudo configurado?" | `uv run autoclips verificar` |
| "como estão as views?", "atualiza o painel" | `uv run autoclips coletar` (também roda a cada 6 h com a tela aberta; o painel fica na aba Resultados) |
| "confere as regras dos podcasts" | `uv run autoclips vigiar` (relê a descrição dos acompanhados; também a cada 3 dias) |
| "testa o envio ao YouTube" | `uv run autoclips teste-youtube <corte>` (sobe como não listado; apague depois no Studio) |
| "mede esta máquina", "benchmark" | `uv run autoclips benchmark --repeticoes 3` em segundo plano (baixa e transcreve o episódio de teste 3 vezes: demora) e depois `uv run autoclips benchmark-relatorio` |
| conferir o código | `uv run pytest` (testes sem internet, sem Mac e sem placa) |
| "faz um vídeo dark sobre X" | pela tela: aba **Dark → Novo vídeo** (roteiro → revisão → produção). Pelo terminal: `uv run autoclips dark "X" --minutos 5` em segundo plano (~5 min); `--roteiro <pasta>/roteiro.json` refaz; `--fontes arquivo.txt` |

A IA usa o Claude Code sem interface (`claude -p`) quando não há `ANTHROPIC_API_KEY` no `.env`
(`motor_ia` em `config.yaml`).

## Estado atual (docs conferidas com o código em 16/11/2026)

- Roda em duas máquinas: Mac (mlx-whisper, VideoToolbox, render em Python) e PC Linux com NVIDIA
  (Zorin OS, RTX 5060: faster-whisper em CUDA, NVENC, render em ffmpeg). Valores por sistema em
  `config.yaml` com `{mac: ..., linux: ...}` (`config.por_sistema`). Benchmark em `benchmark/relatorio.md`
  (`uv run autoclips benchmark` / `benchmark-relatorio`); ainda falta rodar no Mac.
- 05/11: o trabalho do PC (branch `linux-nvidia`, PR #1) e o da tela nova (branch
  `claude/charming-sagan-eno9mn`) foram juntados na `main`. Depois de atualizar: `uv sync` (no PC, as
  bibliotecas da NVIDIA continuam vindo no `uv sync`). Testado com os testes automáticos, vídeos de teste
  e dados de exemplo; ainda não numa rodada real depois da junção.
- 05/11 (depois da junção): tela refeita, com visual novo nas cores do canal (preto e amarelo; tema claro,
  escuro ou automático) e 5 abas: **Revisar**, **Cortar** (episódios novos + rodada, compilado, todos os
  episódios), **Postar** (para postar, agendados, publicados), **Resultados** e **Ajustes** (podcasts,
  nichos e horários, sistema, log). No celular as abas ficam embaixo. Os endereços antigos (`/rodada`,
  `/agenda`, `/podcasts`...) redirecionam. Cartão de revisão enxuto: gancho, título e legenda à vista; o
  resto em "Descrição, hashtags e comentário fixado"; **Rejeitar** abre os motivos (um clique rejeita com
  o motivo); **⋯** tem postar agora, refazer o vídeo e já postei. Alertas só no Revisar. Na `main` desde 06/11,
  junto com a correção do zoom dos longos e o botão de abrir a pasta do vídeo em Postar.
- Canal: **Papo de Dono** (@papodedonocortes, conta canalpapodedono@gmail.com). Senha só em
  `secrets/contas.txt` (fora do git): nunca copie para arquivos versionados. Identidade visual em `marca/`
  (`marca/gerar.py`); os cortes levam a marca d'água (`edicao.logo`) e terminam com a vinheta do canal
  (`edicao.vinheta`).
- Estratégia: canal próprio por nicho (o usuário descartou campanhas pagas tipo Whop/Clipay).
- Nicho ativo: `negocios`, com PrimoCast, Os Sócios, Irmãos Dias e G4 Podcasts marcados como
  `liberado` (o usuário confirmou). Os nichos `historias` e `mercadofinanceiro` existem mas não têm podcasts acompanhados.
- Postagem: o usuário posta **à mão** (contas não conectadas à API). Quando ele disser que postou um
  corte, marque-o `publicado` (`agendado_para` e `publicado_em` = agora, `resultado` =
  `{plataforma: {"ok": true, "manual": "postado à mão", "postado": true}}`). Peça o texto com
  `publish.montar_textos(corte, cfg)`. Publicados até agora: cortes 19, 20, 21 e 22 (G4 Tools Live com Pedro
  Albite), 30 e 33 (Lula 4). Na revisão: 31, 32 e 34–39 (Lula 4, China e Terceira Guerra Mundial). Os demais
  foram rejeitados. Rejeitar na revisão apaga o vídeo, a capa e as sobras do disco
  (`pipeline.apagar_arquivos_corte`; o registro fica no banco para a IA não repetir o corte). "Já postei
  à mão" (menu ⋯ do cartão) marca publicado e apaga; em **Postar → Publicados** dá para apagar o vídeo de um publicado
  ou de todos (`/apagar-video/<id>`, `/apagar-publicados`). Apagar também limpa as cópias em `data/exportar`. Corte que ainda está em "Para postar" (`publish.falta_postar`) não é apagado por esses botões; se o
  vídeo sumir antes de postar, "Refazer o vídeo" em Para postar (`publish.refazer_para_postar`) manda de volta para a fila de refazer.
- O YouTube está em `modo: api` com `agendar_no_youtube: true`: se a conta for conectada, o vídeo sobe logo
  depois de aprovar e o próprio YouTube publica no horário. Sem conta conectada, um corte aprovado com
  YouTube marcado vai para "falhou". Conectar a conta ou usar `modo: manual`.
  Em **Postar → Agendados** (e nos que falharam) o botão **Postar à mão** (`/agenda/<id>/manual`,
  `publish.postar_a_mao`) tira o corte da agenda e manda as plataformas que faltam para "Para você postar".
- Rodada: a aba **Cortar** busca, confirma quais episódios entram e permite pausar, continuar e parar
  (`pipeline.CONTROLE`). O estado (fases, progresso, pedidos de pausa e parada) fica no banco (`estado`),
  então a tela controla uma rodada começada pelo terminal e vice-versa. Um episódio parado fica `pausado` e
  retoma de onde parou. `agenda.cortar_sozinho: false`: a rodada agendada só busca; o corte começa pela tela
  (episódios pedidos por link são cortados de qualquer jeito).
- Refazer com andamento (06/11): o cartão de um corte sendo refeito mostra a etapa (baixando, procurando
  os rostos, editando, finalizando), a porcentagem, uma barra e o tempo; na fila, a posição. `pipeline.aviso_refazer`
  grava em `estado` (`refazendo`), `pipeline.andamento_refazer` lê; `edit.acompanhar(fn)` liga o aviso de progresso
  do `render` (render em Python conta quadros, ffmpeg usa `-progress`).
- Textos padronizados: descrição do YouTube, legenda do TikTok e comentário fixado saem dos modelos em
  `publicacao.modelos` (`config.yaml`), preenchidos por `publish.montar_textos` (`_preencher` tira linha de
  campo vazio). A IA escreve `comentario_pergunta` + `comentario_opcoes` (coluna `cortes.comentario`).
  A revisão tem os campos do comentário; a aba "Prévia do que vai ao ar" do cartão mostra os textos prontos
  com botões de copiar.
- Nota dos episódios (`discover._nota_episodio`): views em relação ao canal na mesma idade (curva de 7 dias,
  1× a média = 5) e bônus por comentários/view (`episodios.comentarios`). `yt.channel_videos` pega as views
  numa listagem em inglês ("10 mil" em português o yt-dlp lia 10); canal que esconde views (G4) usa as views
  dos episódios já registrados. A fila ordena por `discover.prioridade` (a nota cai até a metade entre 3 dias e
  a idade máxima) e `discover.expirar_antigos` tira os `novo` que passaram de 21 dias. PrimoCast, Os Sócios e
  Irmãos Dias lançam o episódio completo como live: `descobrir_episodios` lê também a aba `/streams`.
- Seleção dos cortes (`analyze`): a IA dá 4 notas (gancho, autonomia, valor, fechamento) e a nota final é
  ponderada no Python (`PESOS`); gancho ou autonomia abaixo de 6 descarta. A IA também escreve 3 títulos
  alternativos (um por ângulo) e 2 ganchos alternativos (botões na revisão), as palavras-chave da legenda com
  emoji (`destaques`) e, nos longos, as 3 linhas da miniatura. `_snap` pula muletas de abertura. Antes de cada
  análise, a IA recebe o resumo das decisões do canal (`aprendizado.resumo`).
- Edição: tela dividida com duas pessoas (sempre no render em Python), legenda com palavra-chave verde e
  emoji, zoom nas palavras-chave e nas emendas das pausas (nos dois renders), pausa máxima por formato
  (0,35 s no curto, 0,6 s no longo e no compilado), voz tratada (`edicao.limpar_voz`), logo e vinheta, e
  cartela "SEGREDO 02" entre capítulos do compilado. Se o render pelo ffmpeg falhar, o corte é refeito no
  render em Python.
  Zoom pelo ffmpeg: amplia o quadro (`scale@zoom`) e recorta sempre W×H (`edit._escala_zoom`); mudar o
  tamanho do `crop` no meio do vídeo travava o ffmpeg 6 e a imagem pulava. Nas emendas, a troca de zoom é
  espaçada (`espacar_pulos`: 1,5 s no curto, 6 s e só 4% no longo) e, no longo, a aproximação da
  palavra-chave é mais lenta (0,5 s para entrar, 0,6 s para sair). Ideias analisadas em `tecnicas-edicao.md`.
  Longos, fase 1 do `plano-melhorias-cortes.md` (13/11): legenda de documentário no 16:9 (frase de até 7 palavras,
  fonte menor, sem piscar; `edicao.legenda_horizontal`, `Captions.doc`); cartela "PARTE 02" + frase-ponte da IA
  (`partes[].ponte`) antes da 2ª parte em diante (`formatos.longo.cartela_s`); tarja "NOME / no Podcast" por 4 s
  (`edicao.tarja`, `edit.imagem_tarja`, `pipeline._tarja_da_parte`): no longo, na 1ª frase da pessoa segundo a
  IA (`cortes.quem_fala` + `quem_fala_s`; sem certeza = sem tarja); no compilado, no começo de cada capítulo.
  A revisão tem o campo "Quem fala" nos longos e compilados.
  Curtos, itens simples da fase 3 (13/11): a palavra dita fica 12% maior na legenda (`edicao.palavra_ativa_escala`;
  folga em cima entra em `Captions.faixa`, o texto não muda de lugar) e um "whoosh" quando o gancho entra
  (`edicao.efeito_gancho` = volume; `edit.efeito_no_gancho` remixa só o áudio depois do render; som de
  `data/sons/efeitos/whoosh/` ou o sintetizado de `dark/som.py`).
  Cartões de número nos curtos (13/11, item 3.3; `edicao.cartoes`): a IA sugere até 2 (`cartoes: [{texto, tempo}]`)
  e `cartoes.conferir` só aceita se todo número do texto foi dito na fala perto do instante (lê algarismo e
  extenso; na dúvida, sem cartão). Guardados em `cortes.cartoes` (`[{texto, o}]`); caixa amarela no lugar do
  gancho por 2,5 s (`edit.imagem_cartao`, `edit.janelas_cartoes`: não briga com gancho nem selo). A revisão
  mostra os cartões para corrigir ou apagar. Tarja e cartões usam a mesma lista de sobreposições do render.
- Miniaturas dos longos e compilados: a 1ª opção é a do estilo do canal (pessoa recortada com rembg + 3 linhas
  da IA, `miniatura.gerar`; dá para mudar o texto e "Espelhar pessoa" na revisão); as outras são quadros do
  vídeo com o gancho (`edit.miniaturas`). A escolhida vai para o YouTube (canal verificado).
- Formato `compilado` (estilo do canal Ímpeto): 18–28 min de falas de UMA pessoa juntadas de vários episódios
  liberados, capítulos "Segredo 1: …". Estilo por nicho em `nichos.<nicho>.compilado`; limites em
  `formatos.compilado` (máx. 10 min por fonte). `miniatura.capitulos_sem_pessoa` avisa na revisão quando o
  rosto da pessoa não aparece num capítulo. Primeiro teste: corte 24 (Flávio Augusto), ainda em revisão.
- Garimpo (04/11, pasta `garimpo/`, módulo independente de produtos validados): `publish.produto_citado`
  pergunta `garimpo sugerir --nicho <nichos.X.garimpo_nicho>` com a fala do corte e guarda em
  `cortes.produto` (`"{}"` = checado, nenhum). Campo `{produto}` nos modelos de descrição e comentário
  (texto em `garimpo.texto`). Detalhes em `garimpo/README.md`.
  DLC (09/11): com a pasta `garimpo/` presente, aparece a aba **Produtos** (`app.menu_atual`, rota
  `/produtos/...`, `dlc_garimpo.py`). O AutoClips liga `garimpo tela` na porta 8766 se precisar e repassa as
  páginas em modo embutido (cabeçalhos `X-Garimpo-Embed`/`X-Garimpo-Prefixo`; o Garimpo usa as cores do
  AutoClips e classes `g-*`). O cartão de revisão mostra "Produto citado" quando `cortes.produto` tem um.
  Desligar: `garimpo.ativo: false` no `config.yaml`. Testes em `tests/test_dlc_garimpo.py`.
- Também na tela: aba Resultados (views, metas de monetização, sugestão de horários), agenda que espalha
  episódios e podcasts, vigia (pausa o podcast se a regra mudar ou um vídeo for derrubado), Ajustes → Nichos
  (edita o `config.yaml` com backup). Para o painel mostrar retenção, rodar `login-youtube` de novo.
- Canal dark **Ruptura** (@OCanalARuptura, conta ocanalruptura@gmail.com; senha só em `secrets/contas.txt`, 12/11): colapsos de empresas e projetos, 1 vídeo/semana. Regras em
  `biblia-ruptura.md`; identidade em `marca/ruptura/` (`gerar.py`, fontes OFL); bloco `dark.canais.ruptura`.
  Kit do canal no YouTube em `marca/ruptura/canal-kit.md`. Skills de canal dark (Higgsfield: roteiro, produção,
  embalagem) guardadas em `skills-dark/` com a análise do que vale para o Ruptura (`skills-dark/README.md`).
- Canal dark (11/11, aba **Dark**; plano em `plano-canal-dark.md`, estudo em `estudo-video-fable-edicao.md`): tudo
  local e sem assinatura. Canais em `dark.canais` do `config.yaml` (a aba aparece se houver um). Tabela
  `videos_dark`, status `roteiro` → `revisar_roteiro` → `produzir` → `produzindo` → `revisar` → `aprovado` →
  `publicado` (+ `rejeitado`, `erro`). Fila em `dark/fila.py`, rodada pela thread `produtor_dark` da tela
  (`app_dark.py`, rotas `/dark/...`); andamento em `estado` (`dark_andamento`), parar com `dark_parar`.
  Sub-abas: Novo vídeo (tema + pesquisa), Roteiros (editor cena a cena com prévia, "Ouvir", "Reescrever" pela IA,
  fatos `checar` com caixa "conferido" — Produzir só libera com todos conferidos ou "mesmo assim"), Produção
  (barra), Revisar (player, folha, miniatura, conferência da voz por cena; aprovado mostra textos e "Já postei").
  `dark/montar.py` guarda voz e vídeo POR CENA (`voz/<código>.wav`, `cenas/<código>.mp4`): refazer só refaz o que
  mudou. Voz: Chatterbox (MIT) em `data/modelos/chatterbox/.venv` via `chatterbox_worker.py`, referência padrão
  `data/modelos/vozes-ref/jeff.wav` (brasileiro real, CC0, OHF-Voice/voice-datasets; sem ela sai sotaque de
  inglês); Kokoro no Mac. Trava `gpu` (`estado.esperar_trava`) divide a placa entre Chatterbox e o Whisper das
  rodadas. Imagens (12/11, `dark/imagens.py`): Wikimedia Commons (+ Pexels com `PEXELS_API_KEY`), só licença
  livre, tratadas no padrão do canal e guardadas em `<pasta>/imagens/`; cenas `foto` e `manchete` e abertura com foto;
  a IA escreve `busca_imagem` (inglês); `imagens.resolver` só aceita foto com palavra da busca no título; créditos
  entram na descrição. Editor: "Outras fotos" e "Enviar foto". Fotos nunca são cortadas: formato perto de 16:9
  cobre a tela; em pé/quadrada/4:3/panorâmica aparece inteira sobre fundo desfocado, texto ao lado (`cenas._enquadrar`).
  Som (12/11, `data/sons/`, fora do git; licenças em `data/sons/LICENCAS.md`): trilhas Kevin MacLeod CC BY 4.0, 3 por
  clima (auge, investigacao, tensao, queda, resolucao; `som.climas_por_capitulo`), niveladas por RMS, crédito em
  `creditos.json` → descrição; efeitos reais CC0/domínio público (rachadura, impacto, papel, maquina, tique; origem em
  `origem.json`), com fallback sintetizado. Amostra para ouvir: `data/sons/amostra-biblioteca.mp3`. Linha de comando continua: `autoclips dark "tema"`. Falta (fases 4–8 do plano): Postar/Resultados
  integrados, pauta de outliers, Ajustes → Vozes, som nos cortes.
- Acesso remoto ao PC pelo Mac: Tailscale + SSH (túnel para a porta 8765) ou RustDesk para a área de trabalho.

## Regras de conformidade já implementadas

- Carência de 48 h após a publicação do episódio (`limites.carencia_horas`), também para
  `processar` e "Cortar episódio por link".
- Vídeo longo de 8 a 12 min (`formatos.longo`); o mínimo de 8:00 (anúncio no meio do vídeo) vale
  depois de tirar as pausas (`analyze._duracao_sem_pausas`). O máximo vale também no ajuste de trecho pela tela.
- Crédito e link do episódio no topo da descrição do YouTube (`publish.montar_textos`).
- Regras de título no prompt (`analyze.SYSTEM`): sem acusar, diagnosticar, prometer ganho
  ou parecer canal oficial; nada de automedicação.
- Remoção de pausas (`edit.pausas`, feita no próprio render; `edicao.remover_pausas`): ajuda a evitar
  "conteúdo reutilizado" na monetização. Capítulos usam `analise.duracoes_partes`.
- Canais cujo nome indica cortes (`discover._canal_de_cortes`) não são sugeridos como fonte.
- Prova da liberação de cada podcast fica em Ajustes → Podcasts (`podcasts.prova`).
- Vigia (`vigia.py`): podcast que passa a proibir cortes, ou que tem vídeo derrubado por direitos,
  vai para `pausado` e os cortes agendados dele voltam para revisão, com aviso no topo da tela.

## Como o código funciona

- `pipeline.py`: `buscar` (procura episódios), `processar_lista` (corta os escolhidos; pedidos por link
  entram na frente), `rodar` (agendamento e terminal), `Controle` (fases, pausar, continuar, parar; estado no
  banco). Retomada sem repetir cortes (resposta da IA guardada em `data/episodios/<id>/analise_<formato>.json`
  e `cortes.chave`), fila de refazer. O episódio inteiro é baixado uma vez, junto com a transcrição, e serve a
  todos os cortes; `edicao.renders_simultaneos` cortes editam ao mesmo tempo.
- `discover.py` (podcasts, episódios, nota, fila), `analyze.py` (IA), `edit.py` (edição: render em Python ou
  pelo ffmpeg, `edicao.render`), `miniatura.py` (miniatura do estilo do canal), `compilado.py`,
  `publish.py` (textos e envio).
- `app.py` + `templates/` + `static/`: a tela (Flask + htmx salvo em `static/htmx.min.js`). As abas e
  sub-abas ficam em `MENU` e `SUBABAS`; `ANTIGOS` redireciona os endereços antigos. Ícones em `icones.py`
  (`{{ icone('cortar') }}`), fonte Inter em `static/fontes/` (licença OFL), visual em `static/app.css`.
- `estado.py`: travas em arquivo (`data/rodada.lock`, `data/publicacao.lock`, `data/busca.lock`) para só uma
  rodada, uma publicação e uma busca por vez entre tela e terminal; `gpu.lock` divide a placa entre a voz do
  canal dark e o Whisper; estado da rodada e pedidos.
- `agendamento.py` (horários, recupera horário perdido), `limpeza.py`, `checagens.py`, `ui.py`.
- `sistema.py`: diferenças Mac × Linux (fontes, codificador de vídeo, placa, notificação, versão do ffmpeg).
- `cartoes.py` (confere os cartões de número dos curtos), `dlc_garimpo.py` (aba Produtos), `app_dark.py` +
  `dark/` (canal dark: `roteiro`, `voz`, `imagens`, `cenas`, `som`, `montar`, `fila`).
- `metricas.py` (coleta das views e painel), `vigia.py` (regras e derrubadas), `alertas.py` (avisos no
  topo da tela), `aprendizado.py` (resumo das decisões que vai no pedido à IA), `vagas.py` (agenda
  inteligente), `config_yaml.py` (edita o `config.yaml` pela tela, com cópia em `data/config-backups/`),
  `benchmark.py` (resultados em `benchmark/resultados/`).
- Status dos cortes: `cortando` → `revisar` → (`refazer`) → `aprovado` → `publicando` → `publicado`
  ou `falhou`; também `rejeitado` e `erro` (edição falhou). Formatos: `curto`, `longo` e `compilado`.
- Status dos episódios: `aguardando` (carência) → `novo` → `processando` → `pronto`, `erro`, `ignorado` ou
  `pausado` (parou no meio; retoma de onde estava). `fonte` = episódio usado só num compilado.
  `prioridade = 1` = pedido pelo usuário (vai na frente e não conta no limite da rodada).
- Status dos podcasts: `sugerido`, `acompanhando`, `ignorado` e `pausado` (a vigia tirou das rodadas:
  regra mudou ou vídeo derrubado; motivo em `pausa_motivo`).
- Podcasts do `config.yaml` só são reaplicados quando a permissão escrita lá muda; mudanças feitas na
  tela continuam valendo até lá.

## Regras

- Nunca aprove nem publique um corte pelo chat sem o usuário pedir explicitamente aquele corte.
  A aprovação normal é na tela de revisão.
- Nunca marque um podcast como liberado sem o usuário confirmar. O mesmo vale para tirar um podcast de
  `pausado`: só depois de o usuário conferir a regra nova.
- Um corte em `falhou` por envio interrompido pode já ter subido: confira antes de tentar de novo.
- Configuração em `config.yaml`; código em `src/autoclips/`; guia completo em `LEIAME.md`.
