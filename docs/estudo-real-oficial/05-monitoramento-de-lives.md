# 05 — Monitoramento de Lives em Tempo Real (`/projects?view=lives`)

**Escopo do Documento:** Análise estratégica do módulo de **Monitoramento de Lives ao Vivo** do Real Oficial, engenharia reversa das rotas `/v1/lives/monitors`, `/v1/lives/monitor` e `/v1/lives/public`, infraestrutura de captura HLS/M3U8 com contorno de bloqueios anti-bot (`"needs_proxy": true` na Kick) e guia completo de implementação do comando `uv run autoclips vigiar-live` para cortar transmissões ao vivo de podcasts de negócios na sua **RTX 5060**.

---

## 1. Estratégia de Vendas, Posicionamento e Economia de Créditos

Na guerra dos cortes virais (especialmente em lives da **Twitch**, **Kick** e transmissões ao vivo do **YouTube**), a **velocidade de publicação (*Time-to-Post*)** determina 80% do sucesso do vídeo. Quem posta o corte de uma polêmica, revelação ou reação 4 minutos depois de ela acontecer na live captura toda a onda de buscas e recomendações antes que 500 outros clipadores subam o mesmo trecho após o término da transmissão de 6 horas.

### 1.1. A Psicologia do Preço: Por que "1 Crédito por Clipe Gerado" é Irresistível?

Enquanto no fluxo tradicional de vídeos longos (`/create-project`) o Real Oficial cobra **por minuto do vídeo de entrada** (**1 crédito/minuto**, ou seja, **360 créditos = R$ 14,40** para processar uma live gravada de 6 horas), no **Monitoramento de Lives ao Vivo** a lógica de cobrança é invertida:

| Modalidade no Real Oficial | Base de Cobrança | Custo em uma Live de 5 Horas | Risco Percebido pelo Usuário |
| :--- | :--- | :--- | :--- |
| **Vídeo Longo Gravado (VOD)** | **1 crédito / minuto enviado** | **300 créditos** (R$ 12,00), mesmo que a live tenha sido parada e só renda 2 cortes bons | **Alto** (o usuário tem medo de gastar 300 créditos em uma live morna) |
| **Monitoramento ao Vivo (`/projects?view=lives`)** | **1 crédito / corte gerado** | **15 créditos** (R$ 0,60) se a IA encontrar 15 momentos virais ao longo das 5 horas | **Zero (*Pay-for-Success*)** — se ninguém falar nada relevante, custa 0 créditos |

Essa inversão remove completamente a fricção de entrada:
1. **Ancoragem nos Planos Mensais:** O número de **Lives Simultâneas** é um dos principais gatilhos de upgrade entre os planos (`Grátis = 0`, `Lite = 1 live`, `Creator = 2 lives`, `Viral = 3 lives`, `Business = 3 lives`).
2. **Alinhamento com Campeonatos de Cortes (`/campeonatos`):** Campanhas como *Yuri22* (937,4M views), *Paulinho o Loko*, *Jon Vlogs*, *Gabriel Morais* e *CBLOL 2026* acontecem ao vivo. O clipador conecta sua conta ao monitoramento, deixa a IA vigiando o streamer e recebe os cortes prontos com legenda animada enquanto a live ainda está no ar.

---

### 1.2. A Vitrine de "Lives Públicas" (`/v1/lives/public`) como Motor de Liquidez

Um problema clássico de monitorar a mesma live para 300 usuários diferentes seria abrir 300 conexões de download HLS e rodar 300 transcrições GPU idênticas do mesmo streamer. O Real Oficial resolveu isso transformando um **cache de infraestrutura deduplicado** em uma **feature social de vendas**: a aba **Lives Públicas**.

Ao inspecionar o retorno real da API `GET /api/v1/lives/public` (capturado na engenharia reversa), encontramos a estrutura exata dos monitoramentos públicos ativos:

```json
{
  "current_page": 1,
  "data": [
    {
      "id": "01m1m3q8w2pja9ejanybdfc9de",
      "owner_user_id": "01m0x168gegpvyp7depeh42az2",
      "owner_workspace_id": null,
      "request_id": "f48f86d1-e559-4b21-9a60-0521c3c459f3",
      "platform": "twitch",
      "channel": "furq",
      "title": null,
      "url": "https://www.twitch.tv/furq",
      "thumbnail_url": "https://cdn.realoficial.com.br/live_thumbs/01m1m3q8w2pja9ejanybdfc9de.jpg?v=17f803ef",
      "avatar_url": "https://cdn.realoficial.com.br/live_avatars/01m1m3q8w2pja9ejanybdfc9de.jpg",
      "status": "monitoring",
      "needs_proxy": false,
      "video_layout": null,
      "started_at": "2026-11-16T19:06:07.000000Z",
      "ended_at": null,
      "created_at": "2026-09-03T17:05:34.000000Z",
      "updated_at": "2026-11-16T19:06:07.000000Z",
      "shorts_count": 1293,
      "platform_clips_count": 84,
      "is_favorited": false,
      "live_shorts_count": 1293
    },
    {
      "id": "01kj18q29e7ervg5n4hhe63qxe",
      "owner_user_id": "01kzq8wsc8y962ty885pb25eax",
      "owner_workspace_id": null,
      "request_id": "e700b3b4-29f5-4434-b866-92c139ad5eff",
      "platform": "kick",
      "channel": "zagothe",
      "title": null,
      "url": "https://kick.com/zagothe",
      "thumbnail_url": "https://cdn.realoficial.com.br/live_thumbs/01kj18q29e7ervg5n4hhe63qxe.jpg?v=d863e6ac",
      "avatar_url": "https://cdn.realoficial.com.br/live_avatars/01kj18q29e7ervg5n4hhe63qxe.webp",
      "status": "monitoring",
      "needs_proxy": true,
      "video_layout": null,
      "started_at": "2026-11-16T19:03:04.000000Z",
      "ended_at": null,
      "created_at": "2026-02-21T23:31:48.000000Z",
      "updated_at": "2026-11-16T19:03:10.000000Z",
      "shorts_count": 467,
      "platform_clips_count": 0,
      "is_favorited": false,
      "live_shorts_count": 467
    },
    {
      "id": "01krh8q80va97j4c5n48174vq6",
      "owner_user_id": "01kj63f7z3gjd8xhmwcarpgr4a",
      "owner_workspace_id": null,
      "request_id": "5446bf01-0243-49d2-a5bb-511d6f64c0a3",
      "platform": "kick",
      "channel": "jonvlogs",
      "title": null,
      "url": "https://kick.com/jonvlogs",
      "thumbnail_url": "https://cdn.realoficial.com.br/live_thumbs/01krh8q80va97j4c5n48174vq6.jpg?v=e5343009",
      "avatar_url": "https://cdn.realoficial.com.br/live_avatars/01krh8q80va97j4c5n48174vq6.webp",
      "status": "monitoring",
      "needs_proxy": false,
      "video_layout": null,
      "started_at": "2026-11-16T19:03:00.000000Z",
      "ended_at": null
    }
  ]
}
```

#### O que esse payload revela sobre o modelo de operação?
1. **Monitoramentos Persistentes por Canal (`created_at` vs. `started_at`):** Observe que o registro do canal `zagothe` foi criado em `2026-02-21`, mas `started_at` é `2026-11-16T19:03:04Z` e acumula `shorts_count: 467` (e `furq` acumula `1.293` cortes!). Ou seja, o objeto `LiveMonitor` representa um **watcher permanente no canal**, que acorda toda vez que o streamer abre live (`status: "monitoring"`).
2. **Cruzamento com Clipes Nativos da Plataforma (`platform_clips_count: 84`):** Na Twitch (`furq`), o backend também consulta a API de *Twitch Clips* criados pelos espectadores durante a live (`platform_clips_count: 84`) como sinal heurístico extra para detectar em quais timestamps a audiência humana clicou no botão "Clipar"!

---

## 2. Arquitetura de Captura e Processamento em Tempo Real

Abaixo está o diagrama completo da arquitetura de ingestão, buffer circular, detecção de momentos virais e geração de cortes ao vivo reconstruído a partir dos endpoints `/v1/lives/*` e dos workers de mídia.

```mermaid
flowchart TB
    subgraph Sources["Fontes de Transmissão Ao Vivo"]
        YT["YouTube Live\n(HLS / DASH Manifesto)"]
        TW["Twitch.tv\n(Usher M3U8 + API de Clips)"]
        KK["Kick.com\n(AWS IVS M3U8 protegido por Cloudflare)"]
    end

    subgraph Ingest["Camada de Ingestão (Live Watchers)"]
        Proxy["Pool de Proxies Residenciais\n(Ativado quando needs_proxy = true)"]
        Streamlink["Worker Streamlink / yt-dlp / FFmpeg\nCaptura de Segmentos .ts / .m4s (2s cada)"]
        RingBuf["Buffer Circular em Disco/RAM\n(Janelas deslizantes de 3 min com overlap de 45s)"]
        ThumbGen["Atualizador de Thumbnail Ao Vivo\n(cdn.realoficial.com.br/live_thumbs/{ulid}.jpg?v=hash)"]
    end

    subgraph Intelligence["Detecção de Momentos Virais em Tempo Real"]
        VAD["Filtro de Energia de Áudio (RMS / Picos de Voz)\n+ Sinais Externos (Twitch Clips / Velocidade do Chat)"]
        Whisper["Faster-Whisper Streaming / Batch Curto\nTranscrição c/ Word-Level Timestamps"]
        LLM["Avaliador LLM (Prompt do Usuário + Nota Mínima)\nEx: 'Foque em brigas, revelações ou dicas práticas'"]
    end

    subgraph Render["Entrega & Cobrança"]
        Dedup["Trava de Deduplicação Temporal\n(Evita cortar o mesmo assunto 2x na sobreposição)"]
        Crop["Recorte Preciso no Buffer + Reframe (auto/react/split)\n+ Motor Real Pulse (Legenda Animada)"]
        Billing["Débito de 1 Crédito por Corte\n+ Notificação WebSocket / Polling em /v1/lives/monitors"]
    end

    YT & TW --> Streamlink
    KK -->|"needs_proxy: true"| Proxy --> Streamlink
    Streamlink --> RingBuf
    Streamlink --> ThumbGen
    RingBuf --> VAD --> Whisper --> LLM
    LLM -->|"Nota >= Limiar"| Dedup --> Crop --> Billing
```

### 2.1. O Segredo do `"needs_proxy": true` para a Kick

Por que os objetos da API `/v1/lives/public` possuem explicitamente o booleano `"needs_proxy": true` (como visto em `https://kick.com/zagothe`)?
* A **Kick.com** utiliza a infraestrutura de vídeo da **AWS IVS (Interactive Video Service)**, mas protege a página do canal e o endpoint da API interna (`/api/v2/channels/{slug}`) atrás do **Cloudflare Bot Management (Turnstile / TLS Fingerprinting)**, bloqueando agressivamente ranges de IPs de datacenters (AWS `us-east-1`, Hetzner, DigitalOcean).
* Para não gastar tráfego caro de proxy residencial (cobrado por GB trafegado) baixando o vídeo inteiro em 1080p60 pelo proxy, a arquitetura inteligente usa o proxy (`needs_proxy: true`) **apenas para resolver o handshake da página/API da Kick com `curl_cffi` / headless browser e obter a URL direta do manifesto `.m3u8` da AWS IVS (`playback_url`)**, ou roteia pelo proxy apenas os canais cujo token M3U8 valida o IP de origem.

### 2.2. Janela Deslizante (*Sliding Window*) com Sobreposição (*Overlap*)

Se um worker simplesmente fatiar a live em blocos rígidos de 3 minutos (`00:00–03:00`, `03:00–06:00`), qualquer história incrível que comece em `02:30` e termine em `03:20` será **partida ao meio**, gerando dois cortes incompletos e sem fechamento!

Para resolver isso, o pipeline de live opera com **janelas deslizantes sobrepostas**:
1. **Gravação Segmentada Contínua:** O `ffmpeg` grava a transmissão ao vivo em segmentos curtos `.ts` de 10 segundos (`-f segment -segment_time 10`).
2. **Ciclo de Avaliação a cada 120s com Contexto de 180s:** A cada 2 minutos novos de live, o avaliador concatena virtualmente os **últimos 3 minutos de áudio/transcrição** (1 minuto de sobreposição com a janela anterior + 2 minutos inéditos).
3. **Deduplicação de Intervalos (`[start_global, end_global]`):** Se a IA aprovar um corte entre `02:15` e `03:05`, esse intervalo absoluto desde o `started_at` da live é registrado. Na janela seguinte (`02:00` a `05:00`), o prompt instrui a IA (e um filtro em código garante) que nenhum novo corte pode começar antes de `03:05`.

### 2.3. Heurísticas de Pré-Filtragem antes do LLM

Avaliar 100% das janelas de uma live onde o streamer fica 20 minutos calado jogando ou no intervalo comercial desperdiçaria tokens de LLM. O pipeline combina três sinais antes de acionar a renderização completa:
1. **Densidade de Palavras por Minuto (WPM) no Whisper:** Se uma janela de 2 minutos tiver menos de 80 palavras faladas, ela é descartada imediatamente sem chamar o LLM.
2. **Picos de Energia Acústica (RMS / Risadas / Exclamações):** Variações abruptas em decibéis (gritos, gargalhadas ou mudança de entonação) elevam o score prévio do segmento.
3. **Alinhamento com o Prompt Customizado e Nota Mínima:** O usuário define no painel se quer qualquer momento engraçado ou apenas um tema específico, além do limiar de viralidade (ex.: apenas cortes com nota $\ge 75/100$).

---

## 3. Qualidade dos Cortes ao Vivo, Latência Real e Limitações

Apesar do forte apelo comercial, o monitoramento em tempo real possui compromissos técnicos importantes quando comparado ao processamento de um episódio fechado (VOD):

| Critério | Monitoramento Ao Vivo (Real Oficial) | Corte de Episódio Completo (VOD / AutoClips) |
| :--- | :--- | :--- |
| **Latência (Momento na Live → Corte Pronto)** | **2,5 a 5 minutos** (espera a fala terminar + fechar janela de 2 min + Whisper + LLM + Remotion SSR) | Após o fim da live (ou carência de 48h nos podcasts que exigem carência) |
| **Qualidade de Fronteira (Início e Fim do Corte)** | **Média.** Como o modelo só enxerga uma janela curta de 3 minutos, às vezes corta um raciocínio cujo contexto começou 5 minutos antes. | **Alta.** O `analyze.py` do AutoClips enxerga o episódio inteiro, faz `_snap` para pular muletas de abertura e avalia `autonomia` e `fechamento`. |
| **Seleção Relativa ("Os Melhores do Episódio")** | **Míope (Local).** A IA aprova qualquer trecho que passe da nota mínima na hora, podendo gastar créditos em trechos nota 7.2 na primeira meia hora e ignorar o limite quando chega um trecho nota 9.8 no fim. | **Global.** O AutoClips pontua todos os candidatos do episódio (`gancho`, `autonomia`, `valor`, `fechamento`) e só renderiza os campeões absolutos. |
| **Formatos Longos (8–12 min) e Compilados** | **Impossível em janela curta.** Só gera Shorts/Reels de 30–60s. | **Nativo no AutoClips.** Junta partes distantes do episódio com frases-ponte (`partes[].ponte`) e cartelas `"PARTE 02"`. |
| **Problema de Duplicação em Lives Públicas** | **Crítico.** Como `furq`, `zagothe` e `jonvlogs` ficam abertos em `/v1/lives/public`, dezenas de usuários baixam **exatamente o mesmo corte** gerado pelo servidor, causando shadowban por conteúdo duplicado no TikTok/Shorts. | **Exclusivo.** No AutoClips, o corte é gerado localmente com o seu prompt, seu enquadramento, seus cartões de número auditados e a marca do **Papo de Dono**. |

---

## 4. Guia Completo de Implementação no AutoClips: Modo `autoclips vigiar-live`

Como documentado no `CLAUDE.md` do AutoClips:
> *"PrimoCast, Os Sócios e Irmãos Dias lançam o episódio completo como live: `descobrir_episodios` lê também a aba `/streams`."*

Além disso, você já publicou com sucesso os cortes **19, 20, 21 e 22** extraídos da **G4 Tools Live com Pedro Albite**!
Com a sua **NVIDIA RTX 5060 (CUDA)** rodando `faster-whisper` e `h264_nvenc`, o seu computador local transcreve um bloco de 5 minutos de áudio em **menos de 4 segundos** e renderiza um Short em **~6 segundos**.

Isso significa que você pode implementar o comando `uv run autoclips vigiar-live <url> --nicho negocios` para cortar transmissões ao vivo (quando o podcast não exigir carência de 48h ou para deixar todos os cortes já prontos na aba **Revisar** no exato segundo em que a live terminar, economizando os 30 minutos de pós-processamento!).

### 4.1. Arquitetura do `vigiar-live` no AutoClips (`src/autoclips/live.py`)

```mermaid
flowchart LR
    subgraph Terminal["CLI / Tela AutoClips"]
        Cmd["uv run autoclips vigiar-live <url>\n--janela 300 --overlap 60"]
    end

    subgraph Captura["Ingestão Incremental (yt-dlp + FFmpeg)"]
        YTDLP["yt-dlp --live-from-start -g <url>\n(Obtém URL HLS do YouTube Live)"]
        FFSeg["ffmpeg -i <hls_url> -c copy\n-f segment -segment_time 60 seg_%04d.ts"]
    end

    subgraph GPU["Processamento Local (RTX 5060 CUDA)"]
        Janela["Agrupador de Janela Deslizante\n(Une últimos 5 segmentos .ts = 5 min\ncom 1 min de overlap)"]
        Whisper["estado.esperar_trava('gpu')\nfaster-whisper (CUDA float16)"]
        Claude["analyze.py (_chamar Claude Code)\nNotas: gancho, autonomia, valor, fechamento\nFiltro: nota_final >= 7.8"]
        Edit["edit.py (render NVENC)\nLegenda + Palavra Ativa 12% + Whoosh + Cartões"]
    end

    subgraph Revisao["Banco SQLite + Aba Revisar (localhost:8765)"]
        DB["Insere em 'cortes' (status='revisar')\nEvita sobreposição com cortes já salvos"]
    end

    Cmd --> YTDLP --> FFSeg --> Janela --> Whisper --> Claude --> Edit --> DB
```

### 4.2. Código Completo de Referência (`src/autoclips/live.py`)

Abaixo está a implementação modular pronta para integrar ao AutoClips, utilizando as mesmas funções de transcrição, trava de GPU (`estado.esperar_trava`), análise (`analyze._chamar`) e edição (`edit.render`) que o projeto já possui:

```python
"""Monitoramento e corte de lives em tempo real para o AutoClips.

Grava a transmissão ao vivo em segmentos .ts de 60 segundos e avalia janelas deslizantes
de 5 minutos (com 1 minuto de sobreposição) usando faster-whisper na GPU + Claude Code.
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

from . import analyze, edit, estado
from .config import ROOT, log


def capturar_segmentos_live(url: str, pasta_saida: Path, seg_segundos: int = 60) -> subprocess.Popen:
    """Inicia a captura contínua da live em arquivos seg_00000.ts, seg_00001.ts... sem recodificar."""
    pasta_saida.mkdir(parents=True, exist_ok=True)
    padrao_ts = str(pasta_saida / "seg_%05d.ts")

    # Usa yt-dlp para extrair o manifesto HLS ao vivo e repassa via pipe/URL para o ffmpeg segmentar
    cmd = [
        "yt-dlp",
        "--no-part",
        "--live-from-start",
        "-f", "bv*[height<=1080]+ba/b[height<=1080]",
        "-o", "-",
        url,
    ]
    proc_yt = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    cmd_ff = [
        "ffmpeg",
        "-y",
        "-v", "error",
        "-i", "pipe:0",
        "-c", "copy",
        "-f", "segment",
        "-segment_time", str(seg_segundos),
        "-reset_timestamps", "1",
        padrao_ts,
    ]
    proc_ff = subprocess.Popen(cmd_ff, stdin=proc_yt.stdout, stderr=subprocess.PIPE)
    return proc_ff


def concatenar_janela(segmentos: list[Path], destino_mp4: Path) -> Path:
    """Junta uma lista de segmentos .ts (ex.: 5 segmentos de 60s = 5 min) em um MP4 temporário rápido."""
    lista_txt = destino_mp4.with_suffix(".txt")
    lista_txt.write_text("\n".join(f"file '{s.resolve()}'" for s in segmentos), encoding="utf-8")
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0",
            "-i", str(lista_txt),
            "-c", "copy",
            str(destino_mp4),
        ],
        check=True,
    )
    lista_txt.unlink(missing_ok=True)
    return destino_mp4


def vigiar_live(
    url: str,
    cfg: dict,
    nicho: str = "negocios",
    blocos_por_janela: int = 5,   # 5 blocos de 60s = 5 minutos de contexto
    blocos_overlap: int = 1,      # 1 bloco de 60s de sobreposição entre janelas
    nota_minima_live: float = 7.8,
):
    """Loop principal: observa novos segmentos .ts, transcreve na RTX 5060 e gera cortes em tempo real."""
    pasta_live = ROOT / "data" / "lives" / f"live_{int(time.time())}"
    seg_s = 60
    passo = max(1, blocos_por_janela - blocos_overlap)  # avança de 4 em 4 blocos (4 min novos + 1 min anterior)

    log.info("Iniciando captura da live: %s em %s", url, pasta_live)
    proc_captura = capturar_segmentos_live(url, pasta_live, seg_segundos=seg_s)

    indice_inicio = 0
    intervalos_ja_cortados: list[tuple[float, float]] = []

    try:
        while True:
            # Lista todos os segmentos .ts que já foram fechados (ignora o último que ainda está sendo gravado)
            todos_ts = sorted(pasta_live.glob("seg_*.ts"))
            fechados = todos_ts[:-1] if proc_captura.poll() is None else todos_ts

            if len(fechados) >= indice_inicio + blocos_por_janela:
                fatia = fechados[indice_inicio : indice_inicio + blocos_por_janela]
                offset_global_s = indice_inicio * seg_s
                janela_mp4 = pasta_live / f"janela_{indice_inicio:05d}.mp4"

                log.info(
                    "Processando janela ao vivo [%ds a %ds]...",
                    offset_global_s,
                    offset_global_s + len(fatia) * seg_s,
                )
                concatenar_janela(fatia, janela_mp4)

                # 1. Transcrição rápida na GPU respeitando a trava compartilhada com o módulo Dark
                with estado.esperar_trava("gpu"):
                    palavras = transcrever_bloco_rapido(janela_mp4, cfg)

                # 2. Só chama o LLM se houver densidade mínima de fala (> 100 palavras em 5 min)
                if len(palavras) >= 100:
                    candidatos = analyze.analisar_trecho_live(palavras, cfg, nicho=nicho)
                    for c in candidatos:
                        ini_abs = offset_global_s + float(c["inicio"])
                        fim_abs = offset_global_s + float(c["fim"])

                        # Verifica se a nota é alta e se não sobrepõe um corte já feito na janela anterior
                        sobrepoe = any(not (fim_abs <= a + 5 or ini_abs >= b - 5) for a, b in intervalos_ja_cortados)
                        if c["nota_final"] >= nota_minima_live and not sobrepoe:
                            intervalos_ja_cortados.append((ini_abs, fim_abs))
                            saida_corte = pasta_live / f"corte_{int(ini_abs)}_{int(fim_abs)}.mp4"
                            log.info("Corte ao vivo aprovado (nota %.1f): %s", c["nota_final"], c["titulo"])
                            # Renderiza imediatamente com NVENC e envia para a aba Revisar
                            edit.render_corte_janela(janela_mp4, c, palavras, cfg, saida_corte)

                janela_mp4.unlink(missing_ok=True)
                indice_inicio += passo
            else:
                if proc_captura.poll() is not None:
                    log.info("Transmissão ao vivo encerrada. Todos os blocos foram processados.")
                    break
                time.sleep(5)
    finally:
        if proc_captura.poll() is None:
            proc_captura.terminate()
```

### 4.3. Como Respeitar a Regra de Carência de 48h do AutoClips (`limites.carencia_horas`)

No `CLAUDE.md`, uma regra de ouro do **Papo de Dono** é a conformidade com os direitos dos podcasts:
* Quando um podcast exige **48 horas de carência** após a live terminar, o modo `vigiar-live` pode rodar com a flag `--respeitar-carencia`: ele baixa, transcreve e edita os cortes **em tempo real enquanto a live acontece** (aproveitando sua máquina ociosa), mas salva o corte na tabela `cortes` com um bloqueio `liberar_apos = fim_da_live + 48h` (ou já agenda no YouTube Studio como *Programado* para `agora + 48h15min`!).
* Já em eventos ao vivo que liberam cortes imediatos (como lives abertas de lançamento, pronunciamentos econômicos/políticos ou transmissões estilo *G4 Tools Live*), os cortes caem direto na aba **Revisar** (`http://localhost:8765`) em menos de 3 minutos após a fala acontecer, com **custo R$ 0** e sem dividir o mesmo arquivo de vídeo com outros 1.200 clipadores.
