# 16. Catálogo Integral dos 73 Estilos + 18 Desafios do "Real Fantasia", o Módulo "Faceless" e a Descoberta da Geração Procedural em Código pelo Claude

**Pacotes JS dissecados:** `31uxj78g4yb9t.js` (2,01 MB), `2ihegez8tmckz.js` (34 KB), `0gt9q2algj2zk.js` (37 KB), `32ej_vyqkfsa_.js` (54 KB)  
**Rota analisada:** `https://app.realoficial.com.br/real-fantasia` (`/api/v1/what-if`)

---

## 1. A Grande Descoberta Arquitetural: Os Vídeos do "Real Fantasia" São Escritos em Código pelo Claude!

Ao inspecionar o componente React da página `/real-fantasia` (`2ihegez8tmckz.js`) e o dicionário de strings (`31uxj78g4yb9t.js`), descobrimos o segredo técnico mais interessante de toda a plataforma:

**Os vídeos do Real Fantasia (`Planeta de Brinquedo`, `Corrida de Bolinhas`, `Plinko`, `Fuga do Círculo`, `Diorama Isométrico`, `Cidade Low-Poly`, `Central de Crise`, etc.) NÃO são gerados por modelos de difusão de vídeo caras e lentas (como Kling ou Sora). Eles são animações procedurais (Three.js / Canvas 2D / SVG / WebGL) escritas em código pelo Claude (Anthropic) e gravadas em MP4 a 30/60 fps!**

### 1.1. A Prova no Código-Fonte (`2ihegez8tmckz.js` e `31uxj78g4yb9t.js`)
Veja o objeto literal extraído do pacote `31uxj78g4yb9t.js`:

```json
"claude": {
  "button": "Fazer com o meu Claude",
  "title": "Fazer com o seu Claude",
  "description": "O seu Claude escreve o vídeo em código no estilo escolhido e o seu navegador grava o MP4. Não usa créditos, e o MP4 não é enviado ao Real Oficial.",
  "narration": "Com narração",
  "narrationVoice": "voz {{voice}}",
  "promptLabel": "Pedido para o Claude",
  "open": "Abrir no claude.ai",
  "copy": "Copiar pedido",
  "prompt": "Faça um Real Fantasia com o Real Oficial, escrito por você em código. Estilo: {{style}} (style_id {{styleId}}). Tema: {{topic}}. Idioma do vídeo: {{language}}. {{narration}} Comece pelo ro_fantasia_guide e pelo ro_fantasia_styles com esse style_id.",
  "narrationYes": "Narração: sim, com a voz {{voice}} ({{voiceId}}).",
  "narrationNo": "Sem narração.",
  "planNotice": "Para usar o Real Fantasia com o seu Claude é preciso ter um plano ativo."
}
```

### 1.2. Como Esse Pipeline Funciona nas Duas Modalidades?

```mermaid
flowchart TB
    subgraph ModeA["Modalidade 1: 'Gerar no Fantasia' (No Servidor · Custa 25 Créditos)"]
        U1["Usuário escolhe Estilo (1 dos 73) + Tema + Voz"] --> API["POST /api/v1/what-if"]
        API --> S1["1. scripting: Claude API escreve o roteiro no tom do estilo"]
        S1 --> S2["2. narrating: ElevenLabs gera áudio + timestamps palavra por palavra"]
        S2 --> S3["3. imaging: Claude API escreve as cenas em código (Three.js / Canvas 2D / SVG)"]
        S3 --> S4["4. rendering: Worker Headless Chromium renderiza e grava MP4 9:16 c/ legendas"]
    end

    subgraph ModeB["Modalidade 2: 'Fazer com o meu Claude' (BYO-Claude via MCP · 0 Créditos!)"]
        U2["Assinante clica em 'Fazer com o meu Claude'"] --> ClaudeWeb["Abre claude.ai/new?q=... com conector MCP ativo"]
        ClaudeWeb --> Tool1["Claude chama ro_fantasia_guide + ro_fantasia_styles(style_id)"]
        Tool1 --> CodeGen["Claude escreve o vídeo completo em código (Artefato / Canvas)"]
        CodeGen --> BrowserRec["O próprio navegador do usuário grava o MP4 localmente (WebCodecs / MediaRecorder)"]
    end
```

* **Por que essa arquitetura é genial?**
  1. **Custo de GPU quase zero**: Gerar 60 segundos de vídeo no `Kling 4.0` custaria `63 créditos/s × 60s = 3.780 créditos` (~R$ 151,00 por vídeo!). Já pedir para o Claude gerar um código Three.js/Canvas procedural + 60s de voz ElevenLabs custa menos de **US$ 0,15 (~R$ 0,85)**, permitindo vender o vídeo completo de 60s por **25 créditos (R$ 1,00)** ainda com lucro!
  2. **Zero Alucinação de Texto, Números e Gráficos**: Em vídeos educativos (*"E se a Terra parasse de girar?"*), simulações de física (*Corrida de Bolinhas*, *Fuga do Círculo*) e quizzes (*Só 1% Acerta*), modelos de difusão erram números, textos e física. Já o código Canvas/Three.js renderiza cronômetros perfeitos, contadores ao vivo, física 2D exata e tipografia nítida!
  3. **Quando o usuário usa o próprio Claude (`Fazer com o meu Claude`)**: O custo de tokens do Claude e o custo de CPU/GPU para gravar o MP4 são transferidos **100% para a conta do Claude e para o navegador do próprio usuário**!

---

## 2. Catálogo Completo dos 55 Estilos Narrativos do "Real Fantasia"

Extraídos integralmente de `31uxj78g4yb9t.js` e `2ihegez8tmckz.js`, divididos entre os estilos 2D/Vetoriais/Papel (`X`) e os estilos 3D/Low-Poly/Toon (`Z`):

### 2.1. Brinquedo, Massinha, Voxel e Low-Poly 3D (32 Estilos)

| # | `style_id` (Slug) | Nome Oficial | Direção de Arte, Textura, Câmera e HUD (`description`) |
| :---: | :--- | :--- | :--- |
| **1** | `toy-planet` | **Planeta de Brinquedo** | Brinquedo 3D · globo de diorama · nuvens fofas |
| **2** | `blocos-de-montar` | **Blocos de Montar** | Brinquedo de blocos 3D · globo em placas · grama com pinos (estilo LEGO) |
| **3** | `massinha-pastel` | **Massinha Pastel** | Massinha pastel · diorama fosco · números gordos em 3D |
| **4** | `planeta-cubo` | **Planeta Cubo** | Planeta de voxels no espaço · interface de jogo retrô |
| **5** | `diorama-isometrico` | **Diorama Isométrico** | Diorama isométrico · blocos de terra no carvão · dados em vermelho |
| **6** | `cidade-low-poly` | **Cidade Low-Poly** | Cidade low-poly ensolarada · contadores ao vivo |
| **7** | `contagem-na-nevoa` | **Contagem na Névoa** | Cidade cinza na névoa · contadores gigantes · destroços |
| **8** | `onda-de-calor` | **Onda de Calor** | Low-poly sob sol forte · sombras longas · termômetro |
| **9** | `varredura-noturna` | **Varredura Noturna** | Nuvem de pontos 3D · fundo escuro · interface âmbar de câmera |
| **10** | `facetas` | **Facetas** | Low-poly facetado · vermelhos e azuis saturados · pixel |
| **11** | `manequins` | **Manequins** | Multidão de manequins · relógio de estação · luz quente |
| **12** | `corte-de-laboratorio` | **Corte de Laboratório** | 3D de estúdio em corte · núcleo aceso · destaque laranja |
| **13** | `gelo-low-poly` | **Gelo Low-Poly** | Low-poly gelado · azul-gelo e branco · um laranja |
| **14** | `rede-desligada` | **Rede Desligada** | 3D noturno azul-marinho · manequins brancos · selos de status |
| **15** | `sitio-ao-anoitecer` | **Sítio ao Anoitecer** | Toon 3D ao anoitecer · sítio com varanda · manchete vermelha |
| **16** | `multidao` | **Multidão** | Simulação de multidão · menino amarelo no meio · setas de mapa |
| **17** | `missao-toon` | **Missão Toon** | Anime toon · herói em cel-shading · HUD de aventura |
| **18** | `salao-toon` | **Salão Toon** | Toon 3D quente · multidão arredondada · cronômetro em serifa |
| **19** | `gigante-gasoso` | **Gigante Gasoso** | Documentário espacial · descida pelas nuvens · altitude em serifa |
| **20** | `canion-urbano` | **Cânion Urbano** | Cânion de prédios low-poly à noite · neon fixo · multidão miúda |
| **21** | `croche` | **Crochê** | Crochê 3D · bonecos de amigurumi · céu lavanda e selos de jogo |
| **22** | `selva-anos-90` | **Selva Anos 90** | 3D de console anos 90 · selva verde-escura · diálogo azul de RPG |
| **23** | `poly-web` | **Poly Web** | Low-poly toon · interface web por cima · legenda branca grossa |
| **24** | `estudio-dourado` | **Estúdio Dourado** | Estúdio de produto · ouro polido · numerais em serifa |
| **25** | `guarda-florestal` | **Guarda-Florestal** | Documentário low-poly · nuvem de tempestade mascote · planta técnica |
| **26** | `sala-de-sinais` | **Sala de Sinais** | 3D de cinema quente · ondas azul-petróleo · numerais finos |
| **27** | `gota-lenta` | **Gota Lenta** | Macro escuro · miniaturas molhadas · HUD de câmera e luz âmbar |
| **28** | `cidade-voxel` | **Cidade Voxel** | Cidade voxel · chamadas de infográfico · rótulos em adesivo |
| **29** | `low-poly-sereno` | **Low-Poly Sereno** | Low-poly sóbrio · luz de dia encoberto · paleta terrosa calma |
| **30** | `lanchonete-doce` | **Lanchonete Doce** | Brinquedo de vinil · lanchonete anos 50 · neon e foco de macro |
| **31** | `sitcom-miniatura` | **Sitcom Miniatura** | Miniatura toon 3D · cenários de sitcom aconchegantes · balões de chat |
| **32** | `cosmos-anos-90` | **Cosmos Anos 90** | 3D de console anos 90 · céu cósmico de pixel · diálogo vermelho de RPG |

### 2.2. Desenho, Quadrinhos, Papel, Tinta, Retrô e Bonecos (23 Estilos)

| # | `style_id` (Slug) | Nome Oficial | Direção de Arte, Textura, Câmera e HUD (`description`) |
| :---: | :--- | :--- | :--- |
| **33** | `arcade-8bit` | **Arcade 8-bit** | Pixel art 16-bit · HUD de fliperama · pôr do sol neon |
| **34** | `fosforo-verde` | **Fósforo Verde** | Monitor de fósforo verde · traço vetorial · terminal |
| **35** | `planta-tecnica` | **Planta Técnica** | Desenho técnico em papel azul · cotas e carimbo (*blueprint*) |
| **36** | `atlas-aquarela` | **Atlas Aquarela** | Mapas em aquarela · papel creme · serifa fina |
| **37** | `museu-de-papel` | **Museu de Papel** | Prancha de museu · papel, nanquim e ocre · etiquetas |
| **38** | `prancha-botanica` | **Prancha Botânica** | Gravura botânica · papel creme · numerais elegantes |
| **39** | `nanquim-dourado` | **Nanquim e Ouro** | Aguada de nanquim · silhuetas · folha de ouro |
| **40** | `xilogravura` | **Xilogravura** | Capa de cordel · entalhe preto no papel · carimbo vermelho |
| **41** | `silhueta-sepia` | **Silhueta Sépia** | Silhuetas no entardecer sépia · recortes de papel · serifa |
| **42** | `cartaz-granulado` | **Cartaz Granulado** | Risografia em coral e cobalto · retícula e grão |
| **43** | `primarias` | **Primárias** | Cartaz impresso · formas em vermelho, azul e amarelo · grão |
| **44** | `grade-suica` | **Grade Suíça** | Design suíço · papel, tinta preta e um laranja |
| **45** | `chapado` | **Chapado** | Desenho chapado com contorno grosso · espaço estrelado |
| **46** | `noite-chapada` | **Noite Chapada** | Vetor chapado na noite azul-marinho · dados em vermelho |
| **47** | `celula-violeta` | **Célula Violeta** | Vetor violeta · brilho magenta · planeta de células |
| **48** | `central-de-crise` | **Central de Crise** | Sala de crise · globo de LED · câmeras e alerta vermelho |
| **49** | `mesa-pop` | **Mesa Pop** | Vetor colorido · material escolar · cartões de papel |
| **50** | `escala-pessego` | **Escala Pêssego** | Editorial mínimo · névoa pêssego · notas de escala |
| **51** | `desenho-anos-30` | **Desenho Anos 30** | Desenho animado dos anos 30 · papel velho · art déco (*Cuphead / Rubber Hose*) |
| **52** | `anime-entardecer` | **Anime ao Entardecer** | Anime pintado ao entardecer · céu violeta · numerais serifados |
| **53** | `quadrinho-noir` | **Quadrinho Noir** | HQ noir em nanquim · chuva · balões e vermelho (*Sin City*) |
| **54** | `palitinho` | **Palitinho** | Boneco de palito · caderno pontilhado · qualquer tema |
| **55** | `boneco-3d` | **Boneco 3D** | Personagem low poly · quarto ao entardecer · qualquer tema |

*(Nota: No dicionário `31uxj78g4yb9t.js` há ainda 8 estilos extras em preparação: `filme-de-animacao`, `vetor-em-faixas`, `massinha-stop-motion`, `noite-de-cinema`, `console-anos-2000`, `quadrinhos-pop`, `traco-de-luz` e `quadro-negro`).*

---

## 3. Catálogo Completo dos 18 "Desafios" Interativos (`challenges`)

Além dos vídeos narrativos, o Real Fantasia possui **18 formatos de vídeos-jogos virais** (simulações de física 2D, quizzes com cronômetro, jogos de sorte e testes de atenção visual) que geram altíssimo volume de comentários e retenção no TikTok/Shorts:

### 3.1. Simulações de Física 2D / Competição (5 Formatos)
| # | `style_id` | Nome | Mecânica Visual (`description`) | Placeholder | Exemplos Oficiais |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **56** | `fuga-do-circulo` | **Fuga do Círculo** | Desafio · bolas presas em anéis neon · quem escapa primeiro? | *Quem contra quem? (até 4)* | `Flamengo x Palmeiras`, `Gato x Cachorro`, `Brasil x Argentina x França` |
| **57** | `corrida-de-bolinhas` | **Corrida de Bolinhas** | Desafio · corrida numa pista com obstáculos · aposte no vencedor | *Quem corre? (até 4)* | `Corinthians x São Paulo`, `Pizza x Hambúrguer`, `Rock x Funk x Sertanejo` |
| **58** | `bola-que-cresce` | **Bola que Cresce** | Desafio · cada quique aumenta a bola · quem chega primeiro? | *Quem contra quem? (até 4)* | `Café x Chá`, `Segunda x Sexta`, `Vermelho x Azul` |
| **59** | `guerra-de-territorio` | **Guerra de Território** | Desafio · as bolas pintam a arena · quem domina mais? | *Quem disputa a arena? (até 4)* | `Marvel x DC`, `Coxinha x Pastel`, `Norte x Sul x Leste x Oeste` |
| **60** | `plinko` | **Plinko** | Sorte · a bolinha cai nos pinos e decide entre as opções | *Qual pergunta a bolinha responde?* | `O que eu janto hoje?`, `Qual filme eu vejo?`, `Para onde eu viajo nas férias?` |

### 3.2. Quizzes de Conhecimento com Cronômetro (4 Formatos)
| # | `style_id` | Nome | Mecânica Visual (`description`) | Placeholder | Exemplos Oficiais |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **61** | `quiz-1-porcento` | **Só 1% Acerta** | Quiz · perguntas com cronômetro, da fácil à difícil | *Tema do quiz* | `Capitais do mundo`, `Futebol brasileiro`, `Novelas brasileiras` |
| **62** | `adivinhe-o-icone` | **Adivinhe pelo Ícone** | Quiz · ícones dão a pista, você adivinha | *Tema* | `Filmes da Disney`, `Profissões`, `Ditados populares` |
| **63** | `verdadeiro-ou-falso` | **Verdadeiro ou Falso** | Quiz · afirmações curiosas com cronômetro | *Tema* | `Curiosidades do corpo humano`, `Animais`, `O espaço` |
| **64** | `conta-99-erram` | **Conta que 99% Erram** | Quiz · contas que parecem fáceis (gerador de discussão nos comentários!) | *Que tipo de conta?* | `Ordem das operações`, `Porcentagem`, `Contas de cabeça` |

### 3.3. Jogos de Opinião e Sorte (5 Formatos)
| # | `style_id` | Nome | Mecânica Visual (`description`) | Placeholder | Exemplos Oficiais |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **65** | `voce-prefere` | **Você Prefere?** | Opinião · escolhas impossíveis, uma atrás da outra (*Would You Rather*) | *Tema das escolhas* | `Comida`, `Superpoderes`, `Vida de rico` |
| **66** | `ranking-as-cegas` | **Ranking às Cegas** | Opinião · ranqueie de 1 a 5 sem saber qual será o próximo item | *O que ranquear?* | `Doces de festa junina`, `Salgados de festa`, `Apps de celular` |
| **67** | `escolha-uma-caixa` | **Escolha uma Caixa** | Sorte · três caixas misteriosas, qual você abriria? | *Tema dos prêmios* | `Viagens`, `Presentes de Natal`, `Lanches` |
| **68** | `roleta` | **Roleta** | Sorte · a roleta gira e decide por você | *O que a roleta decide?* | `Meu fim de semana`, `O lanche de hoje`, `Meu próximo corte de cabelo` |
| **69** | `seu-signo` | **Seu Signo** | Sorte · o que cada signo é, ganha ou faria | *O que cada signo...?* | `O que cada signo seria numa festa`, `Que comida cada signo é`, `Que emprego cada signo teria` |

### 3.4. Jogos Visuais de Atenção, Pausa e Memória (4 Formatos)
| # | `style_id` | Nome | Mecânica Visual (`description`) | Placeholder | Exemplos Oficiais |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **70** | `ache-o-diferente` | **Ache o Diferente** | Atenção · ache o ícone diferente na grade antes do tempo acabar | *Tema dos ícones* | `Comidas`, `Animais`, `Tecnologia` |
| **71** | `conte-os-objetos` | **Conte os Objetos** | Atenção · quantos objetos você consegue contar em movimento? | *Tema dos objetos* | `Frutas e comidas`, `Transportes`, `Escritório` |
| **72** | `pause-na-hora-certa` | **Pause na Hora Certa** | Atenção · pause o vídeo exatamente quando o ícone aparecer (explosão de replays!) | *Tema* | `Comidas`, `O espaço`, `Animais` |
| **73** | `memorize` | **Memorize** | Memória · olhe os itens, memorize e diga nos comentários qual sumiu | *Tema dos ícones* | `Cozinha`, `Praia`, `Escola` |

---

## 4. O Módulo "Vídeos Faceless" (`faceless` no Chunk 0)

Além do Real Fantasia procedural, o pacote `31uxj78g4yb9t.js` revelou um fluxo separado chamado **Vídeos Faceless** (`faceless`), que funciona exatamente como o módulo `dark` do seu **AutoClips**:
1. **Etapa 1 (`Tema`)**: O usuário define o tema (*"3 invenções brasileiras que mudaram o dia a dia"*), o estilo do roteiro (`genre`), o idioma e o **número de cenas (`sceneCount`)**.
2. **Etapa 2 (`Revisar roteiro`)**: Antes de gastar créditos gerando imagens e voz, o usuário edita cena por cena (`Cena 1`, `Cena 2`...) ajustando o texto da `Narração` e a `Descrição da imagem` (`visualPrompt`), escolhe a `Voz`, o `Modelo de imagem` e o tipo de movimento:
   * `Imagens com movimento suave` (*Ken Burns* / Pan & Zoom em imagens estáticas — mais barato!)
   * `Animação com IA` (Image-to-Video em cada cena — mais caro!)
3. **Etapa 3 (`Vídeo`)**: Gera as imagens, a narração e as legendas e abre no Editor Remotion (`/editor`) para ajustes finais.

---

## 5. Como Implementar o Motor de "Vídeos em Código pelo Claude" no AutoClips (Custo R$ 0!)

Você já tem no **AutoClips** (`CLAUDE.md`) a integração direta com o Claude Code CLI (`claude -p`) e o Python com FFmpeg!
Veja como você pode criar o comando `uv run autoclips fantasia "<tema>" --estilo <estilo>`:

1. **Narração + Timestamps de Palavras**:
   * Gera a narração de 45–60s localmente (com o seu worker de voz/TTS) e extrai os timestamps exatos de cada palavra com o `faster-whisper` na sua **RTX 5060** (leva ~1 segundo!).
2. **Geração de Cena Procedural pelo `claude -p`**:
   * Passa o JSON de timestamps das palavras + o guia do estilo (ex.: `central-de-crise`, `planta-tecnica`, `fuga-do-circulo`, `corrida-de-bolinhas`) para o `claude -p` pedindo um script HTML5 Canvas / Three.js autocontido que expõe uma função `window.renderFrame(timeSeconds)` em resolução `1080x1920`.
3. **Gravação Determinística para MP4**:
   * Renderiza os quadros deterministicamente (em Python com `Pillow`/`pycairo`/`moderngl` ou no navegador headless local a 30 fps) e junta com o áudio no `ffmpeg -c:v h264_nvenc`!
   * Resultado: Você ganha uma fábrica infinita de vídeos procedurais 9:16 e 16:9 (mapas animados, contadores financeiros ao vivo para o **Papo de Dono**, gráficos que se desenham no ritmo da fala e simulações geopolíticas/econômicas para o **Ruptura**) sem gastar 1 centavo em APIs de vídeo!
