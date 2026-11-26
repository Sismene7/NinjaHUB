# Skills para canais dark

Arquivos guardados para consulta. Origem: blog da Higgsfield, "How to create a faceless YouTube channel with AI"
(baixados em 17/11/2026). São skills no formato do Claude (`.md` com `name`/`description` no topo).

| Arquivo | O que é | Serve para o Ruptura? |
|---|---|---|
| `higgsfield/faceless-script.md` | Roteiro: contrato da premissa, rotas de história, corpo em cadeia, final que responde, biblioteca de 50 receitas (gancho, intro, corpo, recap, fim) | **Sim** — o método vale para documentário de empresa |
| `higgsfield/faceless-production.md` | Produção: plano de cena e som, direção da voz pelo sentido, efeitos com função, arco da trilha, mixagem, conserto local | **Sim, o método.** As ferramentas citadas (Seed Audio, ElevenLabs, Seedance) são pagas e não usamos |
| `higgsfield/youtube-packaging.md` | Embalagem: 3 pares título + miniatura com motivos diferentes de clique, descrição com fontes, teste A/B | **Sim** — só a geração da imagem é paga |
| `higgsfield/seedance-prompts.md` | Prompts de câmera para o gerador de vídeo Seedance | Não — só serve para o gerador pago |
| `higgsfield/thumbnail-guide.pdf` | Guia ilustrado de miniaturas (24 MB) | Referência visual |

## O que aplicamos no vídeo da Blockbuster (17/11)

**Roteiro (faceless-script)**
- Uma pergunta só ("por que a gigante viu o perigo e não reagiu?") e um pedaço da resposta cedo (a multa, aos 40 s).
- Transições por "porque / só que / então"; cortadas as cenas do tipo "e tem mais isso".
- Todo número com fonte e escala; estimativa dita como estimativa ("segundo os relatos da época").
- Limite honesto no fim: "ninguém sabe se comprar a Netflix teria salvado a Blockbuster".

**Fontes (research discipline)**
- Cada fato marcado foi conferido em fonte (Wikipédia + documentos da SEC + imprensa da época). Três foram trocados
  por não ter fonte confiável (número de assinantes/prejuízo da Netflix em 2000, frase atribuída a Antioco, "400 mi
  segundo Antioco") e quatro foram corrigidos (Huizenga: 1 loja a cada 17 h; letra miúda: 47 estados, acordo sem
  admitir culpa; receita de 2004 acima de US$ 6 bi; Viacom: US$ 8,4 bi). Lista de fontes vai na descrição.

**Produção (faceless-production)**
- Efeito sonoro só quando há o que notar; whoosh só na troca de assunto (já era assim).
- Música com arco por capítulo: auge → investigação → tensão → investigação → queda → resolução.
- Mixagem: volume final medido em duas passadas (alvo −14 LUFS; o vídeo da Kodak tinha saído em −16,7) e música
  recuando sob a voz sem "bombear" (compressor mais suave).
- Conferência: todo efeito da biblioteca passa por um detector de voz (a "segunda voz" da Kodak era um locutor
  escondido num som de máquina de escrever).

**Embalagem (youtube-packaging)**
- Título com o nome da empresa no começo e promessa que o vídeo cumpre: "Blockbuster recusou a Netflix. O erro de
  verdade foi outro".
- 3 alternativas, cada uma com um motivo de clique: consequência ("de 9 mil lojas para uma só"), contraste ("por 50
  milhões"), pergunta ("por que não reagiu?").
- Miniatura que não repete o título: "9 MIL LOJAS → 1".

## Onde desconfiar

- O vídeo de propaganda promete números (US$ 10 mil/mês, "treinado em 10 mil Shorts") que as próprias skills
  desmentem: elas dizem que não foram treinadas em nenhum número de vídeos.
- As receitas da biblioteca são para "E se…" de ciência. Para empresas, usamos a rota "controle de comparação" e
  "um conserto tentador" (tentar resolver um problema expõe outro), que é a história da Blockbuster.
