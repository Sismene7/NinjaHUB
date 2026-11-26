# Estudo e Arquitetura: Automação de Envio (YouTube Studio Bot vs. API) e Sistema Multi-Contas / Multi-Nichos

Este documento analisa a viabilidade técnica de automatizar o envio de vídeos diretamente pelo **AutoClips** — comparando a **API Oficial**, um **Bot de Navegador no YouTube Studio / TikTok Studio** (com sessão persistente) e uma **Abordagem Híbrida** — além de projetar a arquitetura para tornar o aplicativo **multi-contas** e **modular por nicho**.

---

## Parte 1: Como Automatizar o Envio de Vídeos no AutoClips

Hoje, o [`src/autoclips/publish.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py) já possui duas implementações (`api` e `manual`), mas a postagem no canal **Papo de Dono** vem sendo feita manualmente por dois motivos práticos:
1. **Na API Oficial do YouTube (`modo: api`)**: Projetos do Google Cloud que não passaram pela auditoria formal (*YouTube API Services Audit*) sofrem o bloqueio **"Private Lock"** — qualquer vídeo enviado via `videos.insert` fica **trancado como Privado** até que você entre manualmente no YouTube Studio para destravá-lo ou até aprovar a auditoria. Além disso, a API oficial **não permite** preencher campos novos cruciais do YouTube Studio, como o **Vídeo Relacionado (*Related Video*)** nos Shorts.
2. **Na API do TikTok (`modo: direto`)**: Sem auditoria do app no portal de desenvolvedores do TikTok, os vídeos publicados via API ficam trancados em `SELF_ONLY` (visíveis apenas para o dono da conta).

Abaixo comparamos as **3 abordagens técnicas** para resolver isso em definitivo dentro do AutoClips.

---

### Comparativo das 3 Formas de Automação

| Critério | 1. API Oficial (`modo: api`) | 2. Bot YouTube/TikTok Studio (`modo: studio`) | 3. Híbrido API + Studio Bot (`modo: hibrido`) |
|---|---|---|---|
| **Como funciona** | Envia via HTTP REST (`google-api-python-client` / TikTok API v2) já existente em `publish.py`. | Abre o navegador real (Chrome) com perfil persistente já logado e interage com `studio.youtube.com` e `tiktokstudio`. | Sobe o arquivo `.mp4`, título, descrição, tags e miniatura via **API** (rápido) e usa o **Bot no Studio** só para agendar/publicar e marcar *Vídeo Relacionado*. |
| **Precisa de auditoria do Google/TikTok?** | **Sim** (sem auditoria, o YouTube trava o vídeo como *Privado* e o TikTok como *Apenas Eu*). | **Não.** Para o YouTube e TikTok, é exatamente o criador usando o navegador normalmente. | **Não** (o Bot do Studio destrava o vídeo enviado pela API e agenda/publica normalmente). |
| **Limite diário (Quota)** | ~100 uploads/dia por projeto Google Cloud. | **Ilimitado** (respeitando o limite humano da conta do YouTube). | Alto (usa 1 chamada de upload da API + 1 edição rápida no Studio). |
| **Define "Vídeo Relacionado" nos Shorts?** | **Não** (a API v3 não expõe esse campo). | **Sim** (preenche o funil *Short $\rightarrow$ Vídeo Longo/Compilado* na tela do Studio). | **Sim** (feito na etapa do Studio). |
| **Agendamento nativo no YouTube?** | Só se o app for auditado (`status.publishAt`). | **Sim** (deixa agendado no próprio YouTube Studio para o horário de `agendado_para`). | **Sim** (agenda no YouTube Studio). |
| **Risco de quebra por mudança de layout** | **Zero** (contrato de API estável). | **Médio** (se o YouTube mudar seletores do Studio, requer ajuste no script). | **Baixo** (o upload pesado e os textos vão pela API; o bot só clica em 3 botões). |

---

## Parte 2: Risco de Banimento com Playwright, Entropia Comportamental e Segurança da Conta

Uma dúvida fundamental antes de usar automação de navegador (Playwright/Selenium) em canais reais: **existe risco de o YouTube ou o TikTok detectarem o bot, reduzirem o alcance (*shadowban*) ou derrubarem a conta, mesmo adicionando entropia humana?**

**Resposta técnica curta: SIM, o risco existe.** Adicionar entropia comportamental reduz a detecção superficial, mas **não elimina** o risco de *shadowban* ou suspensão. Abaixo está o diagnóstico técnico do porquê isso acontece e como proteger o canal.

---

### 1. Como o YouTube Detecta Bots (*BotGuard*) vs. O que a Entropia Resolve

Os sistemas de defesa do Google (*BotGuard* no YouTube Studio) e do TikTok analisam **duas camadas distintas**:

| Camada de Detecção | O que o YouTube/TikTok monitora | Adicionar Entropia (delays, curvas no mouse, digitação variável) resolve? |
|---|---|---|
| **Camada 1: Comportamental (Interação Física)** | • Cliques instantâneos no pixel central exato `(x, y)` sem movimento prévio do mouse;<br>• Intervalos matemáticos fixos (`sleep(1.0)`);<br>• Velocidade sobre-humana de preenchimento de campos. | **Sim.** Usar distribuição log-normal nos tempos de espera, curvas de Bézier com ruído gaussiano no movimento do cursor e pausas variáveis de leitura imita o ritmo humano. |
| **Camada 2: Telemetria de Protocolo e Ambiente (CDP / JS VM)** | • Presença do **CDP (*Chrome DevTools Protocol*)** anexado ao processo do navegador;<br>• Chamadas internas como `Runtime.enable`, `Page.enable` e injeção de *scripts* de busca de seletores no *Shadow DOM*;<br>• Assinatura de execução verificada pelo *BotGuard* (máquina virtual JS ofuscada que roda dentro do `studio.youtube.com` a cada clique em *"Publicar"*). | **Não garante.** Mesmo ferramentas que escondem o `navigator.webdriver` ainda dependem do protocolo CDP para controlar a página. Se o Google atualizar o *BotGuard*, ele identifica que o clique veio via CDP e não do driver de hardware do sistema operacional. |

### 2. Quais são as consequências reais quando o YouTube/TikTok suspeita de Bot no Studio?
1. **Shadowban no Feed de Shorts / TikTok (o risco mais comum e silencioso):** A plataforma aceita o upload normalmente, não dá aviso nenhum, mas classifica o envio como *inauthentic automated behavior* e **trava o vídeo em 0 a 10 visualizações** (não entrega no feed).
2. **Desconexão constante e desafios 2FA:** A sessão é invalidada repetidamente exigindo confirmação no celular ou bloqueando o login com *"Este navegador ou app pode não ser seguro"*.
3. **Suspensão do Canal por Violação dos Termos de Serviço (ToS):** Os Termos do YouTube proíbem explicitamente a automação da interface web do Studio; em reincidências, o canal pode ser removido por spam/automação não autorizada.

---

### 3. A Alternativa de Risco ZERO: "Envio Assistido via API Oficial" (`modo: api`)

Você **não precisa** correr o risco de usar um bot no navegador para se livrar do trabalho manual de subir arquivos pesados, copiar títulos, descrições, capítulos, tags e miniaturas.

O próprio [`src/autoclips/publish.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/publish.py) já tem a integração com a **YouTube Data API v3** (`youtube_upload`) e com a **TikTok API v2** (`tiktok_upload`), que são **100% oficiais e têm risco ZERO de banimento ou shadowban**:

```mermaid
sequenceDiagram
    autonumber
    participant AutoClips as AutoClips (publish.py via API Oficial)
    participant YT as YouTube Data API v3 / TikTok Inbox API
    participant App as App YouTube Studio / TikTok no Celular
    actor Voce as Você (10 segundos no celular ou PC)

    AutoClips->>YT: 1. Sobe o vídeo .mp4 (mesmo de 1.5 GB) em background
    AutoClips->>YT: 2. Preenche Título, Descrição completa, Créditos, Capítulos e Tags
    AutoClips->>YT: 3. Sobe e aplica a Miniatura (thumbnails().set)
    YT-->>App: Vídeo salvo no canal como "Privado" (YouTube) ou "Rascunho na Caixa de Entrada" (TikTok)
    Voce->>App: 4. Abre o app YouTube Studio no celular (ou PC)
    Voce->>App: 5. O vídeo já está 100% pronto! Só muda de "Privado" para "Público" ou "Programado" (e escolhe o Vídeo Relacionado no Short)
```

#### Por que essa abordagem ("API como Rascunho + 1 Clique Humano") é a mais inteligente?
1. **Risco ZERO de perder o canal ou tomar shadowban:** O upload pesado usa a API oficial do Google (`googleapis.com/upload/youtube/v3/videos`) e o clique final de publicação/agendamento é feito por você no app oficial do YouTube Studio.
2. **Elimina 95% do trabalho braçal:** Você nunca mais precisa baixar/mover arquivo `.mp4`, subir miniatura, copiar e colar título, descrição, créditos, capítulos ou tags. Quando você abre o YouTube Studio, **tudo já está preenchido lá dentro**.
3. **Se você pedir a Auditoria Gratuita do Google Cloud (ou usar `publishAt` após verificação), vira 100% automático:** Uma vez que o seu projeto no Google Cloud passa pela verificação da tela OAuth, a própria API oficial já publica direto como `public` ou agenda sozinha com `status.publishAt`, sem precisar nem dos 10 segundos no Studio.

---

### Matriz de Decisão: Qual Modo Escolher?

| Modo | Risco para o Canal | Trabalho Manual por Vídeo | Recomendação |
|---|---|---|---|
| **`api` (como Rascunho Privado + Publicação em 1 clique no Studio)** | **ZERO (100% Oficial)** | **~10 segundos** (apenas mudar de *Privado* para *Público/Programado* no Studio) | **Recomendado agora.** Elimina todo o trabalho de upload/textos/miniatura sem nenhum risco para a conta. |
| **`api` (com Projeto Google Cloud Verificado)** | **ZERO (100% Oficial)** | **0 segundos** (envia e agenda 100% sozinho via `publishAt`) | **Recomendado para escala total** após submeter o formulário gratuito do Google Cloud. |
| **`studio` (Bot de Navegador com Entropia)** | **Médio a Alto** (viola ToS, sujeito ao *BotGuard* e *shadowban* nos Shorts) | 0 segundos | **Não recomendado em canais principais/monetizáveis** pelo risco de *shadowban* ou perda da conta. |

---

## Parte 3: Arquitetura Multi-Contas (Alternância Segura entre Canais)

Para operar múltiplos canais (ex.: **Papo de Dono** em `negocios`, um canal de *True Crime/Relatos* em `historias`, um canal de *Saúde/Performance* em `saude`), o AutoClips deve suportar **dois níveis de isolamento de contas**:

```mermaid
flowchart TD
    subgraph Contas ["Gerenciador de Contas (secrets/perfis/ e secrets/)"]
        P1["Conta: negocios · Perfil Chrome: secrets/perfis/negocios/ · OAuth API: secrets/youtube_negocios.json · Canal: Papo de Dono"]
        P2["Conta: historias · Perfil Chrome: secrets/perfis/historias/ · OAuth API: secrets/youtube_historias.json · Canal: Histórias"]
        P3["Conta: comum (1 Google c/ vários Brand Channels) · Perfil: secrets/perfis/principal/ · Alterna via URL /channel/ID/videos/upload?d=ud"]
    end

    N1["Nicho: negocios"] --> P1
    N2["Nicho: historias"] --> P2
    N1 & N2 -. "Alternativa (Brand Accounts)" .-> P3
```

### Como o usuário gerencia as contas na Interface Web (`app.py`):
1. **Aba ou Seção "Contas e Canais" (`/contas`)**:
   - Mostra cada nicho, o modo configurado (`studio`, `hibrido`, `api`, `manual`), se a sessão do navegador existe em `secrets/perfis/<conta>/` e um botão **"Conectar / Abrir Navegador da Conta"** (que abre o Chrome visível naquela conta para fazer login ou verificar o YouTube Studio).
2. **Seletor Global de Nicho/Canal no Topo da Tela (`http://localhost:8765`)**:
   - Na barra superior do [`app.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/app.py), um seletor rápido (`Todos os canais` | `Papo de Dono (negocios)` | `Histórias (historias)`) filtra instantaneamente as abas **Revisar**, **Rodada**, **Compilado**, **Agenda** e **Podcasts**.

---

## Parte 4: Arquitetura de Módulos Específicos por Nicho

Hoje, o [`config.yaml`](file:///home/mateus/Documents/autoclips/autoClips/config.yaml) define `edicao` (logo, vinheta, cores), `agenda` e os prompts base de forma global, enquanto apenas `compilado` fica dentro de `nichos.<nicho>`. Para que cada nicho funcione como um **canal independente com identidade visual, regras editoriais e estilo de edição próprios**, podemos estruturar **Módulos de Nicho** com herança limpa:

### 4.1. O que cada Nicho pode personalizar (Herança: `nichos.<nicho>` sobrescreve o global)

| Camada | Configuração Global (Padrão) | Sobrescrita / Módulo por Nicho (`nichos.<nicho>`) | Exemplo: `negocios` (*Papo de Dono*) | Exemplo: `historias` (*Relatos / True Crime*) |
|---|---|---|---|---|
| **Identidade Visual (`edicao`)** | `edicao:` global | `nichos.<nicho>.edicao:` | Cor `#FFD400` (amarelo), logo `marca/negocios/marca-dagua.png`, vinheta `"PAPO DE DONO"` | Cor `#FF3B30` (vermelho), logo `marca/historias/marca-dagua.png`, vinheta `"RELATOS REAIS"` |
| **Prompt Editorial (`ia`)** | `analyze.SYSTEM` | `nichos.<nicho>.prompt_regras:` | Prioriza números, caixa, erros de gestão, contrarianismo e lições práticas de fundadores. | Prioriza tensão narrativa, mistério, reviravolta (*plot twist*), clímax emocional e *storytelling*. |
| **Estilo de Compilado** | `formatos.compilado` | `nichos.<nicho>.compilado:` | Capítulos `"Segredo N"`, `"Conselho N"`, fundo branco `#FFFFFF` e faixa amarela `#FFD400`. | Capítulos `"Caso N"`, `"Relato N"`, fundo escuro `#0E0E0E` e faixa vermelha `#FF3B30`. |
| **Ritmo e Áudio** | `pausa_maxima_s: 0.35` | `nichos.<nicho>.formatos:` | Curtos rápidos (`0.35s`), longos analíticos (`0.60s`). | Pausas dramáticas maiores (`0.50s` no curto, `0.75s` no longo) para preservar suspense. |
| **Agenda e Publicação** | `agenda:` e `publicacao:` | `nichos.<nicho>.publicacao:` e `agenda:` | `modo: studio`, `categoryId: "27"` (Educação) ou `"22"`, horários `11:30, 18:00, 21:00`. | `modo: studio`, `categoryId: "24"` (Entretenimento), horários noturnos `19:00, 22:30`. |
| **Plugin Python Opcional** | Fluxo padrão | `src/autoclips/nichos/<nicho>.py` (se existir) | Gancho opcional para pós-processamento específico (ex.: conectar Short ao compilado da mesma pessoa). | Gancho opcional para filtros visuais específicos (ex.: alto contraste / vinheta de suspense). |

### 4.2. Exemplo de como fica no `config.yaml` (Retrocompatível)

Uma função simples `cfg_nicho(cfg, nicho_id)` em [`config.py`](file:///home/mateus/Documents/autoclips/autoClips/src/autoclips/config.py) faz o *merge* automático: tudo o que não for especificado dentro de `nichos.<nicho>` herda do bloco global!

```yaml
nichos:
  negocios:
    nome_canal: "Papo de Dono"
    descricao: "negócios, empreendedorismo, dinheiro, investimentos e carreira"
    contas:
      youtube: negocios
      youtube_channel_id: "UCxxxxxxxxxxxxxxxxxxxxxx"
      tiktok: negocios
    publicacao:
      youtube: {modo: studio, privacidade: public, categoria_id: "27", linkar_short_ao_longo: true}
      tiktok:  {modo: studio, privacidade: PUBLIC_TO_EVERYONE}
    edicao:
      cor_destaque: "#FFD400"
      logo: {arquivo: "marca/marca-dagua.png"}
      vinheta:
        segundos: 3
        titulo: "PAPO DE DONO"
        chamada: "Inscreva-se no Papo de Dono"
        usuario: "@papodedonocortes"
    prompt_regras: |
      Priorize histórias reais de empresas, números de faturamento/margem, erros que quase quebraram o negócio
      e verdades contraintuitivas de gestão.

  historias:
    nome_canal: "Arquivo de Relatos"
    descricao: "histórias reais, casos bizarros, true crime, relatos e curiosidades"
    contas:
      youtube: historias
      youtube_channel_id: "UCyyyyyyyyyyyyyyyyyyyyyy"
      tiktok: historias
    publicacao:
      youtube: {modo: studio, privacidade: public, categoria_id: "24"}
    edicao:
      cor_destaque: "#FF3B30"
      logo: {arquivo: "marca/historias/marca-dagua.png"}
      vinheta:
        segundos: 3
        titulo: "ARQUIVO DE RELATOS"
        chamada: "Inscreva-se para mais histórias"
        usuario: "@arquivoderelatos"
    prompt_regras: |
      Priorize relatos em primeira pessoa com início intrigante, escalada de tensão e desfecho surpreendente.
      Preserve as pausas dramáticas da história.
```

---

## Parte 5: Funil Automático Shorts $\rightarrow$ Vídeo Longo no YouTube Studio

Uma das maiores vantagens de usar o **Bot do YouTube Studio (`modo: studio` ou `modo: hibrido`)** em conjunto com o banco de dados do AutoClips (`data/autoclips.db`) é automatizar o **Funil de Vídeo Relacionado**:

1. Quando o AutoClips processa um episódio, ele gera cortes `longo` (8–12 min) e cortes `curto` (30–90 s) com o mesmo `episodio_id`.
2. Se o corte `longo` daquele episódio (ou um `compilado` daquela mesma pessoa) for publicado primeiro, o link dele (`https://www.youtube.com/watch?v=XXXX`) fica salvo em `cortes.resultado`.
3. Quando o AutoClips for enviar os cortes `curto` daquele mesmo `episodio_id` no YouTube Studio, ele consulta no SQLite se existe um vídeo longo/compilado já publicado do mesmo episódio e **preenche sozinho o campo "Vídeo Relacionado" (*Related Video*) do Short no YouTube Studio**!
4. Resultado: Todo espectador que assistir ao Short verá um botão clicável na parte inferior da tela levando direto para o vídeo de 8–28 minutos (onde estão os anúncios *mid-roll* de alto RPM).

---

## Parte 6: Plano de Implementação Sugerido em `src/autoclips/`

Se você quiser implementar essa automação agora ou em etapas, a arquitetura encaixa perfeitamente nos arquivos atuais:

1. **Novo módulo `src/autoclips/studio.py` (~180 linhas)**:
   - `login_studio(conta: str)`: abre o Google Chrome real com `user_data_dir = SECRETS / "perfis" / conta` em `https://studio.youtube.com` e `https://www.tiktok.com/tiktokstudio` para o usuário logar uma única vez.
   - `youtube_studio_upload(corte: dict, textos: dict, conta: str, cfg: dict) -> str`: abre o perfil persistente da conta, acessa `/channel/<id>/videos/upload?d=ud`, envia o `.mp4` e a miniatura, preenche título, descrição, tags, marca *"Não é conteúdo para crianças"*, vincula o *Vídeo Relacionado* (se houver vídeo longo do mesmo episódio), agenda para `corte["agendado_para"]` (ou publica imediato) e devolve o link do vídeo.
   - `tiktok_studio_upload(corte: dict, textos: dict, conta: str, cfg: dict) -> str`: abre `tiktok.com/tiktokstudio/upload` no mesmo perfil persistente, sobe o `.mp4`, preenche a legenda e agenda/publica.
2. **Atualização em `src/autoclips/publish.py`**:
   - Aceitar `modo: studio` e `modo: hibrido` além de `api` e `manual`.
   - Adicionar um `threading.Lock()` por perfil de navegador para nunca abrir duas instâncias do Chrome no mesmo `user_data_dir` simultaneamente.
3. **Herança por Nicho em `src/autoclips/config.py`**:
   - Criar `cfg_do_nicho(cfg: dict, nicho: str) -> dict` que devolve uma visão do `cfg` onde `edicao`, `publicacao`, `agenda` e `formatos` mesclam os padrões globais com as sobrescritas de `cfg["nichos"][nicho]`.
4. **Seletor de Canal/Nicho e Botão de Login Studio em `src/autoclips/app.py` e `__init__.py`**:
   - Novo comando CLI: `uv run autoclips login-studio <conta>`.
   - Filtro por nicho no topo da interface web (`/?nicho=negocios`) e botão **"Postar pelo YouTube Studio"** na revisão/agenda.
