# Plano de melhora da interface do Garimpo (09/11/2026)

Objetivo: a aba **Produtos** responder em 5 segundos a pergunta "o que eu produzo hoje?" e levar do
produto ao post com o mínimo de cliques, com a mesma cara do resto do AutoClips.

## O que vi nas telas hoje

| Tela | Problema | Impacto |
|---|---|---|
| Ficha | **Fotos aparecem como quadrados brancos** (as de `m.media-amazon.com`; as miniaturas do ranking carregam) | não dá para ver o material real |
| Ranking | Checkboxes dos filtros grudados no texto ("✓A✓B C") dentro do AutoClips | confuso, difícil clicar |
| Ranking | Título inteiro da Amazon ("Electrolux, Pote Hermetico, 12 unidades, A23122901, cinza \| BPA…") | cartão pesado, difícil de bater o olho |
| Ranking | O motivo é uma frase longa em cinza ("+10.000 compras no mês, #1 em mais vendidos, 4.9★…") | os sinais importantes se perdem |
| Ranking | Nota "79" sem dizer de onde vem | não dá confiança para decidir |
| Ranking | Tudo "observação" enquanto não há 7 dias | a lista parece igual; nada se destaca |
| Ficha | 4 botões soltos no topo (Aprofundar, Só página, Exportar, Carrosséis) | não fica claro o passo a passo |
| Ficha | Resultado de exportar/carrossel aparece como caminho de pasta em texto | precisa abrir a pasta à mão para ver |
| Geral | Ações longas (aprofundar ~30 s, carrossel ~1 min) só trocam o texto do botão | parece travado |
| Geral | Avisos próprios (painel cinza) em vez dos avisos do AutoClips | duas linguagens visuais |

## Fase 1: Corrigir (rápido)

1. **Fotos da ficha**: investigar por que `m.media-amazon.com` não carrega dentro do AutoClips
   (provável bloqueio por referência/política de imagens). Solução robusta: o Garimpo serve as fotos
   já baixadas na exportação (`/foto/<id>/<n>`) e usa a URL externa só como reserva.
2. **Checkboxes**: trocar por **chips clicáveis** (A · B · C · observação), que também ficam melhores no
   celular, e isolar dos estilos de `label`/`input` do AutoClips.
3. **Avisos**: usar os toasts do AutoClips (`#toasts`) quando embutido; o painel cinza fica só para o
   log da rodada.

## Fase 2: Cartão do produto que se lê de relance

```
┌──────┬──────────────────────────────────────────────────┬───────┐
│ foto │ Potes Herméticos Electrolux · 12 un.             │  79   │
│      │ R$ 72,90   🔥 +10 mil/mês   #1   ★4,9 (54 mil)    │ ▂▄▆█  │
│      │ 🎥 0 vídeos · 💰 R$ 5,10/venda                    │       │
│      │ [observação]                    [Escolher] [··]  │       │
└──────┴──────────────────────────────────────────────────┴───────┘
```

4. **Nome curto** (sem códigos, marca no fim) e título completo no `title`/ficha.
5. **Chips de sinais** no lugar da frase: compras/mês, posição, estrelas, vídeos, comissão. Cor só onde
   importa (verde = subindo/forte, vermelho = caindo/saturado).
6. **Nota explicada**: ao passar o mouse (ou tocar), mini barras de cada parte da nota (vendas, tração,
   satisfação, comissão, vídeo, saturação).
7. **Destaques automáticos** enquanto não há 7 dias: selo "🔥 muito vendido" (top 10 + selo de compras),
   "🆕 entrou hoje", "📈 subiu X posições". A lista deixa de parecer toda igual.
8. **Ações**: um botão principal (**Escolher**) e o resto no menu `⋯` (ignorar, abrir na loja, aprofundar),
   como o cartão de revisão do AutoClips.
9. Alternar **lista / grade de fotos** (grade é melhor para achadinhos: decide-se pela foto).

## Fase 3: Fluxo "escolher → produzir → postar"

10. **Abas por etapa** no topo da aba Produtos:
    `Descobrir (ranking)` · `Escolhidos` · `Prontos para postar` · `Postados` · `Ignorados`.
    Cada produto avança sozinho: escolhido → ficha feita → carrossel gerado → postado.
11. **Ficha em passos** em vez de 4 botões soltos:
    `1 Ficha (página + IA)` → `2 Material (fotos/vídeo)` → `3 Carrossel` → `4 Postar`, com o passo atual
    destacado e "feito ✓" nos anteriores.
12. **Prévia do carrossel na tela**: os 5 slides em fila, um seletor de gancho (1/2/3), botão **Baixar
    .zip** e **Copiar legenda**. Nada de caminho de pasta.
13. **Roteiro na tela** (o `roteiro.md`) com botões de copiar por bloco (gancho, CTA, legenda, comentário).
14. **Progresso de verdade** nas ações longas: etapas ("baixando página… IA escrevendo…") e barra, no mesmo
    estilo do "Refazer com andamento" do AutoClips; dá para sair da tela e o trabalho continua.
15. **Ações em lote**: marcar vários e "Aprofundar" / "Gerar carrosséis" de uma vez (domingo de produção).

## Fase 4: Medir o teste de vendas

16. **Registro de post** ("Postei"): plataforma, gancho usado, data; depois campos para views, retenção 3 s,
    comentários e cliques (digitados ou colados).
17. **Painel do teste** (sub-aba "Resultados" da aba Produtos): por produto e por gancho, views,
    cliques/1.000 views e a regra de decisão das 3 semanas pintada (verde = dar vídeo, vermelho = trocar).
18. **Lembrete** no topo: "3 posts sem números há 2 dias", "produto X teve 2% de cliques: faça vídeo".

## Fase 5: Acabamento

19. **Início da aba ("Hoje")**: o que mudou desde ontem (novos A, quem subiu, quem caiu), próxima coleta
    automática e um botão "o que produzir hoje" (os 3 melhores escolhidos sem post).
20. **Celular**: cartões em coluna, chips com rolagem, ações em barra fixa embaixo; ficha em uma coluna
    com os passos colados no topo.
21. **Atalhos de teclado** iguais aos da revisão (E escolher, I ignorar, ↓/↑ próximo).
22. **Estados vazios** que ensinam: "Sem produtos ainda: a coleta roda às 10h" / "Nenhum escolhido: escolha
    no Descobrir".
23. **Nichos pela tela**: criar/editar nicho escolhendo categorias da Amazon numa árvore (mapa já existe).

## Ordem sugerida

| # | Entrega | Esforço | Por quê |
|---|---|---|---|
| 1 | Fase 1 (fotos, chips de filtro, toasts) | pequeno | defeitos visíveis hoje |
| 2 | Fase 2 (cartão novo, nota explicada, destaques) | médio | decidir rápido na lista |
| 3 | Itens 11–13 (ficha em passos, prévia do carrossel, roteiro na tela) | médio | o carrossel é o formato do teste |
| 4 | Item 16–17 (registro de post e painel do teste) | médio | sem isso as 3 semanas não dão resposta |
| 5 | Itens 10, 14, 15 (abas por etapa, progresso, lote) | médio | rotina de produção em lote |
| 6 | Fase 5 | pequeno a médio | conforto e celular |

## Princípios

- Mesma linguagem visual do AutoClips (cores, botões, toasts, ícones, menu `⋯`); o Garimpo sozinho
  continua funcionando com a mesma tela.
- Um botão principal por tela; o resto em menus.
- Mostrar números como chips curtos, frase só na ficha.
- Toda ação longa com progresso e que sobreviva a sair da página.
