# Plano: novas features (opções 5 a 14)

Pedido em 05/11/2026: implementar os grupos B (cortes melhores), C (aprender o que funciona) e
D (crescer e se proteger). O grupo A (postar pelo celular, revisar pelo celular, conectar pela tela,
Reels/Kwai) ficou de fora.

Ordem de implementação: primeiro o que destrava testes (14: edição no Linux), depois edição (5, 6, 8),
IA (7, 9), dados (10, 11, 12) e nichos (13). Tudo com testes automáticos.

**Status (05/11/2026): tudo implementado** e juntado na `main` com o trabalho do PC (branch `linux-nvidia`):
na junção, a adaptação ao Linux e o benchmark ficaram com a versão do PC, já testada na máquina real, e a
edição nova (tela dividida, palavra-chave, emoji, zoom) passou a funcionar também no render pelo ffmpeg.
Em seguida, a interface web foi reorganizada em 5 abas principais (`Revisar`, `Cortar`, `Postar`,
`Resultados` — antiga `Desempenho` — e `Ajustes`, onde entraram `Podcasts`, `Nichos e horários`,
`Sistema` e `Log`). O que falta é testar no uso real (ver o fim deste arquivo).

---

## B. Cortes melhores

### 5. Tela dividida com duas pessoas
- `edit.track_faces` passa a guardar também a altura e a posição vertical de cada rosto.
- `edit.plano_dividido(amostras)`: para cada amostra (4 por segundo), decide se há duas pessoas lado a
  lado (dois rostos grandes e separados). Trechos de menos de 1,5 s são suavizados para não piscar.
- Render: nos trechos com duas pessoas, metade de cima mostra quem está à esquerda e metade de baixo
  quem está à direita, cada metade seguindo o seu rosto. Nos outros trechos, continua o enquadramento
  atual (segue o rosto). A legenda fica na linha do meio.
- Config: `edicao.tela_dividida: true` (padrão) e `edicao.layout: dividida` para forçar.

### 6. Legendas mais chamativas
- A IA devolve `destaques`: até 8 palavras-chave do trecho, cada uma com um emoji opcional.
- Legenda: palavra-chave em outra cor (`edicao.cor_palavra_chave`), palavra falada em amarelo (como hoje)
  e o emoji aparece acima da legenda enquanto a frase está na tela (fonte de emoji do sistema;
  sem a fonte, segue sem emoji).
- Zoom: leve aproximação (até 12%) quando a palavra-chave é dita e alternância de zoom nos pulos
  da remoção de pausas, o que disfarça os cortes. `edicao.zoom: true`. Não vale na tela dividida.

### 7. Três opções de título e gancho
- A IA devolve `titulos_alternativos` e `ganchos_alternativos` (2 de cada, além do principal).
- Na revisão, as opções aparecem como botões embaixo de cada campo: um clique troca o texto
  (trocar o gancho pede para refazer o vídeo, como já acontece).

### 8. Miniatura dos vídeos longos
- Depois de editar um vídeo longo, o sistema escolhe 3 quadros (rosto grande e imagem nítida, em
  momentos diferentes) e monta 3 miniaturas 1280×720 com o gancho em letras grandes do lado oposto
  ao rosto.
- Na revisão você escolhe uma (ou "sem miniatura"). Pela API ela sobe junto com o vídeo; se o canal
  não puder usar miniatura personalizada, o vídeo sobe mesmo assim e a tela avisa.
- No modo manual, a miniatura vai junto para a pasta de exportados e aparece em "Para postar".

## C. Aprender o que funciona

### 9. A IA aprende com as suas escolhas
- Ao rejeitar, a linha do corte mostra motivos para tocar: começo fraco, termina mal, sem contexto,
  tema fraco, risco, vídeo ruim.
- O sistema guarda os textos originais da IA. Se você muda o título antes de aprovar, isso vira exemplo.
- Antes de cada análise, a IA recebe um resumo por nicho e formato: quantos cortes você aprova, os
  motivos de rejeição mais comuns, exemplos aprovados (os de mais views primeiro, quando houver dados)
  e títulos que você reescreveu. Aparece no painel em "O que a IA está aprendendo".

### 10. Painel de desempenho (aba nova "Desempenho")
- Coleta a cada 6 h, para cortes publicados nos últimos 90 dias: views, curtidas e comentários
  (YouTube Data API), retenção e inscritos ganhos (YouTube Analytics, se o login tiver a permissão)
  e views/curtidas/compartilhamentos no TikTok (escopo `video.list`). Links colados em "Já postei"
  também contam.
- Mostra: totais de 7 e 28 dias por canal, progresso até as metas de monetização (configuráveis em
  `monetizacao:`), melhores e piores cortes, média por podcast, por formato e por horário de
  postagem, e se a nota da IA acompanha as views.
- Sem contas conectadas, a aba explica o que falta. Logins antigos precisam ser refeitos para dar as
  permissões novas (o painel avisa).

### 11. Agenda inteligente
- Ao aprovar, a vaga escolhida evita dois cortes do mesmo episódio em seguida e prefere alternar
  podcasts (olha as próximas vagas livres).
- Botão "Reorganizar" na Agenda: redistribui os agendados de um canal nos mesmos horários para
  espalhar episódios e podcasts.
- Com dados do painel (10 cortes ou mais), sugere os melhores horários e aplica no `config.yaml`
  com um clique.

## D. Crescer e se proteger

### 12. Vigia de regras e derrubadas
- A cada 3 dias relê a descrição dos podcasts acompanhados. Se um passar a proibir cortes: o podcast
  fica "pausado", os cortes dele agendados voltam para revisão com aviso e aparece um alerta.
  Campanha nova vira alerta informativo.
- Junto com a coleta do painel: vídeo publicado rejeitado, removido ou bloqueado vira alerta. Se o
  motivo for direitos autorais, o podcast também é pausado.
- Alertas aparecem no topo de todas as páginas até você marcar como visto (e notificação no Mac).

### 13. Nicho novo pela tela (aba nova "Nichos")
- Lista os nichos com podcasts, cortes e contas. Criar e editar nicho (descrição, buscas, hashtags,
  formatos, contas) grava no `config.yaml` mantendo os comentários (biblioteca ruamel.yaml).
- "Sugerir com a IA": a partir da descrição, a IA propõe buscas e hashtags.
- "Procurar podcasts agora": roda a descoberta só daquele nicho, incluindo buscas por
  "cortes liberados", e os resultados aparecem em Podcasts → Sugeridos.
- Horários de postagem também editáveis pela tela.

### 14. Processar no PC com placa de vídeo (Linux + NVIDIA)
- Segue o `benchmark.md`: `faster-whisper` no Linux (CUDA quando houver, CPU senão), mesmo JSON de
  transcrição; codificador de vídeo escolhido sozinho (VideoToolbox no Mac, NVENC com NVIDIA,
  libx264 sem placa); fontes com alternativas para Linux; `instalar-agendamento` com systemd no Linux;
  `verificar` confere NVIDIA, NVENC e faster-whisper.
- `autoclips benchmark` (mesmo episódio e cortes fixos, 3 repetições, tempo por etapa, memória, GPU)
  e `autoclips benchmark-relatorio` (junta os resultados das máquinas em `benchmark/relatorio.md`).
- Revisar pelo celular ou de outro computador ficou de fora (era do grupo A).

---

## O que não dá para testar aqui

Este ambiente é Linux sem placa de vídeo e sem acesso ao YouTube, TikTok e Hugging Face:
- Coleta do painel, vigia de vídeos e envio de miniatura: testados com respostas simuladas das APIs.
- Transcrição com faster-whisper: testada com o modelo simulado.
- Edição (tela dividida, legendas, emoji, zoom, miniaturas): testada de verdade com vídeos de exemplo
  e codificador libx264.
