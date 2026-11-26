# Estudo: o vídeo "Claude Fable 5.2 produziu este vídeo" (Maestros da IA)

Vídeo: https://www.youtube.com/watch?v=WuzMxEKJHkQ — 7:36, publicado em 11/11/2026, ~40 mil views no 1º dia
(canal com 120 mil inscritos). Analisado pelo vídeo baixado (quadros a cada 8 s), pela transcrição e pela descrição.

## 1. Como foi feito

Segundo a descrição: 1 prompt, 3 h 48 min de máquina, 7.874 linhas de código, 91 cenas, 13.671 quadros (30 fps).

| Peça | Ferramenta |
|---|---|
| Roteiro (1.075 palavras), edição, motion, conferência | Claude Fable 5.2 |
| Voz | clone no ElevenLabs (22 tomadas → 11 escolhidas, 99 respiros ajustados numa EDL) |
| Rosto | avatar HeyGen (boca guiada pelo áudio) — **não é dark**: tem apresentadora digital |
| Animação | canvas 2D próprio (a maior parte), Three.js (cenas 3D), GSAP, Remotion, HyperFrames |
| Render | Chrome sem janela desenha cada quadro → FFmpeg junta |
| Visão | Apple Vision + OpenCV: rosto (zona protegida para texto), recorte da pessoa, rastreamento, OCR |
| Transcrição | Whisper com tempo por palavra: todo corte cai numa palavra |
| Vídeo real | Pexels pela API, buscando pelo assunto da frase, com ajuste de cor |
| Som | ElevenLabs Music (trilha com uma parte por capítulo) + 40 efeitos gerados por descrição; ducking; −14 LUFS no final |
| Conferência | tira foto de cada cena e olha; checa texto sobre o rosto; transcreve o áudio final e compara com o roteiro |

## 2. Por que funciona (edição e roteiro)

- **Gancho com promessa + mistério**: "ninguém editou… este rosto é um avatar… no final, o prompt e os números reais".
  O "no final" é mostrado com cadeados e "?.???" na tela: segura até o fim.
- **Identidade visual rígida**: fundo grafite, uma cor de destaque (coral), títulos em caixa alta condensada,
  fonte mono para rótulos. Toda cena tem a mesma moldura: capítulo no canto superior esquerdo, barra
  "TERMOS 5/12" no direito e um selo no rodapé dizendo com o que a cena foi feita ("FEITO COM CANVAS 2D").
  Dá para reconhecer o canal com o som desligado — exatamente a "regra central" do `estudo-canais-dark.md`.
- **Cena muda a cada ~5 s** (91 cenas em 455 s), sempre em cima de uma palavra.
- **Mostrar, não dizer**: cada termo vira uma demonstração (a bolinha com 28 quadros para "easing", a mesma frase
  animada em 4 motores, a onda real da narração, a etiqueta grudada na prancha).
- **Contador de progresso** ("12 termos") e glossário no fim: o espectador sente que está colecionando algo.
- **Prova com números reais** na tela, e o fim troca a despedida por CTA + pergunta para comentar.
- Fecha com "o que a IA não faz: a ideia e o gosto" — tira a ameaça e vende a comunidade.

## 3. O que o AutoClips já tem disso

| Do vídeo | No AutoClips |
|---|---|
| Whisper com tempo por palavra | `transcribe` |
| EDL / tirar silêncios e respiros | `edit.pausas`, `edicao.remover_pausas` |
| Render FFmpeg, NVENC | `edit` (Linux) |
| Recorte da pessoa | `rembg` em `miniatura` |
| Achar o rosto | `miniatura` (compilado) |
| Volume no padrão | `loudnorm`, `edicao.limpar_voz` |
| Cartelas de capítulo | `edit.imagem_cartela` ("SEGREDO 02") |
| Aprovar/refazer por humano | tela de revisão |

Ou seja: a parte de **ouvir e cortar** já existe. Falta a parte de **criar imagem do zero** e de **som**.

## 4. Canal dark hipotético com o AutoClips

Proposta: canal "Autópsias de negócios" (Plano 1 do `estudo-canais-dark.md`), 8–12 min, sem rosto, voz narrada.
Reaproveita o nicho `negocios`, a revisão e o render. Fluxo de um novo formato `dark`:

1. **Pauta** — `descobrir` passa a achar temas: vídeos 5× acima da média em canais do nicho (a nota já calcula isso).
2. **Pesquisa e roteiro** — `claude -p` com as fontes; roteiro em atos com frases-ponte, promessa no começo,
   sem despedida (regras que já estão no `analyze.SYSTEM`).
3. **Voz** — TTS (ElevenLabs ou um modelo local) → Whisper dá o tempo de cada palavra.
4. **Plano de cenas** — a IA devolve um JSON: para cada trecho, um *tipo de cena* + dados.
   Ex.: `{"tipo": "numero", "valor": "R$ 4 bi", "legenda": "dívida em 2019", "inicio": 31.2}`.
5. **Cenas por modelo** — 8 a 10 modelos de cena em HTML (HyperFrames ou Remotion), todos na mesma identidade:
   número grande, linha do tempo, manchete com marca-texto (OCR não é necessário se o print for gerado),
   gráfico que sobe, citação, mapa, vídeo do Pexels com Ken Burns e cor unificada, cartela de capítulo.
   **Templates fixos + dados da IA** é muito mais barato e estável que deixar a IA escrever 7.874 linhas por vídeo.
6. **Som** — biblioteca fixa de ~20 efeitos (whoosh, impacto, papel, teclado) associados aos tipos de cena;
   trilha trocando por capítulo; ducking com `sidechaincompress` do FFmpeg; `loudnorm` como hoje.
7. **Conferência automática** — folha de quadros (como a deste estudo) para a IA olhar + Whisper do áudio final
   comparado ao roteiro. Erro → refaz a cena.
8. **Revisão** — a tela atual com Aprovar/Refazer; título, miniatura e textos pelo mesmo `publish.montar_textos`.

Ordem sugerida: começar só com 4 modelos de cena + voz + trilha (um vídeo inteiro com visual pobre, mas completo),
e ir acrescentando modelos.

## 5. Cuidados

- **Conteúdo inautêntico**: o que protege é cada vídeo ter roteiro e pesquisa próprios. Templates repetidos com
  roteiro raso em massa é exatamente o que o YouTube derruba. Manter a revisão humana.
- Marcar "conteúdo alterado ou sintético" no upload quando usar voz clonada/TTS realista.
- Custos por vídeo: TTS e trilha (ElevenLabs) e, se usar, avatar (HeyGen). Pexels é grátis, mas precisa
  dar crédito (o vídeo lista os autores na descrição).
- Render via navegador é pesado: 13 mil quadros em Chrome sem janela leva tempo; no PC Linux vale testar antes.
- O vídeo tem 3 h 48 min de modelo de ponta por 7 min de vídeo: impraticável por semana com `claude -p` sem
  templates. Por isso o passo 5.

---

# Vídeo 2: "How to Build a Faceless Channel YouTube Won't Demonetize" (Higgsfield AI)

Vídeo: https://www.youtube.com/watch?v=YP8D2_j3_Hc — 15:51, em inglês, 11/11/2026, canal com 525 mil inscritos.
**É propaganda da Higgsfield** (ferramenta paga que gera o vídeo inteiro por um MCP dentro do Claude). Os números de
ganho são de canais escolhidos a dedo; leia como vitrine.

## Como ele faz (4 pedidos ao Claude)

1. **Tema**: o Claude pesquisa temas que passaram de 1 milhão de views várias vezes em 5 anos e o que está viralizando
   agora; devolve 3. Dica de outlier: vídeo com views **1.000× maior que o número de inscritos** do canal.
2. **Roteiro** com uma "skill" de roteiro: gancho "E se…", intro, corpo, recapitulação, fim. Primeiro minuto com troca
   de cena a cada 5–10 s, depois cenas de até 30 s. Antes de escrever, a skill lê os comentários de vídeos do nicho.
3. **Vídeo**: a Higgsfield gera as cenas por IA (estilo realista), legendas, motion graphics, trilha e efeitos.
   Voz do ElevenLabs com direção (ritmo, pausas, ênfase): "voz de IA típica afasta o público e pode custar a monetização".
4. **Embalagem**: 3 miniaturas para o teste A/B do próprio YouTube. Regras: momento congelado em ação, no máximo
   4–5 palavras, fiel ao vídeo mas com curiosidade. Marcar "Sim" em uso de IA no Studio.

Extras: **refazer só a cena ruim**, sem gerar o vídeo de novo; Shorts de 15–30 s cortados do vídeo longo, cada um com
gancho e legenda refeita para o vertical; feedback preciso ("comece pela pergunta do asteroide"), nunca "deixe mais
interessante".

## O que desmonetiza, segundo o vídeo

Conteúdo em massa sem valor educativo, isca emocional, e versão de IA de pessoa real dando conselho de saúde,
dinheiro ou direito. O selo de IA não derruba alcance nem anúncio.

## Pontos que valem

- Canal dark de verdade se julga por **10 vídeos**: no exemplo, metade ficou abaixo de 100 mil views e 1 vídeo pagou
  o resto 20×.
- Texto na tela e motion graphics prendem, e a maioria dos canais dark não usa.

---

# Como os dois vídeos servem aos cortes do AutoClips

Os cortes já têm o principal (fala boa, legenda, zoom, pausas tiradas). O que esses vídeos acrescentam é
**camada própria por cima da fala** — e isso é exatamente o que afasta o rótulo de "conteúdo reutilizado".
Em ordem de custo/benefício:

| # | Ideia | De onde | Como no AutoClips | Esforço |
|---|---|---|---|---|
| 1 | **Efeitos sonoros curtos** (whoosh na emenda, pop no emoji, impacto na cartela) | vídeo 1 | biblioteca fixa de ~10 sons em `marca/`, colocados no render nos mesmos instantes do zoom/emoji | baixo |
| 2 | **Trilha baixinha com ducking** nos longos e compilados | vídeo 1 | `sidechaincompress` do ffmpeg com a voz controlando a música; trilha trocando por capítulo | baixo |
| 3 | **Legenda e textos nunca em cima do rosto** ("zona protegida") | vídeo 1 | já achamos rostos na miniatura; usar a posição do rosto para subir/descer a legenda no curto | médio |
| 4 | **Conferência automática** antes da revisão | vídeo 1 | folha de quadros do corte + Whisper do áudio final: avisa corte no meio de palavra, tela preta, texto sobre o rosto | médio |
| 5 | **Cartões de dado** quando o convidado cita número ("faturou R$ 40 milhões") | vídeo 1 | a IA marca números na transcrição (como já marca `destaques`); o render põe um cartão animado por 2–3 s | médio |
| 6 | **Barra de capítulo no canto** nos longos ("Segredo 2/5") | vídeo 1 | igual à cartela, mas fixa e pequena durante o capítulo | baixo |
| 7 | **3 miniaturas para o teste A/B do YouTube** | vídeo 2 | já geramos opções; escolher 3 bem diferentes (rosto/texto/momento) e subir todas no "Testar e comparar" | baixo |
| 8 | **Regras de miniatura** (≤ 5 palavras, momento em ação, fiel ao vídeo) | vídeo 2 | acrescentar ao prompt de `miniatura`/`analyze` | baixo |
| 9 | **Shorts tirados dos longos/compilados** com gancho próprio | vídeo 2 | o longo aprovado vira fonte de 2–3 curtos (o trecho já está transcrito e liberado) | médio |
| 10 | **Refazer só um pedaço** do corte | vídeo 2 | na revisão, ajustar uma parte (capítulo/trecho) sem refazer o vídeo todo | alto |
| 11 | **Garimpo de outlier** (views ≥ 5× a média do canal, ou ≫ inscritos) para escolher o *assunto* do corte | os dois | a nota do episódio já faz parte disso; aplicar também aos temas dentro do episódio | médio |
| 12 | **Pergunta no fim + nada de despedida** | os dois | já feito (`comentario_pergunta`, prompt sem despedida) | — |

O que **não** vale para os cortes: avatar, voz clonada e cenas geradas por IA. O canal de cortes vive de pessoas reais
falando; trocar isso pioraria e criaria o risco de "versão de IA de pessoa real".

Sugestão: começar pelos itens 1, 2 e 7 (baratos e visíveis), depois 4 e 5.

---

# As 4 skills da Higgsfield (blog do vídeo 2)

Fonte: https://higgsfield.ai/@adilinthewildtempo/blogs/how-to-create-a-faceless-youtube-channel-with-ai (11/11/2026).
São 4 arquivos `.md` (formato de skill do Claude) + um PDF de miniaturas. Lidos por inteiro; resumo abaixo.

| Skill | Faz | Preso à Higgsfield? |
|---|---|---|
| `higgsfield-faceless-script` (60 KB) | pesquisa o tema e escreve roteiro + tabela de cenas; traz uma biblioteca de **50 receitas** (gancho, intro, corpo, recap, fim) em 10 famílias: comparação, linha do tempo, escala, jornada, substituição, evidência, sistemas, escala humana, descoberta, causa | **não** — é só método de roteiro |
| `higgsfield-seedance-prompts` (32 KB) | escreve prompts de câmera/luz/ação para o gerador de vídeo Seedance 2.5 | **sim** — só serve para o gerador pago |
| `higgsfield-faceless-production` (21 KB) | dirige a produção: plano de cenas e sons, direção da narração, efeitos, trilha, mixagem, Shorts, consertos | metade: o método é geral, as ferramentas são da Higgsfield |
| `higgsfield-youtube-packaging` (18 KB) | 3 pares miniatura+título que testam motivos diferentes de clique; descrição, tags | método geral; a geração da imagem é paga |

## O que elas têm de bom (e já entrou no protótipo)

- **Contrato da premissa** antes de escrever: uma pergunta só, o que muda, o que fica igual, qual a resposta.
- **Corpo em cadeia**: toda transição é "porque / então / só que / contraste"; "e tem mais isso" é cortado.
- **Entregar um pedaço da resposta cedo** (a pessoa passa a querer o "como"); fim que **responde**, não repete.
- **Cada número com escala e origem**; estimativa dita como estimativa; o que precisa conferir fica marcado.
- **Efeito sonoro só com função**: para cada som, "o que aconteceu, o que notar, por que o som ajuda".
  "Não ponha whoosh em todo corte." (O protótipo agora só usa whoosh quando muda de assunto.)
- **Trilha com arco**: calma → pulso no conflito → solta na resposta.
- **Direção da voz por sentido** da frase (hipótese, contraste, número, revelação), não por palavras/minuto.
- **Mixagem**: voz primeiro; música recua nas explicações; checar no fone e no celular.
- **Conserto local**: refazer só a cena com problema, guardando o resto.
- **Miniatura**: 3 hipóteses diferentes (consequência, escala/contraste, pergunta); 0–5 palavras; texto
  não repete o título; testar no tamanho do celular; o teste A/B do YouTube mede tempo assistido, não só clique.

## Onde desconfiar

- O vídeo diz que a equipe "mediu a narração de 10 mil Shorts com precisão de 20 ms". A própria skill de produção diz
  o contrário: "não afirma ter sido treinada em nenhum número de vídeos" e "20 ms de grade não prova 20 ms de precisão".
  As skills são mais honestas que a propaganda.
- Os números de dinheiro (RPM, US$ 15 mil/mês) são estimativas do vidIQ, de canais escolhidos a dedo.
- Sem Seedance e o MCP, o fluxo "1 prompt → vídeo realista" não existe. O nosso protótipo troca isso por cenas de
  motion graphics desenhadas por código (custo zero), que é o estilo do vídeo 1.
