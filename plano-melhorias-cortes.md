# Plano de melhoria da edição dos cortes (foco nos longos)

**Status:** Fase 1 implementada em 13/11/2026 (legenda de documentário, cartela com frase-ponte, tarja de quem
fala); vale para longos novos ou refeitos. Fase 3, itens simples dos curtos (3.2 palavra ativa maior e 3.4 efeito
no gancho) e 3.3 (cartão de número), também em 13/11. 3.1 decidido: não fazer agora (ver abaixo).
Ainda não: Fase 0 (medir), Fase 2 (longos) e 3.5.

Pedido em 13/11/2026. Base: `tecnicas-edicao.md` (estudo de cortes), `estudo-canais-dark.md` (o que vale levar dos
canais dark para cortes) e um teste real: os cortes 61 (curto) e 62 (longo, 2 min) editados de novo numa pasta à parte
com o código de hoje, medidos e vistos quadro a quadro.

## 1. O que o teste mostrou

| Medido | Resultado | Conclusão |
|---|---|---|
| Volume final | curto −14,1 LUFS · longo −14,5 LUFS | **certo** (meta −14): não mexer |
| Pausas | curto 0,35 s · longo 0,6 s | certo, como no estudo |
| Voz | passa-alta 80 Hz + compressor antes do volume | certo |
| Legenda do longo | blocos de 3 palavras em caixa alta, piscando palavra a palavra, o vídeo inteiro | igual ao Short: o estudo chama de "TikTok esticado" |
| Troca entre as partes do longo | emenda direta (a cartela só existe no compilado) | longo tem em média 3 a 4 partes: são 2 ou 3 pulos secos de assunto |
| Movimento no longo | quadro original 16:9, só zoom de 4% nas emendas e nas palavras-chave | fica estático em trechos longos da mesma câmera |
| Abertura do longo | gancho no topo por 5 s, direto no 1º trecho | sem trailer (o estudo coloca os primeiros 30 s como decisivos) |
| Quem fala | não aparece em lugar nenhum | quem chega pela busca não sabe quem é a convidada |
| Som | só a voz do podcast | sem trilha nem efeito, nem nas trocas |

Números do canal (banco, 13/11):

| Formato | Publicados | Rejeitados | Rejeição |
|---|---|---|---|
| Longo | 6 | 16 | **73%** |
| Curto | 22 | 59 | 73% |

Dos rejeitados, 52 estão "sem motivo": não dá para saber se o problema foi a edição ou a escolha do trecho.
As views e a retenção não são coletadas (as contas não estão ligadas à API).

## 2. Fase 0: medir antes de mexer (1 dia, sem código)

1. **Retenção dos 6 longos publicados:** no YouTube Studio → cada vídeo → Análise → Engajamento, anotar
   a retenção aos 30 s, onde a curva cai e a duração média. É o que diz se o problema é a abertura, as trocas
   de parte ou o meio.
2. **Rejeitar sempre com motivo** (a tela já tem os botões): depois de 10 a 15 rejeições dá para separar
   "trecho ruim" (escolha da IA) de "vídeo ruim" (edição).
3. Repetir a medição 2 semanas depois de cada fase abaixo, para saber o que funcionou.

## 3. Fase 1: longos, mudanças simples (risco baixo)

### 1.1 Legenda de documentário no formato horizontal
- **O quê:** no longo e no compilado, frases de 6 a 8 palavras, fonte menor, em caixa normal, sem destacar
  palavra por palavra; a palavra-chave continua colorida. O curto não muda.
- **Por quê:** no computador e na TV a pessoa quer olhar o rosto do convidado; legenda piscando por 10 min
  cansa (`tecnicas-edicao.md` §3.1-C).
- **Onde:** `edicao.legenda` por orientação no `config.yaml` (hoje `palavras_por_legenda: 3` vale para tudo);
  `edit.Captions`, nos dois renders.
- **Opção a decidir:** legenda o vídeo inteiro (estilo cinema) ou só nos primeiros 25 s e nas palavras-chave.

### 1.2 Cartela entre as partes do longo
- **O quê:** a mesma cartela do compilado ("SEGREDO 02"), de 1,2 s, antes da 2ª, 3ª e 4ª parte, com o título da parte.
- **Por quê:** o longo junta 3 a 4 trechos do episódio; hoje o assunto muda num corte seco. A cartela dá a sensação de
  progresso e é um ponto limpo para o anúncio do meio (`tecnicas-edicao.md` §3.2, Ato 3).
- **Extra dos canais dark (frase-ponte):** a IA escreve, para cada cartela, uma frase curta que abre a próxima
  parte ("Só que o pequeno empregador não tem essa saída"), no lugar de só o título. É a "bucket brigade" do
  `estudo-canais-dark.md` §4, sem precisar de narração.
- **Onde:** `pipeline.renderizar_corte` (hoje `compilado and k > 0`), `edit.imagem_cartela`; campo novo no schema do
  `analyze` para a frase-ponte.

### 1.3 Tarja de quem fala
- **O quê:** nos primeiros 4 s em que a pessoa aparece, uma tarja discreta embaixo à esquerda:
  "OLIVIA CARNEIRO · no Flow" (no compilado, a cada capítulo).
- **Por quê:** quem chega pela busca ou pelas sugestões não conhece a convidada; a tarja também mostra trabalho editorial
  ("conteúdo reutilizado", `tecnicas-edicao.md` §2.5).
- **Onde:** a IA devolve `quem_fala` (nome como aparece na transcrição ou no título do episódio; vazio se não tiver
  certeza); desenho novo em `edit.py`, nos dois renders.

## 4. Fase 2: longos, mudanças maiores (risco médio)

### 2.1 Trailer de abertura (15–20 s)
- **O quê:** o longo abre com 2 ou 3 frases fortes das partes seguintes (5–6 s cada), cortadas antes da resposta,
  e uma cartela rápida antes da 1ª parte.
- **Por quê:** é a técnica mais citada para segurar os primeiros 30 s (`tecnicas-edicao.md` §3.2, Ato 1;
  `estudo-canais-dark.md`, gancho de 15 s).
- **Onde:** a IA devolve `trailer: [{inicio, fim}]` dentro das partes escolhidas; o `pipeline` renderiza esses pedaços
  primeiro. Conferir: o trailer não pode estragar a resposta (cortar antes dela) e conta na duração de 8–12 min.

### 2.2 Plano fechado nas emendas (100% ↔ 112%)
- **O quê:** no longo, alternar entre o quadro original e um recorte 12% mais fechado no rosto, nas emendas grandes
  e a cada 15–25 s de mesma câmera.
- **Por quê:** disfarça o pulo do corte de pausa e tira o 16:9 do estático (`tecnicas-edicao.md` §3.3-A).
- **Onde:** `edit.py`; o horizontal hoje não procura rostos (`track_faces` só roda no vertical): precisa rodar
  também no longo. **Cuidado:** a troca de tamanho no ffmpeg já travou a imagem antes (ver `edit._escala_zoom`);
  testar o longo inteiro, não só um trecho.

### 2.3 Som nas trocas (trilha e efeito só onde tem função)
- **O quê:** um efeito curto (impacto ou passagem) na cartela e uma trilha baixa só no trailer e nas cartelas,
  sumindo quando a fala volta. Nunca trilha embaixo da fala do podcast.
- **Por quê:** é a "terceira camada" do som dos canais dark (`estudo-canais-dark.md` §4, engrenagem 4).
- **Onde:** reaproveitar a biblioteca do canal dark (`data/sons/`) e o `dark/som.py` (ducking pronto).
  As trilhas de Kevin MacLeod são CC BY: o crédito precisa entrar na descrição (campo novo nos modelos de texto).

## 5. Fase 3: curtos

O que já está certo (teste do corte 61, 13/11): volume −14,1 LUFS, pausas de 0,35 s, zoom nas palavras-chave e
nas emendas, palavra-chave verde com emoji, tela dividida com duas pessoas, gancho no topo por 3,5 s e selo
"Inscreva-se" no fim no lugar da vinheta (mantém o loop). Não mexer nisso.

Como nos longos, 73% dos curtos foram rejeitados, quase todos sem motivo: a Fase 0 (rejeitar com motivo) diz se o
problema é a edição ou a escolha do trecho. Se for a escolha, o ajuste é no pedido à IA (`analyze`), não aqui.

### 3.1 Câmera em quem fala (risco médio, maior impacto)
- **O quê:** com duas pessoas no quadro, a câmera segue quem está mexendo a boca, não o maior rosto.
- **Por quê:** hoje `camera_path` escolhe o maior rosto ou o mais perto da posição anterior. Já aconteceu: no corte 18
  a abertura mostrou o Jorge (que só ouvia) por ~4,5 s (`tecnicas-edicao.md` §2.1-A).
- **Onde:** `edit.track_faces` guarda, além da posição, o movimento na região da boca (os pontos da boca vêm do
  próprio YuNet); `camera_path` dá preferência a quem fala numa janela de ~0,5 s.
- **Antes de fazer:** conferir 5 curtos recentes e contar quantas vezes a câmera fica em quem ouve. Se for raro, não vale.
- **Conferido em 13/11 no corte 61 — não é o nosso enquadramento:** no vídeo original, o próprio Flow mostra a
  convidada por ~1 s enquanto o apresentador começa a pergunta e só então corta para ele; cada câmera do Flow
  enquadra UMA pessoa. Com uma pessoa só no quadro não há escolha a fazer, e a detecção pela boca não muda nada.
  O 3.1 só ajuda com as duas pessoas no MESMO quadro, caso que a tela dividida já cobre (mostra as duas).
  **Decisão: não fazer agora.** Voltar a ele só se aparecer um corte com plano aberto em que a câmera fique em quem ouve.

### 3.2 Palavra ativa maior (risco baixo)
- **O quê:** a palavra que está sendo dita, além de amarela, fica ~12% maior que as outras do bloco.
- **Por quê:** o "pulo" da palavra segura o olho no Short (`tecnicas-edicao.md` §2.3-A).
- **Onde:** `edit.Captions.imagem` (só no modo dos curtos; o horizontal usa a legenda de documentário). Conferir que o
  bloco não quebra de linha de um quadro para o outro por causa da palavra maior.

### 3.3 Cartão de número (risco médio)
- **O quê:** quando o convidado diz um dado forte ("90% fecham em 5 anos"), um cartão curto aparece no terço de cima
  por 2–3 s, no segundo exato da fala.
- **Por quê:** o dado passa só na legenda; o cartão destaca e mostra edição própria (contra "conteúdo reutilizado",
  `tecnicas-edicao.md` §2.3-C e §2.5).
- **Onde:** a IA devolve 0 a 2 `cartoes: [{texto, tempo}]` por corte, só com números ditos no trecho (sem inventar
  nem arredondar); desenho novo em `edit.py`, nos dois renders. Não pode cobrir o gancho (que fica nos 3,5 s iniciais)
  nem o rosto.

### 3.4 Efeito sonoro só no gancho (risco baixo)
- **O quê:** um "whoosh" curto quando a caixa do gancho entra, no segundo zero. Um por corte, nunca em toda frase.
- **Por quê:** marca o começo e prende quem está rolando o feed (`estudo-canais-dark.md` §4, efeitos de pontuação).
- **Onde:** reaproveitar a biblioteca do canal dark (`data/sons/efeitos/`; hoje não tem whoosh real, só o sintetizado
  em `dark/som.py`) e misturar no áudio do render (`_filtro_audio`), baixo (~−18 dB).

### 3.5 Barra de progresso fina (testar antes)
- **O quê:** barra de 6 px que mostra quanto falta.
- **Cuidado:** pode atrapalhar o loop do Short (quem vê a barra no fim sabe que acabou). Testar em alguns cortes e
  comparar a taxa de repetição no Studio antes de virar padrão.

## 6. O que fica de fora

- Cortes a cada segundo e efeitos em toda frase: cansam em vídeo de 10 min (o próprio estudo de longos diz isso).
- Trilha embaixo da fala do convidado: atrapalha a voz e pode dar reivindicação de direitos.
- Mexer no volume: já está em −14.
- Nos curtos: trilha de fundo embaixo da fala e pausas menores que 0,35 s (já está no limite de parecer robótico).

## 7. Ordem sugerida e como testar

| Etapa | Itens | Teste |
|---|---|---|
| A | Fase 0 (medir) | — |
| B | 1.1 + 1.2 + 1.3 | refazer 2 longos já existentes numa pasta de teste, comparar a folha de quadros antes e depois, testes automáticos |
| C | 2.1 (trailer) | 3 longos novos; retenção aos 30 s no Studio contra os 6 de hoje |
| D | 2.2 + 2.3 | longo inteiro renderizado pelos dois renders (ffmpeg e Python) |
| E | 3.2 + 3.4 (curtos, simples) | refazer 3 curtos numa pasta de teste; ver e ouvir antes e depois |
| F | 3.1 (câmera em quem fala), se a conferência de 5 cortes mostrar o problema | cortes com duas pessoas na mesma câmera |
| G | 3.3 (cartão de número) e, se quiser, 3.5 | 5 curtos novos; conferir número por número com a fala |

Cada etapa só vale para cortes novos ou refeitos; os publicados não mudam.
