# Arquitetura e Pipeline Geral

O **AutoClips** é um sistema modular em Python 3.12 (gerenciado com `uv`) que automatiza o ciclo completo de canais de cortes e compilados de podcasts: descoberta no YouTube, verificação e vigia contínua de permissões, download otimizado, transcrição local acelerada por GPU, seleção editorial via LLM (Claude) com aprendizado contínuo, edição audiovisual dinâmica, revisão humana, agendamento inteligente e painel de resultados.

---

## 1. Mapa de Módulos do Código (`src/autoclips/` — 31 módulos + pacote `dark/`)

| Módulo | Responsabilidade Principal | Principais Funções / Classes |
|---|---|---|
| [`__init__.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/__init__.py) | CLI principal (`autoclips <comando>`), resumo de status no terminal e instalação de agendamento no macOS (`LaunchAgent`) e Linux (`systemd --user`). | [`main`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/__init__.py#L148-L285), [`_status`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/__init__.py#L29-L87), [`_verificar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/__init__.py#L13-L26), [`_instalar_agendamento`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/__init__.py#L90-L95), [`_remover_agendamento`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/__init__.py#L137-L145) |
| [`config.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config.py) | Carregamento do [`config.yaml`](file:///home/mateus/Documents/autoclips/autoClips/config.yaml) e `.env`, resolução de valores por sistema (`mac` vs `linux`), fontes e diretórios. | [`load`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config.py#L47-L85), [`por_sistema`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config.py#L34-L38), [`primeiro_existente`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config.py#L41-L44) |
| [`config_yaml.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config_yaml.py) | Edição segura do `config.yaml` pela interface web usando `ruamel.yaml` (preserva comentários e formatação) com backup automático em `data/config-backups/`. | [`salvar_nicho`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config_yaml.py#L56-L91), [`definir_horarios_postagem`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config_yaml.py#L104-L117), [`definir_horarios_rodada`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config_yaml.py#L120-L128) |
| [`sistema.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/sistema.py) | Abstração de plataforma (macOS vs. Linux): detecção de GPU NVIDIA, escolha do codificador H.264 (`videotoolbox`, `nvenc`, `libx264`), fontes de texto/emoji e notificações. | [`codificador`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/sistema.py#L120-L130), [`args_codificador`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/sistema.py#L133-L141), [`placa_nvidia`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/sistema.py#L108-L117), [`fonte`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/sistema.py#L66-L72), [`fonte_emoji`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/sistema.py#L75-L80), [`notificar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/sistema.py#L51-L65) |
| [`checagens.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/checagens.py) | Diagnóstico completo de ferramentas, placa de vídeo, modelos ONNX, motor de IA e status de conexão das contas (usado no CLI `verificar` e em `Ajustes → Sistema`). | [`instalacao`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/checagens.py#L13-L67), [`contas`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/checagens.py#L70-L83) |
| [`db.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/db.py) | Banco de dados SQLite (`data/autoclips.db` em modo WAL) com 8 tabelas, índices e migrações automáticas de colunas. | [`init`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/db.py#L165-L184), [`q`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/db.py#L198-L200), [`one`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/db.py#L203-L205), [`run`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/db.py#L208-L212), [`update`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/db.py#L225-L230), [`update_se`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/db.py#L233-L242) |
| [`estado.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/estado.py) | Travas em arquivo (`fcntl.flock` em `data/*.lock`) e estado compartilhado na tabela `estado` para sincronizar terminal, agendador e painel web. | [`trava`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/estado.py#L23-L52), [`ocupada`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/estado.py#L69-L75), [`ler_progresso`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/estado.py#L109-L113), [`pedir_parada`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/estado.py#L121-L125) |
| [`yt.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/yt.py) | Integração com `yt-dlp`: busca, listagem bilíngue de canais nas abas `/videos` e `/streams` (`pt-BR` + `en-US`), metadados e downloads em chunks de 10 MB. | [`search`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/yt.py#L34-L38), [`channel_videos`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/yt.py#L41-L63), [`video_info`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/yt.py#L66-L68), [`download_audio`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/yt.py#L83-L95), [`download_video`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/yt.py#L98-L118), [`download_section`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/yt.py#L121-L141) |
| [`rules.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/rules.py) | Detecção por regex de políticas de cortes nas descrições de canais e episódios. | [`detect`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/rules.py#L46-L53), [`effective`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/rules.py#L56-L61), [`allowed`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/rules.py#L64-L65), [`episode_blocked`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/rules.py#L68-L71) |
| [`discover.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py) | Descoberta de podcasts e episódios (`/videos` e `/streams`), cálculo de *Outlier Score*, carência (`aguardando`) e fila com decaimento de prioridade. | [`sync_config_podcasts`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L30-L51), [`descobrir_podcasts`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L115-L155), [`descobrir_episodios`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L208-L265), [`_nota_episodio`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L156-L174), [`liberar_aguardando`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L268-L290), [`fila`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L299-L308), [`prioridade`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/discover.py#L325-L334) |
| [`transcribe.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/transcribe.py) | Transcrição local com timestamps por palavra (`mlx-whisper` no Mac, `faster-whisper` CUDA/CPU no Linux). | [`transcribe`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/transcribe.py#L32-L50), [`_mlx`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/transcribe.py#L53-L63), [`_faster_whisper`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/transcribe.py#L111-L120), [`dispositivo`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/transcribe.py#L86-L98) |
| [`analyze.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py) | Curadoria de cortes e compilados via Claude (`claude -p` ou API Anthropic), rubrica de 4 notas, `destaques` (palavras-chave + emoji), comentário fixado e sugestão de nichos. | [`analisar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L314-L316), [`selecionar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L394-L419), [`analisar_compilado`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L541-L593), [`sugerir_nicho`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L378-L380), [`nota_da_rubrica`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L91-L95), [`_snap`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L256-L272), [`_pular_muletas`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/analyze.py#L237-L253) |
| [`aprendizado.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/aprendizado.py) | Aprendizado contínuo da IA: sintetiza aprovações, motivos de rejeição, cortes com mais views e títulos reescritos pelo operador para injetar no prompt. | [`resumo`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/aprendizado.py#L48-L86), [`motivos_contagem`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/aprendizado.py#L89-L96), [`MOTIVOS`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/aprendizado.py#L14-L22) |
| [`edit.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py) | Rastreamento facial (`YuNet`), tela dividida 50/50, remoção de pausas, legendas com palavras-chave verdes e emojis, zoom dinâmico, áudio e render (`python` ou `ffmpeg`). | [`render`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L1042-L1243), [`_render_ffmpeg`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L1287-L1458), [`pausas`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L1578-L1612), [`track_faces`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L200-L230), [`plano_dividido`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L321-L340), [`Captions`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L504-L620), [`zoom_em`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L972-L986), [`miniaturas`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L1525-L1577) |
| [`miniatura.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py) | Reconhecimento facial entre episódios (`SFace`), verificação de presença por capítulo, geração de miniatura estilo canal (`rembg`) e espelhamento (*Gaze Cueing*). | [`gerar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L203-L234), [`espelhar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L169-L174), [`capitulos_sem_pessoa`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L106-L119), [`_pessoa_principal`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L71-L103) |
| [`compilado.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/compilado.py) | Busca de episódios de uma personalidade nos canais liberados e orquestração de compilados multi-episódio. | [`buscar_fontes`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/compilado.py#L51-L103), [`criar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/compilado.py#L121-L190) |
| [`pipeline.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/pipeline.py) | Orquestração da rodada, controle de pausa/retomada (`CONTROLE`), ajuste fino de trecho sem IA (`definir_trecho`) e enfileiramento por link (`enfileirar_url`). | [`Controle`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/pipeline.py#L43-L256), [`rodar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/pipeline.py#L1025-L1053), [`processar_episodio`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/pipeline.py#L389-L468), [`renderizar_corte`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/pipeline.py#L582-L741), [`definir_trecho`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/pipeline.py#L811-L836), [`enfileirar_url`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/pipeline.py#L1080-L1146) |
| [`vagas.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vagas.py) | Agendamento inteligente anti-canibalização (evita mesmo episódio/podcast em sequência), redistribuição da fila e sugestão de melhores horários pelas métricas. | [`proxima_vaga`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vagas.py#L54-L74), [`reorganizar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vagas.py#L77-L103), [`sugerir_horarios`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vagas.py#L106-L129) |
| [`publish.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py) | Montagem de textos com modelos e Garimpo (`{produto}`), agendamento nativo no YouTube (`publishAt`), envio TikTok, retentativas automáticas (`5m`/`30m`) e pacotes manuais. | [`montar_textos`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py#L39-L70), [`produto_citado`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py#L109-L131), [`publicar_corte`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py#L435-L499), [`publicar_pendentes`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py#L502-L522), [`tentar_de_novo`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py#L536-L546), [`marcar_postado`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py#L608-L625) |
| [`metricas.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/metricas.py) | Coleta de views, curtidas, comentários e retenção (YouTube Data API + YouTube Analytics API + TikTok API) e cálculo do painel de resultados, metas e correlação da IA. | [`coletar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/metricas.py#L139-L162), [`painel`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/metricas.py#L200-L256), [`_metas`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/metricas.py#L263-L298) |
| [`vigia.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vigia.py) | Vigia periódica das regras nas descrições dos podcasts acompanhados e detecção de vídeos derrubados/bloqueados por direitos autorais (pausa o podcast e devolve agendados para revisão). | [`checar_regras`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vigia.py#L39-L68), [`pausar_podcast`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vigia.py#L18-L36), [`derrubado`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vigia.py#L71-L89) |
| [`alertas.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/alertas.py) | Criação, listagem e confirmação de alertas operacionais críticos na tabela `alertas` e notificação nativa do sistema. | [`criar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/alertas.py#L10-L20), [`abertos`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/alertas.py#L23-L25), [`visto`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/alertas.py#L28-L33) |
| [`agendamento.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/agendamento.py) | Cálculo de rodadas devidas (`agenda.rodar_pipeline_as`) com recuperação automática quando o computador acorda de suspensão (janela de até 6 horas). | [`rodada_devida`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/agendamento.py#L29-L37), [`proxima_rodada`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/agendamento.py#L40-L43) |
| [`limpeza.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/limpeza.py) | Limpeza diária de arquivos `.mp4` de cortes rejeitados (`>= 7d`), publicados (`>= 30d`) e órfãos, preservando transcrições e cortes pendentes. | [`limpar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/limpeza.py#L43-L85), [`uso_disco`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/limpeza.py#L88-L93) |
| [`ui.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/ui.py) | Filtros Jinja2 de formatação em português para a interface web (datas relativas, durações, números compactos e tamanhos em disco). | [`quando`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/ui.py#L20-L38), [`duracao`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/ui.py#L71-L81), [`compacto`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/ui.py#L98-L108), [`tamanho`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/ui.py#L111-L117) |
| [`icones.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/icones.py) | Conjunto de 45 ícones SVG inline servidos offline nos templates Jinja (`{{ icone('nome') }}`). | [`icone`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/icones.py#L57-L60), [`ICONES`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/icones.py#L7-L54) |
| [`app.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app.py) | Servidor web Flask (`http://localhost:8765`) organizado em 5 abas fixas (`Revisar`, `Cortar`, `Postar`, `Resultados`, `Ajustes`) mais `Dark` e `Produtos` quando ativas (`menu_atual`), proteção local CSRF/DNS e agendador em segundo plano. | [`iniciar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app.py#L1443-L1454), [`revisar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app.py#L291-L319), [`cortar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app.py#L1250-L1267), [`postar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app.py#L606-L622), [`resultados`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app.py#L971-L986), [`ajustes_podcasts`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app.py#L895-L909) |
| [`benchmark.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/benchmark.py) | Medição reprodutível de desempenho e qualidade entre máquinas (Mac vs. Linux NVIDIA) e geração automática de relatório comparativo. | [`rodar_benchmark`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/benchmark.py#L127-L260), [`gerar_relatorio`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/benchmark.py#L319-L433) |
| [`app_dark.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app_dark.py) | Rotas da aba **Dark** (`/dark/...`): novo vídeo, editor de roteiro cena a cena, produção, revisão e a thread `produtor_dark` que roda a fila. | [`produtor_dark`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app_dark.py), [`dark_novo`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app_dark.py), [`dark_editor`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app_dark.py), [`dark_produzir`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app_dark.py), [`dark_decidir`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app_dark.py) |
| [`cartoes.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/cartoes.py) | Confere os cartões de número dos curtos: só aceita se cada número do texto foi dito na fala perto do instante (algarismos e por extenso). | [`conferir`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/cartoes.py), [`numeros_na_fala`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/cartoes.py) |
| [`dlc_garimpo.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dlc_garimpo.py) | DLC do Garimpo: aba **Produtos** (`/produtos/...`), liga `garimpo tela` na porta 8766 e repassa as páginas em modo embutido. | [`instalado`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dlc_garimpo.py), [`garantir_servidor`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dlc_garimpo.py), [`repassar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dlc_garimpo.py), [`produto_do_corte`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dlc_garimpo.py) |
| [`dark/roteiro.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark/roteiro.py) | Roteiro do vídeo dark pela IA (capítulos, cenas, fatos a checar, `busca_imagem`). | — |
| [`dark/voz.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark/voz.py) + [`dark/chatterbox_worker.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark/chatterbox_worker.py) | Voz local: Chatterbox (PC com NVIDIA, em `data/modelos/chatterbox/.venv`) ou Kokoro (Mac). | — |
| [`dark/imagens.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark/imagens.py) | Fotos de licença livre (Wikimedia Commons, Pexels com `PEXELS_API_KEY`), tratadas no padrão do canal, com créditos. | [`resolver`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark/imagens.py) |
| [`dark/cenas.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark/cenas.py) | Desenho das cenas (abertura, foto, manchete...) com a identidade do canal; fotos nunca cortadas. | [`_enquadrar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark/cenas.py) |
| [`dark/som.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark/som.py) | Trilhas por clima e efeitos da biblioteca `data/sons/` (ou sintetizados), nivelados por RMS. | [`climas_por_capitulo`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark/som.py) |
| [`dark/montar.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark/montar.py) | Monta o vídeo guardando voz e vídeo **por cena** (refazer só refaz o que mudou). | — |
| [`dark/fila.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark/fila.py) | Fila e status dos vídeos dark (tabela `videos_dark`), andamento em `estado`. | [`ativo`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark/fila.py) |

---

## 2. Diagrama do Pipeline Principal (`curto` e `longo`)

```mermaid
flowchart TD
    subgraph Descoberta ["1. Descoberta, Fila e Vigia (discover.py + rules.py + vigia.py)"]
        A["Canais em config.yaml (sync_config_podcasts) + Buscas por Nicho (descobrir_podcasts)"] --> B["Filtro de Canais: ignora canais de cortes (_canal_de_cortes) e avalia mediana de views e regras"]
        B --> C["Podcasts Acompanhados e Autorizados (liberado | parceria | campanha · vigia.checar_regras a cada 3d)"]
        C --> D["Listagem Bilíngue yt.channel_videos nas abas /videos e /streams (PT-BR + EN-US)"]
        D --> E{"Idade <= 21d, não é live ativa e descrição não proíbe?"}
        E -- "Não" --> H[("episodios: status = 'ignorado'")]
        E -- "Sim" --> F{"Idade >= 48h (carencia_horas)?"}
        F -- "Não (< 48h)" --> FA[("episodios: status = 'aguardando' (liberar_aguardando promove depois)")]
        F -- "Sim (>= 48h)" --> I["Calcula _nota_episodio (0-10): Curva de idade (7d) + Ratio Mediana + Bônus Comentários"]
        I --> J[("episodios: status = 'novo' (ordenado por discover.prioridade com decaimento)")]
    end

    subgraph Ingestao ["2. Ingestão e Transcrição (pipeline.py + transcribe.py)"]
        J --> K["Seleção na aba /cortar ou Automática ('pausado' e pedidos via link primeiro, depois fila por prioridade)"]
        K --> L["yt.download_audio → data/episodios/ID/audio.m4a"]
        L --> M{"Sistema Operacional?"}
        M -- "Linux (NVIDIA)" --> N["faster-whisper (CUDA float16) · large-v3-turbo (áudio via ffmpeg PCM 16kHz)"]
        M -- "macOS (Apple Silicon)" --> O["mlx-whisper (Metal) · mlx-community/whisper-large-v3-turbo"]
        N & O --> P["Salva data/episodios/ID/transcricao.json (segmentos + timestamps exatos por palavra)"]
    end

    subgraph Analise ["3. Seleção Editorial com IA e Aprendizado (analyze.py + aprendizado.py)"]
        P --> Q["Para cada formato do nicho (curto, longo) + injeta aprendizado.resumo (após 6+ decisões)"]
        Q --> R{"motor_ia?"}
        R -- "claude-code (sem API key)" --> S["claude -p --output-format json --json-schema"]
        R -- "api (ANTHROPIC_API_KEY)" --> T["Anthropic Messages Stream + Ephemeral Prompt Cache"]
        S & T --> U["Rubrica (0-10): Gancho (35%) + Autonomia (25%) + Valor (25%) + Fechamento (15%) + Destaques/Emojis + Comentário"]
        U --> V{"gancho >= 6, autonomia >= 6 e nota_final >= 7.0?"}
        V -- "Não" --> W["Corte Descartado"]
        V -- "Sim" --> X["_snap + _pular_muletas · No longo: valida _duracao_sem_pausas >= 480s (8 min)"]
        X --> Y[("cortes: status = 'cortando'")]
    end

    subgraph Edicao ["4. Edição, Tela Dividida, Zoom e Miniaturas (edit.py + miniatura.py)"]
        Y --> Z["yt.download_video (episódio completo uma vez) ou yt.download_section"]
        Z --> AA["edit.pausas: Calcula jump cuts pelos tempos das palavras (0.35s curto | 0.60s longo)"]
        AA --> AB["edit.track_faces (YuNet 4 fps) + detecção de corte de cena + plano_dividido (50/50 com 2 pessoas)"]
        AB --> AC{"edicao.render (ou dividida)?"}
        AC -- "linux: ffmpeg (1 pessoa)" --> AD["_render_ffmpeg: filter_complex_script + sendcmd crop/zoom + PNG captions/emojis + h264_nvenc"]
        AC -- "mac: python (ou tela dividida / fallback)" --> AE["render Python: OpenCV + Pillow Sobreposicao + zoom_em + h264_videotoolbox / nvenc"]
        AD & AE --> AF["Áudio: highpass → acompressor → loudnorm (-14 LUFS) · Visual: Logo + Gancho + Legendas/Emojis + Vinheta/Selo"]
        AF --> AG["No longo: gera 3 opções de miniatura (1 estilo canal + 2 quadros) · Limpa video.mp4 e audio.m4a"]
        AG --> AH[("cortes: status = 'revisar'")]
    end

    subgraph Revisao ["5. Revisão, Agendamento e Resultados (app.py + vagas.py + publish.py + metricas.py)"]
        AH --> AI["Aba Revisar (/) · Player + Ajuste de Trecho na Transcrição + Opções de Título/Gancho/Miniatura"]
        AI --> AJ{"Decisão Humana"}
        AJ -- "Rejeitar (com motivo 1..6)" --> AK[("cortes: status = 'rejeitado' (alimenta aprendizado.py e apaga .mp4)")]
        AJ -- "Mudar trecho ou gancho" --> Y
        AJ -- "Aprovar" --> AL[("cortes: status = 'aprovado' · agendado_para = vagas.proxima_vaga (anti-canibalização)")]
        AL --> AM["publish.py: Modelos + Garimpo ({produto}) · Sobe com publishAt no YouTube ou aguarda horário (retentativas 5m/30m)"]
        AM --> AN[("cortes: status = 'publicado' → metricas.coletar a cada 6h alimenta /resultados e aprendizado.py")]
    end
```

---

## 3. Diagrama do Pipeline de Compilados (`compilado.py` + `miniatura.py`)

O formato `compilado` junta falas de **uma mesma personalidade** através de múltiplos episódios de podcasts liberados (estilo do canal *Ímpeto*, de 18 a 28 minutos), operado em **Cortar → Compilado** (`/cortar/compilado`):

```mermaid
sequenceDiagram
    autonumber
    actor Operador
    participant Web as Aba /cortar/compilado (:8765)
    participant Comp as compilado.py
    participant YT as yt.py / transcribe.py
    participant IA as analyze.analisar_compilado
    participant Pipe as pipeline.py / edit.py
    participant Mini as miniatura.py (SFace + rembg)

    Operador->>Web: Digita nome da pessoa (ex: "Flávio Augusto") e nicho
    Web->>Comp: buscar_fontes(pessoa, nicho)
    Comp->>YT: Lista 300 vídeos de cada canal liberado + busca no YouTube
    YT-->>Comp: Filtra episódios >= 20 min com nome no título ou descrição
    Comp-->>Web: Exibe lista ordenada (nome no título primeiro, depois por views)
    Operador->>Web: Marca até 4 episódios (max_fontes: 4) e clica em "Criar compilado"
    Web->>Comp: criar_em_segundo_plano(pessoa, nicho, ids)
    loop Para cada episódio fonte (A, B, C, D)
        Comp->>Comp: _garantir_episodio (insere em episodios com status='fonte')
        Comp->>YT: Baixa áudio e gera/lê transcricao.json
    end
    Comp->>IA: Envia transcrições das fontes A..D + regras do compilado + aprendizado.resumo
    IA-->>Comp: Retorna 5 a 10 capítulos ("Segredo 1..N"), títulos, 3 linhas de miniatura, destaques e textos
    Comp->>Pipe: Insere corte (formato='compilado') e chama renderizar_corte
    loop Para cada capítulo (k = 0..N-1)
        Pipe->>YT: Baixa video.mp4 da fonte (uma vez por fonte)
        Pipe->>Pipe: A partir do 2º capítulo (k > 0), gera cartela de 1.5s ("SEGREDO 02 / no Podcast X")
        Pipe->>Pipe: Renderiza capítulo em 30 fps fixos (vinheta apenas no último capítulo)
    end
    Pipe->>Pipe: edit.juntar (ffmpeg concat -c copy sem recodificar)
    Pipe->>Mini: capitulos_sem_pessoa(partes) via YuNet + SFace (cosine >= 0.363)
    Mini-->>Pipe: Alerta na revisão se algum capítulo não tiver o rosto da pessoa principal
    Comp->>Mini: pipeline._miniaturas(cid, cfg) → miniatura.gerar + edit.miniaturas
    Mini->>Mini: Opção 1: recorta busto da pessoa principal com rembg (u2net_human_seg), aplica contraste/sombra e 3 linhas · Opções 2 e 3: melhores quadros do vídeo
    Mini-->>Comp: Salva corte_<cid>_miniatura.jpg, _miniatura_2.jpg, _miniatura_3.jpg e _pessoa.png
    Comp->>Comp: Apaga video.mp4 das fontes e libera corte para revisão (status='revisar')
```

---

## 4. Esquema do Banco de Dados e Máquinas de Estado (`data/autoclips.db`)

O banco SQLite opera em modo `WAL` (`PRAGMA journal_mode=WAL`) e possui **8 tabelas** gerenciadas e migradas automaticamente em [`db.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/db.py):

### Diagrama Entidade-Relacionamento Completo
```mermaid
erDiagram
    PODCASTS ||--o{ EPISODIOS : "contém"
    EPISODIOS ||--o{ CORTES : "origina"
    CORTES ||--o{ METRICAS : "mede"

    PODCASTS {
        int id PK
        string nicho
        string nome
        string canal_url UK
        string permissao_config "desconhecido | liberado | parceria | campanha | proibido"
        string permissao_detectada "detectada por regex (rules.py)"
        string evidencia "trecho da descrição"
        string permissao_yaml "permissão do config.yaml na última sincronização"
        string prova "link do print, e-mail ou DM"
        string prova_em
        string pausa_motivo "por que a vigia pausou"
        string vigia_em "última leitura da regra"
        int seguidores
        int media_views
        float nota
        string status "acompanhando | sugerido | ignorado | pausado"
        string atualizado_em
    }

    EPISODIOS {
        string id PK "id do vídeo no YouTube"
        int podcast_id FK
        string nicho
        string titulo
        string url
        string publicado_em
        float duracao
        int views
        int comentarios "entram na nota"
        float nota "0 a 10"
        int prioridade "1 = pedido pelo operador"
        string libera_em "fim da carência"
        string status "aguardando | novo | processando | pausado | pronto | ignorado | erro | fonte"
        string erro
        string resumo
        string iniciado_em
        float processado_s "tempo de máquina (previsão)"
        string criado_em
    }

    CORTES {
        int id PK
        string episodio_id FK
        string nicho
        string formato "curto | longo | compilado"
        string partes "JSON [{inicio, fim, titulo, ponte?, episodio?}]"
        float inicio
        float fim
        float nota "média ponderada da rubrica"
        string notas "JSON {gancho, autonomia, valor, fechamento}"
        string motivo
        string riscos
        string gancho
        string alternativas "JSON {titulos, ganchos}"
        string titulos_alt "JSON"
        string destaques "JSON [{palavra, emoji}]"
        string titulo_youtube
        string legenda_tiktok
        string descricao
        string hashtags "JSON"
        string comentario "JSON {pergunta, opcoes}"
        string textos_ia "JSON com os textos originais da IA"
        string motivo_rejeicao "comeco | final | contexto | tema | risco | video"
        string quem_fala "nome da tarja"
        float quem_fala_s
        string cartoes "JSON [{texto, o}]"
        string produto "JSON do Garimpo; {} = checado, nenhum"
        string arquivo
        string thumb
        string miniaturas "JSON com as opções"
        string miniatura "escolhida; vazio = sem"
        string miniatura_texto "JSON com 3 linhas"
        string analise "JSON (layout, tela dividida, checagens...)"
        string chave "formato + tempos da IA (retomar sem repetir)"
        string status "cortando | refazer | revisar | aprovado | publicando | publicado | falhou | rejeitado | erro"
        string plataformas "JSON"
        string agendado_para
        string resultado "JSON por plataforma (ok, id, link, tentativas, erro, manual)"
        string publicando_desde "evita postar duas vezes"
        string proxima_tentativa "retentativa (+5 min / +30 min)"
        string decidido_em
        string publicado_em
        string erro
        string criado_em
    }

    METRICAS {
        int id PK
        int corte_id FK
        string plataforma "youtube | tiktok"
        string video_id
        string coletado_em
        int views
        int curtidas
        int comentarios
        int compartilhamentos
        float retencao_pct "YouTube Analytics"
        float duracao_media_s
        int inscritos "ganhos com o vídeo"
    }

    CANAIS {
        int id PK
        string nicho
        string plataforma
        string conta
        string coletado_em
        int seguidores
        int views_total
        int videos
    }

    ALERTAS {
        int id PK
        string tipo "regra_proibida | regra_campanha | video_derrubado ..."
        string nivel "erro | aviso"
        string texto
        string link
        string ref "evita alerta repetido"
        string criado_em
        string visto_em "vazio = aberto"
    }

    ESTADO {
        string chave PK "rodada | refazendo | dark_andamento | dark_parar | ..."
        string valor "JSON"
        string atualizado_em
    }

    VIDEOS_DARK {
        int id PK
        string canal "chave em dark.canais"
        string tema
        float minutos
        string fontes "pesquisa colada"
        string voz
        string status "roteiro | revisar_roteiro | produzir | produzindo | revisar | aprovado | publicado | rejeitado | erro"
        string roteiro "JSON com marcas de conferido"
        string pasta
        float duracao
        string titulo
        string conferencia
        string erro
        string criado_em
        string produzido_em
        string decidido_em
        string publicado_em
    }
```

### Máquina de Estados: `podcasts.status`
```mermaid
stateDiagram-v2
    [*] --> sugerido: Descoberto nas buscas (auto_acompanhar_liberados=false)
    [*] --> acompanhando: Definido no config.yaml ou aprovado pelo operador
    sugerido --> acompanhando: Botão "Acompanhar" (Ajustes → Podcasts)
    sugerido --> ignorado: Botão "Ignorar"
    acompanhando --> ignorado: Botão "Parar de acompanhar"
    acompanhando --> pausado: Vigia detectou regra proibida na descrição ou strike de copyright
    pausado --> acompanhando: Operador conferiu a regra e clicou em "Voltar a acompanhar"
```

### Máquina de Estados: `episodios.status`
```mermaid
stateDiagram-v2
    [*] --> aguardando: Descoberto ou colado via link com < 48h de publicado
    [*] --> novo: Descoberto com >= 48h, <= 21d e permitido
    [*] --> ignorado: Antigo (> 21d), live ativa ou descrição proíbe cortes
    [*] --> fonte: Adicionado via Cortar → Compilado (_garantir_episodio)
    aguardando --> novo: Completou 48h (discover.liberar_aguardando)
    novo --> processando: Início do processamento (processar_episodio)
    novo --> ignorado: Passou da idade máxima de 21 dias (expirar_antigos; pedidos pelo operador ficam)
    processando --> pronto: Cortes gerados e arquivos brutos limpos
    processando --> pausado: Parada imediata na aba /cortar ou reinício do app
    processando --> erro: Exceção no download, transcrição ou IA
    pausado --> processando: Retomado na aba /cortar (reaproveita transcrição e cortes prontos)
    erro --> novo: Botão "Pôr na fila" em Cortar → Todos os episódios (prioridade=1)
    ignorado --> novo: Botão "Pôr na fila" (prioridade=1)
    pronto --> novo: Botão "Pôr na fila"
```

### Máquina de Estados: `cortes.status`
```mermaid
stateDiagram-v2
    [*] --> cortando: Criado após aprovação na rubrica da IA
    cortando --> revisar: Vídeo e miniaturas renderizados com sucesso
    cortando --> erro: Falha no FFmpeg ou download
    revisar --> refazer: Operador mudou o gancho na revisão (bloqueia aprovação até refazer)
    revisar --> cortando: Botão "Refazer vídeo" ou ajuste de trecho na aba Transcrição
    refazer --> cortando: Clique em "Refazer vídeo"
    revisar --> aprovado: Botão "Aprovar" (agenda em vagas.proxima_vaga e sobe se agendar_no_youtube=true)
    revisar --> rejeitado: Botão "Rejeitar" com motivo 1..6 (apaga .mp4 e alimenta aprendizado.py)
    aprovado --> revisar: Botão "Voltar para revisão" ou podcast pausado pela vigia
    aprovado --> publicando: Horário chegou (ou clique em "Postar agora") com trava em arquivo
    publicando --> publicado: Upload API concluído ou pacote manual exportado
    publicando --> aprovado: Falha transitória (tentativas 1 e 2 → proxima_tentativa +5m / +30m)
    publicando --> falhou: 3ª falha, conta desconectada ou processo interrompido no meio do envio
    falhou --> publicando: Botão "Tentar de novo" na aba Postar
    revisar --> publicado: Botão "Já postei à mão" no menu ⋯
```

### Máquina de Estados: `videos_dark.status` (aba Dark)
```mermaid
stateDiagram-v2
    [*] --> roteiro: Novo vídeo (tema + pesquisa); a IA escreve o roteiro
    roteiro --> revisar_roteiro: Roteiro pronto
    revisar_roteiro --> produzir: Botão "Produzir" (fatos conferidos ou "mesmo assim")
    produzir --> produzindo: Thread produtor_dark pega da fila (voz, imagens, cenas, trilha)
    produzindo --> revisar: Vídeo montado
    produzindo --> erro: Falha (botão "Tentar de novo")
    revisar --> aprovado: Aprovar
    produzir --> revisar_roteiro: "Parar" antes de começar (sai da fila)
    revisar --> rejeitado: Rejeitar (também de revisar_roteiro ou erro)
    revisar --> produzir: Editar cenas e produzir de novo (refaz só o que mudou)
    aprovado --> publicado: "Já postei"
    aprovado --> revisar: Reabrir
    rejeitado --> revisar: Reabrir
```

---

## 5. Arquitetura Dual-Engine (macOS vs. Linux NVIDIA) e Benchmark Real

O sistema detecta automaticamente o sistema operacional em [`config.SISTEMA`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config.py#L31-L31) (`"mac"` em `darwin`, `"linux"` nos demais), resolve chaves `{mac: ..., linux: ...}` via [`config.por_sistema`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config.py#L34-L38) e escolhe o codificador de vídeo em [`sistema.codificador`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/sistema.py#L120-L130).

| Componente | Mac (Apple Silicon M1, 8 GB RAM) | PC Linux (Ryzen 5 5500X3D, RTX 5060 8 GB, 24 GB RAM) |
|---|---|---|
| **Motor Whisper** | `mlx-whisper` (Metal / Unified Memory) | `faster-whisper` (`CUDA` / `float16` via CTranslate2; fallback `CPU int8`) |
| **Modelo Whisper** | `mlx-community/whisper-large-v3-turbo` | `large-v3-turbo` |
| **Decodificação de Áudio** | Interna do `mlx-whisper` | `ffmpeg` para PCM `f32le` 16 kHz mono em memória |
| **Bibliotecas CUDA** | N/A | Pré-carregadas via `ctypes` dos pacotes pip `nvidia-cublas` e `nvidia-cudnn` ([`_carregar_cuda`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/transcribe.py#L66-L85)) |
| **Motor de Render (`edicao.render`)** | `python` (quadros via pipe OpenCV/Pillow → FFmpeg) | `ffmpeg` ([`_render_ffmpeg`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/edit.py#L1287-L1458): grafo completo no FFmpeg com `sendcmd` e `ffconcat`; usa `python` em tela dividida ou como fallback automático) |
| **Encoder de Vídeo (`sistema.codificador`)** | `-c:v h264_videotoolbox` | `-c:v h264_nvenc -preset p5` (fallback `-c:v libx264 -preset veryfast`) |
| **Renders Simultâneos** | `1` (evita swap em 8 GB de RAM) | `1` (medido: 1 simultâneo é mais rápido que 4 pois o FFmpeg já satura os 6 núcleos da CPU) |

### Resultados Medidos no Benchmark ([`benchmark/relatorio.md`](file:///home/mateus/Documents/autoclips/autoClips/benchmark/relatorio.md))
Teste padronizado com o episódio de 77 minutos (*"O Mounjaro ameaça a Smart Fit? com Diogo Corona | EXTREMOS"* — `ozhjqFK8uD0`) e 7 cortes fixos (5 curtos + 2 longos):

| Etapa | Mac M1 8 GB (ref. `rodada.log`) | PC Linux `v1` (1ª adaptação) | PC Linux `v2-python` (pipes + pausas na mesma passada) | PC Linux Final (`render: ffmpeg` + NVENC) |
|---|---|---|---|---|
| **Transcrição (77 min)** | ~22 min 52 s | 2 min 01 s (38.2× real) | 2 min 03 s (37.4× real) | **1 min 59 s (38.8× tempo real)** |
| **Render 5 curtos (soma)** | ~2 min 30 s (+ downloads) | 2 min 12 s (~85 fps) | 1 min 36 s (~116 fps) | **1 min 09 s (~161 fps)** |
| **Render 2 longos (soma)** | ~6 min 25 s | 9 min 38 s (~103 fps) | 7 min 31 s (~131 fps) | **3 min 43 s (~266 fps)** |
| **Tirar pausas (etapa separada)** | — | 2 min 45 s | 0 s (integrado ao render) | **0 s (integrado ao render)** |
| **Tempo de Máquina Total** | **~32 min+** | **16 min 39 s** | **11 min 11 s** | **6 min 52 s** |
| **Projeção (10 eps de 2h)** | ~6,5 h | ~3,0 h | ~2,1 h | **~1,3 h (~7 min 58 s / ep)** |

> [!NOTE]
> A qualidade da transcrição entre versões se manteve em **100,0% de palavras idênticas** (`14.574` palavras) com diferença de tempo de `0,0 s`. O modo `BatchedInferencePipeline` (`whisper_lote: 8`) chegou a reduzir a transcrição para `1 min 10 s`, mas foi mantido desligado por padrão porque deslocava o timestamp de 5% das palavras em mais de `0,28 s`, o que afetaria a sincronia das legendas.
