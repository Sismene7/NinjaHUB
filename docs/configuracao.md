# Guia de Configuração, Estrutura de Pastas e Segurança

Todo o comportamento do **AutoClips** é centralizado no arquivo [`config.yaml`](file:///home/mateus/Documents/autoclips/autoClips/config.yaml) na raiz do projeto, carregado por [`src/autoclips/config.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config.py) e editável também pela interface web via [`src/autoclips/config_yaml.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config_yaml.py).

---

## 1. Resolução Dinâmica por Sistema e Edição Segura do YAML

### 1.1. Adaptação macOS vs. Linux ([`config.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config.py) + [`sistema.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/sistema.py))
O código detecta automaticamente se está rodando em macOS (`SISTEMA = "mac"`) ou Linux (`SISTEMA = "linux"`) e oferece:
1. **[`config.por_sistema(valor)`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config.py#L34-L38)**: Qualquer chave que receba um dicionário `{mac: ..., linux: ...}` devolve automaticamente o valor correspondente à máquina atual (`whisper_modelo`, `edicao.render`, `edicao.renders_simultaneos`).
2. **[`config.primeiro_existente(caminhos)`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config.py#L41-L44)** e **[`sistema.fonte`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/sistema.py#L66-L72)**: Percorrem as listas de fontes de legenda e de emoji (`Apple Color Emoji.ttc` no Mac, `NotoColorEmoji.ttf` no Linux) e selecionam o primeiro arquivo existente no disco.

### 1.2. Edição pela Interface Web com Backup Automático ([`config_yaml.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config_yaml.py))
Quando você cria ou edita um nicho ou altera horários em **Ajustes → Nichos e horários** (ou aplica horários sugeridos em **Resultados**):
- [`config_yaml._salvar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config_yaml.py#L37-L46) usa `ruamel.yaml` (`preserve_quotes=True`) para atualizar apenas as chaves alteradas **preservando todos os comentários do `config.yaml`**.
- Antes de gravar (de forma atômica via `.config.yaml.tmp` $\rightarrow$ `replace`), salva uma cópia datada em `data/config-backups/config-YYYYMMDD-HHMMSS.yaml` (mantendo os últimos 20 backups).

---

## 2. Referência Completa de Chaves do [`config.yaml`](file:///home/mateus/Documents/autoclips/autoClips/config.yaml)

### 2.1. Motores de IA e Transcrição
| Chave | Valor Atual | Descrição |
|---|---|---|
| `motor_ia` | `auto` | `auto` (usa `api` se houver `ANTHROPIC_API_KEY` no `.env`, senão usa `claude-code`), `claude-code` (usa o CLI `claude -p` do seu plano) ou `api`. |
| `modelo_ia` | `claude-opus-5-5` | Modelo Claude utilizado em `analyze.py` para selecionar cortes, capítulos, títulos, destaques e comentários. |
| `whisper_modelo` | `{mac: mlx-community/whisper-large-v3-turbo, linux: large-v3-turbo}` | Modelo Whisper por sistema operacional. |
| `idioma` | `pt` | Idioma forçado na transcrição do Whisper. |
| `whisper_lote` | *(opcional, padrão `0`)* | Se `> 1` no Linux, ativa `BatchedInferencePipeline(batch_size=lote)`. Mantido desativado por padrão para preservar sincronia exata das palavras. |

### 2.2. Agenda (`agenda:`)
| Chave | Valor Atual | Descrição |
|---|---|---|
| `rodar_pipeline_as` | `["06:00", "15:00"]` | Horários diários em que o agendador dispara `pipeline.rodar` (com recuperação em até 6 h caso o computador estivesse dormindo, via `agendamento.py`). |
| `cortar_sozinho` | `false` | Se `false`, nos horários agendados apenas busca episódios novos e aguarda confirmação na aba **Cortar**. Se `true`, corta automaticamente os melhores. |
| `horarios_postagem.curto` | `["11:30", "18:00", "21:00"]` | Vagas diárias de postagem para cortes `curto`. |
| `horarios_postagem.longo` | `["19:00"]` | Vagas diárias de postagem para vídeos `longo` e `compilado`. |

### 2.3. Limites e Descoberta (`limites:` e `descoberta:`)
| Chave | Valor Atual | Descrição |
|---|---|---|
| `limites.episodios_por_execucao` | `3` | Quantidade padrão de episódios pré-selecionados por rodada. |
| `limites.nota_minima` | `7` | Nota mínima ponderada da rubrica (`0–10`) para um corte ser aprovado pela IA. |
| `limites.idade_maxima_episodio_dias` | `21` | Episódios publicados há mais de 21 dias são marcados como `ignorado`. |
| `limites.duracao_minima_episodio_min` | `20` | Vídeos com menos de 20 minutos são ignorados (não são episódios completos). |
| `limites.carencia_horas` | `48` | Espera mínima após a publicação do episódio antes de cortar (episódios mais novos ficam em `aguardando`). |
| `descoberta.resultados_por_busca` | `20` | Quantidade de vídeos retornados por termo de busca no YouTube. |
| `descoberta.auto_acompanhar_liberados` | `false` | Se `false`, canais descobertos entram como `sugerido` para revisão humana em **Ajustes → Podcasts**. |

### 2.4. Formatos (`formatos:`)
```yaml
formatos:
  curto:
    orientacao: vertical
    duracao_min_s: 30
    duracao_max_s: 90
    max_por_episodio: 8
    preferir_acima_de_60s: true     # TikTok Creator Rewards exige > 1 min
  longo:
    orientacao: horizontal
    duracao_min_s: 480              # 8:00 min líquidos APÓS cortar pausas (mid-roll ads)
    duracao_max_s: 720              # 12:00 min
    pausa_maxima_s: 0.6
    max_por_episodio: 2
    permitir_compilado: true        # permite juntar 3 a 8 partes do mesmo episódio
    cartela_s: 1.5                  # cartela "PARTE 02" + frase-ponte da IA antes da 2ª parte em diante (0 = sem)
    plataformas: [youtube]
  compilado:
    orientacao: horizontal
    duracao_min_s: 1080             # 18:00 min
    duracao_max_s: 1680             # 28:00 min
    capitulos: {min: 5, max: 10}
    capitulo_s: {min: 60, max: 240}
    max_por_fonte_s: 600            # máx. 10 min de um mesmo episódio
    max_fontes: 4                   # até 4 episódios baixados/transcritos por compilado
    pausa_maxima_s: 0.6
    cartela_s: 1.5                  # cartela "SEGREDO 02" antes de cada capítulo a partir do 2º
    plataformas: [youtube]
```

### 2.5. Edição (`edicao:`)
| Chave | Valor Atual | Descrição |
|---|---|---|
| `layout` | `auto` | `auto` (`rosto` se rosto visível em `>= 60%` dos quadros, senão `desfocado`), `rosto`, `desfocado` ou `dividida`. |
| `tela_dividida` | `true` | Quando duas pessoas aparecem lado a lado no plano aberto do podcast, divide a tela vertical 50/50 (uma em cima, outra embaixo). |
| `palavras_por_legenda` | `3` | Máximo de palavras simultâneas em cada bloco de legenda. |
| `cor_destaque` | `"#FFD400"` | Cor da palavra falada na legenda e dos destaques da vinheta/cartela. |
| `cor_palavra_chave` | `"#3DDC84"` | Cor diferenciada das palavras-chave marcadas pela IA em `destaques`. |
| `emoji` | `true` | Exibe o emoji colorido acima da legenda quando o bloco contém uma palavra-chave com emoji. |
| `zoom` | `true` | Zoom leve nas palavras-chave (`1.12x` vertical / `1.08x` horizontal) e alternância `1.00x ↔ 1.07x` nos cortes de pausa. |
| `miniaturas` | `true` | Gera 3 opções de miniatura (`1280×720`) para vídeos `longo` e `compilado`. |
| `fonte` | Lista de caminhos `.ttf` | Prioriza `Arial Black` (Mac/Linux) com fallback para `DejaVuSans-Bold.ttf`. |
| `legenda_horizontal` | `{estilo: documentario, palavras: 7}` | Longos e compilados: `documentario` mostra a frase inteira (até 7 palavras), menor e sem destacar palavra por palavra (`Captions.doc`); `dinamica` usa a mesma legenda dos curtos. |
| `tarja` | `true` | Nome de quem fala + "no <Podcast>" por 4 s nos longos (na 1ª frase da pessoa, segundo a IA) e no começo de cada capítulo do compilado. |
| `palavra_ativa_escala` | `1.12` | Curtos: a palavra que está sendo dita fica 12% maior (`1` desliga). |
| `efeito_gancho` | `0.25` | Curtos: volume (0 a 1) do "whoosh" quando o gancho entra (`edit.efeito_no_gancho`; `0` desliga). |
| `cartoes` | `true` | Curtos: até 2 cartões amarelos com um número forte dito na fala. A IA sugere e [`cartoes.conferir`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/cartoes.py) só aceita se o número foi dito perto daquele instante. |
| `mostrar_gancho_segundos` | `3.5` | Duração do card de gancho inicial no vertical (`+1.5s = 5.0s` no horizontal). |
| `logo` | `marca/marca-dagua.png` | Opacidade `0.7`; posição `vertical: {largura: 120, x: 40, y: 150}` e `horizontal: {largura: 100, x: -40, y: 40}`. |
| `vinheta` | `segundos: 3` | Inclui `titulo`, `chamada: {vertical, horizontal}`, `curto: vinheta | selo` (hoje `selo`, que mantém o loop nos Shorts), `selo`, `usuario` e `credito`. |
| `bitrate_video` | `8M` | Taxa de bits alvo da codificação H.264. |
| `codificador` | `auto` | `auto`, `videotoolbox` (Mac), `nvenc` (NVIDIA) ou `libx264` (CPU). |
| `remover_pausas` | `true` | Ativa o corte dinâmico de silêncios (`edit.pausas`). |
| `pausa_maxima_s` | `0.35` | Limite padrão de pausa (sobrescrito por `formatos.<f>.pausa_maxima_s` quando presente). |
| `limpar_voz` | *(opcional, padrão `true`)* | Ativa `highpass=f=80` e `acompressor` antes do `loudnorm`. |
| `render` | `{mac: python, linux: ffmpeg}` | Backend de renderização por sistema operacional (com fallback automático para `python`). |
| `baixar_episodio_completo` | `true` | Baixa `video.mp4` inteiro uma vez por episódio e apaga ao concluir. |
| `renders_simultaneos` | `{mac: 1, linux: 1}` | Quantidade de threads de corte simultâneas por episódio. |

### 2.6. Garimpo, Publicação, Limpeza, Monetização e Nichos
- **`garimpo`**: `pasta: garimpo`, `ativo` (opcional, padrão `true`; `false` esconde a aba **Produtos**) e `texto: "📚 Citado no vídeo: {nome} → {link}"` (preenche `{produto}` quando um livro/produto aprovado no Garimpo é citado na fala do corte).
- **`publicacao.youtube`**: `modo: api | manual`, `privacidade: public | unlisted | private`, `agendar_no_youtube: true` (sobe logo ao aprovar com `publishAt`).
- **`publicacao.tiktok`**: `modo: manual | rascunho | direto`, `privacidade: PUBLIC_TO_EVERYONE`, `coletar_metricas: false | true`.
- **`publicacao.credito` e `publicacao.canal`**: Texto de crédito obrigatório e nome do canal para os templates.
- **`publicacao.modelos`**: Templates multiline para `descricao_curto`, `descricao_longo`, `legenda_tiktok` e `comentario_fixado` (variáveis `{credito}`, `{descricao}`, `{capitulos}`, `{produto}`, `{canal}`, `{hashtags}`, `{legenda}`, `{pergunta}`, `{opcoes}`).
- **`limpeza`**: `rejeitados_dias: 7` e `publicados_dias: 30` (dias até apagar o arquivo `.mp4` local de cortes rejeitados ou já publicados).
- **`monetizacao`**: Metas exibidas na aba **Resultados** para `youtube` (`inscritos: 1000`, `views_shorts_90d: 10000000`, `horas_longos_12m: 4000`) e `tiktok` (`seguidores: 10000`, `views_30d: 100000`).
- **`nichos`**: hoje `negocios` (ativo, com os podcasts liberados), `historias` e `mercadofinanceiro` (estrutura pronta, sem podcasts acompanhados).
- **`nichos.<nome>`**: Define `descricao`, `buscas`, `hashtags`, `formatos`, `contas`, `categoria_youtube` (`"27"` = Educação), `garimpo_nicho`, bloco `compilado` e lista de `podcasts` (`nome`, `canal`, `permissao`, `prova`).

- **`dark.canais.<nome>`**: um bloco por canal dark (a aba **Dark** aparece quando há pelo menos um). Campos: `nome`, `canal` (aparece no canto das cenas), `tema`, `minutos`, `motor_voz` (`chatterbox` no PC com NVIDIA, `kokoro` no Mac), `voz` (`""` = a referência padrão `data/modelos/vozes-ref/jeff.wav`, ou o caminho de um `.wav`), `cores`, `fontes` (`titulo`, `texto`, `mono`), `contas`, `categoria_youtube` e `hashtags`. Canal configurado hoje: `ruptura` (**Ruptura**, `@OCanalARuptura`).
- **`.env`** (opcional): `ANTHROPIC_API_KEY` (usa a API em vez do `claude -p`) e `PEXELS_API_KEY` (fotos do Pexels além do Wikimedia Commons no canal dark).

---

## 3. Estrutura de Diretórios e Arquivos do Projeto

```text
autoClips/
├── config.yaml                  # Configuração central do sistema
├── pyproject.toml               # Dependências Python (mlx-whisper no Mac, faster-whisper no Linux, ruamel.yaml)
├── CLAUDE.md                    # Instruções operacionais rápidas e mapa de módulos para o agente
├── LEIAME.md                    # Guia completo de uso diário
├── plano-features.md            # Registro das features 5 a 14 implementadas em 05/11/2026
├── plano-melhorias-cortes.md    # Fases de melhoria dos cortes (fase 1 dos longos e itens da fase 3 feitos em 13/11)
├── plano-canal-dark.md          # Plano do canal dark (fases 1–3 feitas; 4–8 pendentes)
├── biblia-ruptura.md            # Regras editoriais do canal dark Ruptura
├── docs/                        # Documentação técnica e estratégica detalhada
├── src/autoclips/               # Código-fonte (31 módulos + pacote dark/ com 9 arquivos, templates/ e static/)
│   ├── dark/                    # Canal dark: roteiro, voz, imagens, cenas, som, montagem e fila
│   ├── templates/               # Templates Jinja2 das 5 abas (base.html, revisar.html, cortar.html, postar.html...)
│   └── static/                  # Assets offline (app.css, inter.woff2, htmx.min.js)
├── tests/                       # Suíte de testes automatizados (pytest)
├── marca/                       # Identidade visual do canal Papo de Dono
│   ├── gerar.py                 # Script gerador das artes da marca
│   ├── avatar.png               # 800×800
│   ├── banner.png               # 2560×1440 (área segura 1546×423)
│   ├── marca-dagua.png          # 300×300 transparente (usada nos vídeos)
│   ├── miniatura-modelo.png     # 1280×720
│   └── ruptura/                 # Identidade do canal dark Ruptura (gerar.py, fontes OFL, logo, banner)
├── models/                      # Modelos ONNX locais de visão computacional (fora do git)
│   ├── face_detection_yunet_2023mar.onnx     # Detecção de rosto + 5 landmarks (YuNet)
│   └── face_recognition_sface_2021dec.onnx   # Reconhecimento de identidade facial (SFace)
├── data/                        # Dados em tempo de execução (fora do git)
│   ├── autoclips.db             # Banco SQLite com 8 tabelas (podcasts, episodios, cortes, videos_dark, metricas, canais, alertas, estado)
│   ├── *.lock                   # Travas em arquivo (rodada, publicacao, busca, gpu, dark)
│   ├── config-backups/          # Backups automáticos do config.yaml antes de edições pela tela
│   ├── autoclips.log            # Log geral do sistema
│   ├── rodada.log               # Log de rodadas executadas em segundo plano
│   ├── episodios/<video_id>/    # Cache por episódio (transcricao.json; audio/video temporários)
│   ├── cortes/                  # Vídeos e miniaturas (corte_<id>.mp4, .jpg, _miniatura*.jpg, _pessoa.png)
│   ├── exportar/                # Pacotes (.mp4 + .txt + miniatura) exportados no modo manual
│   ├── dark/<id>-<tema>/        # Vídeos do canal dark (roteiro.json, voz/ e cenas/ por cena, imagens/)
│   ├── sons/                    # Trilhas e efeitos com licença livre (LICENCAS.md, creditos.json)
│   └── modelos/                 # Voz local: chatterbox/.venv e vozes-ref/jeff.wav
├── benchmark/                   # Resultados e relatórios de comparação de hardware
│   ├── resultados/              # JSONs medidos por máquina
│   └── relatorio.md             # Relatório comparativo gerado automaticamente
└── secrets/                     # Credenciais e tokens OAuth (NUNCA versionados no git)
    ├── contas.txt               # Credenciais da conta do canal (somente local)
    ├── youtube_client_secret.json
    ├── youtube_<conta>.json
    └── tiktok_<conta>.json
```

---

## 4. Regras de Segurança e Credenciais

> [!CAUTION]
> **Isolamento Estrito de Segredos**:
> - Senhas e dados de acesso do canal (como `secrets/contas.txt`), chaves OAuth (`secrets/*.json`) e variáveis do `.env` estão protegidos no `.gitignore` e **jamais** devem ser copiados para arquivos versionados ou commits.
> - O servidor web escuta apenas localmente (`127.0.0.1`) e valida `Host` e `Origin`/`Referer` em toda requisição `POST` (`app._proteger`).
> - Nunca aprove ou publique um corte via código/banco sem solicitação explícita do usuário para aquele corte específico.
> - Nunca altere a permissão de um podcast para `liberado` sem confirmação do usuário.
