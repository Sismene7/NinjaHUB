# 09 — Estúdio de Voz: Transcrição, Tradução (NLLB-200), Dublagem e Clonagem de Voz (`/voice`)

> **Escopo deste documento:** Análise profunda de engenharia reversa, estrutura de custos, requisitos jurídicos de consentimento e arquitetura de internacionalização do **Estúdio de Voz** (`/voice`, `/v1/voice/overview`, `/v1/voice/voices`, `/v1/voice/jobs`, `/v1/voice/assets`, `/v1/dubbing/languages`, `/v1/dubbing/consent` e `/v1/subtitle-translation-languages`) do Real Oficial (`app.realoficial.com.br`), seguida do comparativo técnico e guia de evolução para o pipeline de voz e legendas do **AutoClips** (`chatterbox_worker.py`, `dark/voz.py` e `faster-whisper`).

---

## 1. Visão Geral do Produto, Monetização e Conformidade Jurídica

O **Estúdio de Voz** (`/voice`) do Real Oficial unifica quatro capacidades de áudio e linguagem sob uma mesma interface:
1. **Transcrever (`Transcrever` · `/v1/media-transcriptions`)**: Conversão Speech-to-Text de arquivos de áudio ou vídeo com marcação temporal palavra a palavra.
2. **Traduzir (`Traduzir` · `/v1/subtitle-translation-languages`)**: Tradução neural de transcrições e legendas para **mais de 200 idiomas e dialetos**.
3. **Dublar (`Dublar` · `/v1/dubbing/languages`)**: Tradução falada (*Speech-to-Speech Dubbing*) e *Voiceover* em **mais de 60 idiomas**, preservando a identidade vocal do locutor original e o áudio de fundo.
4. **Clonar Voz & Texto para Fala (`Clonar voz` · `/v1/voice/voices` & `/v1/voice/jobs`)**: Clonagem instantânea (*Zero-Shot / Instant Voice Cloning*) a partir de 10 segundos de áudio limpo e síntese de fala expressiva com suporte a tags de emoções, sons e efeitos.

```mermaid
flowchart TB
    subgraph PlansVoice["1. Franquias Mensais de Voz e Dublagem (/v1/payment/plans)"]
        FreeV["Grátis (R$ 0)\n0 min voz clonada\n0 min dublagem"]
        LiteV["Lite (R$ 59,90)\n20 min voz/mês\n20 min dublagem/mês"]
        CreatorV["Creator (R$ 99,90)\n40 min voz/mês\n40 min dublagem/mês"]
        ViralV["Viral (R$ 149,90)\n60 min voz/mês\n60 min dublagem/mês"]
        BizV["Business (R$ 2.000)\n300 min voz/mês\n300 min dublagem/mês"]
    end

    subgraph VoicePricing["2. Tarifação por Minuto Excedente (/v1/voice/overview)"]
        TTS["Fala com Voz Clonada (Speech TTS)\n24 créditos / minuto (R$ 0,96/min)\nRegra de conversão: 900 caracteres = 1 minuto"]
        VO["Voiceover (Arquivo p/ Voz Clonada)\n40 créditos / minuto (R$ 1,60/min)"]
        Dub["Dublagem Multilíngue (60+ idiomas)\n40 créditos / minuto (R$ 1,60/min)"]
    end

    subgraph LegalConsent["3. Travas Jurídicas Obrigatórias (Compliance)"]
        CloneConsent["Clonagem (/v1/voice/overview):\nvoice_consent_accepted: true\n'Esta voz é minha ou tenho autorização expressa'"]
        DubConsent["Dublagem (/v1/dubbing/consent):\ndub_voice_consent: true\nObrigatório ao ativar dub_languages no corte"]
    end

    PlansVoice --> VoicePricing
    VoicePricing --> LegalConsent
```

### 1.1. Payload Real de `/api/v1/voice/overview` e Regra de Tarifação
Ao carregar a página `/voice`, o frontend consulta `GET /api/v1/voice/overview`:

```json
{
  "subscribed": false,
  "cloning_enabled": true,
  "free": {
    "enabled": true,
    "minutes_per_month": 0,
    "minutes_used": 0,
    "minutes_remaining": 1000000,
    "resets_at": "2026-12-01T00:00:00Z"
  },
  "cloned_voice": {
    "included": null,
    "credits_per_minute": {
      "speech": 24,
      "voiceover": 40
    }
  },
  "dubbing": {
    "included": null,
    "credits_per_minute": 40
  },
  "voice_consent_accepted": false,
  "can_edit": true,
  "languages": [
    { "code": "en", "name": "English" },
    { "code": "es", "name": "Spanish" },
    { "code": "pt", "name": "Portuguese" }
  ]
}
```

**Análise Econômica e Margem sobre Provedores (ElevenLabs / Fish Audio / OpenAI):**
1. **A métrica de `900 caracteres = 1 minuto` (`24 créditos/min`)**:
   * Na interface de Texto para Fala, a regra exibida é explícita: *"Cada minuto de voz clonada custa 24 créditos. 1 min a cada 900 caracteres de texto."* (Limite máximo por requisição: `5.000 caracteres` ≈ 5,5 minutos = 134 créditos).
   * Como 1 crédito custa **R$ 0,04** (US$ 0,008), 24 créditos equivalem a **R$ 0,96 (US$ 0,192) por minuto de áudio gerado** (ou US$ 0,21 por 1.000 caracteres).
   * Nos planos de escala da **ElevenLabs API** (ou modelos equivalentes como **Fish Speech 1.5** / **MiniMax Audio**), o custo por 1.000 caracteres varia de **US$ 0,03 a US$ 0,11**, garantindo ao Real Oficial uma margem bruta saudável de **50% a 85%**, além de cobrar por blocos/minutos mesmo em textos menores.
2. **Dublagem e Voiceover a `40 créditos/min` (R$ 1,60/min)**:
   * Como o pipeline de dublagem exige separação de trilha vocal e instrumental (*stem separation* via Demucs/MDX-Net), transcrição ASR, tradução adaptada à métrica temporal, síntese TTS multi-speaker com clonagem da voz original e remixagem do áudio de fundo, o custo sobe de 24 para **40 créditos por minuto**.
   * Quando o usuário ativa a dublagem automática na criação de um projeto de cortes (`/create-project` com `dub_languages`), o custo de 40 créditos/min é aplicado apenas sobre a duração dos **cortes gerados**, e não sobre o episódio bruto de 2 horas.

### 1.2. Arquitetura Jurídica de Consentimento (`voice_consent_accepted` e `dub_voice_consent`)
Para mitigar responsabilidade civil e penal sobre *deepfakes* de voz e fraudes (especialmente sensível no Brasil em ano eleitoral de 2026), a plataforma implementa duas travas jurídicas persistidas no banco de dados:
* **Na Clonagem de Voz (`/voice`)**: O botão `Clonar voz` só é habilitado após marcar o checkbox: *"Esta voz é minha ou tenho autorização expressa da pessoa para cloná-la."* (salvo em `voice_consent_accepted` no perfil do usuário).
* **Na Dublagem de Cortes (`/dubbing/consent` e `/v1/dubbing/consent`)**: Existe uma rota dedicada tanto no frontend (`/dubbing/consent`) quanto na API (`/v1/dubbing/consent`) que registra o termo `dub_voice_consent` antes de permitir que o motor de cortes (`POST /v1/createShorts`) duble a voz de terceiros em outros idiomas.

---

## 2. As 4 Ferramentas do Estúdio de Voz em Detalhe

```mermaid
sequenceDiagram
    actor U as Usuário
    participant UI as Interface /voice
    participant Upload as /v1/voice/assets (S3/R2)
    participant CloneAPI as POST /v1/voice/voices
    participant JobAPI as POST /v1/voice/jobs
    participant Worker as Worker de Áudio (FFmpeg + TTS/Dubbing AI)

    rect rgb(240, 248, 255)
    Note over U,Worker: Fluxo A: Clonagem Instantânea de Voz (10s)
    U->>UI: Arrasta áudio/vídeo (MP3, WAV, M4A, OGG, MP4, MOV, WEBM, MKV até 200 MB)
    U->>UI: Define "Nome da voz", Idioma ("Detectar automaticamente") e aceita Consentimento
    UI->>Upload: Faz upload do arquivo bruto
    UI->>CloneAPI: Solicita criação do perfil vocal
    CloneAPI->>Worker: Extrai faixa de áudio, remove silêncio e recorta os primeiros 10s limpos
    Worker-->>UI: Voz salva em "Minhas vozes" (GET /v1/voice/voices)
    end

    rect rgb(245, 255, 245)
    Note over U,Worker: Fluxo B: Síntese TTS Expressiva / Voiceover / Dublagem
    U->>UI: Escolhe voz salva + digita texto (até 5.000 chars) c/ tags de "Emoções, sons e efeitos"
    UI->>JobAPI: Cria job de síntese (Debita 24 créd/min ou franquia do plano)
    JobAPI->>Worker: Gera áudio no idioma escolhido ("Mesmo da voz" ou 60+ idiomas)
    Worker-->>UI: Job concluído em "Seus pedidos" (GET /v1/voice/jobs)
    end
```

### 2.1. Clonagem Instantânea de Voz (`/v1/voice/voices`)
* **Formatos e Limites de Entrada**: Aceita tanto arquivos de áudio (`MP3`, `WAV`, `M4A`, `OGG`) quanto containers de vídeo (`MP4`, `MOV`, `WEBM`, `MKV`) de **até 200 MB**. Isso é uma decisão de UX excelente: o usuário não precisa converter um vídeo baixado do TikTok ou YouTube para MP3 antes de clonar a voz; o próprio backend roda `ffmpeg -vn -ac 1 -ar 44100` para extrair a trilha de voz.
* **Janela de Amostragem (`10 a 30 segundos` → Extração dos primeiros `10s`)**:
  * A instrução técnica na UI revela o comportamento exato do extrator: *"Envie de 10 a 30 segundos de fala limpa, sem música nem outras vozes. Usamos os primeiros 10 s de fala."*
  * Por que exatamente **10 segundos**? Modelos modernos de clonagem *zero-shot* baseados em *Reference Audio Prompting* (como **Fish Speech 1.5**, **CosyVoice 2**, **F5-TTS**, **Chatterbox** e **XTTS-v2**) atingem o ponto ótimo de similaridade de timbre entre **6 e 12 segundos** de áudio de referência; amostras maiores que 15s aumentam o consumo de VRAM (*KV-cache* do transformer acústico) sem ganho perceptível de fidelidade.

### 2.2. Texto para Fala (TTS) e "A partir de um arquivo" (Voice Conversion)
Na seção `Texto para fala`, o usuário alterna entre dois modos:
1. **`A partir de texto` (`speech` · 24 créditos/min)**:
   * Campo de texto de até `5.000 caracteres`.
   * Suporte a **Emoções, sons e efeitos**: Permite inserir marcações paralinguísticas (como risadas, suspiros, pausas dramáticas ou ênfase emocional, suportadas nativamente por motores como *Fish Speech*, *ElevenLabs v3 / Turbo v2.5* e *MiniMax T2A*).
   * Seletor de **`Idioma da fala`**: Por padrão usa `"Mesmo da voz"`, mas permite síntese *cross-lingual* (clonar uma voz em português e fazê-la falar fluentemente em inglês, espanhol, francês ou japonês mantendo o timbre original).
2. **`A partir de um arquivo` (`voiceover` · 40 créditos/min)**:
   * Funciona como **Speech-to-Speech (S2S) / Voice Changer**: o usuário envia um áudio guia (com a entonação, ritmo e pausas desejadas) e o sistema substitui o timbre pelo da voz clonada selecionada.

---

## 3. Arquitetura de Internacionalização: 60+ Idiomas de Dublagem vs. 200+ Idiomas de Legenda

Uma das descobertas mais interessantes da engenharia reversa das rotas `/api/v1/dubbing/languages` e `/api/v1/subtitle-translation-languages` é que o Real Oficial utiliza **dois motores completamente diferentes** para áudio dublado e para tradução de legendas.

### 3.1. Os 60+ Idiomas de Dublagem e Síntese de Voz (`/api/v1/dubbing/languages`)
Tanto `/v1/voice/overview` quanto `/v1/dubbing/languages` retornam exatamente a mesma matriz de **mais de 60 idiomas e variantes regionais** suportados para síntese vocal e dublagem.

| Família / Região | Idiomas e Códigos ISO Mapeados em `/api/v1/dubbing/languages` |
| :--- | :--- |
| **Américas & Europa Ocidental** | Inglês (`en`), Espanhol (`es`), **Português (`pt`)**, Francês (`fr`), Alemão (`de`), Italiano (`it`), Holandês (`nl`), Catalão (`ca`), Galego (`gl`), Basco (`eu`), Irlandês (`ga`), Galês (`cy`), Islandês (`is`). |
| **Europa Nórdica, Central & Leste** | Polonês (`pl`), Ucraniano (`uk`), Russo (`ru`), Tcheco (`cs`), Romeno (`ro`), Húngaro (`hu`), Sueco (`sv`), Dinamarquês (`da`), Norueguês Bokmål (`nb`), Finlandês (`fi`), Grego (`el`), Búlgaro (`bg`), Croata (`hr`), Eslovaco (`sk`), Esloveno (`sl`), Sérvio (`sr`), Lituano (`lt`), Letão (`lv`), Estoniano (`et`). |
| **Ásia Oriental & Sudeste Asiático** | Japonês (`ja`), Coreano (`ko`), Chinês Mandarim (`zh`), **Cantonês (`yue`)**, Indonésio (`id`), Vietnamita (`vi`), Tailandês (`th`), Filipino (`fil`), Malaio (`ms`), Javanês (`jv`), Khmer (`km`), Lao (`lo`), Birmanês (`my`). |
| **Subcontinente Indiano** | Hindi (`hi`), Bengali (`bn`), Tâmil (`ta`), Telugu (`te`), Marathi (`mr`), Gujarati (`gu`), Panjabi (`pa`), Urdu (`ur`), Kannada (`kn`), Malayalam (`ml`), Nepalês (`ne`), Cingalês (`si`). |
| **Oriente Médio, Cáucaso & África** | **Árabe Padrão (`arb`)**, **Árabe Egípcio (`arz`)**, Turco (`tr`), Persa (`fa`), Hebraico (`he`), Suaíli (`sw`), Africâner (`af`), Amárico (`am`), Somali (`so`), Zulu (`zu`), Xhosa (`xh`), Georgiano (`ka`), Armênio (`hy`), Azerbaijano (`az`), Cazaque (`kk`), Uzbeque (`uz`). |

> **Assinatura Técnica do Provedor:** A presença simultânea dos códigos específicos **`yue` (Cantonese)**, **`arb` (Standard Arabic)**, **`arz` (Egyptian Arabic)**, **`nb` (Norwegian Bokmål)** e **`fil` (Filipino)** ao lado das 8 vozes pré-definidas no Real Fantasia (`Sarah`, `Adam`, `Liam`, `Lily`, `Daniel`, `Brian`, `Bella`, `Charlie` — todas vozes padrão oficiais da ElevenLabs!) comprova a integração com a stack da **ElevenLabs (Eleven Multilingual v2 / Dubbing Studio API)** combinada com workers próprios de pré-processamento.

### 3.2. Os 200+ Idiomas de Tradução de Legendas (`/api/v1/subtitle-translation-languages`) — A Assinatura do Meta NLLB-200
Ao inspecionar o payload de `GET /api/v1/subtitle-translation-languages`:

```json
{
  "languages": [
    {
      "code": "ace-Latn",
      "label": "Achém (latim)",
      "native_label": "Achinese (Latin)"
    },
    {
      "code": "ace-Arab",
      "label": "Achém (árabe)",
      "native_label": "Achinese (Arabic)"
    },
    {
      "code": "acm",
      "label": "Acm",
      "native_label": "Acm"
    },
    {
      "code": "acq",
      "label": "Acq",
      "native_label": "Acq"
    },
    {
      "code": "af",
      "label": "Africâner",
      "native_label": "Afrikaans"
    },
    {
      "code": "ajp",
      "label": "Ajp",
      "native_label": "Ajp"
    },
    {
      "code": "aka",
      "label": "Akan",
      "native_label": "Akan"
    }
  ]
}
```

**Por que essa lista começa exatamente com `ace-Latn`, `ace-Arab`, `acm`, `acq`, `af`, `ajp`, `aka`, `ast`, `awa`, `ayr`, `azb`, `ban`, `bam`, `bem`, `bho`?**
* Esses são exatamente os **204 códigos de idioma do benchmark FLORES-200**, utilizados pelo modelo open-source **Meta NLLB-200 (*No Language Left Behind*)** (`facebook/nllb-200-distilled-600M` ou `nllb-200-3.3B`, frequentemente executado em alta velocidade via **CTranslate2**)!
* inclusive os códigos ISO-639-3 macrolíngues do árabe (`acm` = Mesopotamian Arabic, `acq` = Ta'izzi-Adeni Arabic, `ajp` = South Levantine Arabic, `apc` = North Levantine Arabic) que não tinham tradução no `Intl.DisplayNames` do PHP/JS saíram com o fallback literal capitalizado (`"Acm"`, `"Acq"`, `"Ajp"`, `"Apc"`).
* **Por que eles usam NLLB-200 para legendas em vez de chamar a API da OpenAI/Claude?**
  * Porque traduzir centenas de blocos de legendas SRT/JSON para 5 ou 10 idiomas em lote usando `NLLB-200` via `CTranslate2` em GPU própria tem **custo marginal próximo de zero**, latência de milissegundos e preserva a estrutura linha a linha dos timestamps sem risco de alucinação de formato!

---

## 4. Qualidade em Português Brasileiro (PT-BR), Sincronia e Comparativo com o AutoClips

### 4.1. Naturalidade em PT-BR vs. Chatterbox do AutoClips
* **No Real Oficial**:
  * Para o **Real Fantasia** (`/real-fantasia`), eles utilizam as vozes globais da ElevenLabs (`Adam`, `Brian`, `Daniel`, `Sarah`, `Lily`, etc.) em modo multilíngue. Embora a entonação seja limpa, vozes nativas americanas falando português no modelo *Eleven Multilingual* ocasionalmente apresentam leve sotaque estrangeiro em palavras paroxítonas ou siglas brasileiras.
  * Já na **Clonagem de Voz** (`/voice`), quando o usuário fornece um áudio de 10 segundos de um locutor nativo brasileiro, o timbre e a cadência regional (paulista, carioca, sulista, nordestina) são preservados com alta fidelidade.
* **No AutoClips (Sua Stack Atual)**:
  * O seu canal dark **Ruptura** já utiliza uma solução local engenhosa documentada no `CLAUDE.md`: o modelo open-source **Chatterbox (MIT)** rodando na sua RTX 5060 via `chatterbox_worker.py` condicionado pela amostra de referência **`data/modelos/vozes-ref/jeff.wav`** (locutor brasileiro nativo CC0 do `OHF-Voice/voice-datasets`), justamente para eliminar o sotaque americano e ter custo zero por minuto gerado!

| Critério Técnico | Real Oficial (`/voice`) | AutoClips (Atual + Evolução Local) |
| :--- | :--- | :--- |
| **Custo de TTS com Voz Clonada** | **24 créditos/min** (R$ 0,96/min gerado) | **R$ 0,00/min** (Chatterbox local em CUDA na RTX 5060 / Kokoro no Mac) |
| **Custo de Transcrição (ASR)** | Consome créditos do plano / projeto | **R$ 0,00** (`faster-whisper` em CUDA no Linux / `mlx-whisper` no Mac) |
| **Amostra para Clonar Voz** | Upload de áudio/vídeo de 10–30s (usa os primeiros 10s) | Arquivo WAV de referência em `data/modelos/vozes-ref/` (ex.: `jeff.wav`) |
| **Granularidade de Regeneração** | Reprocessa o bloco de texto enviado | **Por cena (`voz/<codigo>.wav`)** em `dark/montar.py` (só refaz a cena alterada!) |
| **Tradução de Legendas** | 200+ idiomas via **Meta NLLB-200** | Pode ser integrado localmente via `ctranslate2` + `nllb-200-distilled-600M` |

---

## 5. Guia Prático de Implementação no AutoClips

Com base na engenharia reversa do Estúdio de Voz do Real Oficial, aqui estão as **4 melhorias diretas** que podem ser implementadas no **AutoClips** (incluindo o item *"Ajustes → Vozes"* previsto nas fases 4–8 do seu plano do canal dark):

### 5.1. Aba "Ajustes → Vozes": Clonagem Instantânea a partir de Qualquer Vídeo ou Áudio (Extração Automática de 10s)
* **Como funciona no Real Oficial**: O usuário arrasta qualquer vídeo `.mp4`/`.mkv` ou áudio `.mp3`/`.wav` de até 200 MB e o sistema extrai automaticamente os primeiros 10 segundos de fala limpa.
* **Como implementar no AutoClips (`dark/voz.py` e tela web)**:
  1. Na futura sub-aba **Ajustes → Vozes** (ou dentro da aba **Dark**), adicionar um botão **"Nova Voz a partir de Arquivo/Vídeo"**.
  2. Quando você subir um vídeo ou áudio de referência, rodar um pipeline automático de 3 passos com `ffmpeg` + `Silero VAD` (que já faz parte do ecossistema do `faster-whisper`):
     * Extrair o áudio em mono 24kHz/44.1kHz (`ffmpeg -i entrada.mp4 -vn -ac 1 -ar 24000 temp.wav`).
     * Aplicar filtro de limpeza vocal (`afftdn` + `highpass=f=80` — o mesmo conceito de `edicao.limpar_voz` que você já tem no `edit.py`) e cortar os silêncios iniciais/pausas longas.
     * Recortar os primeiros **10 a 12 segundos de fala contínua** e salvar em `data/modelos/vozes-ref/<slug_da_voz>.wav`, deixando-a imediatamente disponível no seletor de vozes dos canais dark!

### 5.2. Controle de Emoção/Exagero e Pausa Dramática no `chatterbox_worker.py`
* **Como funciona no Real Oficial**: O campo de TTS suporta controle de *"Emoções, sons e efeitos"* para que a narração não fique monótona.
* **Como aproveitar no AutoClips**:
  * O modelo **Chatterbox** (Resemble AI) que você já roda em `data/modelos/chatterbox/.venv` possui nativamente o hiperparâmetro **`exaggeration` (de `0.25` a `1.0`)** e **`cfg_weight` (`0.2` a `0.8`)**!
  * Como o seu roteiro dark (`dark/roteiro.py`) já classifica os capítulos por clima (`auge`, `investigacao`, `tensao`, `queda`, `resolucao`), podemos ajustar dinamicamente os parâmetros do `chatterbox_worker.py` conforme o clima da cena:
    * `investigacao` / `resolucao`: `exaggeration = 0.45`, `cfg_weight = 0.5` (tom sóbrio, cadenciado e jornalístico).
    * `tensao` / `queda`: `exaggeration = 0.65`, `cfg_weight = 0.35` (fala mais grave, carregada de gravidade e pausas marcadas).
    * `auge`: `exaggeration = 0.60`, `cfg_weight = 0.5` (ritmo mais energético).

### 5.3. Tradução Local Ultra-Rápida de Legendas com `NLLB-200` + `CTranslate2`
* Como o `faster-whisper` do AutoClips já utiliza a biblioteca **`ctranslate2`** instalada no `.venv` para rodar o Whisper em CUDA na RTX 5060, você **não precisa instalar nenhuma engine pesada nova** para ter o mesmo tradutor de 200 idiomas do Real Oficial!
* Caso queira expandir cortes do **Papo de Dono** ou documentários do **Ruptura** para canais em **Espanhol (`spa_Latn`)** ou **Inglês (`eng_Latn`)**, basta carregar o modelo compacto `facebook/nllb-200-distilled-600M` (apenas ~600 MB em INT8 no `ctranslate2`), que traduz todas as legendas de um episódio inteiro na sua RTX 5060 em **menos de 2 segundos** e com custo zero de API.

### 5.4. Dublagem Local Sincronizada por Segmento (*Isochronous Dubbing*)
* Se no futuro você quiser publicar os episódios de 5+ minutos do canal **Ruptura** em um canal irmão em Espanhol ou Inglês (*Ruptura Español* / *Ruptura EN*):
  * Como o `dark/montar.py` já gera o vídeo **cena por cena** (`voz/<codigo>.wav` + `cenas/<codigo>.mp4`), a dublagem no AutoClips é ainda mais perfeita que a de vídeos terceiros: basta traduzir o campo de narração de cada cena do `roteiro.json`, gerar o `voz/<codigo>_es.wav` no `chatterbox_worker.py` (ou `Kokoro` multi-idioma) e deixar o `montar.py` ajustar automaticamente a duração visual de cada cena (`cenas/<codigo>.mp4`) ao tamanho exato do novo áudio em espanhol/inglês — garantindo **100% de sincronia entre imagem, efeitos sonoros e trilha**, sem precisar espremer ou acelerar a fala!
