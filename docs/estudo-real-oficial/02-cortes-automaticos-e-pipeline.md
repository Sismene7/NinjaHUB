# 02. Cortes Automáticos de Vídeos Longos e Pipeline de Processamento

**Módulos analisados:** `/dashboard` (aba *Cortes*), `/create-project`, `/projects`  
**APIs mapeadas:** `POST /v1/createShorts`, `POST /v1/videoMetadata`, `/v1/projects`, `/v1/project-video-uploads`, `/v1/imported-video-uploads`, `/v1/fastpass/me`, `/v1/fastpass/skip-queue`, `https://cdn.realoficial.com.br/fastpass/metrics.json`  
**Pacotes JS analisados:** `0dslknccdr5ya.js`, `13kf0am517k7r.js`, `1gj1r8io645_8.js`, `0c79ygvt48yja.js`

---

## 1. Visão Geral e Posicionamento da Feature

O gerador de **Cortes Automáticos** é o produto-chefe (*core product*) que deu origem ao Real Oficial. A proposta é simples e direta:
> *"Cole o link. A gente faz o resto. YouTube, Twitch, Kick ou Google Drive. Em poucos minutos seus cortes ficam prontos, com legenda e rosto enquadrado."*

### 1.1. Estratégia de Vendas e Ativação no Módulo de Cortes
* **Eliminação de Fricção na Entrada**: Na página inicial (`/dashboard`), a aba `Cortes` tem um único campo de texto e o aviso tranquilizador: *"Enter mostra o plano. Nada é gerado sem você confirmar."* Isso aumenta drasticamente a taxa de usuários que colam um link para testar.
* **TTFC (*Time-To-First-Clip*)**: No objeto `/api/v1/user`, existe a flag `"eligible_for_ttfc": true` e `"ttfc_used": false`. No primeiro projeto de um usuário novo, o sistema ativa o modo `ttfc: true` no payload de `/v1/createShorts`. Em vez de esperar o vídeo inteiro de 2 horas ser processado para mostrar resultados, o pipeline prioriza e entrega os **primeiros cortes em poucos instantes** para gerar o efeito *"Uau"* imediato enquanto o usuário ainda está com a aba aberta.
* **FastPass (Fila Gratuita Patrocinada vs. Fura-Fila Pago)**:
  * Quando o usuário não tem créditos ou está em eventos promocionais, ele entra na fila do **FastPass** (`/v1/fastpass/me`).
  * O frontend faz polling a cada **10 segundos** (`FASTPASS_METRICS_POLL_MS = 10000`) no arquivo estático `https://cdn.realoficial.com.br/fastpass/metrics.json` (que contém o estado global `projects` e `slots` da fila em CDN para não sobrecarregar o banco do Laravel!) e a cada **20 segundos** em `/v1/fastpass/me`.
  * **Gatilho de Monetização**: Vídeos processados de graça pelo FastPass recebem obrigatoriamente a marca d'água do evento patrocinador, e o usuário vê um botão para furar a fila (`POST /v1/fastpass/skip-queue` ou reenviar com `use_own_credits: true`).

---

## 2. Fluxo Completo do Usuário e Parâmetros de Criação (`/create-project`)

```mermaid
sequenceDiagram
    participant U as Usuário (Browser)
    participant FE as Next.js Frontend
    participant API as Laravel API (/v1/*)
    participant S3 as AWS S3 / Cloudflare CDN
    participant W as Workers GPU (Whisper + LLM + Remotion/FFmpeg)

    U->>FE: Cola URL (YouTube/Twitch/Kick/Drive/Instagram) ou escolhe Arquivo Local
    alt URL Externa
        FE->>API: POST /v1/videoMetadata { url }
        API-->>FE: Título, Duração, Thumbnail, Resolução
    else Upload de Arquivo Local (Assinantes / Com Créditos)
        FE->>FE: Extrai duração e thumbnail via <video> no browser
        FE->>API: Solicita URL pré-assinada (/v1/project-video-uploads)
        FE->>S3: PUT arquivo direto no S3/R2 (até 10 GB)
    end
    U->>FE: Configura Intervalo (timeRange), Layout, Legenda, Prompt, Auto-CTA, Dublagem, Launcher
    FE->>API: POST /v1/createShorts (Payload completo)
    API->>W: Enfileira Job (Prioridade Alta se Assinante/TTFC, Fila FastPass se Grátis)
    W->>W: Download -> Transcrição -> Seleção LLM (Nota Viralidade) -> Face Tracking -> Render
    W->>S3: Salva cortes MP4 + Previews + Metadados
    FE->>API: Polling /v1/projects -> Exibe cortes com Nota de Viralidade, Título e Transcrição
```

### 2.1. Engenharia Reversa do Payload de `POST /v1/createShorts`
No pacote `0dslknccdr5ya.js`, encontramos a função exata que monta o payload enviado para `POST /v1/createShorts`. Abaixo estão todos os campos suportados pelo backend:

```json
{
  "url": "https://www.youtube.com/watch?v=...",
  "title": "Título do Vídeo Original",
  "video_type": "shorts",
  "aspect_ratio": "vertical",
  "clipDuration": "auto",
  "startTime": 600,
  "endTime": 2400,
  "layout": "auto",
  "editorTemplate": null,
  "layoutTemplate": null,
  "ignoreCaptions": false,
  "captionFont": "Montserrat",
  "captionTemplate": {
    "id": "surprise",
    "style": "random",
    "config": {
      "fontFamily": "Montserrat"
    }
  },
  "emojisEnabled": true,
  "autoCta": true,
  "cta": { ... },
  "autoEdit": true,
  "autopilotLauncherId": "01m...",
  "autoThumbnail": true,
  "target_languages": ["es", "en"],
  "dub_languages": ["en"],
  "dub_voice_consent": true,
  "uploadedDuration": 3600,
  "uploadedThumbnail": "https://cdn.realoficial.com.br/...",
  "prompt": "Foque nos momentos sobre vendas e gestão",
  "useMyCredits": true,
  "use_own_credits": true,
  "ttfc": true
}
```

### 2.2. Detalhamento Técnico de Cada Parâmetro
1. **`url` e `uploadedDuration` / `uploadedThumbnail`**:
   * Aceita links do YouTube, Twitch, Kick, Instagram ou Google Drive.
   * Quando o usuário faz upload direto para `cdn.realoficial.com.br` ou `realoficial.s3`, o frontend extrai `uploadedDuration` e `uploadedThumbnail` via HTML5 Video no próprio navegador antes de chamar `/v1/createShorts`.
   * Se o frontend falhar em enviar `uploadedDuration`, ele dispara um alerta ao Sentry:
     > `"createShorts (onboarding): upload direto sem uploadedDuration (backend cairá no ffprobe)"`
   * Isso revela que o backend evita baixar o arquivo inteiro de 10 GB na instância web do Laravel apenas para saber a duração e cobrar os créditos: ele confia nos metadados pré-extraídos ou roda `ffprobe` remoto como fallback.
2. **`startTime` e `endTime` (`timeRange`)**:
   * Permite selecionar apenas uma janela do vídeo (ex.: do minuto 10 ao minuto 40).
   * O cálculo de créditos no frontend (`Math.round((t[1] - t[0]) / 60)`) mostra que a cobrança de **1 crédito por minuto** incide apenas sobre o trecho selecionado (`endTime - startTime`), e não sobre o vídeo completo!
3. **`clipDuration`**:
   * Pode ser `"auto"` (a IA decide o tamanho ideal de cada corte conforme o arco completo do raciocínio) ou durações fixas em segundos (ex.: `"30"`, `"60"`, `"90"`).
4. **`layout` vs. `editorTemplate` vs. `layoutTemplate` (`brandKit`)**:
   * Se o usuário escolher um layout padrão (`auto`, `single`, `center`, `split`, `react`, `gaming`), vai no campo `layout`.
   * Se escolher um template customizado do editor (`/templates`), vai serializado em `editorTemplate`.
   * Se aplicar um **Brand Kit**, vai em `layoutTemplate`.
5. **`captionTemplate` (Modo `"surprise"` / `"random"`)**:
   * Além de permitir escolher qualquer um dos 320 templates do catálogo, existe o ID especial `"surprise"` (`style: "random"`), que sorteia estilos de legenda virais diferentes entre os cortes gerados.
6. **`autoCta` e `cta` (`serializeCtaSettings`)**:
   * Insere automaticamente um overlay/banner de Call-To-Action (ex.: *"Siga @papodedonocortes para mais cortes"*) durante o corte.
7. **`autoEdit`**:
   * Habilita cortes de pausas/silêncios, zoom dinâmico nos momentos de ênfase e efeitos automáticos.
8. **`autopilotLauncherId`**:
   * Conecta a geração diretamente a um **Launcher** (`/agendamento?view=launcher`). Assim que os cortes são gerados, os melhores já entram automaticamente na fila de postagem agendada do TikTok/YouTube/Reels sem intervenção manual!
9. **`autoThumbnail`**:
   * Gera capas automáticas para cada corte exportado.
10. **`target_languages` e `dub_languages`**:
    * Permite que um único vídeo em português já saia com legendas traduzidas em N idiomas (`target_languages`) e/ou áudio dublado com a voz clonada do falante (`dub_languages`), desde que `dub_voice_consent: true` seja aceito.

---

## 3. Pipeline Interno de Processamento, Seleção e Renderização

A partir dos endpoints (`/v1/media-transcriptions`, `/v1/projects`, `/v1/shorts/`, `/v1/renders`) e do código do editor Remotion (`35vt7ipidfc-9.js`), o pipeline de cortes opera em **two-stage rendering** (Rascunho Rápido + Renderização Final sob Demanda):

### Etapa 1: Ingestão e Transcrição (`Whisper` com Timestamps por Palavra)
* O vídeo é baixado pelo worker (usando `yt-dlp` + proxies residenciais para YouTube/Kick/Twitch).
* O áudio é extraído e transcrito gerando timestamps exatos **palavra por palavra** (essencial para o efeito karaokê/bump elástico do Real Pulse) e diarização de locutores (para saber quando trocar a câmera ou inverter a inclinação da legenda `tilted-3d`).

### Etapa 2: Segmentação Semântica e Nota de Viralidade (LLM)
* A transcrição com timestamps (junto com o `prompt` opcional do usuário) é enviada a um LLM que identifica os ganchos mais fortes, recorta os trechos autocontidos, gera um **título viral** e atribui uma **Nota de Viralidade (*Virality Score*)** a cada corte.
* Essa nota é usada inclusive pelo servidor MCP quando o usuário pede:
  > *"Renderize o corte com maior nota de viralidade do meu último projeto."*

### Etapa 3: Preview Instantâneo no Navegador via `@remotion/player` (Zero Custo de GPU Inicial!)
* **Segredo de Arquitetura e Economia de GPU**: Quando um projeto termina de processar e gera 15 ou 20 cortes, o Real Oficial **não precisa renderizar 20 arquivos MP4 finais pesados com todas as legendas After Effects/3D imediatamente**!
* Na listagem do projeto e no `/editor`, o navegador carrega o vídeo bruto recortado e renderiza as legendas animadas, molduras, Brand Kit e efeitos 3D **em tempo real no cliente usando `@remotion/player` + `WebCodecs` + `Three.js`**.
* Quando o usuário clica em **Exportar / Renderizar** (ou quando o `autopilotLauncher` / MCP solicita a renderização em `/v1/renders`), aí sim um worker Remotion SSR / FFmpeg renderiza o MP4 final com tudo "queimado" (*burned-in*) e salva na **Biblioteca (`/renders`)**.
* É exatamente por isso que, quando o usuário compra um pacote de créditos para remover a marca d'água, a plataforma avisa:
  > *"Os pacotes removem a marca d'água, mas só dos cortes exportados de novo depois da compra. Exporte outra vez para baixar sem ela."*

---

## 4. Análise de Qualidade, Pontos Fortes e Limitações

| Critério | Avaliação no Real Oficial | Comparativo com o AutoClips |
| :--- | :--- | :--- |
| **Velocidade Inicial (Percepção)** | **Excelente**: O uso de `TTFC` (entregar os primeiros cortes rápido) e preview em `@remotion/player` antes do render final dá sensação de rapidez. | O AutoClips já renderiza o MP4 final direto na RTX 5060 via `NVENC` (~7 min para um episódio de 2h inteiro). |
| **Qualidade de Seleção dos Cortes** | **Boa, porém genérica**: Usa nota única de viralidade + prompt opcional. Não possui memória histórica do que você aprovou ou rejeitou antes. | **AutoClips é superior para o seu canal**: O `analyze.py` do AutoClips avalia 4 notas separadas (`gancho`, `autonomia`, `valor`, `fechamento`), descarta se gancho/autonomia `< 6`, consulta o histórico de decisões do canal (`aprendizado.resumo`), gera 3 títulos por ângulo + 2 ganchos alternativos e audita números nos cartões (`cartoes.conferir`). |
| **Cortes Longos (16:9) e Compilados** | **Limitado**: O foco do `/v1/createShorts` é `video_type: "shorts"`. Não cria vídeos longos multi-partes com cartelas de transição (`PARTE 02` + frase-ponte) nem compilados multi-episódio por convidado. | **AutoClips é muito superior**: Já possui pipeline dedicado para longos 16:9 com legenda documental (`Captions.doc`), cartela + frase-ponte da IA, tarja de quem fala (`edit.imagem_tarja`) e gerador de **Compilados por pessoa** (`compilado.py`). |
| **Polimento de Áudio e Ritmo** | Possui `autoEdit`, mas focado em legendas visuais. | O AutoClips trata a voz (`edicao.limpar_voz`), corta pausas (`0,35s` no curto, `0,6s` no longo), dá zoom nas emendas espaçadas (`espacar_pulos`) e aplica efeito *whoosh* no gancho (`edit.efeito_no_gancho`). |

---

## 5. O Que Implementar no AutoClips a Partir Deste Módulo

1. **Seletor de Intervalo (`--inicio` / `--fim` ou `timeRange` na interface web)**:
   * Às vezes um episódio de 3 horas tem 40 minutos iniciais de bate-papo aleatório ou patrocinadores antes de entrar no assunto de negócios. Permitir informar `inicio` e `fim` na aba **Cortar** economiza tempo de transcrição e evita cortes fora de pauta.
2. **Modo TTFC (*Time-To-First-Clip*) na Rodada Local**:
   * Atualmente, o AutoClips baixa o episódio, transcreve tudo, analisa tudo e depois renderiza os cortes. Se na etapa de renderização (`pipeline.py`) os cortes forem renderizados **em ordem decrescente de nota final** (do maior score para o menor), o primeiro corte já aparece pronto na aba **Revisar** em menos de 1 minuto após a análise da IA, permitindo que você já comece a revisar enquanto a RTX 5060 termina de renderizar os demais!
3. **Autopilot / Agendamento Direto ao Aprovar**:
   * O você já tem o `agendar_no_youtube: true` no `config.yaml`, mas pode adicionar o conceito de **Launcher** (fila automática de horários por plataforma) para que, ao aprovar 5 cortes de uma vez na aba **Revisar**, cada um ocupe automaticamente o próximo slot livre da agenda (`12h`, `18h`, `21h`).
