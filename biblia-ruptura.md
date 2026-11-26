# Bíblia do canal Ruptura

Tudo o que torna o canal reconhecível e consistente. Toda decisão de vídeo passa por aqui; se algo aqui mudar,
muda para todos os vídeos dali em diante. Identidade gerada por `marca/ruptura/gerar.py`; canal configurado em
`config.yaml → dark.canais.ruptura`.

---

## 1. O canal em uma frase

> **Ruptura conta por que empresas, marcas e grandes projetos dão errado — as decisões, o dinheiro e os sinais que
> todo mundo ignorou.**

- **Nome:** Ruptura · **@OCanalARuptura** (canal criado em 12/11/2026; conta ocanalruptura@gmail.com).
- **Promessa ao espectador:** em 12 minutos você entende uma queda inteira e sai com uma lição que serve para a sua
  vida ou o seu negócio.
- **Público:** brasileiros de 18 a 45 anos que gostam de negócios, história e "como as coisas funcionam"; muitos
  trabalham em empresa ou têm um pequeno negócio. Mesmo público do Papo de Dono.
- **O que o canal NÃO é:** fofoca, notícia do dia, conselho financeiro, teoria da conspiração, ataque a pessoas.
- **Cuidado com o nome:** "Ruptura" também é a série da Apple TV (Severance). Título e descrição sempre levam o nome
  da empresa/projeto e "documentário"/"história" para não disputar busca com a série.

## 2. Tom e voz

- **Tom:** investigador calmo. Sério sem ser fúnebre; curioso sem ser sensacionalista. Fala como quem explica
  para um amigo inteligente.
- **Voz:** Jeff (Chatterbox + referência CC0), sempre a mesma. Ritmo médio, pausa antes de número importante e antes de
  revelação. Tratamento da voz igual em todos os vídeos (ver `estudo-video-fable-edicao.md`; qualidade de estúdio com
  Resemble Enhance quando aprovado).
- **Linguagem:** português falado do Brasil, frases curtas, nada de jargão sem explicar. Números por extenso na fala,
  compactos na tela ("dezesseis bilhões de dólares" / "US$ 16 bi").
- **Frases proibidas:** "olá, pessoal", "neste vídeo", "não esqueça de se inscrever" no começo, "deixa o like",
  "e é isso", qualquer despedida. Nunca "fraude"/"crime" sem condenação ou admissão pública — usar "a própria
  empresa admitiu", "a investigação apontou", "foi acusado".

## 3. Formato fixo de todo episódio (10–14 min)

| Tempo | Bloco | O que acontece | Tela |
|---|---|---|---|
| 0:00–0:20 | **Gancho** | Começa no momento da queda, com o número mais chocante ("Em 2012, a empresa que inventou a câmera digital pediu falência."). | Abertura: título grande + foto real + rachadura atravessando |
| 0:20–0:50 | **A pergunta** | Diz a pergunta que o vídeo responde e entrega um pedaço da resposta. | Frase + o primeiro "sinal ignorado" sendo anunciado |
| ~0:50 | **Vinheta** (3 s) | Logo RUPTURA com o som da rachadura. Sempre igual. | Logo |
| Cap. 1 | **O auge** | Como ela chegou ao topo (números, linha do tempo). | Números, linha do tempo, fotos |
| Cap. 2 | **A decisão** | A escolha que mudou tudo, contada como cena. | Citação, comparação "o que diziam × o que era" |
| Cap. 3 | **Os sinais** | Os alertas que existiam (marca registrada do canal: contador "SINAL IGNORADO 1/3"). | Selo âmbar de sinal + manchete com marca-texto |
| Cap. 4 | **A ruptura** | O colapso: datas, dinheiro, pessoas afetadas. | Gráfico em queda (ferrugem), linha do tempo final |
| Cap. 5 | **O que ficou** | O que restou, quem ganhou, e a lição em uma frase. | Lista curta + frase final |
| Fim | **Veredito + pergunta** | Uma frase de veredito e uma pergunta para os comentários. Sem despedida. | Frase + tela final (vídeo sugerido) |

- **Capítulos:** 4 a 5, títulos curtos e com tensão ("A reunião que durou 20 minutos").
- **Ritmo de tela:** troca visual a cada 3–6 s no primeiro minuto; até 8 s depois. Nenhuma imagem parada: tudo com
  zoom lento ou movimento.
- **Frase-ponte** no fim de todo capítulo, abrindo o próximo.
- **Marcas registradas recorrentes** (o que faz o canal ser reconhecido de olhos fechados):
  1. a **rachadura ferrugem** que atravessa a tela nas trocas de capítulo, com o som de concreto rachando;
  2. o **contador "SINAL IGNORADO"** (selo âmbar, 1/3, 2/3, 3/3);
  3. a **linha do colapso**: a mesma linha do tempo volta no começo e no fim, completada;
  4. o **veredito** final em uma frase, sempre no mesmo cartão.

## 4. Identidade visual

Arquivos em `marca/ruptura/`: `logo.png`, `logo-fundo.png`, `avatar.png` (800×800), `banner.png` (2560×1440, área
segura no centro), `miniatura-modelo.png`, `quadro-identidade.png` (tudo numa página).

| Cor | Hex | Uso |
|---|---|---|
| Concreto | `#111214` | fundo de tudo |
| Concreto 2 | `#1D1E21` | grade, painéis |
| Papel | `#ECE8E1` | texto |
| Poeira | `#7D7A76` | rótulos, datas, coisas secundárias |
| **Ferrugem** | `#D9482B` | a marca: rachadura, queda, perigo, selo de número na miniatura |
| **Âmbar** | `#F2B23A` | dados, marca-texto, "sinal ignorado" |

| Fonte (licença OFL, em `marca/ruptura/fontes/`) | Uso |
|---|---|
| **Bebas Neue** | títulos, números grandes, miniaturas, logo |
| **Inter SemiBold** | texto na tela, listas, legendas |
| **JetBrains Mono Bold** | rótulos, datas, fontes, capítulo no canto |

**Regras:**
- Uma cor de destaque por cena (âmbar OU ferrugem), nunca as duas brigando.
- Fotos reais sempre com o mesmo tratamento: dessaturadas, contraste alto, leve tom frio, grão; a cor só no destaque.
- Imagens geradas por IA (quando não existe foto): sempre o mesmo estilo base — "fotografia documental, luz dura,
  tons frios e dessaturados, grão de filme" — e nunca rosto de pessoa real.
- **Nunca** o arquivo de logotipo de terceiros isolado nem foto sem licença: quando o nome entra na tela, vai escrito na
  nossa fonte. Em foto real com licença (fachada de loja, produto), a marca aparecer é normal.
- Fotos vêm do Wikimedia Commons (domínio público, CC0, CC BY, CC BY-SA) e do Pexels; crédito na descrição e no canto
  da cena. Melhor sem foto do que com foto errada: a busca automática deixa vazio e você escolhe no editor.
- Moldura fixa: capítulo no canto superior esquerdo, segmentos de progresso no direito, @OCanalARuptura no rodapé, barra fina
  de progresso embaixo.

## 5. Som

- **Trilha:** biblioteca própria de faixas da Biblioteca de Áudio do YouTube (grátis e liberada para monetizar),
  separada por clima: `auge` (crescente, confiante), `investigacao` (pulso baixo), `tensao`, `queda` (grave, pesado),
  `resolucao` (calma). Uma faixa por capítulo, trocando com o clima; abaixa sozinha sob a voz (ducking).
- **Efeitos:** biblioteca fixa de sons reais CC0 — rachadura de concreto (assinatura), impacto grave, papel/documento,
  máquina de escrever para datas, whoosh suave, tique de contador. Efeito só quando tem função; nunca em todo corte.
- **Vinheta sonora:** o mesmo som de rachadura + impacto em todo vídeo (3 s).
- **Volume final:** −14 LUFS; voz sempre clara acima da trilha.

## 6. Embalagem (título, miniatura, descrição)

- **Miniatura** (modelo em `marca/ruptura/miniatura-modelo.png`): fundo concreto, foto real tratada ou objeto
  central, rachadura ferrugem atravessando, até 4 palavras em Bebas Neue, 1 palavra em âmbar, número no selo
  ferrugem quando houver. 3 versões por vídeo para o teste A/B do YouTube, cada uma com um motivo diferente de clique
  (a consequência · o contraste · a pergunta).
- **Título:** até 60 caracteres; nome da empresa nas primeiras palavras; complementa a miniatura sem repetir.
  Fórmulas: "Como a [X] [verbo de queda] [contraste]", "Por que a [X] [decisão absurda]", "A [X] viu o futuro — e
  ignorou".
- **Descrição:** 2 frases do que a pessoa vai entender → capítulos com tempo → fontes consultadas → créditos de
  imagens (Wikimedia/Pexels) → hashtags `#ruptura #negocios #documentario`.
- **Upload:** marcar "conteúdo alterado ou sintético" (voz sintética).

## 7. Calendário

- **1 vídeo por semana, quinta-feira às 19h** (hipótese inicial; ajustar com a aba Resultados depois de 6 vídeos).
- **Lote de segurança:** ter sempre 1 vídeo pronto a mais antes de publicar o primeiro (o canal nunca atrasa).
- **Shorts** (opcional, a partir do vídeo 4): 2 cortes de 30–45 s de cada vídeo, na terça e no sábado, apontando
  para o vídeo longo.

## 8. Rotina semanal (2–3 h suas)

| Dia | Etapa | Quem | Tempo seu |
|---|---|---|---|
| Sex | Escolher o tema da próxima semana (lista abaixo + Ideias) | você | 10 min |
| Sáb | Pesquisa: colar fontes (reportagens, balanços, livros) na aba Dark → Novo vídeo | você + IA | 40 min |
| Sáb | Roteiro pela IA | IA | — |
| Dom | Revisar roteiro: conferir cada fato marcado, ajustar falas e cenas | você | 45 min |
| Dom | Produção (voz, imagens, cenas, som) | AutoClips | — |
| Seg | **Refino** (checklist abaixo) e correção das cenas com problema | Claude + AutoClips | — |
| Ter | Revisão final no celular e aprovação | você | 20 min |
| Qua | Embalagem: escolher título e as 3 miniaturas; agendar | você | 15 min |
| Qui 19h | Publica sozinho | — | — |
| Qui+7 | Ler números do vídeo da semana anterior (taxa de clique, retenção) | você + Claude | 15 min |

## 9. Checklist de refino (todo vídeo, antes de chegar até você)

**Informação**
- [ ] Todo fato marcado foi conferido com a fonte; nenhum número sem origem.
- [ ] Nenhuma acusação sem condenação/admissão; datas e valores batem entre fala e tela.
- [ ] A pergunta do começo é respondida no fim.

**Roteiro e ritmo**
- [ ] Os primeiros 20 s começam no conflito e mostram a promessa do título.
- [ ] Cada capítulo termina com frase-ponte; nenhuma transição "e tem mais isso".
- [ ] Duração entre 10 e 14 min.

**Imagem**
- [ ] Nenhuma cena parada mais de 6 s; nenhuma imagem repetida.
- [ ] Texto legível no celular (folha de quadros vista em tamanho pequeno).
- [ ] Texto nunca sobre o ponto principal da foto; cores só da paleta; uma cor de destaque por cena.
- [ ] Todas as imagens com licença registrada; nenhum logotipo de terceiros.
- [ ] As 4 marcas registradas presentes (rachadura, sinal ignorado, linha do colapso, veredito).

**Som**
- [ ] Voz × roteiro ≥ 98% na conferência; nomes estrangeiros ouvidos e corrigidos.
- [ ] Trilha troca por capítulo e nunca encobre a voz; sem estalos nas emendas; −14 LUFS.
- [ ] Efeitos só onde têm função.

**Embalagem**
- [ ] 3 miniaturas com motivos diferentes; título ≤ 60 caracteres com o nome da empresa no começo.
- [ ] Descrição com capítulos, fontes e créditos.

## 10. Os 12 primeiros temas

Mistura planejada para testar os 4 sub-temas (empresa brasileira, empresa gringa, marca de consumo, projeto/
engenharia). Depois de 6 vídeos, dobrar no sub-tema que reteve mais.

| # | Tema | Sub-tema | Ângulo (o "sinal ignorado") | Cuidado |
|---|---|---|---|---|
| 1 | **Kodak** inventou a câmera digital e quebrou | gringa | a própria invenção ameaçava o lucro do filme | — (piloto: já temos rascunho) |
| 2 | **Varig**: a maior companhia aérea do Brasil que sumiu | brasileira | dívidas e dependência do governo | muitas versões; usar fontes sólidas |
| 3 | **Blockbuster** recusou comprar a Netflix | gringa | o lucro vinha da multa por atraso | — (já temos roteiro) |
| 4 | **Mappin**: o maior magazine de São Paulo | marca | a cidade mudou e a loja não | — |
| 5 | **Boeing 737 MAX**: o avião que a empresa não quis redesenhar | projeto | custo e prazo acima da segurança | tragédia com vítimas: tom respeitoso |
| 6 | **Nokia**: de 50% do mercado a quase nada | gringa | apostou no sistema próprio | — |
| 7 | **Encol**: a construtora que deixou 42 mil famílias sem casa | brasileira | crescer vendendo na planta | falar de condenações só com fonte |
| 8 | **Saraiva**: a livraria que perdeu para a internet | marca | lojas enormes quando o cliente já comprava online | — |
| 9 | **Theranos**: o exame de sangue que não existia | gringa | ninguém de fora via o aparelho funcionar | condenação existe (2022): citar com data |
| 10 | **Concorde**: o avião mais rápido que nunca deu lucro | projeto | velocidade não pagava o custo | — |
| 11 | **OGX / Eike Batista**: o império do petróleo que não tinha petróleo | brasileira | promessas de produção sem produção | processos: usar "foi acusado/condenado" com data |
| 12 | **Toys "R" Us**: a loja de brinquedos que fechou em todos os EUA | marca | dívida da compra alavancada | — |

## 11. Metas e como ler os números

- **Por vídeo (48 h):** taxa de clique ≥ 5%; retenção aos 30 s ≥ 65%; duração média ≥ 40% do vídeo.
- **Se o clique está baixo:** trocar miniatura/título nas primeiras 24 h (o teste A/B já faz isso).
- **Se a retenção cai cedo:** o gancho não cumpriu o título → refazer a abertura dos próximos.
- **Se cai no meio:** faltou frase-ponte ou um capítulo arrastou.
- **Marco do canal:** 1.000 inscritos e 4.000 horas em até 12 meses (≈ 6 vídeos de 50 mil views com 5 min médios).
- Julgar o canal por 10 vídeos, não por um.
