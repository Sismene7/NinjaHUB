# Garimpo: o que falta (plano de 04/11/2026, situação conferida com o código em 16/11/2026)

Objetivo: abrir uma tela, escolher o nicho e ver **quais produtos produzir hoje e por quê**, com
tudo pronto para virar vídeo, sem precisar de terminal.

## Onde estamos (16/11)

| Pronto | Observação |
|---|---|
| Coletor Amazon (mais vendidos top 100 + "em alta"), sem login | pausas, limite de páginas, cache 20 h, para em captcha |
| Filtros por nicho (preço, nota, avaliações, comissão, palavras, `compras_mes_min`) | YAML por nicho em `nichos/` |
| Nota 0–100 + classes A/B/C/observação | A/B/C só com 7 dias de histórico |
| Sinal de vídeo no YouTube (bônus + saturação) | TikTok sem busca pública |
| Coletor Mercado Livre pela API | parado: exige app com CPF/CNPJ |
| `garimpo rodar` (todos os nichos) + timer do systemd às 10h | itens 1 e 13 |
| Tela web `garimpo tela` (8766): ranking, filtros, escolher/ignorar, rodar agora | item 2 |
| Mapa de categorias da Amazon (`garimpo categorias`) | item 4; nichos ainda criados pelo YAML (item 3 pendente) |
| Página do produto + análise da IA (`aprofundar`): selo de compras no mês, ganchos, dores, objeções, riscos, "achadinho" | itens 6, 7 e parte do 8 (a IA marca achadinho; lista de marcas não) |
| Exportar pasta (fotos, vídeo do anúncio, roteiro, avaliações) + link de afiliado (`afiliados.amazon`) | itens 10 e 11 |
| `garimpo sugerir` / `api.sugerir` usado pelo AutoClips (`publish.produto_citado`) e aba **Produtos** dentro do AutoClips | item 12 (o produto vai para a descrição e o comentário fixado, não para o CTA do `analyze.py`) |
| Carrossel de 5 slides e vídeo de venda 9:16 com voz, legenda e tarjas de dados reais | além do plano original |
| Teste de vendas: registro dos posts, números e decisão (`/teste`) | começo do item 9 (pesos ainda não se ajustam sozinhos) |
| Testes com HTML salvo da Amazon (`tests/fixtures/`) | parte do item 14 |

Faltando: criar nicho pela tela (3), avisos de bloqueio na tela (5), ajuste dos pesos pelos resultados (9),
mais fontes e deduplicação (fase D), aviso de "0 produtos" e limpeza de dados antigos (14 e 15), repositório
próprio (16). As melhorias de interface estão em `PLANO-INTERFACE.md`.

O resto deste arquivo é o plano original, mantido para referência.

## Fase A: Deixar fácil de usar (prioridade)

1. **Um comando só: `garimpo rodar`.** Faz coletar + vídeos + ranking de todos os nichos e mostra
   um resumo ("3 produtos novos na classe A"). Hoje são 3 comandos por nicho.
2. **Tela web** (`garimpo tela` em http://localhost:8766, Flask como no AutoClips):
   - ranking por nicho com foto, preço, nota, classe e o motivo em português;
   - filtros na tela (classe, faixa de preço, só subindo);
   - gráfico pequeno da posição no ranking nos últimos dias;
   - botões **Escolher** (vai para a fila de produção) e **Ignorar** (não aparece mais);
   - botão "Rodar agora" com barra de progresso.
3. **Criar nicho pela tela.** Formulário: nome, categorias da Amazon (lista para escolher, não
   caminho digitado), faixa de preço. Gera o YAML sozinho.
4. **Mapa de categorias da Amazon.** Baixar uma vez a árvore de "mais vendidos" (cozinha, pet,
   beleza, casa, ferramentas, eletrônicos, livros…) para escolher subcategorias pelo nome.
   Subcategoria é melhor que a geral: "Organização de cozinha" mostra achadinhos, "Cozinha" mostra
   eletrodoméstico de marca.
5. **Avisos claros.** Bloqueio, captcha ou falta de dados aparecem na tela em português, com o
   que fazer ("Amazon pediu captcha, tente amanhã").

## Fase B: Melhorar a qualidade do produto encontrado

6. **Página do produto na Amazon** (só para os escolhidos e o top 20): selo "Mais de X compras no
   mês passado" (o melhor sinal de vendas que a Amazon mostra), fotos em alta, vídeos do anúncio,
   variações. Com esse selo, o filtro `vendidos_min` volta a valer na Amazon.
7. **Reviews + IA** (`claude -p`, igual ao AutoClips): ler 30–50 avaliações (5★ e 1–3★) e gerar
   **dores, benefícios, objeções e 3 ganchos**. Também nota de "encaixe no nicho" e de "fácil de
   mostrar em vídeo", e alerta de risco (saúde, promessa, produto de marca com restrição).
8. **Filtro "achadinho"**: separar produto de marca grande (Electrolux, Stanley) de produto
   genérico/útil, que viraliza mais. Regra simples por lista de marcas + IA.
9. **Ajuste dos pesos com o tempo.** Depois que você publicar vídeos, guardar o resultado
   (views, cliques, vendas) por produto e mostrar quais sinais acertaram. Pesos continuam no YAML.

## Fase C: Ligar com a produção

10. **Ficha / exportar** (`garimpo exportar <id>`): pasta com fotos, vídeos do anúncio, reviews,
    dores e ganchos, link de afiliado. É a entrada do futuro módulo de vídeo (AutoShop).
11. **Links de afiliado.** Campo com seu ID de Associado Amazon; o link sai pronto (`?tag=`).
    Exige cadastro no Associados Amazon (pede CPF ou CNPJ).
12. **AutoClips**: `garimpo.api.sugerir(nicho, texto_do_corte)` devolve o produto validado mais
    ligado à fala; o `analyze.py` usa isso no CTA ("Comenta LIVRO"). Nicho `negocios` com a
    categoria de livros de negócios.

## Fase D: Mais fontes (quando der)

| Fonte | Situação | Caminho |
|---|---|---|
| Mercado Livre | site bloqueia robô | API oficial com app em nome de um MEI |
| Shopee | pede login até no público | API de afiliado Shopee (cadastro com documento) |
| TikTok Shop | precisa conta de afiliado | painel de afiliado; manual por enquanto |
| Importar lista | sempre funciona | colar/CSV de produtos que você viu (Kalodata, vitrine) e o Garimpo dá a nota |
| YouTube Shorts por nicho | sem login | ver quais produtos aparecem nos Shorts mais vistos do nicho (descoberta, não só medição) |

Com mais de uma fonte, entra a **deduplicação** (mesmo produto em lojas diferentes) e o sinal
"vende em várias lojas".

## Fase E: Robustez

13. **Agendamento opcional** (cron/systemd timer) para quem quiser automático. Por enquanto é
    manual, como você escolheu.
14. **Saúde do scraper:** testes com HTML salvo para cada fonte; se a Amazon mudar o layout e vierem 0
    produtos, avisar em vez de gravar vazio.
15. **Limpeza:** apagar cache antigo e snapshots com mais de 90 dias de produtos descartados.
16. **Repositório próprio** com `git init`, já que o Garimpo é independente do AutoClips.

## Ordem sugerida

| # | Entrega | Por quê |
|---|---|---|
| 1 | `garimpo rodar` + mapa de categorias + nicho de achadinhos em subcategorias | rodar todo dia fica trivial e o histórico começa a acumular |
| 2 | Tela web (ranking, escolher/ignorar, rodar) | uso sem terminal |
| 3 | Página do produto (selo de compras no mês) + reviews com IA | qualidade do produto e roteiro pronto |
| 4 | Exportar + link de afiliado | ponte para o vídeo |
| 5 | Integração AutoClips (Papo de Dono) | monetizar os cortes que já existem |
| 6 | Importar lista + novas fontes | mais cobertura |

## Decisões suas

1. Começar pelo item 1 da ordem (rodar + categorias)?
2. Quer fazer o cadastro de afiliado (Amazon) agora ou depois? Sem ele não há link que pague comissão.
3. Primeiro nicho de verdade: achadinhos de casa/organização, pet, ou livros (Papo de Dono)?
