# Garimpo

Acha produtos **já validados** (vendas, avaliações, tração em 7 dias) para qualquer nicho.
Módulo independente que mora na pasta `garimpo/` do repositório do AutoClips. Plano completo: `../docs/plano-garimpo-produtos.md`.

## Fontes

- **Amazon** (padrão): páginas públicas de "Mais vendidos" (top 100) e "Em alta", sem login.
  Pausa de 8–20 s entre páginas, no máximo 12 páginas por rodada, cache de 20 h, e para na hora se
  aparecer captcha. Não mostra nº de vendidos: a nota usa a posição no ranking.
- **Mercado Livre**: só pela API oficial (o site bloqueia navegador automático). Exige app com CPF/CNPJ.
- **Shopee**: pede login até nas páginas públicas; fora por enquanto.

## Sinal de vídeo

`uv run garimpo videos --nicho casa-cozinha --top 20` busca no YouTube (último mês e última semana,
sem login) vídeos que falam de cada produto do topo. Views no mês dão **bônus** de até `pesos.video`
pontos; 5+ vídeos novos na semana contam como **saturação** (penalidade). Pausa de 5–12 s entre
buscas; medição vale 3 dias. TikTok não tem busca pública no yt-dlp, então o YouTube é o termômetro.

## Mercado Livre (opcional)

A API do Mercado Livre exige login. Uma vez só:

1. Crie um app em https://developers.mercadolivre.com.br/devcenter (redirect URI com https, ex.: `https://www.google.com`).
2. Crie `secrets/mercadolivre.json`:
   ```json
   {"client_id": "...", "client_secret": "...", "redirect_uri": "https://www.google.com"}
   ```
3. `uv run garimpo login-ml`: abra o link, autorize e cole o `code=` que aparece na barra de endereço.

O token se renova sozinho depois disso.

## Tela

```
uv run garimpo tela        # http://localhost:8766
```

Ranking por nicho com foto, preço, nota, classe, motivo e mini gráfico da posição nos últimos dias.
Filtros: classe, preço máximo, "só subindo" e busca no título. **Escolher** manda para a aba
Escolhidos (fila de produção); **Ignorar** tira da lista e da nota. **Rodar agora** roda a rotina
de todos os nichos e mostra o progresso.

## Ficha do produto (página + IA)

Na tela, clique no título do produto e em **Aprofundar**: baixa a página do produto na Amazon (selo
"Mais de X compras no mês passado", fotos em alta, vídeo do anúncio, tópicos e avaliações em
destaque) e a IA (`claude -p`, seu plano do Claude Code) escreve **3 ganchos, dores, objeções com
resposta, o que mostrar no vídeo**, encaixe no nicho e riscos. Leva uns 20–60 s.

Pelo terminal: `uv run garimpo aprofundar --nicho achadinhos-casa --top 10` (escolhidos primeiro)
ou `--id N`. `--sem-ia` só baixa a página. Modelo: variável `GARIMPO_MODELO` (padrão `sonnet`).
O filtro `compras_mes_min` do nicho usa o selo quando ele existe.

## Exportar para produzir o vídeo

Na ficha, **Exportar pasta**, ou `uv run garimpo exportar` (todos os escolhidos) / `--id N`.
Cria `data/exportar/<nicho>/<id>-<nome>/` com `fotos/`, `video_anuncio.mp4` (vídeo real do vendedor),
`roteiro.md` (ganchos, roteiro de 30 s, CTAs, legendas e link), `avaliacoes.txt` e `ficha.json`.

Link de afiliado: coloque seu ID do Associados Amazon em `config.yaml` (`afiliados.amazon`, ex.
`seucanal-20`); sem ele o link sai sem comissão. CTAs ficam em `config.yaml` e a palavra do
Instagram em `cta_palavra` no nicho.

## Integração com o AutoClips

`echo "texto da fala" | uv run garimpo sugerir --nicho negocios` devolve (JSON) o produto validado do
nicho **citado** no texto, ou `null`. Nome curto ou comum ("Deixa pra lá") só conta com palavra de
contexto perto (livro, li, ler, autor…). O AutoClips chama isso uma vez por corte
(`publish.produto_citado`, guarda em `cortes.produto`) e põe a linha `{produto}` na descrição e no
comentário fixado. Em Python: `garimpo.api.sugerir(nicho, texto)`.

## Carrossel (5 slides)

Na ficha, **Gerar carrosséis**, ou `uv run garimpo carrossel --id N --gancho -1` (os 3 ganchos).
Cria `carrossel-gancho1/`, `-gancho2/`, `-gancho3/` na pasta do produto: 5 imagens 1080x1350
(gancho, problema, como resolve, prova, preço + chamada) e `legenda.txt`. Texto do botão final em
`config.yaml` (`cta.carrossel`).

## Vídeo de venda (9:16, local)

Na ficha, **Gerar vídeos (3 ganchos)**, ou `uv run garimpo video --id N --gancho -1` (em segundo plano; ~50 s
cada). Baseado em `estudo-videos-vendas-fomo.md`, sem as partes de urgência inventada.

- **Ganchos em 3 ângulos** (IA, `ia.SYSTEM`): 1 dor/erro comum, 2 preço ou benefício, 3 prova social em forma de
  curiosidade. Escritos para a voz (sem "#", sem "R$").
- **Locução** (`ia.roteiro_falado`): recebe os números reais (`fatos_produto`: compras no mês, nota, avaliações,
  posição, preço por unidade via `modelos.quantidade_kit`) e uma dúvida diferente por vídeo. Proibido: frase de
  relatório, urgência inventada, falar como quem testou, qualquer fato fora dos dados.
- **Voz**: edge-tts (precisa de internet; `video.voz`, `video.velocidade`), sem silêncio nas pontas
  (`recorte_fala`, com os horários das palavras corrigidos), compressor e −14 LUFS. Efeitos sonoros curtos gerados
  no ffmpeg na entrada do gancho, da prova e do preço (`video.sfx: false` desliga).
- **Legenda**: palavra a palavra; a falada cresce e ganha cor pelo sentido (vermelho = dor, verde = preço/benefício,
  amarelo = atenção e prova).
- **Tarjas com dados reais**: "+1 MIL COMPRAS NO MÊS PASSADO" (ou "#N MAIS VENDIDO NA CATEGORIA") no gancho,
  estrelas e avaliações na prova, placa de preço + "SAI R$ X CADA" quando é kit, e a chamada. Sem dado, sem tarja.
- **3 formatos, um por gancho**: `frenetico` (cortes rápidos), `split` (vídeo do anúncio em cima, fotos embaixo) e
  `vitrine` (abre com as estrelas, começa em outro ponto do anúncio e mostra uma frase real de avaliação).
- **Áreas seguras**: tarjas em y 210–520; legenda e chamada em y 1180–1490 (os botões das redes cobrem o resto).
- Sem imagem gerada por IA; fotos de medidas são puladas. Música própria opcional em `video.musica`.

Arquivos na pasta do produto: `video-gancho1..3.mp4`, `video-gancho1..3.json` (falas, formato, duração) e
`fala-gancho1..3.json` (locução; `--refazer-fala` pede outra à IA).

## Teste de vendas (posts e decisão)

Na ficha, **Postei** registra um post do produto (plataforma: Instagram, TikTok ou YouTube Shorts; formato:
carrossel ou vídeo; qual gancho; link). Depois, preencha os números de cada post (views, retenção, comentários,
cliques, vendas). A página **Teste** (`/teste`, por nicho) soma os posts de cada produto e dá a decisão
(`teste.py`):

- 500+ views e cliques ≥ 1% das views → **fazer vídeo** (vencedor);
- 500+ views e cliques < 0,3% → **trocar produto**;
- 3+ posts com números e menos de 300 views no total → **rever gancho/conta** (o problema não é o produto);
- senão → **coletando**. Sem cliques medidos, comentários "LINK" (5+ por mil views) contam como interesse.

## Coleta automática

Timer do systemd (usuário): todo dia às 10h, ou ao ligar o PC se perdeu o horário. Log em
`data/rodar.log`.

```
systemctl --user list-timers garimpo.timer      # próxima execução
systemctl --user start garimpo.service          # rodar agora
systemctl --user disable --now garimpo.timer    # desligar
```

## Como DLC do AutoClips

Com esta pasta dentro do AutoClips (`garimpo/`, apontada por `garimpo.pasta` no `config.yaml`), a tela do AutoClips ganha a aba **Produtos**: o
AutoClips liga `garimpo tela` sozinho e mostra estas páginas dentro dele, com as cores e o tema dele.
O Garimpo continua rodando sozinho também (`garimpo tela`, porta 8766). Para tirar a DLC: apague a pasta
ou ponha `garimpo: {ativo: false}` no `config.yaml` do AutoClips.

## Uso

```
uv run garimpo rodar                            # rotina do dia: todos os nichos (coleta + vídeos + resumo)
uv run garimpo ranking --nicho achadinhos-casa  # melhores produtos (A/B e "observacao")
uv run garimpo ranking --nicho achadinhos-casa --classe A --json
```

Rode `rodar` 1x por dia: A/B/C só aparece depois de 7 dias de histórico. Rodar de novo no mesmo dia
usa o cache (não acessa a Amazon).

Comandos avulsos: `coletar --nicho X`, `videos --nicho X --top 20`.

## Nichos e categorias

Cada nicho é um arquivo em `nichos/` (copie `achadinhos-casa.yaml`). Para escolher categorias:

```
uv run garimpo categorias                       # departamentos da Amazon
uv run garimpo categorias kitchen               # subcategorias de Cozinha
uv run garimpo categorias --buscar tempero      # procura no mapa já baixado
```

Prefira subcategorias ("Porta-Temperos") à categoria geral ("Cozinha"): a geral é dominada por
eletrodoméstico de marca; a subcategoria mostra os achadinhos. Até 4 categorias por nicho cabem no
limite de 12 páginas por rodada.

## Nota (0–100)

Vendas (ou posição no ranking), tração em 7 dias, satisfação (estrelas × nº de avaliações) e comissão em R$, com os pesos do
nicho; sinal sem dado não entra na conta. Produto caindo leva penalidade. Classes: **A** ≥ 75,
**B** 55–74, **C** < 55; sem 7 dias de histórico fica **observacao**.
