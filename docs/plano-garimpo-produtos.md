# Plano: módulo Garimpo (scraper de produtos validados)

Primeira peça do "AutoShop" descrito em `pesquisa_vendas_tiktok_instagram_ia.md`. O objetivo é
achar **produtos que já provaram que vendem** em qualquer nicho, com filtros e uma nota de
validação, e entregar uma lista pronta para o roteiro e o vídeo.

## 1. Princípios

- **Independente do AutoClips.** Pacote próprio (`garimpo`), com `pyproject.toml`, CLI, banco SQLite
  e config próprios. Não importa nada do `autoclips`. O AutoClips só consome a saída (JSON ou
  `garimpo.api.buscar(...)`). Assim dá para destacar para outro repositório depois sem refatorar.
- **Nicho é configuração, não código.** Cada nicho é um arquivo YAML (palavras‑chave, categorias,
  faixa de preço, pesos da nota). Trocar de "negócios" para "pet" ou "cozinha" = criar um YAML.
- **Validado = números, não opinião.** Um produto só sobe se tiver vendas, avaliações e tração
  recentes medidas. A IA entra depois, para ler reviews e checar se o produto combina com o nicho.
- **API oficial primeiro, scraping só onde não houver.** Diminui bloqueio e risco com os termos de
  uso. Scraping com Playwright em ritmo humano, cache e sem login.

## 2. Fontes (em ordem de prioridade)

| Fonte | Como coletar | O que dá | Observação |
|---|---|---|---|
| Mercado Livre | API pública (`/sites/MLB/search`, `/items`, `/reviews`) | preço, vendidos, avaliações, vendedor, frete | Mais fácil e estável; começar por aqui |
| Shopee | API de afiliados (Open API) + Playwright nas páginas "Mais vendidos" | vendidos, nota, comissão, link afiliado | Confirmar acesso à API de afiliado da conta |
| Amazon BR | Playwright em "Mais vendidos" e "Em alta" (rank por categoria) | rank BSR, nota, nº de avaliações | PA‑API só libera depois de vendas como afiliado |
| TikTok Shop | Painel de afiliado / vitrine (Playwright) + vídeos por hashtag com yt-dlp | comissão, vendas, vídeos que já vendem | Mais frágil; fase 2 |
| Sinal de vídeo | yt-dlp em busca do TikTok/YouTube Shorts pelo nome do produto | views e nº de vídeos recentes | Mede se o produto "viraliza" |

Cada fonte é um **coletor** com a mesma interface:

```python
class Coletor(Protocol):
    nome: str
    def buscar(self, consulta: Consulta) -> Iterable[ProdutoBruto]: ...
    def detalhar(self, produto_id: str) -> ProdutoDetalhe: ...   # reviews, fotos, vídeos
```

Novo marketplace = novo arquivo em `coletores/`, sem mexer no resto.

## 3. Fluxo

```
nicho.yaml ─► 1. Coleta (coletores) ─► 2. Normalização + deduplicação
           ─► 3. Filtros duros ─► 4. Snapshots diários (tração)
           ─► 5. Nota de validação ─► 6. Análise de IA (top N)
           ─► 7. Saída: ranking + ficha do produto (JSON / tela)
```

1. **Coleta**: para cada palavra‑chave/categoria do nicho, busca nas fontes ativas.
2. **Normalização**: tudo vira o mesmo formato (`Produto`). Deduplica o mesmo item em lojas
   diferentes por título normalizado + imagem (hash perceptual) → um produto, várias ofertas.
3. **Filtros duros** (descartam na hora, configuráveis por nicho):
   - preço entre `preco_min` e `preco_max` (impulso funciona melhor até ~R$ 150);
   - vendidos ≥ `vendidos_min` (ex.: 500);
   - nota ≥ 4,5 e avaliações ≥ `avaliacoes_min` (ex.: 100);
   - comissão ≥ `comissao_min` quando a fonte informar;
   - categorias proibidas (remédio, suplemento com promessa de saúde, réplica, arma, adulto,
     itens que pedem registro na Anvisa/Inmetro sem selo);
   - palavras bloqueadas no título.
4. **Snapshots**: guarda preço, vendidos e avaliações **todo dia**. Sem histórico não dá para
   saber se o produto está subindo ou já saturou. É a parte mais importante do banco.
5. **Nota de validação (0–100)**, pesos no YAML do nicho:

   | Sinal | Peso padrão | Cálculo |
   |---|---|---|
   | Volume de vendas | 25 | log(vendidos), normalizado no nicho |
   | Tração recente | 25 | crescimento de vendidos em 7 dias (Δ7d / vendidos) |
   | Satisfação | 15 | nota média × confiança (nº de avaliações) |
   | Comissão | 15 | % comissão × preço (R$ por venda) |
   | Prova em vídeo | 10 | nº de vídeos recentes e views médias com o produto |
   | Presença em várias lojas | 5 | vende em 2+ marketplaces |
   | Saturação (penalidade) | −10 | muitos vídeos iguais nos últimos 7 dias, ou queda de vendas |

   Classes: **A** ≥ 75 (validado, produzir já), **B** 55–74 (testar), **C** < 55 (monitorar).
   Produto novo sem 7 dias de histórico fica como **"em observação"**, não entra em A.
6. **Análise de IA** (só no top N, para gastar pouco; usa `claude -p` como no AutoClips):
   - lê as 50 reviews (5★ e 1–3★) e extrai **dores, benefícios e objeções**;
   - confirma se o produto combina com o nicho (0–10) e se é "demonstrável em vídeo";
   - marca riscos (promessa de saúde, produto que a IA não pode mostrar fiel);
   - sugere 3 ganchos. Isso alimenta direto o roteiro de 30 s da pesquisa.
7. **Saída**: ficha por produto com ofertas, links, fotos, vídeos brutos, reviews, nota e motivo da
   nota em texto ("subiu 62% em 7 dias, 4,8★ com 3.200 avaliações, R$ 9 de comissão").

## 4. Configuração de nicho (exemplo)

```yaml
# nichos/casa-cozinha.yaml
nome: casa-cozinha
palavras: ["organizador cozinha", "utensílio cozinha", "mop", "porta tempero"]
categorias: {mercadolivre: [MLB1574], shopee: ["Casa e Decoração"]}
fontes: [mercadolivre, shopee, amazon]
filtros:
  preco_min: 20
  preco_max: 150
  vendidos_min: 500
  nota_min: 4.5
  avaliacoes_min: 100
  comissao_min: 0.08
  bloquear: ["réplica", "anvisa", "emagrecedor"]
pesos: {vendas: 25, tracao: 25, satisfacao: 15, comissao: 15, video: 10, multiloja: 5, saturacao: -10}
ia: {top_n: 20, analisar_reviews: true}
```

Para o Papo de Dono: `nichos/negocios.yaml` com livros, Kindle, planners, etc. Neste caso as
palavras podem vir dos **títulos citados nos cortes** (integração da seção 7).

## 5. Banco (SQLite, `garimpo.db`)

- `produtos` (id, titulo_norm, categoria, nicho, img_hash, status: observacao/A/B/C/descartado/escolhido)
- `ofertas` (produto_id, fonte, id_externo, url, url_afiliado, preco, comissao)
- `snapshots` (oferta_id, data, preco, vendidos, nota, n_avaliacoes, posicao_rank)
- `reviews` (oferta_id, estrelas, texto, data, tem_foto_video)
- `midias` (produto_id, tipo foto/video, origem, url, caminho_local)
- `analises` (produto_id, data, dores, objecoes, ganchos, risco, encaixe_nicho, json_ia)
- `notas` (produto_id, data, nota, classe, detalhe_json)  ← para ver a nota evoluindo
- `execucoes` (fonte, nicho, inicio, fim, itens, erros)

## 6. Estrutura do pacote

```
garimpo/
  pyproject.toml            # deps: playwright, requests, pydantic, pyyaml, imagehash, rapidfuzz
  nichos/*.yaml
  src/garimpo/
    cli.py                  # garimpo coletar|atualizar|ranking|ficha|exportar
    modelos.py              # Produto, Oferta, Snapshot, Consulta (pydantic)
    coletores/{mercadolivre,shopee,amazon,tiktokshop,videos}.py
    normalizar.py           # limpeza de título, dedup (rapidfuzz + imagehash)
    filtros.py
    nota.py                 # nota de validação + classes
    ia.py                   # análise de reviews (claude -p / API)
    db.py
    api.py                  # funções públicas usadas por AutoClips e outros
    web.py                  # (fase 2) tela de ranking
```

Comandos:

```
garimpo coletar --nicho casa-cozinha        # busca nova
garimpo atualizar                           # snapshot diário dos produtos acompanhados (cron)
garimpo ranking --nicho casa-cozinha --classe A
garimpo ficha <produto_id>                  # tudo sobre um produto
garimpo exportar <produto_id> --para pasta/ # fotos, vídeos, reviews e análise para o vídeo
```

## 7. Como o AutoClips usa

- **Caminho A (cortes do Papo de Dono):** o `analyze.py` pede a `garimpo.api.sugerir(nicho,
  texto_do_corte)` o produto validado que mais combina com a fala e gera o CTA ("Comenta LIVRO").
- **Caminho B (AutoShop):** `garimpo exportar` entrega a pasta com mídias reais + dores e ganchos;
  o futuro módulo de vídeo monta o vídeo 70/30 e o carrossel.

O AutoClips depende do Garimpo; o Garimpo nunca depende do AutoClips.

## 8. Anti-bloqueio e cuidados

- Ritmo: 1 requisição a cada 2–5 s por site, com variação; cache de 24 h por página.
- Playwright com navegador normal, sem login, sem burlar captcha. Se aparecer captcha, a fonte
  pausa e registra em `execucoes`.
- Respeitar `robots.txt` e termos de uso; preferir sempre a API oficial ou de afiliado.
- Mídias baixadas ficam marcadas com a origem (fornecedor/review), para o vídeo respeitar a regra
  de mostrar o produto real.

## 9. Etapas de entrega

| Fase | Entrega | Pronto quando |
|---|---|---|
| 1 | Pacote, modelos, banco, coletor **Mercado Livre** (API), filtros, CLI `coletar`/`ranking` | Ranking de um nicho sai em < 2 min |
| 2 | Snapshots diários + tração 7d + nota completa + classes A/B/C | Depois de 7 dias de coleta, classe A faz sentido olhando à mão |
| 3 | Coletores **Shopee** e **Amazon** + deduplicação entre lojas | Mesmo produto aparece com várias ofertas |
| 4 | IA de reviews (dores, objeções, ganchos) + `ficha` e `exportar` | Ficha serve direto para escrever um roteiro |
| 5 | Sinal de vídeo (TikTok/Shorts) + saturação + TikTok Shop | Penalidade de saturação derruba produtos "queimados" |
| 6 | Tela web de ranking e integração `api.sugerir` no AutoClips | Corte do Papo de Dono sai com produto sugerido |

## 10. Decisões em aberto

1. Repositório separado já, ou pasta `garimpo/` dentro deste repo e separa depois?
2. Quais contas de afiliado você já tem (Shopee, Mercado Livre, Amazon, TikTok Shop)? Isso define
   quais APIs dá para usar logo.
3. Primeiro nicho para validar o scraper: `negocios` (livros, junto com os cortes) ou um nicho de
   achadinhos (casa, pet, gadgets)?
