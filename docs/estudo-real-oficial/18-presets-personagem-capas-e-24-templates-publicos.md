# 18 — Presets de "Seu Personagem" (`/ai-studio/character`), Workflows de Capas, 21 Receitas de Vídeo IA e Dissecação dos 24 Templates Públicos

> **Escopo deste documento:** Engenharia reversa completa dos três motores de estilização visual guiada da plataforma Real Oficial (`app.realoficial.com.br`):
> 1. **Os 19 Presets de "Seu Personagem" (`/ai-studio/character`)** e os **5 Workflows de Thumbnail (`/yt-thumb`)**, incluindo capas de alta CTR (*cara de choque*, *apontando*, *no estádio*), decomposição em camadas via `qwen-image-layered` e o fluxo eleitoral brasileiro (*Foto com o Lula* / *Foto com o Flávio Bolsonaro* com trava jurídica do TSE).
> 2. **As 21 Receitas de Vídeo com IA (`templates` em `/api/v1/ai-usage/video/models`)**, com todos os campos dinâmicos (`fields`), opções de seleção, modos de operação (`text`, `image`, `reference`) e regras de consentimento.
> 3. **A Galeria dos 24 Templates Públicos da Comunidade (`/api/v1/templates/public`)**, com tabela completa de uso (`use_count`), genealogia de *forks* (`forked_from_seed_id`) e dissecação geométrica + JSON integral dos layouts mais complexos criados por usuários brasileiros (`template-vicecentral`, `Dopamina Dupla`, `PR TIAGO1`, `Padrão Incrível`, `Choquei`, `Minecraft + História` e `defaultricksz`).

---

## 1. Os 19 Presets de "Seu Personagem" (`/ai-studio/character`) e Fluxos de Capas (`/yt-thumb`)

O módulo **Seu Personagem** (`/ai-studio/character`) foi projetado para eliminar a barreira de engenharia de prompt na geração de imagens com preservação de identidade facial (*Face-Preserving Image Generation*). Em vez de pedir ao usuário que descreva iluminação, lente e composição, a interface exige apenas **uma foto frontal bem iluminada do rosto** (`needFace: "Envie uma foto sua para continuar."`), permite adicionar um complemento opcional curto (`detailsPlaceholder: "Ex.: camisa do time, boné pra trás, sorrindo"`) e oferece **19 presets prontos** divididos em **5 categorias**.

```mermaid
flowchart LR
    subgraph Input["1. Entrada do Usuário (/ai-studio/character)"]
        Face["Upload de 1 Selfie Frontal\n(face: 'Rosto de frente e bem iluminado')"]
        Preset["Escolha de 1 dos 19 Presets\n(5 Categorias)"]
        Details["Detalhes Extras Opcionais\n('camisa do time, boné pra trás')"]
    end

    subgraph Engine["2. Roteamento de Fluxo no Backend"]
        Standard["17 Presets Gerais / Capas:\nAbre Projeto Pre-Preenchido em /ai-images/new\n(Modelos com accepts_reference_image: true)"]
        Candidate["2 Presets Políticos (with-lula / with-flavio-bolsonaro):\nFluxo 'Você com o seu candidato'\n(Modelo fixo GPT Image 2 + Aviso TSE)"]
    end

    subgraph ThumbWorkflows["3. 5 Workflows de Thumbnail (/v1/ai-usage/image/models)"]
        W1["scene (Cena do Zero - 5 a 32 cr)"]
        W2["portrait (Retrato do Quadro do Corte - 5 a 32 cr)"]
        W3["edit (Edição Semântica Qwen/LongCat/GPT - 5 a 32 cr)"]
        W4["layers (Decomposição em Camadas: qwen-image-layered - 24 cr)"]
        W5["recompose (Troca Rápida de Texto/Layout - 1 cr)"]
    end

    Face --> Engine
    Preset --> Engine
    Details --> Engine
    Engine --> Standard
    Engine --> Candidate
    Standard -. "Usado como Capa de Corte" .-> ThumbWorkflows
```

### 1.1. Tabela Completa dos 19 Presets de "Seu Personagem" (Extraídos de `ro_fantasia_chunk_0.js`)

Abaixo estão todos os **19 slugs oficiais** extraídos dos dicionários de internacionalização (`pt`, `en`, `es`, `fr`) do bundle frontend, com sua categoria no seletor (`categories: {all, election, cover, style, camera, art}`) e o comportamento técnico de cada preset:

| # | Slug Interno (`preset`) | Categoria (`category`) | Nome em Português (`pt`) | Nome em Inglês (`en`) | Nome em Espanhol (`es`) | Direção Fotográfica / Engenharia do Prompt Oculto |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `cover-shock` | `cover` *(Capa de corte)* | **Capa: cara de choque** | *Thumbnail: shocked face* | *Portada: cara de sorpresa* | **Foco em CTR de Shorts/YouTube:** Mantém a identidade facial da selfie, mas reconstrói a expressão com olhos arregalados, boca aberta em choque extremo, mãos próximas ao rosto, iluminação de recorte (*rim light*) e fundo contrastante. |
| 2 | `cover-pointing` | `cover` *(Capa de corte)* | **Capa: apontando** | *Thumbnail: pointing* | *Portada: señalando* | **Foco em CTR de Shorts/YouTube:** Coloca o personagem em meio-corpo apontando expressivamente para o espaço lateral/superior da tela (onde entra a manchete ou o objeto do vídeo), com nitidez de estúdio. |
| 3 | `cover-stadium` | `cover` *(Capa de corte)* | **Capa: no estádio** | *Thumbnail: at the stadium* | *Portada: en el estadio* | **Foco em Cortes de Futebol/Esportes:** Posiciona o criador com expressão vibrante tendo ao fundo uma arquibancada de estádio iluminada por refletores noturnos e *bokeh* dramático. |
| 4 | `mirror-selfie` | `camera` *(Foto de câmera)* | **Selfie no espelho** | *Mirror selfie* | *Selfie en el espejo* | Simula foto casual tirada de frente para um espelho com smartphone visível, iluminação natural interna e enquadramento de meio-corpo. |
| 5 | `golden-hour` | `camera` *(Foto de câmera)* | **Golden hour** | *Golden hour* | *Golden hour* | Retrato externo banhado por luz solar dourada baixa de fim de tarde (~5500K–3500K), sombras suaves e *flare* quente na lente. |
| 6 | `direct-flash` | `camera` *(Foto de câmera)* | **Flash direto** | *Direct flash* | *Flash directo* | Estética de câmera digital compacta (*point-and-shoot*) ou paparazzi à noite: flash frontal duro no rosto, sombras marcadas atrás e fundo escuro. |
| 7 | `beach-analog` | `camera` *(Foto de câmera)* | **Praia, câmera analógica** | *Beach, analog camera* | *Playa, cámara analógica* | Simulação de filme 35mm Kodak Portra/Gold em cenário de praia ensolarada, com granulação orgânica, tons pastel quentes e leve halation. |
| 8 | `bw-dramatic` | `camera` *(Foto de câmera)* | **P&B dramático** | *Dramatic B&W* | *B/N dramático* | Retrato monocromático de alto contraste (*chiaroscuro* / iluminação Rembrandt), ideal para perfis de negócios, filosofia ou documentários. |
| 9 | `y2k` | `style` *(Estilos)* | **Y2K** | *Y2K* | *Y2K* | Estética anos 2000: lente grande-angular leve (*fisheye* sutil), tons metálicos/azulados, figurino e ambientação retrô futurista do início dos anos 2000. |
| 10 | `film-90s` | `style` *(Estilos)* | **Filme anos 90** | *90s film* | *Película años 90* | Estética cinematográfica anos 90, cores saturadas de película, luz ambiente urbana/interna e profundidade de campo rasa. |
| 11 | `street-night` | `style` *(Estilos)* | **Rua à noite** | *Street at night* | *Calle de noche* | Retrato urbano noturno com reflexos de neon no asfalto molhado e *bokeh* colorido de faróis ao fundo. |
| 12 | `editorial-purple` | `style` *(Estilos)* | **Editorial roxo** | *Purple editorial* | *Editorial morado* | Ensaio de revista de moda/estúdio com géis de iluminação roxa e magenta (*cyber/editorial lighting*) sobre fundo escuro. |
| 13 | `studio-white` | `style` *(Estilos)* | **Estúdio branco** | *White studio* | *Estudio blanco* | Foto corporativa/profissional limpa em fundo infinito branco (*high-key lighting*), pronta para avatar de canal, LinkedIn ou recorte sem fundo. |
| 14 | `gamer-setup` | `style` *(Estilos)* | **Setup gamer** | *Gamer setup* | *Setup gamer* | Posiciona a pessoa em um quarto/estúdio de streamer com cadeira gamer, microfone de broadcast e iluminação LED RGB ao fundo. |
| 15 | `anime` | `art` *(Arte)* | **Anime** | *Anime* | *Anime* | Conversão estilizada em traço de animação japonesa moderna preservando formato de rosto, penteado, óculos/barba e roupa descrita. |
| 16 | `clay` | `art` *(Arte)* | **Massinha** | *Claymation* | *Plastilina* | Transforma a pessoa em um boneco tridimensional de argila/massinha estilo *stop-motion* (Aardman / Planeta de Brinquedo) com textura tátil. |
| 17 | `festival-poster` | `art` *(Arte)* | **Pôster de festa** | *Party poster* | *Póster de fiesta* | Composição gráfica estilo flyer/pôster de festival e balada, com iluminação dramática de palco e recortes gráficos. |
| 18 | `with-lula` | `election` *(Eleições 2026)* | **Foto com o Lula** | *Photo with Lula* | *Foto con Lula* | **Receita de Candidato (`candidate`):** Combina a selfie do usuário com uma foto de referência de Luiz Inácio Lula da Silva em uma pose conjunta realista. |
| 19 | `with-flavio-bolsonaro` | `election` *(Eleições 2026)* | **Foto com o Flávio Bolsonaro** | *Photo with Flávio Bolsonaro* | *Foto con Flávio Bolsonaro* | **Receita de Candidato (`candidate`):** Combina a selfie do usuário com uma foto de referência de Flávio Bolsonaro em uma pose conjunta realista. |

### 1.2. Dissecação do Fluxo Político ("Você com o seu candidato") e Conformidade com o TSE
Os presets `with-lula` e `with-flavio-bolsonaro` acionam um subfluxo especial no frontend (`character.candidate` em `ro_fantasia_chunk_0.js`):
* **Fusão Multi-Referência (`fixedModel: "Modelo fixo da receita"`):** Enquanto os outros 17 presets abrem o projeto no criador de imagens permitindo escolher qualquer modelo que aceite imagem de referência (`accepts_reference_image: true`), os 2 presets políticos travam o modelo em uma receita dedicada que recebe **duas imagens de entrada** (a foto do usuário + a foto oficial do político armazenada no backend) e dispara a geração direto no projeto (`opened: "Foto pedida. O projeto abre com ela gerando."`).
* **Trava e Aviso Jurídico Obrigatório do TSE:** Para mitigar responsabilidade civil e eleitoral da plataforma durante o ciclo das **Eleições 2026 no Brasil**, a interface injeta obrigatoriamente o aviso legal:
  ```json
  {
    "title": "Você com o seu candidato",
    "hint": "Sua foto e a foto do candidato viram uma foto juntos, gerada por IA. Sai direto num projeto de imagens.",
    "notice": "Conteúdo gerado por IA. Em propaganda eleitoral, a resolução do TSE exige aviso explícito de que a imagem é artificial e proíbe conteúdo que engane ou prejudique candidato.",
    "fixedModel": "Modelo fixo da receita",
    "flowName": "Foto com {{name}}"
  }
  ```

### 1.3. Os 5 Workflows de Thumbnail (`/api/v1/ai-usage/image/models` -> `thumbnail_workflows`)
Além dos 3 presets de capa em `/ai-studio/character` (`cover-shock`, `cover-pointing`, `cover-stadium`), o endpoint `/api/v1/ai-usage/image/models` (também acionado pela tool MCP `ro_estimate_thumbnail` e pela rota `/yt-thumb`) expõe **5 workflows estruturados de criação e edição de capas**:

| # | ID do Workflow (`id`) | Créditos Padrão (`credits_per_image`) | Qtd. por Request (`min`–`max`) | Modelo Default (`default_model`) | Incluso no Plano? | Modelos Suportados e Preços (`model_credits`) | Como Funciona na Prática |
| :---: | :--- | :---: | :---: | :--- | :---: | :--- | :--- |
| 1 | `scene` | **5 créd** (R$ 0,20) | `1` a `4` | `gpt-image-2` | **Sim** | `gpt-image-2` (5), `gpt-image-2-5-flare/sunburst` (5), `z-image-turbo` (8), `flux-2-klein-4b` (8), `krea-2-turbo` (10), `seedream-5-5` (12), `minimax-h3-image` (14), `gpt-image-2-6-*` (14), `nano-banana-2` (32) | Gera uma capa de corte completa a partir do contexto/tema do corte sem exigir frame do vídeo. |
| 2 | `portrait` | **5 créd** (R$ 0,20) | `1` a `4` | `gpt-image-2` | **Sim** | Todos os acima **exceto** `krea-2-turbo` (pois `krea-2-turbo` não aceita imagem de referência!) | Extrai o quadro do apresentador/convidado do corte e gera um retrato estilizado de alta CTR mantendo a fisionomia. |
| 3 | `edit` | **5 créd** (R$ 0,20) | `1` a `1` | `gpt-image-2` | **Sim** | `gpt-image-2` (5), `seedream-5-5` (12), `minimax-h3-image` (14), `gpt-image-2-6-*` (14), **`qwen-image-edit-2511` (16)**, **`longcat-image-edit-turbo` (16)**, `nano-banana-2` (32) | Edição instrucional sobre uma thumbnail já gerada (ex.: *"mude a cor da camisa para vermelho"*, *"adicione fogo no fundo"*). |
| 4 | `layers` | **24 créd** (R$ 0,96) | `1` a `1` | `qwen-image-layered` | **Sim** | Exclusivo: **`qwen-image-layered` (24 créd)** | **Decomposição em Camadas:** Usa a arquitetura *Qwen-Image-Layered* para separar uma imagem plana em camadas independentes (fundo, sujeito recortado, elementos gráficos) editáveis no canvas! |
| 5 | `recompose` | **1 créd** (R$ 0,04) | `1` a `1` | Pipeline Interno | Não | Processamento determinístico/leve (`1 crédito`) | Troca ou reposiciona apenas o texto/manchete sobre a arte da capa sem precisar regerar a imagem inteira na IA. |

---

## 2. As 21 Receitas de Vídeo com IA (`templates` em `/api/v1/ai-usage/video/models`)

Na aba **Apps e efeitos** do Estúdio de Vídeos (`/ai-videos?pick=apps`), a plataforma transforma geração de vídeo em **formulários parametrizados de 5 segundos em formato vertical `9:16` com áudio sempre ligado (`audio: true`)**.

O bundle `ro_fantasia_chunk_0.js` explica a distinção exata na UI:
* **Efeitos de câmera (`category: "camera"`, 10 receitas):** *"Todo efeito começa na sua foto: ela é o primeiro quadro e só o movimento de câmera muda."* (`mode: "image"`).
* **Apps (`creator`, `photo`, `business`, `style`, `fun`, 11 receitas):** *"Apps são receitas completas, com modelo e duração fixos."* Podem operar sem foto (`mode: "text"`), com foto inicial (`mode: "image"`) ou usando a foto/avatar como guia de identidade (`mode: "reference"` — *"o estilo e o cenário mudam e a pessoa continua reconhecível"*).

### 2.1. Catálogo Técnico Integral das 21 Receitas (`templates`)

| # | Slug (`slug`) | Categoria | Nome na UI (`pt`) | Descrição Oficial na UI | Modelo Fixo (`model`) | Modo (`mode`) | Foto? / Consent.? | Custo (`5s`) | Campos Dinâmicos (`fields`) e Opções (`options`) |
| :---: | :--- | :---: | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| 1 | `opening-hook` | `creator` | **Abertura do canal** | *Vinheta de 5 s com o nome do seu canal em letras 3D, pronta para abrir seus vídeos.* | `minimax-h3` | `text` | Não / Não | **85 cr** (R$ 3,40) | • `channel` (`text`, obrig., máx `30` chars — *"Nome que aparece na tela"*, ex: `"Canal do Léo"`)<br>• `vibe` (`select`, obrig. — *"Clima"*: `energetic` [Energético], `cinematic` [Cinematográfico], `neon` [Neon]) |
| 2 | `themed-broll` | `creator` | **B-roll temático** | *Cenas de apoio para cobrir sua fala: dinheiro, cidade, games, academia e mais.* | `minimax-h3-turbo` | `text` | Não / Não | **15 cr** (R$ 0,60) | • `theme` (`select`, obrig. — *"Tema"*: `money` [Dinheiro], `city` [Cidade], `gaming` [Games], `gym` [Academia], `nature` [Natureza], `technology` [Tecnologia], `food` [Comida], `travel` [Viagem])<br>• `detail` (`text`, opcional, máx `120` chars — ex: `"chuva caindo, tons de azul"`) |
| 3 | `animate-photo` | `photo` | **Anima sua foto** | *Dá vida a uma foto parada com movimentos naturais de câmera e das pessoas.* | `minimax-h3-turbo` | `image` | **Sim / Sim** | **15 cr** (R$ 0,60) | • `motion` (`text`, opcional, máx `120` chars — *"Como deve se mexer?"*, ex: `"ela sorri e acena para a câmera"`) |
| 4 | `animated-poster` | `photo` | **Pôster animado** | *Transforma uma arte ou capa em pôster com movimento, sem mexer no texto.* | `minimax-h3-turbo` | `image` | **Sim** / Não | **15 cr** (R$ 0,60) | `fields: []` (Sem campos de texto; preserva a tipografia da capa enviada e anima o fundo/personagem). |
| 5 | `product-ad` | `business` | **Comercial de produto** | *Seu produto em um comercial de estúdio, com câmera girando e luz premium.* | `minimax-h3` | `image` | **Sim** / Não | **85 cr** (R$ 3,40) | • `product` (`text`, opcional, máx `60` chars — *"Nome do produto"*, ex: `"Tênis Air Run"`) |
| 6 | `claymation` | `style` | **Estilo massinha** | *Você vira um boneco de massinha em animação stop-motion.* | `minimax-h3-turbo` | `reference` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Aceita foto enviada ou Avatar salvo da conta). |
| 7 | `anime` | `style` | **Estilo anime** | *Você como personagem de anime, com vento no cabelo e pétalas no ar.* | `minimax-h3-turbo` | `reference` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Aceita foto enviada ou Avatar salvo da conta). |
| 8 | `k-drama` | `style` | **Dorama** | *Você como protagonista de um dorama coreano: chuva, cerejeiras, café ou neve.* | `minimax-h3-turbo` | `reference` | **Sim / Sim** | **15 cr** (R$ 0,60) | • `scene` (`select`, obrig. — *"Cena"*: `rain` [Chuva], `blossoms` [Cerejeiras], `cafe` [Café], `rooftop` [Terraço à noite], `snow` [Neve]) |
| 9 | `goal-celebration` | `fun` | **Comemoração de gol** | *Você comemorando um gol num estádio lotado, com fogos e torcida.* | `minimax-h3-turbo` | `reference` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Gera cena de estádio com áudio de torcida/fogos). |
| 10 | `meme-reaction` | `fun` | **Reação de meme** | *Sua cara numa reação exagerada de meme, pronta para usar nos cortes.* | `minimax-h3-turbo` | `reference` | **Sim / Sim** | **15 cr** (R$ 0,60) | • `reaction` (`select`, obrig. — *"Reação"*: `shocked` [Chocado], `laughing` [Rindo muito], `confused` [Confuso], `facepalm` [Facepalm]) |
| 11 | `fruit-soap-opera` | `fun` | **Novela das frutas** | *Frutas com carinha num dramalhão de novela: traição, barraco e casamento interrompido.* | `minimax-h3-turbo` | `text` | Não / Não | **15 cr** (R$ 0,60) | • `drama` (`select`, obrig. — *"Drama"*: `betrayal` [Traição], `confession` [Declaração], `wedding` [Casamento interrompido], `argument` [Barraco], `reveal` [Segredo revelado])<br>• `fruits` (`text`, opcional, máx `60` chars — *"Quais frutas?"*, ex: `"um morango e uma banana"`) |
| 12 | `crash-zoom` | `camera` | **Crash zoom** | *A câmera avança num zoom seco até o seu rosto. Começa na sua foto.* | `minimax-h3-turbo` | `image` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Usa a foto como *first frame* e aplica zoom rápido). |
| 13 | `orbit-360` | `camera` | **Órbita 360°** | *A câmera dá a volta completa em você, a partir da sua foto.* | `minimax-h3-turbo` | `image` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Giro orbital de 360 graus ao redor do sujeito). |
| 14 | `dolly-in` | `camera` | **Dolly in** | *Aproximação lenta e cinematográfica, começando na sua foto.* | `minimax-h3-turbo` | `image` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Movimento de trilho frontal suave). |
| 15 | `bullet-time` | `camera` | **Bullet time** | *Você congela e a câmera gira em volta, em câmera lenta.* | `minimax-h3-turbo` | `image` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Efeito *Matrix* congelado com rotação de câmera). |
| 16 | `explosion-behind` | `camera` | **Explosão atrás** | *Você anda em direção à câmera e tudo explode atrás, sem olhar.* | `minimax-h3-turbo` | `image` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Action hero walk + explosão pirotécnica no fundo). |
| 17 | `eyes-in` | `camera` | **Zoom na íris** | *Zoom até o olho, e o reflexo vira outra cena.* | `minimax-h3-turbo` | `image` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Macro-zoom extremo no olho com transição no reflexo). |
| 18 | `drone-rise` | `camera` | **Drone subindo** | *A câmera sobe e revela o cenário inteiro, como um drone.* | `minimax-h3-turbo` | `image` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Afastamento aéreo vertical *pull-back & rise*). |
| 19 | `handheld` | `camera` | **Câmera na mão** | *Tremida natural, estilo documentário, você olha pra lente.* | `minimax-h3-turbo` | `image` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Balanço orgânico de câmera documental). |
| 20 | `slow-motion` | `camera` | **Slow motion** | *Cada movimento esticado em câmera bem lenta.* | `minimax-h3-turbo` | `image` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Animação fluida em *super slow-motion*). |
| 21 | `whip-pan` | `camera` | **Chicote** | *Giro rápido com borrão e você numa pose nova.* | `minimax-h3-turbo` | `image` | **Sim / Sim** | **15 cr** (R$ 0,60) | `fields: []` (Panorâmica rápida com *motion blur* e mudança de pose). |

> **Observação sobre Consentimento (`consent: true` vs `false`):** Repare na precisão jurídica da tabela acima: receitas que animam rostos humanos (`animate-photo`, `claymation`, `anime`, `k-drama`, `goal-celebration`, `meme-reaction` e todos os 10 efeitos de câmera) exigem marcar o checkbox `"Tenho autorização de todas as pessoas que aparecem na foto para usar a imagem delas neste vídeo"` (`consent: true`). Já `animated-poster` e `product-ad` têm `needs_image: true`, mas `consent: false`, pois lidam com artes gráficas ou fotos de objetos comerciais!

---

## 3. Dissecação dos 24 Templates Públicos da Comunidade (`/api/v1/templates/public`)

Enquanto o documento `10-brand-kit-templates-agendamento-e-launchers.md` analisou os **8 Seed Templates oficiais** da plataforma, a sondagem autenticada em `GET /api/v1/templates/public` (`api_probes.templates_public.body.items` em `/tmp/ro_7_fronts.json`) revelou os **24 templates públicos reais criados e publicados por usuários e agências brasileiras**, ordenados por popularidade (`use_count`).

### 3.1. Ranking Completo dos 24 Templates Públicos e Genealogia de Forks

| Pos. | Nome do Template (`name`) | ID (`id`) | Autor (`author.name`) | Usos (`use_count`) | Formato | Origem / Fork (`forked_from_seed_id` ou `source_template_id`) | Fundo (`background.kind`) | Qtd. Elementos | O que o Layout Faz na Prática |
| :---: | :--- | :--- | :--- | :---: | :---: | :--- | :--- | :---: | :--- |
| **1º** | **`template-vicecentral`** | `01m11dbx3s5b4b44wzdshvera5` | `CONECTA LTDA` | **311** | `vertical` | Criado do zero | `blur-video` (`blur: 24`) | **6** | **Portal de Notícias/Fofoca Roxo:** Foto de capa no topo (`y: 0..42%`), tarja roxa `#8441FF` no meio (`y: 31%`) com `{{title}}` em Poppins, vídeo principal embaixo (`y: 42..101%`), selo circular de avatar (`x: 84%, y: 43%`) e overlay PNG no rodapé. |
| **2º** | **`KORTEZ`** | `01m0edmtmxgmdx5b4s0w6rmfr7` | `DAVI PEIXOTO DE OLIVEIRA` | **182** | `vertical` | Fork de `01m0b76twreat9mys5ac3jn3y6` | `solid` (`#000000`) | **1** | **Cinema Black:** Fundo preto sólido com `video-slot` centralizado no terço superior-médio (`y: 15%, height: 50%`) e `backgroundBlur: 14`, deixando a base livre para legendas grandes. |
| **3º** | **`meu template`** | `01m1j1akhaptawtcxt9d684t29` | `Gabriel machado` | **160** | `vertical` | Criado do zero (com `brandKit`) | `None` | **1** | **Marca d'Água de Rodapé:** Aplica apenas 1 banner/logo PNG (`width: 70%, height: 21.2%`) centralizado na base (`x: 16%, y: 80%`) sobre o corte. |
| **4º** | **`Dopamina Dupla`** | `01m0dmy81y5j1r7ezwz7at7k63` | `Alvino Barbosa da Silva Neto` | **157** | `vertical` | Fork de `01m00rdqp3ac0wd3ws53yjej63` (*Dominick Betancurt*) | `solid` (`#07070A`) | **8** | **Retenção Extrema Split-Screen:** Topo roxo `"NÃO DESVIA O OLHAR 👁️"`, vídeo no topo, divisória neon ciano `#22D3EE` + pílula amarela `"A PARTE BOA É AGORA"` no meio (`y: 49%`), vídeo hipnótico de Subway Surfers (`brainrots_30s/subway/1.mp4`) embaixo + barra de progresso ciano + legenda `After Effects Creato Display` (`ae-247`). |
| **5º** | **`Template sem nome`** | `01m0td6vpjpedzq9qzk391sx8h` | `NA TELINHA TV` | **150** | `vertical` | Criado do zero | `image` (Moldura JPG própria) | **1** | **Moldura de Canal de TV/Cortes:** Usa uma imagem JPG 9:16 personalizada como `background` e encaixa o `video-slot` com `crop: "face-track"` no centro (`y: 21%, height: 60%`). |
| **6º** | **`Template sem nome`** | `01m1vyyzhtztemxq09w5w4tdn6` | `contato.avelinovlogs@gmail.com` | **130** | `vertical` | Fork do #5 (`01m0td6vpjpedzq9qzk391sx8h`) | `solid` (`#FFFFFF`) | **2** | **Cabeçalho PNG + Vídeo 76%:** Fundo branco, imagem PNG no topo (`y: 0..34%`) e `video-slot` (`face-track`) ocupando os 76% inferiores (`y: 24..100%`). |
| **7º** | **`Minecraft + História`** | `01m0t4kthbkazvbmhpgen86kyr` | `Josiel Silva` | **105** | `vertical` | Fork do seed `minecraft-historia` | `gradient` (`emerald`) | **4** | **Storytelling + Parkour Arredondado:** Vídeo `face-track` no topo com cantos super arredondados (`borderRadius: 61`), gameplay de Minecraft no fundo (`y: 53..100%, borderRadius: 99`), barra de progresso rosa `#F43F5E` com bolinha (`showHandle: true`) e legenda `Luckiest Guy` com animação *bounce* por palavra. |
| **8º** | **`defaultricksz`** | `01m2dvbghnnbsrqkzt2jw149pz` | `Leandro Henriques` | **101** | `vertical` | Criado do zero | `None` | **6** | **Estilo Twitter/Branco Duplo Video-Slot:** Faixa branca no topo (`y: 0..17%`) com avatar redondo, handle `"rickszclips"` e `"titulo do vídeo"` na fonte `Komika`, seguido de **dois `video-slots` empilhados** (`y: 17..50%` e `y: 49..100%`) para mostrar dois ângulos/webcams! |
| **9º** | **`BELA 01`** | `01m2gazn39vqwpxnd53pbzyg34` | `Ana Beatriz Aguiar Montenegro` | **86** | `vertical` | Criado do zero | `None` | **1** | **Título Vinculado Simples:** Único elemento de texto vinculado ao título do corte (`bindToCutTitle: true`) na posição `y: 63%` com fonte `Poppins` branca e borda preta (`strokeWidth: 4`). |
| **10º** | **`Curuclips`** | `01m2h1kq2fd8d3asj09zzvrd0z` | `Cleverson Bhering Clare Junior` | **63** | `vertical` | Criado do zero | `none` | **0** | **Preset de Filtro de Cor e Animação:** `elements: []`, usado apenas para salvar `colorFilter` e `animations` padrão do canal Curuclips. |
| **11º** | **`Choquei`** | `01m28byaqzjemj6q8t0emfy3wh` | `JOAO BIG` | **63** | `vertical` | Fork do seed `choquei` | `blur-video` (`blur: 10`) | **4** | **Jornalismo de Fofoca Choquei:** Imagem ilustrativa no topo (`y: 7..47%`), `video-slot` (`face-track`) embaixo (`y: 46.9..100%`), **onda vermelha SVG (`#DC2626`)** na divisa (`y: 26.3%`) e manchete `{{title}}` em `Montserrat` peso `900` com contorno preto. |
| **12º** | **`Padrão Incrível`** | `01m2bfss1z5ng6qew7qz3qxq5k` | `Dener` | **51** | `vertical` | Fork do seed `x-em-alta` | `solid` (`#000000`) | **9** | **Card de Post do X (Twitter) Completo:** Card branco (`x: 5%, y: 8%, w: 90%, h: 90%`), avatar, nome `"Melhores Vídeos ✓"`, handle `"@invenciveis · 2 min"`, ícone `"𝕏"`, vídeo `face-track` arredondado (`borderRadius: 26`) com suporte a Chroma Key configurado, data `"· Set 2026 ·"` e contador animado (`animateNumbers: true`). |
| **13º** | **`PR TIAGO1`** | `01m1cfhhvknk6qnv9ys67gb1a1` | `Miqueias Tiago de Souza` | **35** | `vertical` | Fork do seed `leo-dias-2` | `solid` (`#050505`) | **12** | **Adaptação Cristã/Rádio do Layout Léo Dias (O mais complexo — 12 elementos!):** Vídeo `face-track` nos 69% superiores, coluna dourada vertical `"F U R O"` à direita, avatar do pastor/repórter, selo vermelho inclinado (`rotation: -1`) `"EXCLUSIVO"`, nome do programa `"Debate Maravilha FM"`, painel preto inferior com `{{title}}`, assinatura `"Pastor Miquéias Tiago"` e rodapé `"CONTEÚDO EXCLUSIVO"`. |
| **14º** | **`meia tela`** | `01m5yyewp8dkaexma1ya75wqn3` | `Eliasafe José da Silva` | **12** | `vertical` | Criado do zero | `none` | **3** | **Imagem Superior + Tarja Vermelha + Vídeo Inferior:** Foto no topo (`y: -7..38%`), texto `Bebas Neue` com fundo vermelho (`#ff0000`, opacidade `0.82`) na divisa (`y: 28%`) e vídeo embaixo (`y: 31..100.5%`). |
| **15º** | **`1`** | `01m49k4gy1s8y94grpakqx2mhz` | `PATRICK OLIVEIRA` | **12** | `vertical` | Criado do zero | `None` | **2** | **Split-Screen Puro 50/50 (`cover`):** Dois `video-slots` empilhados (`y: -1..49%` e `y: 48.5..101%`), ambos com `crop: "cover"`. |
| **16º** | **`2`** | `01m49kh6rh2477473gt4ykaw17` | `PATRICK OLIVEIRA` | **11** | `vertical` | Fork do #15 (`01m49k4gy1s8y94grpakqx2mhz`) | `None` | **2** | **Split-Screen Híbrido (`face-track` + `cover`):** Idêntico ao #15, mas altera o slot superior para `crop: "face-track"` mantendo o inferior em `cover`. |
| **17º** | **`TEMPLATE SUBSOLORIMA`** | `01m405rrm59k041c05kx0njc0k` | `Iago Maia` | **10** | `vertical` | Criado do zero | `solid` (`#000000`) | **4** | **Batalha de Rima / Cultura Hip-Hop:** Fundo preto, vídeo no centro (`y: 20..71%`), logo arredondado à esquerda (`x: 9%, y: 76%`), linha divisória fina branca (`height: 0.16%`, opacidade `0.35`) e assinatura `"PORTAL"` com espaçamento largo (`letterSpacing: 3`). |
| **18º** | **`Wild Rift Rounds`** | `01m4vcrv2wrtd11j68nxeecsty` | `Rainier Gomes Pironi` | **9** | `vertical` | Criado do zero | `None` | **1** | **Overlay Gamer de Rodapé:** Banner PNG horizontal (`width: 105%, height: 14%`) na altura `y: 65%` para cortes de *League of Legends: Wild Rift*. |
| **19º** | **`Padrão`** | `01m4ekbpfn4amgmqvwnsqfrtmw` | `Luís Gustavo de Sousa Camargo` | **9** | **`horizontal`** | Criado do zero | `None` | **1** | **Único Template Horizontal (16:9) da Galeria:** Marca d'água PNG semitransparente (`opacity: 0.26`) no canto inferior esquerdo (`x: -2%, y: 68%, w: 26%, h: 30%`). |
| **20º** | **`template-vicecentral` (Fork)** | `01m5fs1yr8c40qcvga19w55xyx` | `Luiz Gustavo Lima` | **8** | `vertical` | Fork do #1 (`01m11dbx3s5b4b44wzdshvera5`) | `blur-video` (`blur: 24`) | **5** | **Customização do ViceCentral:** Troca a tarja roxa `#8441FF` por preta `#000000`, remove o selo de avatar e substitui as imagens de topo e rodapé pelas da própria página. |
| **21º** | **`LOGO`** | `01m4b9j46h06h0m3bca63m5y9b` | `CARLOS EDUARDO CARDOZO MENDES` | **8** | `vertical` | Criado do zero | `None` | **1** | **Marca d'Água Central Anti-Roubo:** Logo PNG posicionado bem no centro da tela (`x: 41%, y: 47%, w: 17.8%, h: 11%`) com **`opacity: 0.26`** para impedir que outros clipadores roubem o corte! |
| **22º** | **`Curuclips` (Fork)** | `01m49wvrw3dgb61pqedeya4akp` | `Patrick Ferreira Carneiro de olivera` | **8** | `vertical` | Fork do #10 (`01m2h1kq2fd8d3asj09zzvrd0z`) | `none` | **0** | Cópia direta do preset de filtro de cor/animação Curuclips. |
| **23º** | **`Template sem nome`** | `01m499te9k5h8rejgzefjr3r7t` | `Willian José Barbieri` | **7** | `vertical` | Criado do zero | `None` | **1** | Banner PNG (`fit: "contain"`, `w: 80.5%, h: 25%`) no rodapé (`x: 9.75%, y: 81%`). |
| **24º** | **`Template sem nome`** | `01m4sq26h46apgaqyzdhd9hs75` | `Wellingthon Balbino` | **4** | `vertical` | Criado do zero | `None` | **1** | Marca d'água larga (`w: 93%, h: 18.5%`) em `y: 63%` com `opacity: 0.3` e leve inclinação (`rotation: 1`). |

---

### 3.2. Anatomia JSON dos 4 Templates Mais Complexos e Virais

Abaixo examinamos o código JSON real dos 4 templates mais sofisticados da galeria pública, que demonstram como o motor de composição (`1080x1920`, coordenadas percentuais `0..100`) combina camadas de vídeo, formas vetoriais, textos dinâmicos (`{{title}}`) e estilos de legenda (`captionsStyle`):

#### A. `Dopamina Dupla` (`id: 01m0dmy81y5j1r7ezwz7at7k63` — 8 Elementos + Legenda After Effects `ae-247`)
Criado por *Alvino Barbosa da Silva Neto* (a partir do template `01m00rdqp3ac0wd3ws53yjej63` de *Dominick Betancurt*), acumula **157 usos** e é uma aula de engenharia de retenção para TikTok/Shorts:
1. **Topo Roxo (`top-accent` + `hook`):** Faixa `#8441FF` (`y: 0..6%`) com o texto fixo **`"NÃO DESVIA O OLHAR 👁️"`** em `Archivo Black`.
2. **Divisória Central com Gatilho de Curiosidade (`neon-divider` + `retention-pill` + `retention-copy`):** Na metade exata da tela (`y: 49.2..54.2%`), desenha uma linha neon ciano (`#22D3EE`) e sobrepõe uma pílula amarela (`#FDE047`, `borderRadius: 16`) com a frase **`"A PARTE BOA É AGORA"`**.
3. **Brainrot Nativo + Barra de Progresso (`subway` + `progress`):** Carrega `https://cdn.realoficial.com.br/brainrots_30s/subway/1.mp4` (`muted: true, loop: true`) na metade inferior (`y: 59..106%`) e uma barra de progresso ciano no extremo rodapé (`y: 98.8%, height: 1.2%`).
4. **Legenda After Effects (`after-effects-247`):** Configura `captionsZone` exatamente acima da divisória (`y: 41%, height: 10%`) usando a fonte `After Effects Creato Display` (peso `900`, `fontSize: 110`, cor primária `#FFFFFF` e destaque `#FBBF24` com variante `ae-247`).

```json
{
  "id": "01m0dmy81y5j1r7ezwz7at7k63",
  "name": "Dopamina Dupla",
  "description": "Corte e Subway em tela dividida com barra de retenção neon",
  "use_count": 157,
  "forked_from": {
    "id": "01m00rdqp3ac0wd3ws53yjej63",
    "name": "Dopamina Dupla",
    "author": { "id": "01kzhqn60rj11wk8pnbjj0z9m7", "name": "Dominick Betancurt" }
  },
  "data": {
    "format": "vertical",
    "background": { "kind": "solid", "color": "#07070A" },
    "composition": { "width": 1080, "height": 1920 },
    "elements": [
      {
        "id": "top-accent",
        "kind": "shape",
        "shape": "rect",
        "fill": "#8441FF",
        "rect": { "x": 0, "y": 0, "width": 100, "height": 6 },
        "zIndex": 0
      },
      {
        "id": "hook",
        "kind": "text",
        "content": "NÃO DESVIA O OLHAR 👁️",
        "rect": { "x": 3, "y": 3, "width": 88, "height": 4 },
        "style": {
          "align": "center",
          "color": "#FFFFFF",
          "fontFamily": "Archivo Black",
          "fontSizePct": 2.59,
          "lineHeight": 1.08,
          "letterSpacing": 0.4
        },
        "zIndex": 1
      },
      {
        "id": "subway",
        "kind": "video",
        "src": "https://cdn.realoficial.com.br/brainrots_30s/subway/1.mp4",
        "fit": "cover",
        "loop": true,
        "muted": true,
        "durationInSeconds": 30,
        "rect": { "x": 0, "y": 59, "width": 100, "height": 47 },
        "zIndex": 3
      },
      {
        "id": "neon-divider",
        "kind": "shape",
        "shape": "rect",
        "fill": "#22D3EE",
        "rect": { "x": 0, "y": 51.6, "width": 100, "height": 1.4 },
        "zIndex": 4
      },
      {
        "id": "retention-pill",
        "kind": "shape",
        "shape": "rect",
        "fill": "#FDE047",
        "borderRadius": 16,
        "rect": { "x": 22, "y": 49.2, "width": 56, "height": 5 },
        "zIndex": 5
      },
      {
        "id": "retention-copy",
        "kind": "text",
        "content": "A PARTE BOA É AGORA",
        "rect": { "x": 24, "y": 50, "width": 52, "height": 3 },
        "style": {
          "align": "center",
          "color": "#09090B",
          "fontFamily": "Archivo Black",
          "fontSizePct": 1.81
        },
        "zIndex": 6
      },
      {
        "id": "progress",
        "kind": "progress",
        "direction": "ltr",
        "fillColor": "#22D3EE",
        "trackColor": "#27272A",
        "showHandle": false,
        "rect": { "x": 0, "y": 98.8, "width": 100, "height": 1.2 },
        "zIndex": 7
      }
    ],
    "captionsZone": { "rect": { "x": 6, "y": 41, "width": 86, "height": 10 } },
    "captionsStyle": {
      "fontFamily": "After Effects Creato Display",
      "fontSize": 110,
      "templateId": "after-effects-247",
      "templateStyle": "after-effects",
      "highlightColor": "#FBBF24",
      "maxWordsPerPage": 3,
      "animationDuration": 0.44,
      "pageDurationInMilliseconds": 900,
      "templateConfig": {
        "afterEffectsVariant": "ae-247",
        "fontWeight": "900",
        "textTransform": "uppercase",
        "subtitleGrouping": { "wordsPerGroup": 6, "maxGapBetweenWords": 0.8, "respectPunctuation": true }
      }
    }
  }
}
```

#### B. `PR TIAGO1` (`id: 01m1cfhhvknk6qnv9ys67gb1a1` — 12 Elementos, Fork de `leo-dias-2`)
Este template mostra como um criador do nicho gospel/rádio (*Pastor Miquéias Tiago*, programa *Debate Maravilha FM*) adaptou o seed de jornalismo de celebridades **`leo-dias-2`** para criar um layout de **12 camadas simultâneas**:
* `zIndex 0` (`video`): `video-slot` com `crop: "face-track"` ocupando `y: 0..69%`.
* `zIndex 1..2` (`gold-corner` + `edition`): Faixa vertical dourada semitransparente (`#F5C518CC`, `x: 89..100%, y: 0..69%`) com o texto vertical empilhado **`"F\nU\nR\nO"`** em preto.
* `zIndex 3..5` (`reporter-ring` + `reporter-avatar` + `reporter`): Foto circular do pastor com anel branco em `x: 8%, y: 57%` e crédito em itálico **`"Debate Maravilha FM"`**.
* `zIndex 6..7` (`exclusive-pill` + `exclusive`): Tarja vermelha (`#E91E3A`) levemente inclinada (`rotation: -1`) com o selo **`"EXCLUSIVO"`**.
* `zIndex 8..11` (`headline-panel` + `title` + `brand` + `exclusive-footer`): Painel escuro (`#050505`, `y: 65.5..93%`) que recebe automaticamente o título do corte (`content: "{{title}}", bindToCutTitle: true`) em `Archivo Black`, mais rodapé duplo com `"Pastor Miquéias Tiago"` à esquerda e `"CONTEÚDO EXCLUSIVO"` em `Roboto Mono` dourado à direita.

```json
{
  "id": "01m1cfhhvknk6qnv9ys67gb1a1",
  "name": "PR TIAGO1",
  "forked_from_seed_id": "leo-dias-2",
  "use_count": 35,
  "data": {
    "background": { "kind": "solid", "color": "#050505" },
    "captionsZone": { "rect": { "x": 10, "y": 48, "width": 80, "height": 10 } },
    "elements": [
      { "id": "video", "kind": "video-slot", "crop": "face-track", "rect": { "x": 0, "y": 0, "width": 100, "height": 69 }, "zIndex": 0 },
      { "id": "gold-corner", "kind": "shape", "shape": "rect", "fill": "#F5C518CC", "rect": { "x": 89, "y": 0, "width": 11, "height": 69 }, "zIndex": 1 },
      { "id": "edition", "kind": "text", "content": "F\nU\nR\nO", "rect": { "x": 90, "y": 4, "width": 8, "height": 20 }, "style": { "color": "#090909", "fontFamily": "Archivo Black", "fontSizePct": 2.53, "lineHeight": 0.95 }, "zIndex": 2 },
      { "id": "reporter-ring", "kind": "shape", "shape": "circle", "fill": "#FFFFFF", "rect": { "x": 8, "y": 57, "width": 13, "height": 7.3 }, "zIndex": 3 },
      { "id": "reporter-avatar", "kind": "image", "role": "avatar", "borderRadius": 999, "rect": { "x": 9, "y": 58, "width": 11, "height": 6.2 }, "zIndex": 4 },
      { "id": "reporter", "kind": "text", "content": "Debate Maravilha FM", "rect": { "x": 22, "y": 57.3, "width": 42, "height": 2.4 }, "style": { "color": "#FFFFFF", "fontFamily": "Inter", "fontStyle": { "weight": "700", "variant": "italic" }, "fontSizePct": 1.32 }, "zIndex": 5 },
      { "id": "exclusive-pill", "kind": "shape", "shape": "rect", "fill": "#E91E3A", "rotation": -1, "borderRadius": 4, "rect": { "x": 22, "y": 60, "width": 42, "height": 5.2 }, "zIndex": 6 },
      { "id": "exclusive", "kind": "text", "content": "EXCLUSIVO", "rotation": -1, "rect": { "x": 24, "y": 60.7, "width": 38, "height": 3.4 }, "style": { "color": "#FFFFFF", "fontFamily": "Archivo Black", "fontSizePct": 2.48 }, "zIndex": 7 },
      { "id": "headline-panel", "kind": "shape", "shape": "rect", "fill": "#050505", "rect": { "x": 0, "y": 65.5, "width": 100, "height": 27.5 }, "zIndex": 8 },
      { "id": "title", "kind": "text", "content": "{{title}}", "bindToCutTitle": true, "rect": { "x": 6, "y": 68, "width": 88, "height": 18 }, "style": { "align": "center", "color": "#FFFFFF", "fontFamily": "Archivo Black", "fontSizePct": 4.15, "lineHeight": 0.95 }, "zIndex": 9 },
      { "id": "brand", "kind": "text", "content": "Pastor Miquéias Tiago", "animateNumbers": true, "rect": { "x": 6, "y": 94, "width": 55, "height": 4 }, "style": { "align": "left", "color": "#FFFFFF", "fontFamily": "Archivo Black", "fontSizePct": 2.37 }, "zIndex": 10 },
      { "id": "exclusive-footer", "kind": "text", "content": "CONTEÚDO EXCLUSIVO", "rect": { "x": 62, "y": 94.2, "width": 32, "height": 3 }, "style": { "align": "right", "color": "#F5C518", "fontFamily": "Roboto Mono", "fontSizePct": 1.14, "letterSpacing": 0.7 }, "zIndex": 11 }
    ]
  }
}
```

#### C. `Choquei` (`id: 01m28byaqzjemj6q8t0emfy3wh` — 4 Elementos com Onda SVG Inline)
Um detalhe técnico brilhante do template `Choquei` (63 usos, fork de `choquei`) é o elemento `bar-2` (`zIndex: 2, y: 26.3%, height: 15.26%`): em vez de carregar um PNG externo pesado, a tarja vermelha ondulada característica das páginas de fofoca brasileiras é embutida como uma **Data URI SVG vetorial com curvas de Bézier cúbicas (`<path d="M0,75 C50,50 ... Z" fill="#DC2626"/>`)**, sobreposta pelo título `{{title}}` em `Montserrat` Black (`weight: 900`) com contorno preto (`strokeWidth: 3`):

```json
{
  "id": "01m28byaqzjemj6q8t0emfy3wh",
  "name": "Choquei",
  "forked_from_seed_id": "choquei",
  "use_count": 63,
  "data": {
    "background": { "kind": "blur-video", "blur": 10 },
    "elements": [
      {
        "id": "image-mtx0qjpi-1",
        "kind": "image",
        "fit": "cover",
        "src": "https://cdn.realoficial.com.br/templates/01m28byaqzjemj6q8t0emfy3wh/a88eae38-f402-4787-9fb6-9289ac1c61e6.png",
        "rect": { "x": 1, "y": 7, "width": 100, "height": 40 },
        "zIndex": 0
      },
      {
        "id": "video-1",
        "kind": "video-slot",
        "crop": "face-track",
        "backgroundBlur": 10,
        "rect": { "x": 0, "y": 46.927, "width": 100, "height": 53.073 },
        "zIndex": 1
      },
      {
        "id": "bar-2",
        "kind": "image",
        "fit": "fill",
        "src": "data:image/svg+xml,%3Csvg%20viewBox%3D%220%2040%20800%20120%22%20preserveAspectRatio%3D%22none%22%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%3E%3Cpath%20d%3D%22M0%2C75%20C50%2C50%20110%2C60%20170%2C55%20C250%2C48%20330%2C68%20410%2C62%20C490%2C55%20570%2C70%20650%2C60%20C720%2C53%20770%2C65%20800%2C75%20L800%2C125%20C760%2C145%20710%2C135%20650%2C140%20C570%2C148%20490%2C132%20410%2C138%20C330%2C145%20250%2C130%20170%2C138%20C110%2C145%2050%2C135%200%2C125%20Z%22%20fill%3D%22%23DC2626%22%2F%3E%3C%2Fsvg%3E",
        "rect": { "x": -2.778, "y": 26.325, "width": 105.556, "height": 15.26 },
        "zIndex": 2
      },
      {
        "id": "text-3",
        "kind": "text",
        "content": "{{title}}",
        "bindToCutTitle": true,
        "rect": { "x": 3.704, "y": 29.072, "width": 92.593, "height": 10.682 },
        "style": {
          "align": "center",
          "color": "#FFFFFF",
          "fontFamily": "Montserrat",
          "fontStyle": { "weight": "900", "variant": "normal" },
          "fontSizePct": 2.5,
          "strokeColor": "#000000",
          "strokeWidth": 3
        },
        "zIndex": 3
      }
    ]
  }
}
```

#### D. `Minecraft + História` (`id: 01m0t4kthbkazvbmhpgen86kyr` — 4 Elementos + `captionStyleRecipe` Completa)
Este template expõe a estrutura completa do motor de animação de legendas **`style-map-reaction`** (`captionStyleRecipe`), que anima cada palavra (`scope: "token"`) com 3 curvas simultâneas durante `260ms`:
* **Canal `alpha`**: `0 -> 1` em `t = 0..0.4` (`easeOutQuad`).
* **Canal `scale`**: `0.4 -> 1.15 -> 1.0` (`easeOutBack` seguido de `easeOutQuad`, criando o efeito elástico de *overshoot*).
* **Canal `translateY`**: `-14 -> 0` (`easeOutBounce`), fazendo cada palavra saltar em amarelo `#FFD600` (`fontSizeVh: 6.6` vs `6.0` das palavras inativas) exatamente na linha divisória (`yPercent: 74`) entre o rosto do narrador e o vídeo de parkour de Minecraft!

```json
{
  "captionStyleRecipe": {
    "text": {
      "color": "#FFFFFF",
      "fontFamily": "Luckiest Guy",
      "fontSizeVh": 6,
      "fontWeight": 400,
      "textTransform": "uppercase",
      "outline": { "size": 0.7, "color": "#000000" },
      "shadow": { "blur": 6, "size": 0, "color": "#000000", "offsetXPercent": 0, "offsetYPercent": 0.3 }
    },
    "spokenWord": {
      "text": { "color": "#FFD600", "fontSizeVh": 6.6 }
    },
    "placement": {
      "anchor": { "xPercent": 50, "yPercent": 74 }
    },
    "motion": {
      "entrance": {
        "name": "bounce",
        "scope": "token",
        "durationMs": 260,
        "hideInactiveTokens": false,
        "channels": [
          { "channel": "alpha", "points": [{ "at": 0, "curve": "out-quad", "value": 0 }, { "at": 0.4, "value": 1 }] },
          { "channel": "scale", "points": [{ "at": 0, "curve": "out-back", "value": 0.4 }, { "at": 0.55, "curve": "out-quad", "value": 1.15 }, { "at": 1, "value": 1 }] },
          { "channel": "translateY", "points": [{ "at": 0, "curve": "out-bounce", "value": -14 }, { "at": 1, "value": 0 }] }
        ]
      }
    }
  }
}
```

---

## 4. O que os 24 Templates Públicos Revelam sobre os Criadores Brasileiros (e Como Usar no AutoClips)

A análise empírica dos 24 templates mais usados na comunidade brasileira revela **4 padrões claros de comportamento**:
1. **O Layout "Portal de Notícias / Fofoca" é o Campeão Absoluto de Uso:** O 1º lugar isolado (`template-vicecentral`, com **311 usos**), o 11º (`Choquei`, 63 usos), o 12º (`Padrão Incrível` / X, 51 usos) e o 13º (`PR TIAGO1` / Léo Dias, 35 usos) provam que os clipadores brasileiros adoram **transformar cortes de podcast em "manchetes urgentes de portal"**, combinando uma imagem/foto fixa no topo, uma tarja colorida (`#8441FF` roxa ou `#DC2626` vermelha) com o `{{title}}` no meio e o vídeo na metade inferior.
2. **Marca d'Água Central de Baixa Opacidade contra Re-upload (`opacity: 0.26–0.30`):** Vários templates (`LOGO`, `Padrão`, `Template sem nome #24`) consistem exclusivamente em um logotipo PNG posicionado no centro/terço inferior do vídeo com **26% a 30% de opacidade**, técnica clássica de clipadores de campeonato para impedir que concorrentes baixem o corte pronto e repostem em outra conta.
3. **Forte Reutilização por Fork:** Metade dos templates mais complexos não foi desenhada do zero, mas criada via *fork* dos *Seed Templates* oficiais (`choquei`, `leo-dias-2`, `x-em-alta`, `minecraft-historia`), trocando apenas o avatar, o `@handle` e as cores para a identidade do canal.

### Como Absorver no AutoClips (`src/autoclips/edit.py` e `src/autoclips/miniatura.py`)
* **Novo Modo de Layout `portal_manchete` no `edit.py`:** Inspirado no `template-vicecentral` (#1 mais usado) e no `PR TIAGO1` (`leo-dias-2`), podemos adicionar no `edit.py` uma opção de layout onde o topo exibe o frame de maior impacto do convidado (ou a capa gerada pelo `miniatura.py`), cruzado ao centro por uma tarja com o `gancho` em `Archivo Black` / `Montserrat Black` e o vídeo `face-track` abaixo.
* **Presets de Expressão no `miniatura.py`:** Adotar a taxonomia das 3 capas de corte do `/ai-studio/character` (**`cara de choque`**, **`apontando`** e **`cenário temático`**) como critérios de pontuação automática de frames no `miniatura.py` para o canal **Papo de Dono**.
