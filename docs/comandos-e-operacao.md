# Manual de Comandos, Painel Web e Operação Diária

O **AutoClips** pode ser operado tanto pela interface web local (`http://localhost:8765`), quanto por comandos de terminal (`uv run autoclips ...`) ou diretamente por linguagem natural via chat.

---

## 1. Referência Completa de Comandos CLI ([`__init__.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/__init__.py))

Execute sempre a partir da pasta raiz do projeto com `uv run autoclips <comando>`:

| Comando | Argumentos e Flags | O que faz |
|---|---|---|
| `uv run autoclips iniciar` | `--porta 8765`<br/>`--sem-navegador` | Inicia o servidor web Flask em `http://127.0.0.1:8765`, converte eventuais episódios interrompidos (`processando` $\rightarrow$ `pausado`), recupera envios interrompidos (`publicando` $\rightarrow$ `falhou`) e ativa a thread do agendador em segundo plano. |
| `uv run autoclips rodar` | — | Executa uma rodada completa do pipeline no terminal (`cortar_tudo=True`): sincroniza e descobre podcasts/episódios e processa automaticamente os melhores episódios da fila. |
| `uv run autoclips descobrir` | — | Apenas sincroniza os podcasts do `config.yaml`, busca novos canais sugeridos e registra episódios novos nos canais acompanhados, sem iniciar cortes. |
| `uv run autoclips processar` | `<url> --nicho <nicho>` | Coloca um episódio específico do YouTube na frente da fila (`episodios.prioridade = 1`) e o processa se já tiver cumprido a carência de 48 h (se tiver `< 48h`, fica em `aguardando` até completar a carência). |
| `uv run autoclips status` | — | Mostra no terminal um resumo completo: estado da rodada ao vivo (porcentagem, episódio, etapa e previsão de término), cortes para revisar/agendados/com falha, fila de episódios e alertas abertos. |
| `uv run autoclips parar` | — | Solicita parada limpa da rodada em andamento (se estiver rodando em outro terminal ou na interface web via `estado.pedir_parada`), parando após concluir o episódio atual. |
| `uv run autoclips pausar` | — | Pausa a rodada em andamento no próximo ponto seguro (`CONTROLE.pausar()`). |
| `uv run autoclips continuar` | — | Retoma uma rodada pausada (`CONTROLE.continuar()`). |
| `uv run autoclips publicar` | — | Publica (via API ou exportação manual para `data/exportar/`) todos os cortes `aprovado` cujo horário `agendado_para` (e, depois de uma falha, `proxima_tentativa`) já chegou. |
| `uv run autoclips coletar` | — | Coleta imediatamente views, curtidas, comentários e retenção dos cortes publicados nos últimos 90 dias (YouTube Data/Analytics API e TikTok API). |
| `uv run autoclips vigiar` | — | Relê imediatamente as descrições dos podcasts acompanhados para detectar mudanças de regras de cortes ([`vigia.checar_regras`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vigia.py#L39-L68)). |
| `uv run autoclips limpar` | — | Executa a limpeza de vídeos antigos de cortes rejeitados (`>= 7d`), publicados (`>= 30d`) e arquivos órfãos ([`limpeza.limpar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/limpeza.py#L43-L85)). |
| `uv run autoclips verificar` | — | Diagnóstico completo do sistema ([`checagens.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/checagens.py)): confere `ffmpeg`, `node`/`deno`, driver NVIDIA + `h264_nvenc` + `faster-whisper` CUDA (no Linux), modelos `YuNet`/`SFace`, motor de IA e estado das contas de cada nicho. |
| `uv run autoclips login-youtube` | `<conta>` | Abre o fluxo OAuth 2.0 usando `secrets/youtube_client_secret.json` (escopos `youtube.upload`, `youtube.readonly` e `yt-analytics.readonly`) e salva o token em `secrets/youtube_<conta>.json`. |
| `uv run autoclips teste-youtube` | `<id_do_corte>`<br/>`--privacidade unlisted\|private` | Faz um upload de teste **não listado** (`unlisted`, ou `private`) para validar a conexão OAuth e a API do YouTube sem afetar o status do corte no banco. |
| `uv run autoclips login-tiktok` | `<conta>` | Inicia o fluxo OAuth 2.0 do TikTok API v2 e salva o token em `secrets/tiktok_<conta>.json`. |
| `uv run autoclips instalar-agendamento` | — | Configura o AutoClips para iniciar sozinho ao ligar o computador: cria `LaunchAgent` no macOS (`~/Library/LaunchAgents/com.autoclips.plist`) ou serviço `systemd --user` no Linux (`~/.config/systemd/user/autoclips.service`). |
| `uv run autoclips remover-agendamento` | — | Remove o `LaunchAgent` (macOS) ou desativa e remove o serviço `systemd --user` (Linux). |
| `uv run autoclips benchmark` | `--repeticoes 3`<br/>`--com-ia`<br/>`--maquina <nome>`<br/>`--simultaneos <n>` | Mede o desempenho da máquina atual com o episódio e os 7 cortes fixos de teste, salvando JSONs de tempo, RAM, VRAM e qualidade da transcrição em `benchmark/resultados/`. |
| `uv run autoclips benchmark-relatorio` | — | Lê todos os resultados de `benchmark/resultados/` e gera a tabela comparativa em [`benchmark/relatorio.md`](file:///home/mateus/Documents/autoclips/autoClips/benchmark/relatorio.md). |
| `uv run autoclips dark` | `"tema"`<br/>`--minutos 5`<br/>`--motor-voz chatterbox\|kokoro`<br/>`--voz <arquivo.wav>`<br/>`--velocidade 1.0`<br/>`--fontes <pesquisa.txt>`<br/>`--roteiro <pasta>/roteiro.json`<br/>`--canal @canal` | Produz pelo terminal um vídeo de canal dark (roteiro pela IA, voz local, cenas e trilha) em `data/dark/`. Com `--roteiro`, refaz a partir de um roteiro já escrito. O caminho normal é a aba **Dark** da tela. |

---

## 2. As Abas do Painel Web (`http://localhost:8765` — [`app.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app.py))

A interface web funciona 100% offline (fonte `inter.woff2`, `htmx.min.js` e ícones SVG em [`icones.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/icones.py) servidos localmente), conta com seletor de tema (**Automático / Claro / Escuro**), barra lateral no computador (e barra inferior no celular) com indicador ao vivo da rodada e proteção local contra CSRF e *DNS rebinding* ([`_proteger`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app.py#L67-L85)).

```mermaid
flowchart TD
    Nav["Navegação Lateral / Inferior (:8765)"] --> T1["1. Revisar (/)"]
    Nav --> T2["2. Cortar (/cortar)"]
    Nav --> T3["3. Postar (/postar)"]
    Nav --> T4["4. Resultados (/resultados)"]
    Nav --> T5["5. Ajustes (/ajustes/*)"]
    Nav -.-> T6["Dark (/dark) · só com canal em dark.canais"]
    Nav -.-> T7["Produtos (/produtos) · só com garimpo/ presente"]

    T1 --> T1A["Filtros: Para revisar | Com problema | Rejeitados · Por formato (Curtos/Longos) e nicho · Modo 'Um por vez'"]
    T2 --> T2A["Sub-abas: Episódios novos (/cortar) · Compilado (/cortar/compilado) · Todos os episódios (/cortar/episodios)"]
    T3 --> T3A["Sub-abas: Para postar (/postar) · Agendados (/postar/agenda) · Publicados (/postar/publicados)"]
    T4 --> T4A["Views 7d/28d · Metas de monetização · Por podcast, formato, horário e nota da IA · O que a IA aprendeu"]
    T6 --> T6A["Sub-abas: Novo vídeo (/dark) · Roteiros (/dark/roteiros) · Produção (/dark/producao) · Revisar (/dark/revisar)"]
    T7 --> T7A["Tela do Garimpo embutida (proxy para a porta 8766, dlc_garimpo.py)"]
    T5 --> T5A["Sub-abas: Podcasts (/ajustes/podcasts) · Nichos e horários (/ajustes/nichos) · Sistema (/ajustes/sistema) · Log (/ajustes/log)"]
```

> [!NOTE]
> As abas **Dark** e **Produtos** entram no menu só quando ativas (`app.menu_atual`): Dark quando existe ao menos um canal em `dark.canais` do `config.yaml`; Produtos quando a pasta `garimpo/` existe e `garimpo.ativo` não é `false`.
>
> Todas as rotas antigas (`/rodada`, `/compilado`, `/fila`, `/desempenho`, `/podcasts`, `/nichos`, `/episodios`, `/contas`, `/log`) são redirecionadas automaticamente em [`app.ANTIGOS`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app.py#L51-L54) para as novas abas equivalentes.

### 2.1. Aba 1 — Revisar (`/`)
- **Cartão Enxuto com Salvamento Automático**: Mostra apenas gancho, título do YouTube e legenda do TikTok (com botões de 1 clique para usar as opções alternativas da IA). Descrição, hashtags e comentário fixado ficam recolhidos em `<details>` (já preenchidos pela IA). Qualquer alteração de texto é salva sozinha (`hx-trigger="input changed delay:600ms"`).
- **Trava de Segurança do Gancho**: Se você alterar o texto do gancho (que é desenhado dentro do vídeo), o corte entra em `status = 'refazer'` e o botão **Aprovar** fica bloqueado até clicar em **Refazer vídeo**, evitando publicar um vídeo com o gancho antigo na imagem.
- **Abas Internas do Cartão**:
  - **Prévia**: Mostra os textos finais montados com os modelos de `publicacao.modelos` e o livro/produto do Garimpo, com botões de copiar e indicador da vaga em que o corte será agendado.
  - **Transcrição (Ajuste de Trecho sem IA)**: Exibe o texto falado no corte e as frases imediatamente anteriores e posteriores do episódio. Clicar em **"começar aqui"** ou **"terminar aqui"** chama [`pipeline.definir_trecho`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/pipeline.py#L811-L836) e refaz o vídeo diretamente, sem gastar nova chamada ao Claude.
  - **Miniatura** (em vídeos `longo` e `compilado`): Permite alternar em 1 clique entre as 3 opções geradas (Estilo do canal + 2 quadros do vídeo) ou "Sem miniatura", editar as 3 linhas de texto e clicar em **Espelhar pessoa** ([`miniatura.espelhar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/miniatura.py#L169-L174)).
- **Rejeição com Aprendizado e Desfazer**: Clicar em **Rejeitar** abre os 6 motivos (`Começo fraco`, `Termina mal`, `Sem contexto`, `Tema fraco`, `Risco`, `Vídeo ruim`). Ao aprovar ou rejeitar, uma faixa compacta permanece no lugar do cartão com o botão **Desfazer** (`/corte/<cid>/desfazer`).
- **Campos extras**: nos longos e compilados, **Quem fala** (nome da tarja; vazio = sem tarja); nos curtos, os **cartões de número** sugeridos pela IA e já conferidos na fala, para corrigir ou apagar. Quando o Garimpo achou um produto citado, aparece **Produto citado**.
- **Refazer com andamento**: um corte sendo refeito mostra a etapa (baixando, procurando os rostos, editando, finalizando), a porcentagem e o tempo; na fila, a posição.
- **Menu `⋯`**: Contém **Postar agora**, **Refazer o vídeo** e **Já postei à mão**.

#### Atalhos de Teclado na Revisão (fora de campos de texto)
| Tecla | Ação |
|---|---|
| `J` / `K` | Próximo corte / Corte anterior |
| `Espaço` | Tocar / Pausar o vídeo do corte ativo |
| `I` | Ir para o início do vídeo (`currentTime = 0`) |
| `F` | Pular para os últimos 8 segundos do vídeo (conferir fechamento e vinheta/selo) |
| `1` / `2` / `3` | Velocidade do vídeo: `1x` / `1.5x` / `2x` |
| `A` | Aprovar e agendar o corte ativo |
| `R` (e depois `1` a `6`) | Abrir os motivos de rejeição (e escolher o motivo `1..6`) |
| `O` | Alternar o modo **"Um por vez"** (foco total em um cartão por tela) |
| `?` | Mostrar/ocultar a janela de ajuda de atalhos |

### 2.2. Aba 2 — Cortar (`/cortar`, `/cortar/compilado`, `/cortar/episodios`)
- **Episódios novos (`/cortar`)**:
  - Botão **Buscar episódios novos** e formulário **Cortar um episódio pelo link** (se o canal ainda não estiver liberado, pede confirmação antes de cadastrar e acompanhar).
  - Lista de episódios da fila já pré-marcada com os `pausado`, os pedidos por você e os melhores `novo`. Uma barra fixa inferior calcula em tempo real **quantos episódios estão marcados e o tempo estimado** (`~8 min/ep` no Linux NVIDIA, `~22 min/ep` no Mac).
  - Quando há rodada em andamento, exibe o painel ao vivo com progresso por fase (`Baixar áudio` $\rightarrow$ `Transcrever` $\rightarrow$ `Escolher trechos com a IA` $\rightarrow$ `Editar vídeos`), ETA em minutos, atividade recente e os botões **Pausar**, **Continuar**, **Parar depois deste episódio** e **Parar agora (guardar onde parou)**.
- **Compilado de uma pessoa (`/cortar/compilado`)**: Busca episódios nos canais liberados com o nome do convidado, permite marcar até 4 fontes e cria o compilado em segundo plano.
- **Todos os episódios (`/cortar/episodios`)**: Histórico completo com filtros por situação (`Na fila`, `Esperando 48h`, `Cortando/Pausados`, `Já cortados`, `Com problema`, `Pulados`, `De compilado`, `Todos`) e botão **Pôr na fila**.

### 2.3. Aba 3 — Postar (`/postar`, `/postar/agenda`, `/postar/publicados`)
- **Para postar (`/postar`)**:
  - Exibe os cortes do modo manual cujo horário já chegou, com passo a passo em 4 etapas (1. Baixar vídeo/miniatura; 2. Copiar título/descrição/legenda e comentário fixado; 3. Postar no app/site; 4. Colar o link do vídeo publicado e clicar em **Já postei** para o painel acompanhar as views e apagar o `.mp4` local).
  - Exibe também a seção **Falhou ao enviar** (cortes que falharam após 3 tentativas de API ou por conta desconectada), com o motivo do erro e o botão **Tentar de novo**.
- **Agendados (`/postar/agenda`)**: Lista os cortes `aprovado` aguardando horário (indicando se já subiram agendados no YouTube via `publishAt`), permite alterar a data/hora individualmente, usar os botões **Mais cedo** / **Mais tarde** (`/agenda/<cid>/mover/<direcao>`) e clicar em **Espalhar episódios** ([`vagas.reorganizar`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/vagas.py#L77-L103)) quando houver 3+ cortes agendados no mesmo canal.
- **Publicados (`/postar/publicados`)**: Histórico de cortes publicados com links diretos para o YouTube/TikTok, espaço ocupado em disco e botões para apagar o `.mp4` do computador individualmente ou todos de uma vez.

### 2.4. Aba 4 — Resultados (`/resultados`)
- Totais de visualizações em **7 e 28 dias** por nicho e botão **Atualizar números agora**.
- Barras de progresso para as **metas de monetização** do YouTube (1.000 inscritos + 10M views Shorts 90d ou 4.000 h longos 12m) e TikTok (10.000 seguidores + 100k views 30d).
- Tabelas de desempenho por **podcast**, por **formato** (`curto`, `longo`, `compilado`), por **horário de postagem** (com sugestão automática dos melhores horários e botão **Usar estes horários** que grava direto no `config.yaml`) e por **faixa de nota da IA** (calculando a correlação de Spearman $\rho$ entre a nota da IA e as views reais).
- Seção **"O que a IA aprendeu neste canal"**, mostrando o texto exato gerado por [`aprendizado.resumo`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/aprendizado.py#L48-L86).

### 2.5. Aba Dark (`/dark`, `/dark/roteiros`, `/dark/producao`, `/dark/revisar`)
Código em [`app_dark.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app_dark.py) e no pacote [`dark/`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dark). Status do vídeo (tabela `videos_dark`): `roteiro` → `revisar_roteiro` → `produzir` → `produzindo` → `revisar` → `aprovado` → `publicado` (também `rejeitado` e `erro`).
- **Novo vídeo**: tema, minutos e a pesquisa colada (base dos fatos). A IA escreve o roteiro em segundo plano.
- **Roteiros**: editor cena a cena com prévia da imagem, **Ouvir** (voz da cena), **Reescrever** pela IA, **Outras fotos** / **Enviar foto** e caixas "conferido" nos fatos marcados para checar. **Produzir** só libera com todos conferidos (ou "mesmo assim").
- **Produção**: barra de andamento da thread `produtor_dark` (estado em `estado.dark_andamento`; parar grava `dark_parar`). Voz e vídeo são guardados por cena: refazer só refaz o que mudou.
- **Revisar**: player, folha do roteiro, miniatura e conferência da voz por cena; aprovado mostra os textos (com os créditos das fotos e trilhas) e **Já postei**.

### 2.6. Aba Produtos (`/produtos/...`)
Com a pasta `garimpo/` presente, [`dlc_garimpo.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/dlc_garimpo.py) liga `garimpo tela` na porta `8766` se ela não estiver no ar e repassa as páginas em modo embutido (cabeçalhos `X-Garimpo-Embed` e `X-Garimpo-Prefixo`), com as cores do AutoClips. Detalhes em `garimpo/README.md`.

### 2.7. Aba 5 — Ajustes (`/ajustes/podcasts`, `/ajustes/nichos`, `/ajustes/sistema`, `/ajustes/log`)
- **Podcasts (`/ajustes/podcasts`)**: Separado em `Acompanhando`, `Sugeridos`, `Pausados` (pela vigia) e `Ignorados`, além do histórico de avisos da vigia e botão **Reler as regras agora**. Permite definir a permissão e salvar o link da **prova da autorização**.
- **Nichos e horários (`/ajustes/nichos`)**: Criar novo nicho (com botão **Sugerir buscas e hashtags com a IA** e botão **Procurar podcasts**), editar nichos existentes e alterar horários de rodada e postagem no `config.yaml` (com backup automático em `data/config-backups/`).
- **Sistema (`/ajustes/sistema`)**: Mesmo diagnóstico do `autoclips verificar`, status das contas YouTube/TikTok de cada nicho e painel de **uso de disco** (`data/cortes`, `data/episodios`, `data/exportar`) com botão **Limpar vídeos antigos agora**.
- **Log (`/ajustes/log`)**: Últimas 300 linhas de `data/autoclips.log` (mais recentes no topo) com filtro **"Só erros e avisos"**.

---

## 3. Operação Rápida pelo Chat ([`CLAUDE.md`](file:///home/mateus/Documents/autoclips/autoClips/CLAUDE.md))

| Pedido do Usuário | Ação / Comando Executado |
|---|---|
| *"roda"*, *"busca episódios e corta"* | `uv run autoclips rodar` |
| *"só procura podcasts/episódios"* | `uv run autoclips descobrir` |
| *"corta este episódio `<url>`"* | Confirma se o podcast libera cortes e executa `uv run autoclips processar <url> --nicho <nicho>` |
| *"abre a tela de revisão"* | `uv run autoclips iniciar` em segundo plano $\rightarrow$ `http://localhost:8765` |
| *"como está?"*, *"o que tem para revisar?"*, *"previsão"* | `uv run autoclips status` |
| *"para depois deste episódio"* | `uv run autoclips parar` |
| *"pausa"* / *"continua"* | `uv run autoclips pausar` / `uv run autoclips continuar` |
| *"atualiza as métricas"* / *"checa as regras"* | `uv run autoclips coletar` / `uv run autoclips vigiar` |
| *"limpa vídeos antigos"* | `uv run autoclips limpar` |
| *"está tudo configurado?"* | `uv run autoclips verificar` |
| *"faz um vídeo dark sobre X"* | Aba **Dark → Novo vídeo**, ou `uv run autoclips dark "X" --minutos 5` em segundo plano |
| *"faz um compilado de `<pessoa>`"* | Abre **Cortar → Compilado** (`http://localhost:8765/cortar/compilado`) ou usa `compilado.buscar_fontes` |

---

## 4. Agendamento, Retentativas, Travas em Arquivo e Acesso Remoto

1. **Travas em Arquivo (`data/*.lock` em [`estado.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/estado.py))**:
   - `estado.trava("rodada")`, `estado.trava("publicacao")` e `estado.trava("busca")` usam `fcntl.flock(LOCK_EX | LOCK_NB)`. Isso garante que apenas uma rodada, uma publicação e uma busca rodem por vez na máquina, mesmo que o operador dispare um comando no terminal enquanto o servidor web está aberto.
   - Há também `gpu.lock` (`estado.esperar_trava`), que divide a placa de vídeo entre a voz do canal dark (Chatterbox) e o Whisper das rodadas, e `dark.lock` para a fila do canal dark.
   - O progresso ao vivo da rodada é gravado na tabela `estado` (`chave = 'rodada'`), permitindo que a barra lateral da web e o comando `autoclips status` mostrem em tempo real uma rodada iniciada no terminal (e que `autoclips parar` pare uma rodada iniciada pela web).
2. **Upload Antecipado com `publishAt` no YouTube (`agendar_no_youtube: true`)**:
   - Quando `publicacao.youtube.modo: api` e `agendar_no_youtube: true`, assim que o operador aprova o corte na revisão (e a vaga agendada está a mais de 15 minutos no futuro), o vídeo já sobe em segundo plano para o YouTube como `private` com `status.publishAt = agendado_para` (UTC). O próprio YouTube torna o vídeo público no horário exato, mesmo com o computador desligado.
3. **Retentativas Automáticas (`5 min` e `30 min`)**:
   - Antes de enviar, [`publish.publicar_corte`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py#L435-L499) marca o corte como `publicando` de forma atômica (`db.update_se`).
   - Se o envio falhar por erro de rede/API, o corte volta para `aprovado` com o número de tentativas guardado por plataforma em `resultado` e `proxima_tentativa = +5 min`; depois `+30 min` (`publish.ESPERA_MIN`). Na 3ª falha (ou imediatamente se a conta OAuth não estiver conectada), passa para `status = 'falhou'` e aparece em **Postar → Para postar**.
4. **Acesso Remoto (Mac $\leftrightarrow$ PC Linux)**:
   - **Tailscale + Túnel SSH**: Redirecionar a porta `8765` (`ssh -L 8765:localhost:8765 <ip-tailscale>`) e abrir `http://localhost:8765` no navegador do Mac.
   - **RustDesk**: Acesso direto à área de trabalho gráfica do PC Linux.
