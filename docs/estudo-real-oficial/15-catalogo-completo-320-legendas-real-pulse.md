# 15. Catálogo Integral dos 320 Templates de Legenda ("Real Pulse") Extraídos do Código-Fonte

**Pacotes JS dissecados:** `08-7ha1ipf3ah.js` (57 KB), `2z4kupvh4fixf.js` (197 KB), `1vvk4alluvvkn.js` (148 KB), `3durcxlgzppay.js` (50 KB)  
**Rotas de referência:** `https://app.realoficial.com.br/docs/caption-templates` e `/debug/ae-captions-compare`

---

## 1. Arquitetura Unificada de Receitas de Legenda (`CaptionStyleRecipe`)

A análise do módulo `832620` em `08-7ha1ipf3ah.js` revelou como o Real Oficial converte um template declarativo (`CaptionStyleRecipe`) para instruções de animação quadro a quadro no `@remotion/player`:

* **Curvas de Easing Suportadas**:
  * `easeOutQuad` (`out-quad`), `easeOutCubic` (`out-cubic`), `easeOutExpo` (`out-expo`), `easeOutBack` (`out-back`), `easeOutBounce` (`out-bounce`), `easeInOutQuad` (`in-out-quad`), `easeInOutCubic` (`in-out-cubic`).
* **Escopos de Animação (`Mode`)**:
  * `phrase` (`element`): Anima a frase inteira como um bloco único (usado nas legendas editoriais e *After Effects*).
  * `type-on` (`perCharacter`): Efeito máquina de escrever letra por letra (*Serif Typewriter*, *Glyph Decode*).
  * `active-token` (`perWordActive`): Anima apenas a palavra sendo pronunciada no instante `t` (bump elástico, karaokê, caixa móvel).
  * `perWord`: Anima a entrada individual de cada palavra da linha em cascata.

---

## 2. Os 13 Motores 3D e Volumétricos Especiais (`category: "3d"`)

Além do `Presença 3D` (`camera-presence-3d`) e do `3D Inclinado` (`tilted-3d`), extraímos de `08-7ha1ipf3ah.js` **11 novos motores 3D WebGL/Three.js (`style-map-*-3d`)**:

| # | ID do Template (`id`) | Nome na Interface | Descrição Técnica e Visual Oficial |
| :---: | :--- | :--- | :--- |
| **1** | `camera-presence-3d` | **Presença 3D** | Palavras com volume dos dois lados do rosto (`subjectMode: "behind"`, `followFace: true`, `depth: 60`), destacadas no ritmo da fala. |
| **2** | `tilted-3d` | **3D Inclinado** | Texto com volume (`layers: 18`, `depth: 48`, `tilt: 16`), inclinado embaixo do rosto (`chinY: 0.4`) e virando a cada troca de quem fala. |
| **3** | `style-map-mirror-rush-3d` | **Mirror Rush 3D** | Vídeo espelhado em uma extrusão 3D estática e texturizada |
| **4** | `style-map-kinetic-wrap-3d` | **Kinetic Wrap 3D** | Cobrinha tipográfica 3D percorrendo toda a borda do vídeo |
| **5** | `style-map-roller-coaster-3d` | **Montanha-russa 3D** | Texto 3D atravessa a tela subindo e descendo em diagonal |
| **6** | `style-map-prism-flip-3d` | **Prism Flip 3D** | Cada letra vira como uma lâmina prismática e encaixa na frase |
| **7** | `style-map-jelly-punch-3d` | **Jelly Punch 3D** | Impacto elástico com volume gelatinoso e ondas na superfície |
| **8** | `style-map-particle-forge-3d` | **Particle Forge 3D** | Centelhas voam do espaço e forjam a legenda na tela |
| **9** | `style-map-hologram-slice-3d` | **Hologram Slice 3D** | Fatias holográficas se alinham com scanlines ciano e magenta |
| **10** | `style-map-neon-echo-3d` | **Neon Echo 3D** | Ecos volumétricos deixam um rastro neon em profundidade |
| **11** | `style-map-type-tunnel-3d` | **Type Tunnel 3D** | As palavras formam um túnel tipográfico em perspectiva |
| **12** | `style-map-voxel-melt-3d` | **Voxel Melt 3D** | Blocos digitais sobem e se fundem até formar a palavra |
| **13** | `style-map-glass-lens-3d` | **Glass Lens 3D** | Vidro prismático translúcido com reflexos que atravessam as letras |

---

## 3. Catálogo Completo dos 62 Templates Clássicos, Karaokê, 3D e Criadores (`08-7ha1ipf3ah.js`)

Abaixo estão todos os 62 templates `style-map` e `KLAP_CAPTION_TEMPLATES` extraídos diretamente do pacote `08-7ha1ipf3ah.js`:

| # | ID (`id`) | Nome | Descrição Oficial | Fonte Padrão | Cores / Destaques |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | `green-fresh` | **Verde Fresco** | Destaque verde sincronizado palavra por palavra | `Montserrat` | `Dinâmico` |
| **2** | `style-map-mirror-rush-3d` | **Mirror Rush 3D** | Vídeo espelhado em uma extrusão 3D estática e texturizada | `Poppins` | `Dinâmico` |
| **3** | `style-map-kinetic-wrap-3d` | **Kinetic Wrap 3D** | Cobrinha tipográfica 3D percorrendo toda a borda do vídeo | `Poppins` | `Dinâmico` |
| **4** | `style-map-roller-coaster-3d` | **Montanha-russa 3D** | Texto 3D atravessa a tela subindo e descendo em diagonal | `Poppins` | `Dinâmico` |
| **5** | `style-map-prism-flip-3d` | **Prism Flip 3D** | Cada letra vira como uma lâmina prismática e encaixa na frase | `Poppins` | `Dinâmico` |
| **6** | `style-map-jelly-punch-3d` | **Jelly Punch 3D** | Impacto elástico com volume gelatinoso e ondas na superfície | `Poppins` | `Dinâmico` |
| **7** | `style-map-particle-forge-3d` | **Particle Forge 3D** | Centelhas voam do espaço e forjam a legenda na tela | `Poppins` | `Dinâmico` |
| **8** | `style-map-hologram-slice-3d` | **Hologram Slice 3D** | Fatias holográficas se alinham com scanlines ciano e magenta | `Poppins` | `Dinâmico` |
| **9** | `style-map-neon-echo-3d` | **Neon Echo 3D** | Ecos volumétricos deixam um rastro neon em profundidade | `Poppins` | `Dinâmico` |
| **10** | `style-map-type-tunnel-3d` | **Type Tunnel 3D** | As palavras formam um túnel tipográfico em perspectiva | `Poppins` | `Dinâmico` |
| **11** | `style-map-voxel-melt-3d` | **Voxel Melt 3D** | Blocos digitais sobem e se fundem até formar a palavra | `Poppins` | `Dinâmico` |
| **12** | `style-map-glass-lens-3d` | **Glass Lens 3D** | Vidro prismático translúcido com reflexos que atravessam as letras | `Poppins` | `Dinâmico` |
| **13** | `manrope-slide` | **Manrope Slide** | Palavras deslizam e acendem em amarelo | `Manrope` | `Dinâmico` |
| **14** | `nunito-box` | **Nunito Box** | Caixas vermelhas surgem palavra por palavra | `Nunito` | `#FF2D55` |
| **15** | `dark-underline` | **Dark Underline** | Faixa escura com sublinhado azul progressivo | `Poppins` | `#52CBFF` |
| **16** | `light-underline` | **Light Underline** | Faixa clara com sublinhado azul progressivo | `Poppins` | `#52CBFF` |
| **17** | `open-underline` | **Open Underline** | Sublinhado aberto com cores alternadas | `Open Sans` | `#FFFF33` |
| **18** | `rainbow` | **Rainbow** | Destaque por palavra em cinco cores vibrantes | `Montserrat` | `#FD3535` |
| **19** | `yellow` | **Yellow** | Linha única amarela, limpa e direta | `Inter` | `Dinâmico` |
| **20** | `classic` | **Classic** | Impacto branco com destaque amarelo clássico | `Poppins` | `#FFFF00` |
| **21** | `sara` | **Sara** | Lexend encorpada com profundidade e vermelho queimado | `Lexend` | `#E13809` |
| **22** | `jimi` | **Jimi** | Titan One grande com profundidade azul e verde | `Titan One` | `#75FA55` |
| **23** | `basker` | **Basker** | Serifa elegante com destaque creme | `Libre Baskerville` | `#FFF194` |
| **24** | `bobby` | **Bobby** | Caixa azul com sombra profunda e leitura forte | `Poppins` | `#5CD3FF` |
| **25** | `beast` | **Beast** | Bangers gigante com profundidade e destaque verde | `Bangers` | `#50FE3C` |
| **26** | `billy` | **Billy** | Uma palavra por vez em roxo e alto impacto | `Lilita One` | `#DC7AFF` |
| **27** | `simple` | **Simple** | Legenda branca minimalista com contorno | `Inter` | `#FFFFFF` |
| **28** | `camera-presence-3d` | **Presença 3D** | Palavras com volume dos dois lados do rosto, destacadas no ritmo da fala. | `Bebas Neue` | `#FFF8F0 / #D8B4FE` |
| **29** | `tilted-3d` | **3D Inclinado** | Texto com volume, inclinado embaixo do rosto e virando a cada troca de quem fala. | `Luckiest Guy` | `#FFFFFF / #FFD43B` |
| **30** | `simple-white` | **Simples Branco** | Texto branco limpo com contorno suave | `Inter` | `#ffffff / #ffffff` |
| **31** | `simple-yellow` | **Simples Amarelo** | Branco com destaque amarelo discreto | `Inter` | `#ffffff / #FBBF24` |
| **32** | `classic` | **Clássico** | Branco com destaque verde | `Montserrat` | `#ffffff / #00ff00` |
| **33** | `explosive-boom` | **Explosive** | Explosão com impacto | `Montserrat` | `#ffffff / #FF4444` |
| **34** | `yellow-energy` | **Amarelo Energia** | Amarelo vibrante que explode | `Montserrat` | `#ffffff / #F59E0B` |
| **35** | `blue-box` | **Caixa Azul** | Fundo azul elétrico | `Montserrat` | `#ffffff` |
| **36** | `gold-italic` | **Dourado Itálico** | Dourado luxuoso | `Montserrat` | `#ffffff / #D4AF37` |
| **37** | `bounce-viral` | **Bounce** | Legenda pula animada | `Montserrat` | `#ffffff / #4ADE80` |
| **38** | `shake-energy` | **Shake** | Tremor energético | `Montserrat` | `#ffffff / #FBBF24` |
| **39** | `zoom-impact` | **Zoom** | Zoom dramático | `Montserrat` | `#ffffff / #2196F3` |
| **40** | `fade-smooth` | **Fade** | Fade suave elegante | `Montserrat` | `#ffffff / #B366FF` |
| **41** | `glitch-tech` | **Glitch** | Efeito glitch tech | `Montserrat` | `#ffffff / #E879F9` |
| **42** | `rotate-spin` | **Rotate** | Rotação completa | `Montserrat` | `#ffffff / #FF6D00` |
| **43** | `glow-magic` | **Glow** | Brilho mágico pulsante | `Montserrat` | `#ffffff / #00E5FF` |
| **44** | `karaoke-fill` | **Karaokê** | Preenchimento progressivo palavra por palavra | `Montserrat` | `#ffffff / #F87171` |
| **45** | `typewriter-code` | **Typewriter** | Texto aparece como máquina de escrever | `Roboto Mono` | `#FFFFFF / #4ADE80` |
| **46** | `typewriter-erase-clean` | **Digita e Apaga** | Digita o texto e depois apaga | `Roboto Mono` | `#FFFFFF / #4ADE80` |
| **47** | `wave-rhythm` | **Onda** | Palavras ondulam em sequência | `Montserrat` | `#ffffff / #00D4FF` |
| **48** | `pill-modern` | **Pílula** | Palavra ativa com fundo arredondado | `Montserrat` | `#ffffff / #6366F1` |
| **49** | `flicker-neon` | **Flicker** | Efeito neon piscando | `Montserrat` | `#ffffff / #FB923C` |
| **50** | `highlighter-study` | **Marca-texto** | Destaque tipo marca-texto amarelo | `Montserrat` | `#ffffff / #FBBF24` |
| **51** | `blur-focus` | **Foco** | Palavras futuras embaçadas, foco na ativa | `Montserrat` | `#ffffff / #60A5FA` |
| **52** | `rainbow-vfx` | **Rainbow VFX** | Gradiente espectral contínuo com impacto na palavra ativa | `Montserrat` | `#ff4d8d / #9b6cff` |
| **53** | `rainbow-fun` | **Arco-íris** | Cores ciclam pelo espectro | `Montserrat` | `#ffffff / #FF0000` |
| **54** | `spotlight-cinema` | **Spotlight** | Holofote ilumina a palavra ativa | `Montserrat` | `#ffffff / #FBBF24` |
| **55** | `gradient-sunset` | **Gradiente** | Texto com gradiente colorido | `Montserrat` | `#F472B6 / #818CF8` |
| **56** | `underline-clean` | **Sublinhado** | Barra animada embaixo da palavra ativa | `Montserrat` | `#ffffff / #F87171` |
| **57** | `shadow-neon` | **Sombra Neon** | Sombra colorida na palavra ativa | `Montserrat` | `#ffffff / #60A5FA` |
| **58** | `pop-word-viral` | **Pop Word** | Uma palavra gigante por vez com efeito pop | `Montserrat` | `#ffffff / #FBBF24` |
| **59** | `big-impact-viral` | **Big Impact** | Palavra ativa fica gigante com impacto | `Montserrat` | `#ffffff / #F87171` |
| **60** | `cap-crazy` | **capCrazy** | Última palavra gigante em serifa itálica, estilo CapCut | `Montserrat` | `#ffffff / #ffffff` |
| **61** | `elegant-reels` | **Reels Editorial** | Apoio fino; de tempos em tempos uma palavra vira serifa gigante | `Poppins` | `#ffffff / #ffffff` |
| **62** | `elegant-reels-lower` | **Reels Minimal** | Tudo minúsculo, apoio thin; destaque em serifa itálica sutil | `Poppins` | `#ffffff / #ffffff` |

---

## 4. Catálogo Completo dos 248 Templates After Effects (`after-effects-02` a `after-effects-249`)

Extraídos integralmente do pacote `2z4kupvh4fixf.js`. Cada template combina de 1 a 3 linhas tipográficas (`lineCount: 1..3`), papéis de fonte contrastantes (`fontRole: "ornamentalScript" | "serif" | "creato"`), vetores de movimento (`translateXFrom`, `translateYFrom`, `scaleFrom`, `blurFrom`), grades técnicas (`grid: true`) e sombras projetadas:

| # | ID (`id`) | Código AE | Nome do Template | Descrição Visual Oficial | Coleção (`family`) | Fonte Base | Cores (`Primária / Secundária`) |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | `after-effects-02` | `ae-02` | **Golden Layers** | Amarelo em camadas com entrada desfocada | `originals` | `Montserrat` | `#FFD817 / #FFFFFF` |
| **2** | `after-effects-03` | `ae-03` | **Grid Focus** | Título branco sobre grade técnica | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **3** | `after-effects-04` | `ae-04` | **Signature Impact** | Impacto branco com assinatura laranja e grade | `originals` | `Montserrat` | `#FFFFFF / #FF7A00` |
| **4** | `after-effects-05` | `ae-05` | **Clean Signature** | Impacto branco com assinatura laranja limpa | `originals` | `Montserrat` | `#FFFFFF / #FF7A00` |
| **5** | `after-effects-06` | `ae-06` | **Reverse Signature** | Assinatura laranja acima do título | `originals` | `Montserrat` | `#FFFFFF / #FF7A00` |
| **6** | `after-effects-07` | `ae-07` | **Blue Editorial** | Título editorial com assinatura azul | `originals` | `Poppins` | `#FFFFFF / #168CFF` |
| **7** | `after-effects-08` | `ae-08` | **Botanical Serif** | Serifa verde editorial em três níveis | `originals` | `Poppins` | `#FFFFFF / #B8FF37` |
| **8** | `after-effects-09` | `ae-09` | **Fresh Signature** | Composição verde e branca com assinatura | `originals` | `Montserrat` | `#FFFFFF / #72F24A` |
| **9** | `after-effects-10` | `ae-10` | **Rose Hierarchy** | Hierarquia editorial branca e rosa | `originals` | `Montserrat` | `#FFFFFF / #FF4E91` |
| **10** | `after-effects-11` | `ae-11` | **Focus Blur** | Título em foco com blur cinematográfico | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **11** | `after-effects-12` | `ae-12` | **Deep Focus** | Entrada de foco intenso | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **12** | `after-effects-13` | `ae-13` | **Side Focus** | Foco lateral suave | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **13** | `after-effects-14` | `ae-14` | **Soft Fade** | Revelação limpa por opacidade | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **14** | `after-effects-15` | `ae-15` | **Vertical Reveal** | Abertura vertical cinematográfica | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **15** | `after-effects-16` | `ae-16` | **Center Zoom** | Zoom rápido a partir do centro | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **16** | `after-effects-17` | `ae-17` | **Soft Zoom** | Aproximação com foco suave | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **17** | `after-effects-18` | `ae-18` | **Impact Pullback** | Recuo desfocado de impacto | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **18** | `after-effects-19` | `ae-19` | **Right Stretch** | Revelação horizontal luminosa pela direita | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **19** | `after-effects-20` | `ae-20` | **Center Stretch** | Abertura horizontal desfocada pelo centro | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **20** | `after-effects-21` | `ae-21` | **Vertical Stretch** | Abertura vertical ascendente com foco | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **21** | `after-effects-22` | `ae-22` | **Slide Right** | Entrada luminosa pela direita com fade | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **22** | `after-effects-23` | `ae-23` | **Slide Left** | Entrada pela esquerda com fade suave | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **23** | `after-effects-24` | `ae-24` | **Blur Rise** | Subida desfocada com fade | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **24** | `after-effects-25` | `ae-25` | **Glow Drop** | Descida luminosa com fade | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **25** | `after-effects-26` | `ae-26` | **Green Editorial** | Três camadas com assinatura verde em movimento | `originals` | `Poppins` | `#FFFFFF / #72F24A` |
| **26** | `after-effects-27` | `ae-27` | **Golden Grid** | Título dourado com assinatura sobre grade técnica | `originals` | `Poppins` | `#F5A700 / #FFFFFF` |
| **27** | `after-effects-28` | `ae-28` | **Pink Script** | Assinatura rosa central com linhas de apoio | `originals` | `Poppins` | `#FFFFFF / #FF3FC8` |
| **28** | `after-effects-29` | `ae-29` | **Orange Minimal** | Título laranja minimalista com apoio atrasado | `originals` | `Poppins` | `#FF5A24 / #FFFFFF` |
| **29** | `after-effects-30` | `ae-30` | **Pink Offset** | Título rosa com assinatura deslocada | `originals` | `Poppins` | `#F414B4 / #FFFFFF` |
| **30** | `after-effects-31` | `ae-31` | **Orange Offset** | Título laranja com assinatura inclinada | `originals` | `Poppins` | `#FF5A24 / #FFFFFF` |
| **31** | `after-effects-32` | `ae-32` | **Blue Offset** | Título azul inclinado com assinatura atrasada | `originals` | `Poppins` | `#278BFF / #FFFFFF` |
| **32** | `after-effects-33` | `ae-33` | **Violet Signature** | Assinatura violeta entre duas linhas de apoio | `originals` | `Poppins` | `#D52CD5 / #FFFFFF` |
| **33** | `after-effects-34` | `ae-34` | **Crimson Signature** | Título carmesim com assinatura branca deslocada | `originals` | `Poppins` | `#FF174D / #FFFFFF` |
| **34** | `after-effects-35` | `ae-35` | **Halo Sweep** | Revelação horizontal branca com aro luminoso | `originals` | `Poppins` | `#FFFFFF / #FFFFFF` |
| **35** | `after-effects-36` | `ae-36` | **Lime Stack** | Duas camadas em branco e verde-limão | `originals` | `Poppins` | `#7DFF89 / #FFFFFF` |
| **36** | `after-effects-37` | `ae-37` | **Amber Pop** | Composição âmbar em dois níveis com entrada elástica | `originals` | `Poppins` | `#F2B566 / #FFFFFF` |
| **37** | `after-effects-38` | `ae-38` | **Violet Editorial** | Hierarquia editorial violeta com serifa de apoio | `originals` | `Poppins` | `#A08DFF / #FFFFFF` |
| **38** | `after-effects-39` | `ae-39` | **Amber Editorial** | Serifa âmbar central com entradas laterais | `originals` | `Poppins` | `#FFA800 / #FFFFFF` |
| **39** | `after-effects-40` | `ae-40` | **Lime Impact** | Impacto branco e verde em três níveis | `originals` | `Poppins` | `#00FF30 / #FFFFFF` |
| **40** | `after-effects-41` | `ae-41` | **White Cascade** | Cascata tipográfica branca com sombra profunda | `originals` | `Poppins` | `#FFFFFF / #FFFFFF` |
| **41** | `after-effects-42` | `ae-42` | **Neon Statement** | Declaração branca e verde com glow cinematográfico | `originals` | `Poppins` | `#00FF30 / #FFFFFF` |
| **42** | `after-effects-43` | `ae-43` | **Cyan Capsule** | Título ciano com linha de apoio em cápsula | `originals` | `Poppins` | `#6ADDF9 / #FFFFFF` |
| **43** | `after-effects-44` | `ae-44` | **Lime Story** | Editorial verde em camadas com entrada sequencial | `originals` | `Poppins` | `#00FF30 / #FFFFFF` |
| **44** | `after-effects-45` | `ae-45` | **Echo Glide** | Display itálico com rastro desfocado lateral | `originals` | `Poppins` | `#FFFFFF / #FFFFFF` |
| **45** | `after-effects-46` | `ae-46` | **Monument Stack** | Hierarquia pesada em três níveis sobrepostos | `originals` | `Poppins` | `#FFFFFF / #FFFFFF` |
| **46** | `after-effects-47` | `ae-47` | **Editorial Rise** | Blocos editoriais que crescem em cascata | `originals` | `Poppins` | `#FFFFFF / #FFFFFF` |
| **47** | `after-effects-48` | `ae-48` | **Scarlet Signature** | Assinatura escarlate com apoio editorial branco | `originals` | `Poppins` | `#FF1919 / #FFFFFF` |
| **48** | `after-effects-49` | `ae-49` | **Serif Typewriter** | Serifa fina revelada caractere por caractere | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **49** | `after-effects-50` | `ae-50` | **Handwritten Reveal** | Entrada orgânica com acabamento quente | `originals` | `Montserrat` | `#FFF6E8 / #FFF6E8` |
| **50** | `after-effects-51` | `ae-51` | **Neon Slide** | Deslize lateral azul com brilho neon | `originals` | `Montserrat` | `#00DFFF / #00DFFF` |
| **51** | `after-effects-52` | `ae-52` | **Golden Blur** | Dourado com entrada suave de desfoque e foco | `originals` | `Montserrat` | `#FFD800 / #FFD800` |
| **52** | `after-effects-53` | `ae-53` | **VHS Flicker** | Digitação com oscilação analógica | `originals` | `Montserrat` | `#C8F7FF / #C8F7FF` |
| **53** | `after-effects-54` | `ae-54` | **Bounce Trail** | Letras com rebote, rotação e rastro suave | `originals` | `Montserrat` | `#B8B8B8 / #FFFFFF` |
| **54** | `after-effects-55` | `ae-55` | **Smooth Script** | Caligrafia suave com revelação ascendente | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **55** | `after-effects-56` | `ae-56` | **Blur Cascade** | Duas linhas entrando em foco numa cascata suave | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **56** | `after-effects-57` | `ae-57` | **Focus Relay** | O foco passa da linha superior para a inferior | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **57** | `after-effects-58` | `ae-58` | **Soft Lens** | Desfoque luminoso que fecha sobre as duas linhas | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **58** | `after-effects-59` | `ae-59` | **Lateral Focus** | Linhas opostas deslizam lateralmente até o foco | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **59** | `after-effects-60` | `ae-60` | **Split Convergence** | As duas linhas convergem de lados contrários | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **60** | `after-effects-61` | `ae-61` | **Editorial Typewriter** | Apoio leve e serifa fina revelados por digitação | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **61** | `after-effects-62` | `ae-62` | **Golden Script** | Título dourado com assinatura manuscrita clara | `originals` | `Montserrat` | `#FF9B18 / #FFFFFF` |
| **62** | `after-effects-63` | `ae-63` | **Prism Signature** | Linha editorial com assinatura prismática em movimento | `originals` | `Montserrat` | `#FFFFFF / #FF58C7` |
| **63** | `after-effects-64` | `ae-64` | **Crimson Strategy** | Construção editorial em branco e vermelho luminoso | `originals` | `Montserrat` | `#FFFFFF / #FA0404` |
| **64** | `after-effects-65` | `ae-65` | **Spectrum Editorial** | Serifa prismática revelada letra por letra | `originals` | `Montserrat` | `#FFFFFF / #FF56B8` |
| **65** | `after-effects-66` | `ae-66` | **Old Money** | Editorial clássico em marfim e assinatura verde | `originals` | `Montserrat` | `#FFF1D0 / #EAF3B2` |
| **66** | `after-effects-67` | `ae-67` | **Scarlet Wave** | Texto vermelho em itálico com revelação progressiva | `originals` | `Montserrat` | `#FFFFFF / #FD0609` |
| **67** | `after-effects-68` | `ae-68` | **Red Bounce** | Destaque vermelho com entrada elástica e glow | `originals` | `Montserrat` | `#FFFFFF / #EA0000` |
| **68** | `after-effects-69` | `ae-69` | **Artificial Contrast** | Serifa editorial com impacto condensado amarelo | `originals` | `Montserrat` | `#FFFFFF / #FFF800` |
| **69** | `after-effects-70` | `ae-70` | **Cinema Stack** | Bloco condensado amarelo com composição assimétrica | `originals` | `Montserrat` | `#FFFF00 / #FFFF00` |
| **70** | `after-effects-71` | `ae-71` | **Silver Spectrum** | Editorial claro com assinatura azulada em sequência | `originals` | `Montserrat` | `#FFFFFF / #8FA2FF` |
| **71** | `after-effects-72` | `ae-72` | **Playfair Cascade** | Serifa ampla entre duas linhas editoriais em cascata | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **72** | `after-effects-73` | `ae-73` | **Helvetica Cascade** | Impacto itálico encorpado com apoios diagonais | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **73** | `after-effects-74` | `ae-74` | **Offset Momentum** | Três linhas entram de direções opostas com alto impacto | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **74** | `after-effects-75` | `ae-75` | **Diagonal Stack** | Composição branca em degraus com entrada diagonal | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **75** | `after-effects-76` | `ae-76` | **Ghost Relay** | Foco e profundidade passam entre três camadas editoriais | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **76** | `after-effects-77` | `ae-77` | **Reverse Cascade** | Hierarquia invertida com movimentos laterais cruzados | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **77** | `after-effects-78` | `ae-78` | **Scarlet Monument** | Bloco vermelho monumental entre apoios itálicos claros | `originals` | `Montserrat` | `#FFFFFF / #F21A0A` |
| **78** | `after-effects-79` | `ae-79` | **Magenta Strategy** | Estratégia magenta construída letra por letra em três níveis | `originals` | `Montserrat` | `#FFFFFF / #D821FF` |
| **79** | `after-effects-80` | `ae-80` | **Monument Reveal** | Contraste monumental em cinza com construção por camadas | `originals` | `Montserrat` | `#FFFFFF / #D4D4D4` |
| **80** | `after-effects-81` | `ae-81` | **Red Grammar** | Sintaxe assimétrica com destaque vermelho luminoso | `originals` | `Montserrat` | `#FFFFFF / #FF1717` |
| **81** | `after-effects-82` | `ae-82` | **Scarlet Staircase** | Palavras descem em degraus até um impacto escarlate | `originals` | `Montserrat` | `#FFFFFF / #FF1414` |
| **82** | `after-effects-83` | `ae-83` | **Strategy Pulse** | Destaque vermelho pulsa entre dois apoios editoriais | `originals` | `Montserrat` | `#FFFFFF / #FF1010` |
| **83** | `after-effects-84` | `ae-84` | **Focus Highlight** | Três níveis de foco culminam em itálico vermelho | `originals` | `Montserrat` | `#FFFFFF / #E40000` |
| **84** | `after-effects-85` | `ae-85` | **Follower Stream** | Fluxo lateral com palavra central vermelha e profundidade | `originals` | `Montserrat` | `#FFFFFF / #F11212` |
| **85** | `after-effects-86` | `ae-86` | **Italic Impact** | Impacto vermelho itálico revelado caractere por caractere | `originals` | `Montserrat` | `#FFFFFF / #F10A0A` |
| **86** | `after-effects-87` | `ae-87` | **Word Relay** | Palavras entram em sequência com um rastro suave | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **87** | `after-effects-88` | `ae-88` | **Quiet Sequence** | Montagem minimalista com deslocamento e foco delicados | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **88** | `after-effects-89` | `ae-89` | **Clean Assembly** | Construção limpa e precisa, palavra após palavra | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **89** | `after-effects-90` | `ae-90` | **Letter Precision** | Digitação compacta com acabamento editorial preciso | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **90** | `after-effects-91` | `ae-91` | **Minimal Stack** | Duas linhas minimalistas montadas em sequência | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **91** | `after-effects-92` | `ae-92` | **Linear Reveal** | Texto revelado da esquerda para a direita em fluxo contínuo | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **92** | `after-effects-93` | `ae-93` | **Soft Type** | Digitação suave com luminosidade crescente | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **93** | `after-effects-94` | `ae-94` | **Sticky Pulse** | Letras elásticas se encaixam com impacto alternado | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **94** | `after-effects-95` | `ae-95` | **Strobe Cut** | Entrada pulsante em cortes rápidos de opacidade | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **95** | `after-effects-96` | `ae-96` | **Glyph Decode** | Caracteres embaralhados decodificam a frase em sequência | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **96** | `after-effects-97` | `ae-97` | **Wide Track** | Espaçamento aberto converge para um título compacto | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **97** | `after-effects-98` | `ae-98` | **Scale Snap** | Cada letra cresce e trava no lugar com elasticidade | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **98** | `after-effects-99` | `ae-99` | **Neon Flicker** | Brilho branco acende com pulsos elétricos | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **99** | `after-effects-100` | `ae-100` | **Stop Motion Wiggle** | Tremor recortado em baixa cadência de quadros | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **100** | `after-effects-101` | `ae-101` | **Perspective Cascade** | Letras atravessam a profundidade em cascata | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **101** | `after-effects-102` | `ae-102` | **Orbit Scatter** | Caracteres orbitam do centro até formar a frase | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **102** | `after-effects-103` | `ae-103` | **Depth Flip** | Flip vertical com volume e encaixe elástico | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **103** | `after-effects-104` | `ae-104` | **Focus Tunnel** | Texto emerge do fundo e ganha foco progressivamente | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **104** | `after-effects-105` | `ae-105` | **Tilt Wave** | Onda tridimensional inclina e alinha cada letra | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **105** | `after-effects-106` | `ae-106` | **Universal Echo** | Pilha monumental em três níveis com profundidade cinética | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **106** | `after-effects-107` | `ae-107` | **Type Ladder** | Hierarquia crescente avança em degraus editoriais | `originals` | `Montserrat` | `#FFFFFF / #FF3B30` |
| **107** | `after-effects-108` | `ae-108` | **Mint Switch** | Etiqueta verde se abre e encaixa com elasticidade | `originals` | `Montserrat` | `#07120E / #51F6B5` |
| **108** | `after-effects-109` | `ae-109` | **Spectrum Shadow** | Destaque espectral com rastro colorido e apoio compacto | `originals` | `Montserrat` | `#FFFFFF / #52FFB8` |
| **109** | `after-effects-110` | `ae-110` | **Ribbon Punch** | Faixa branca inclinada atravessa a cena com impacto | `originals` | `Montserrat` | `#090909 / #FFFFFF` |
| **110** | `after-effects-111` | `ae-111` | **Tape Storm** | Três fitas cruzadas montam a frase em alta velocidade | `originals` | `Montserrat` | `#FFFFFF / #FF3158` |
| **111** | `after-effects-112` | `ae-112` | **Slash Manifesto** | Duas linhas itálicas se cruzam como uma chamada editorial | `originals` | `Poppins` | `#FFFFFF / #FF3158` |
| **112** | `after-effects-113` | `ae-113` | **Mint Typography** | Título verde converge do tracking aberto para o centro | `originals` | `Montserrat` | `#51F6B5 / #FFFFFF` |
| **113** | `after-effects-114` | `ae-114` | **Reverse Deck** | Letras chegam de trás para frente e formam um bloco pesado | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **114** | `after-effects-115` | `ae-115` | **Category Rail** | Etiquetas coloridas entram em sequência como uma seleção | `originals` | `Montserrat` | `#07120E / #51F6B5` |
| **115** | `after-effects-116` | `ae-116` | **Weekly Block** | Blocos preto e branco expandem em contraste direto | `originals` | `Montserrat` | `#FFFFFF / #080808` |
| **116** | `after-effects-117` | `ae-117` | **Scarlet Label** | Etiquetas branca e escarlate colidem numa chamada compacta | `originals` | `Montserrat` | `#FFFFFF / #FF183F` |
| **117** | `after-effects-118` | `ae-118` | **Blur Bloom** | Letras atravessam um desfoque profundo até ganhar nitidez | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **118** | `after-effects-119` | `ae-119` | **Spiral Split** | Caracteres giram em sentidos alternados e fecham no centro | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **119** | `after-effects-120` | `ae-120` | **Counter Spin** | Entrada reversa dobra e rotaciona a palavra pelo lado direito | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **120** | `after-effects-121` | `ae-121` | **Elastic Wiggle** | Texto elástico permanece oscilando com energia orgânica | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **121** | `after-effects-122` | `ae-122` | **Clean Flicker** | Cintilação seca de opacidade sem brilho ou deslocamento | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **122** | `after-effects-123` | `ae-123` | **Depth Trail** | Rastro desfocado percorre a profundidade até montar o texto | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **123** | `after-effects-124` | `ae-124` | **Hinge Sweep** | Cada letra abre como uma dobradiça em perspectiva lateral | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **124** | `after-effects-125` | `ae-125` | **Stereo Fold** | Dobra tridimensional alterna os lados e converge no centro | `originals` | `Montserrat` | `#FFFFFF / #FFD43B` |
| **125** | `after-effects-126` | `ae-126` | **Gradient Command** | Manifesto em azul e violeta com etiqueta editorial inclinada | `originals` | `Montserrat` | `#12CFFF / #8E56FF` |
| **126** | `after-effects-127` | `ae-127` | **Passage Stack** | Frase hierárquica atravessa o quadro em azul e ciano | `originals` | `Montserrat` | `#1233FF / #43F4FF` |
| **127** | `after-effects-128` | `ae-128` | **World Steps** | Três níveis editoriais avançam com destaque coral inclinado | `originals` | `Montserrat` | `#FFFFFF / #FF5A3D` |
| **128** | `after-effects-129` | `ae-129` | **Letter Stream** | Fluxo espectral traz cada letra de uma direção alternada | `originals` | `Montserrat` | `#FFFFFF / #7AE7FF` |
| **129** | `after-effects-130` | `ae-130` | **Vertical Type** | Hierarquia vertical condensada com acentos geométricos | `originals` | `Bebas Neue` | `#FFFFFF / #A8FF00` |
| **130** | `after-effects-131` | `ae-131` | **Cyan Stack** | Duas linhas compactas com extrusão ciano alternada | `originals` | `Bebas Neue` | `#FFFFFF / #00F3FF` |
| **131** | `after-effects-132` | `ae-132` | **Waking Dream** | Três níveis com sombras ciano e entrada expansiva | `originals` | `Bebas Neue` | `#FFFFFF / #00E9FF` |
| **132** | `after-effects-133` | `ae-133` | **Future Signal** | Editorial itálico com barras de sinal em turquesa | `originals` | `Bebas Neue` | `#FFFFFF / #00C9D6` |
| **133** | `after-effects-134` | `ae-134` | **Neon Capsule** | Cápsula magenta com abertura horizontal elástica | `originals` | `Bebas Neue` | `#FFFFFF / #FF1B9C` |
| **134** | `after-effects-135` | `ae-135` | **Motion Accent** | Título assimétrico com cruzes amarelas em movimento | `originals` | `Bebas Neue` | `#FFC51F / #FFC51F` |
| **135** | `after-effects-136` | `ae-136` | **Quality Seal** | Selo circular dourado com montagem por rotação | `originals` | `Bebas Neue` | `#FFFFFF / #FFB034` |
| **136** | `after-effects-137` | `ae-137` | **Live Hex** | Assinatura elegante dentro de selo hexagonal dourado | `originals` | `Montserrat` | `#FFFFFF / #E7A817` |
| **137** | `after-effects-138` | `ae-138` | **Laurel Award** | Premiação tipográfica com folhas laterais animadas | `originals` | `Bebas Neue` | `#FFFFFF / #FFD43B` |
| **138** | `after-effects-139` | `ae-139` | **Flame Crest** | Insígnia minimalista coroada por uma chama dourada | `originals` | `Bebas Neue` | `#FFFFFF / #FFB629` |
| **139** | `after-effects-140` | `ae-140` | **Festival Stars** | Título de premiação com fileira de estrelas douradas | `originals` | `Bebas Neue` | `#FFFFFF / #FFD617` |
| **140** | `after-effects-141` | `ae-141` | **Emerald Diamond** | Selo geométrico verde com hierarquia compacta | `originals` | `Bebas Neue` | `#FFFFFF / #00FFA8` |
| **141** | `after-effects-142` | `ae-142` | **Quality Check** | Linha corporativa com check verde e expansão lateral | `originals` | `Montserrat` | `#FFFFFF / #00FF61` |
| **142** | `after-effects-143` | `ae-143` | **Producer Tag** | Etiqueta rosa compacta para nomes e créditos | `originals` | `Bebas Neue` | `#FFFFFF / #FF1454` |
| **143** | `after-effects-144` | `ae-144` | **Seller Pack** | Composição em três níveis com selo amarelo inclinado | `originals` | `Bebas Neue` | `#FFFFFF / #FFD029` |
| **144** | `after-effects-145` | `ae-145` | **Split Glitch** | Blocos invertidos com corte RGB e letras fragmentadas | `originals` | `Bebas Neue` | `#FFFFFF / #FF174F` |
| **145** | `after-effects-146` | `ae-146` | **Scanline Signal** | Interferência horizontal com ecos ciano e magenta | `originals` | `Bebas Neue` | `#FFFFFF / #00E7FF` |
| **146** | `after-effects-147` | `ae-147` | **Plugin Break** | Decodificação em duas linhas com tremor digital rápido | `originals` | `Bebas Neue` | `#FFFFFF / #FF2B6A` |
| **147** | `after-effects-148` | `ae-148` | **Render Distortion** | Moldura técnica com linhas desencontradas e distorção | `originals` | `Bebas Neue` | `#FFFFFF / #00E7FF` |
| **148** | `after-effects-149` | `ae-149` | **Corner Noise** | Título em caixa com ruído cromático nas extremidades | `originals` | `Bebas Neue` | `#FFFFFF / #FF175F` |
| **149** | `after-effects-150` | `ae-150` | **Static Required** | Interferência agressiva com ecos, inclinação e posterização | `originals` | `Bebas Neue` | `#FFFFFF / #FF174F` |
| **150** | `after-effects-151` | `ae-151` | **Diamond Distortion** | Crédito em selo angular com separação RGB discreta | `originals` | `Bebas Neue` | `#FFFFFF / #00E7FF` |
| **151** | `after-effects-152` | `ae-152` | **Underline Tear** | Linha estreita com tracking aberto e rasgo cromático | `originals` | `Bebas Neue` | `#FFFFFF / #00DBFF` |
| **152** | `after-effects-153` | `ae-153` | **Studio Interference** | Placa de estúdio com compressão vertical e ruído RGB | `originals` | `Bebas Neue` | `#FFFFFF / #FF174F` |
| **153** | `after-effects-154` | `ae-154` | **Hive Corruption** | Duas linhas decodificadas dentro de moldura instável | `originals` | `Bebas Neue` | `#FFFFFF / #00DEFF` |
| **154** | `after-effects-155` | `ae-155` | **Dream Pillar** | Manifesto condensado em três linhas com barra vertical | `originals` | `Bebas Neue` | `#FFFFFF / #D9FB33` |
| **155** | `after-effects-156` | `ae-156` | **Render Rush** | Título itálico rápido entre duas linhas corporativas | `originals` | `Bebas Neue` | `#FFFFFF / #D9FB33` |
| **156** | `after-effects-157` | `ae-157` | **Day Focus** | Hierarquia assimétrica com palavra central ampliada | `originals` | `Bebas Neue` | `#D9FB33 / #D9FB33` |
| **157** | `after-effects-158` | `ae-158` | **Brand Column** | Três níveis alinhados à esquerda com guia vertical | `originals` | `Bebas Neue` | `#D9FB33 / #D9FB33` |
| **158** | `after-effects-159` | `ae-159` | **Never Yield** | Pilha motivacional com entrada vertical letra por letra | `originals` | `Bebas Neue` | `#FFFFFF / #C7FF1B` |
| **159** | `after-effects-160` | `ae-160` | **Creative Frame** | Composição em três níveis dentro de moldura verde | `originals` | `Montserrat` | `#FFFFFF / #D9FB33` |
| **160** | `after-effects-161` | `ae-161` | **Clean Brief** | Card editorial limpo com título aberto e texto de apoio | `originals` | `Montserrat` | `#FFFFFF / #D9FB33` |
| **161** | `after-effects-162` | `ae-162` | **Motion Divider** | Título itálico em dois pesos ao lado de divisor vertical | `originals` | `Montserrat` | `#FFFFFF / #D9FB33` |
| **162** | `after-effects-163` | `ae-163` | **Elegant Rules** | Duas linhas leves entre filetes verdes expansivos | `originals` | `Montserrat` | `#FFFFFF / #D9FB33` |
| **163** | `after-effects-164` | `ae-164` | **Minimal Block** | Bloco verde expansivo com assinatura tipográfica aberta | `originals` | `Montserrat` | `#FFFFFF / #D9FB33` |
| **164** | `after-effects-165` | `ae-165` | **Orbit Label** | Título condensado montado dentro de círculo verde | `originals` | `Bebas Neue` | `#FFFFFF / #D9FB33` |
| **165** | `after-effects-166` | `ae-166` | **Quote Control** | Frase itálica entre aspas geométricas verdes | `originals` | `Montserrat` | `#FFFFFF / #D9FB33` |
| **166** | `after-effects-167` | `ae-167` | **Color Bubbles** | Três balões alternados com entrada lateral elástica | `originals` | `Montserrat` | `#2CE23E / #00B4FF` |
| **167** | `after-effects-168` | `ae-168` | **Pulse Line** | Linha de pulso desenhada antes do título leve | `originals` | `Montserrat` | `#FFFFFF / #D9FB33` |
| **168** | `after-effects-169` | `ae-169` | **Growth Chart** | Gráfico ascendente desenhado atrás do selo corporativo | `originals` | `Montserrat` | `#FFFFFF / #D9FB33` |
| **169** | `after-effects-170` | `ae-170` | **Cyan Split** | Duas linhas cromáticas que se encontram pelas laterais | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **170** | `after-effects-171` | `ae-171` | **Construction Stack** | Pilha cinética assimétrica com eixo tipográfico vertical | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **171** | `after-effects-172` | `ae-172` | **Waking Rise** | Palavra central crescente entre apoios deslocados | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **172** | `after-effects-173` | `ae-173` | **Vision Tower** | Hierarquia vertical com centro largo e apoios abertos | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **173** | `after-effects-174` | `ae-174` | **Easy Pivot** | Palavra pivô gigante encaixada entre duas laterais | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **174** | `after-effects-175` | `ae-175` | **Color Control** | Título cromático com letras dobrando a partir do centro | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **175** | `after-effects-176` | `ae-176` | **Dream Dares** | Duas manchetes opostas conectadas por uma linha central | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **176** | `after-effects-177` | `ae-177` | **Love Axis** | Composição em eixo com palavra central girada | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **177** | `after-effects-178` | `ae-178` | **Render Velocity** | Três velocidades tipográficas culminando em itálico largo | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **178** | `after-effects-179` | `ae-179` | **Frame Rate** | Números largos em zoom com conector cromático compacto | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **179** | `after-effects-180` | `ae-180` | **Modern Ampersand** | Escala editorial assimétrica com destaque monumental | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **180** | `after-effects-181` | `ae-181` | **Success Mass** | Manchete massiva acompanhada por etiquetas em eixo | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **181** | `after-effects-182` | `ae-182` | **Dream Reflection** | Título cinético com reflexo invertido e translúcido | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **182** | `after-effects-183` | `ae-183` | **Animated Script** | Assinatura inclinada com apoio condensado e espaçado | `originals` | `Montserrat` | `#FFFFFF / #20E6F4` |
| **183** | `after-effects-184` | `ae-184` | **Never Surrender** | Escada itálica crescente com entrada alternada por caractere | `originals` | `Bebas Neue` | `#FFFFFF / #20E6F4` |
| **184** | `after-effects-185` | `ae-185` | **Minimal Counter** | Número dominante sobre duas linhas editoriais compactas | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **185** | `after-effects-186` | `ae-186` | **Plugin Signal** | Etiqueta vermelha expansiva com apoio espaçado | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **186** | `after-effects-187` | `ae-187` | **Motion Rules** | Título minimalista revelado entre dois filetes vermelhos | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **187** | `after-effects-188` | `ae-188` | **Modern Edge** | Composição lateral direita apoiada por linha longa | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **188** | `after-effects-189` | `ae-189` | **Version Lead** | Linha técnica conduzida por marcador vertical vermelho | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **189** | `after-effects-190` | `ae-190` | **Music Column** | Três níveis condensados presos a uma barra vertical | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **190** | `after-effects-191` | `ae-191` | **Dream Label** | Manchete em etiqueta com dois apoios assimétricos | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **191** | `after-effects-192` | `ae-192` | **Slash Drive** | Escada itálica cortada por acentos diagonais | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **192** | `after-effects-193` | `ae-193` | **Design Rails** | Hierarquia à direita atravessada por três trilhos vermelhos | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **193** | `after-effects-194` | `ae-194` | **Broken Titles** | Tipografia fragmentada com entrada alternada por caractere | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **194** | `after-effects-195` | `ae-195` | **Brand Ladder** | Três pesos crescentes formando uma escada de marca | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **195** | `after-effects-196` | `ae-196` | **Signature Glide** | Assinatura suave acompanhada por apoio vermelho aberto | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **196** | `after-effects-197` | `ae-197` | **Name Orbit** | Duas palavras convergem ao redor de uma órbita vermelha | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **197** | `after-effects-198` | `ae-198` | **Elegant Diamond** | Título leve revelado dentro de um losango vermelho | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **198** | `after-effects-199` | `ae-199` | **Save Line** | Manchete espaçada que desenha uma linha contínua | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **199** | `after-effects-200` | `ae-200` | **Studio Credit** | Crédito condensado com assinatura vermelha espaçada | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **200** | `after-effects-201` | `ae-201` | **Name Plate** | Nome limpo apoiado por uma pequena placa vermelha | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **201** | `after-effects-202` | `ae-202` | **Quality Outline** | Duas linhas em contraste dentro de uma moldura fina | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **202** | `after-effects-203` | `ae-203` | **Life Tower** | Coluna editorial com três pesos presa a uma barra | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **203** | `after-effects-204` | `ae-204` | **Big Pack** | Pilha curta com primeira linha monumental e final aberto | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **204** | `after-effects-205` | `ae-205` | **Quality Slash** | Manchete itálica recortada por acentos diagonais | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **205** | `after-effects-206` | `ae-206` | **Creative Capsule** | Título minimalista revelado dentro de uma cápsula fina | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **206** | `after-effects-207` | `ae-207` | **Unique Split** | Duas linhas em pesos opostos entrando pelas laterais | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **207** | `after-effects-208` | `ae-208` | **Reality Stack** | Centro condensado entre duas linhas editoriais leves | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **208** | `after-effects-209` | `ae-209` | **Number Tag** | Título lateral acompanhado por etiqueta numérica expansiva | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **209** | `after-effects-210` | `ae-210` | **Motion Brackets** | Tracking aberto contido por colchetes vermelhos animados | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **210** | `after-effects-211` | `ae-211` | **Fast Marker** | Manchete itálica lançada por marcador vermelho lateral | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **211** | `after-effects-212` | `ae-212` | **Clean Corners** | Título limpo montado dentro de quatro cantos parciais | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **212** | `after-effects-213` | `ae-213` | **Fast Stack** | Apoio vermelho leve sobre manchete branca compacta | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **213** | `after-effects-214` | `ae-214` | **Music Tower** | Pilha musical condensada com barra lateral e final vermelho | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **214** | `after-effects-215` | `ae-215` | **Signal Plate** | Manchete compacta revelada dentro de uma placa vermelha | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **215** | `after-effects-216` | `ae-216` | **Terminal Mark** | Título limpo concluído por um marcador vertical à direita | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **216** | `after-effects-217` | `ae-217` | **Animated Baseline** | Manchete monumental com apoio espaçado e linha contínua | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **217** | `after-effects-218` | `ae-218` | **Plugin Accent** | Duas linhas condensadas presas a um acento vertical | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **218** | `after-effects-219` | `ae-219` | **Split Motto** | Duas metades convergem ao redor de um divisor vermelho | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **219** | `after-effects-220` | `ae-220` | **Outline Banner** | Título espaçado expandido dentro de uma moldura horizontal | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **220** | `after-effects-221` | `ae-221` | **Quality Baseline** | Apoio técnico sobre manchete condensada com sublinhado | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **221** | `after-effects-222` | `ae-222` | **Love Plate** | Chamada em duas linhas finalizada por uma placa vermelha | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **222** | `after-effects-223` | `ae-223` | **Numeric Header** | Número dominante sustentado por assinatura tipográfica | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **223** | `after-effects-224` | `ae-224` | **Minimal Divider** | Pesos opostos divididos por uma linha vertical central | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **224** | `after-effects-225` | `ae-225` | **Resolution Rules** | Título condensado revelado entre dois filetes vermelhos | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **225** | `after-effects-226` | `ae-226` | **Love Outline** | Chamada leve apoiada por uma etiqueta apenas contornada | `originals` | `Bebas Neue` | `#FFFFFF / #FF1748` |
| **226** | `after-effects-227` | `ae-227` | **Title Window** | Três níveis tipográficos animados dentro de uma janela fina | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **227** | `after-effects-228` | `ae-228` | **Dream Blocks** | Composição assimétrica em três blocos de peso crescente | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **228** | `after-effects-229` | `ae-229` | **Brand Baseline** | Crédito leve sobre marca pesada com linha de apoio | `originals` | `Montserrat` | `#FFFFFF / #FF1748` |
| **229** | `after-effects-230` | `ae-230` | **Smooth Zoom** | Zoom suave por palavra com foco progressivo | `originals` | `Poppins` | `#FFFFFF / #27E5FF` |
| **230** | `after-effects-231` | `ae-231` | **Universal Reflection** | Manchete monumental com ecos verticais persistentes | `originals` | `Montserrat` | `#FFFFFF / #BFC4CC` |
| **231** | `after-effects-232` | `ae-232` | **Diagonal Promise** | Duas linhas itálicas atravessadas por cortes diagonais | `originals` | `Montserrat` | `#FFFFFF / #D9D9D9` |
| **232** | `after-effects-233` | `ae-233` | **Trend Gradient** | Título verde azulado com apoio editorial espaçado | `originals` | `Montserrat` | `#FFFFFF / #10F5A5` |
| **233** | `after-effects-234` | `ae-234` | **Vertical Column** | Tipografia vertical compacta dentro de uma coluna amarela | `originals` | `Montserrat` | `#111111 / #FFE617` |
| **234** | `after-effects-235` | `ae-235` | **Motion Credit** | Manchete central entre dois créditos editoriais leves | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **235** | `after-effects-236` | `ae-236` | **Gradient Statement** | Composição em três níveis finalizada por uma placa violeta | `originals` | `Montserrat` | `#FFFFFF / #5B57FF` |
| **236** | `after-effects-237` | `ae-237` | **Gallery Select** | Três etiquetas de galeria distribuídas em uma faixa horizontal | `originals` | `Montserrat` | `#FFFFFF / #F4CF13` |
| **237** | `after-effects-238` | `ae-238` | **Typography Blocks** | Manchete em blocos preto e branco com crédito espaçado | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **238** | `after-effects-239` | `ae-239` | **Professional Stack** | Duas placas pretas em contraste sobre painel vermelho | `originals` | `Montserrat` | `#FFFFFF / #FF003D` |
| **239** | `after-effects-240` | `ae-240` | **Chromatic Passage** | Passagem editorial com duas manchetes em gradiente frio | `originals` | `Montserrat` | `#FFFFFF / #43F4B6` |
| **240** | `after-effects-241` | `ae-241` | **Switch Card** | Cartão verde compacto aberto por expansão horizontal | `originals` | `Montserrat` | `#141414 / #28F3B1` |
| **241** | `after-effects-242` | `ae-242` | **Coral Sequence** | Sequência tipográfica com centro coral e apoios em oposição | `originals` | `Montserrat` | `#FFFFFF / #FF462E` |
| **242** | `after-effects-243` | `ae-243` | **Spectrum Headline** | Manchete multicolorida apoiada por duas linhas editoriais | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **243** | `after-effects-244` | `ae-244` | **Unusual Ribbon** | Faixa branca inclinada com apoio técnico discreto | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **244** | `after-effects-245` | `ae-245` | **Project Ribbons** | Três faixas cinéticas sobrepostas em direções alternadas | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |
| **245** | `after-effects-246` | `ae-246` | **Punch Flow** | Impacto Tactic Black com destaque Playfair fluido | `originals` | `Montserrat` | `#FFFFFF / #FFFD03` |
| **246** | `after-effects-247` | `ae-247` | **Editorial Contrast** | Creato Display com destaque clássico em Apple Garamond | `originals` | `Montserrat` | `#FFFFFF / #FBBF24` |
| **247** | `after-effects-248` | `ae-248` | **Condensed Signature** | Bebas condensada com assinatura Tempting rotacionada | `originals` | `Montserrat` | `#FFFFFF / #FFFD03` |
| **248** | `after-effects-249` | `ae-249` | **Vanishing Point** | Frase cresce do ponto de fuga e atravessa a tela | `originals` | `Montserrat` | `#FFFFFF / #FFFFFF` |

---

## 5. Receitas Matemáticas Reais do Motor After Effects (`2z4kupvh4fixf.js`)

Para reproduzir exatamente o comportamento dos templates *After Effects* no **AutoClips**, veja o trecho literal das definições de geometria e movimento extraído de `2z4kupvh4fixf.js`:

```javascript
e._debugIds={}))[n]="edb903fd-b233-6eaf-3635-d6813d774bad")}catch(e){}}();
(globalThis.TURBOPACK||(globalThis.TURBOPACK=[])).push(["object"==typeof document?document.currentScript:void 0,232117,157142,e=>{"use strict";let t="primary",o="secondary",a={"ae-02":{lineCount:2,lines:[{color:t,letterSpacing:-1.4},{color:{value:"#FFFFFF"},fontSizeScale:.34,fontWeight:"500",letterSpacing:3.2}],motion:{translateYFrom:[34,20],scaleFrom:.94,blurFrom:9}},"ae-03":{lineCount:1,lines:[{letterSpacing:-1.2}],motion:{scaleFrom:.9,blurFrom:12},grid:!0},"ae-04":{lineCount:2,lines:[{letterSpacing:-1.1},{color:o,fontRole:"ornamentalScript",fontSizeScale:.72,fontStyle:"normal",fontWeight:"400",textTransform:"none"}],motion:{translateXFrom:[-80,80],blurFrom:5},grid:!0,shadow:{x:.035,y:.075,blur:.018,color:"rgba(0,0,0,0.92)"}},"ae-05":{lineCount:2,lines:[{letterSpacing:-1.1},{color:o,fontRole:"ornamentalScript",fontSizeScale:.72,fontStyle:"normal",fontWeight:"400",textTransform:"none"}],motion:{translateXFrom:[-80,80],blurFrom:5},shadow:{x:.035,y:.075,blur:.018,color:"rgba(0,0,0,0.92)"}},"ae-06":{lineCount:2,lines:[{color:o,fontRole:"ornamentalScript",fontSizeScale:.7,fontStyle:"normal",fontWeight:"400",textTransform:"none"},{letterSpacing:-1.1}],motion:{translateYFrom:[-34,34],blurFrom:5},shadow:{x:.03,y:.065,blur:.018,color:"rgba(0,0,0,0.9)"}},"ae-07":{lineCount:2,lines:[{fontRole:"creato",fontWeight:"900",letterSpacing:-1},{color:o,fontRole:"ornamentalScript",fontSizeScale:.7,fontWeight:"400",textTransform:"none"}],motion:{translateYFrom:[18,-16],scaleFrom:1.18,blurFrom:7},shadow:{x:.025,y:.055,blur:.016,color:"rgba(0,0,0,0.82)"}},"ae-08":{lineCount:3,lines:[{color:{value:"#FFFFFF"},fontSizeScale:.34,fontWeight:"500",letterSpacing:4},{color:o,fontRole:"serif",fontSizeScale:1.12,fontStyle:"italic",fontWeight:"700",letterSpacing:-1},{color:{value:"#FFFFFF"},fontRole:"serif",fontSizeScale:.7,fontStyle:"italic",fontWeight:"700",letterSpacing:1,opacity:.7}],motion:{translateXFrom:[-75,75,-75],blurFrom:6},lineHeight:.96,shadow:{x:0,y:.09,blur:.09,color:"rgba(0,0,0,0.55)"}},"ae-09":{lineCount:3,lines:[{fontSizeScale:.55,letterSpacing:.5},{color:o,fontSizeScale:1.04},{color:t,fontRole:"ornamentalScript",fontSizeScale:.62,fontWeight:"400",textTransform:"none"}],motion:{translateYFrom:[32,40,48],scaleFrom:.95,blurFrom:4}},"ae-10":{lineCount:3,lines:[{fontSizeScale:.46,fontWeight:"700",letterSpacing:2.4},{color:o,fontSizeScale:1.06},{fontSizeScale:.46,fontWeight:"500",letterSpacing:1.2}],motion:{translateXFrom:[-90,0,90],scaleFrom:[1,.82,1],blurFrom:5}},"ae-11":{lineCount:1,lines:[{letterSpacing:-1.5}],motion:{scaleFrom:1.1,blurFrom:20}},"ae-12":{lineCount:1,motion:{opacityFrom:0,scaleFrom:.92,blurFrom:34}},"ae-13":{lineCount:1,motion:{opacityFrom:0,translateXFrom:-28,blurFrom:14}},"ae-14":{lineCount:1,motion:{opacityFrom:0}},"ae-15":{lineCount:1,motion:{opacityFrom:.12,scaleYFrom:.06,blurFrom:1.5}},"ae-16":{lineCount:1,motion:{opacityFrom:0,scaleFrom:.08}},"ae-17":{lineCount:1,motion:{opacityFrom:0,scaleFrom:.94,blurFrom:10}},"ae-18":{lineCount:1,motion:{opacityFrom:.45,scaleFrom:1.14,blurFrom:16}},"ae-19":{lineCount:1,motion:{brightnessFrom:1.75,opacityFrom:.02,translateXFrom:280,scaleXFrom:0,blurFrom:34}},"ae-20":{lineCount:1,motion:{opacityFrom:.02,scaleXFrom:0,blurFrom:34}},"ae-21":{lineCount:1,motion:{brightnessFrom:1.13,opacityFrom:.02,translateYFrom:180,scaleYFrom:0,blurFrom:34}},"ae-22":{lineCount:1,motion:{brightnessFrom:1.75,opacityFrom:0,translateXFrom:170,blurFrom:34}},"ae-23":{lineCount:1,motion:{brightnessFrom:1.17,opacityFrom:0,translateXFrom:-170,blurFrom:34}},"ae-24":{lineCount:1,motion:{brightnessFrom:1.11,opacityFrom:0,translateYFrom:290,blurFrom:34}},"ae-25":{lineCount:1,motion:{brightnessFrom:1.75,opacityFrom:0,translateYFrom:-290,blurFrom:34}},"ae-26":{lineCount:3,lines:[{activeColor:o,color:o,fontSizeScale:.34,fontWeight:"700",letterSpacing:1.4},{activeColor:t,color:t,fontRole:"creato",fontSizeScale:1.05,fontWeight:"900",lette
```

### Como Portar Essa Matemática para o `Captions` do AutoClips (`src/autoclips/edit.py`)
1. **Estrutura de 2 ou 3 Linhas Simultâneas (`lineCount: 2` ou `3`)**: Em vez de mostrar uma linha corrida de legenda tradicional, o motor *After Effects* divide o bloco de 3 a 5 palavras da fala em 2 ou 3 linhas empilhadas, onde a **Linha 1** usa uma fonte Sans-Serif pesada (`Montserrat Black` ou `Anton`, `letterSpacing: -1.1`) e a **Linha 2** usa uma fonte cursiva/serifada (`Playfair Display Italic` ou `Tempting`, `fontSizeScale: 0.72`) na cor secundária (`#FFD400` amarelo do *Papo de Dono*).
2. **Vetor de Entrada Oposto (`translateXFrom: [-80, 80]`)**: Nos primeiros 6 quadros (200ms) da frase, a Linha 1 desliza da esquerda (`-80px -> 0px`) enquanto a Linha 2 desliza da direita (`+80px -> 0px`) com desfoque gaussiano decrescente (`blurFrom: 5 -> 0`).
