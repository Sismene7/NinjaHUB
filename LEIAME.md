# AutoClips

Cortes de podcast automáticos para YouTube Shorts, TikTok e vídeos longos no YouTube (inclusive
compilados de uma pessoa), rodando no seu Mac ou num PC com Linux.

```
descobrir podcasts → checar regras de cortes → achar episódios em alta → baixar áudio
→ transcrever (Whisper, local) → Claude escolhe trechos e escreve títulos
→ baixar o episódio → editar (9:16, rosto ou tela dividida, legenda, gancho) → VOCÊ REVISA → postar
→ painel de desempenho (a IA aprende com o que você aprova e com o que dá views)
```

Nada é publicado sem a sua aprovação na tela de revisão.

## 1. Primeiro uso

Não precisa de chave de API: a IA roda pelo seu login do Claude Code e conta no uso do seu
plano (`motor_ia: auto` em `config.yaml`). Se um dia preferir a API, coloque
`ANTHROPIC_API_KEY=...` no `.env`.

**Pelo chat do Claude Code (nesta pasta)**, é só pedir:
- "roda o autoclips" → busca episódios, corta e edita
- "corta este episódio: <link> no nicho negocios"
- "abre a tela de revisão"
- "como está a rodada?" e "para depois deste episódio"

**Pelo terminal:**
```bash
cd ~/Documents/AutoClips && uv run autoclips verificar
```
```bash
cd ~/Documents/AutoClips && uv run autoclips iniciar
```
A tela abre em http://localhost:8765. Vá em **Cortar** e clique em **Buscar episódios novos**.

Na primeira busca o sistema só **sugere** podcasts (Ajustes → Podcasts). Para cada um que você
quiser cortar, confirme a permissão (liberado, parceria ou campanha), guarde a prova da liberação
e clique em **Acompanhar**. Na rodada seguinte ele já busca os episódios e gera os cortes.

## 2. A tela

São 5 abas fixas e 2 que aparecem quando fazem sentido. No computador elas ficam na barra lateral; no celular, embaixo da tela.

| Aba | Para que serve |
|---|---|
| **Revisar** | Os cortes prontos, agrupados por episódio. Assista, ajuste os textos e aprove ou rejeite. Também os cortes com problema e os rejeitados |
| **Cortar** | **Episódios novos**: buscar, marcar quais cortar (com o tempo estimado), cortar um episódio pelo link e acompanhar a rodada (pausar, continuar, parar). **Compilado**: um vídeo de 18 a 28 min com as falas de uma pessoa. **Todos os episódios**: fila, carência, pausados, prontos e com erro |
| **Postar** | **Para postar**: os cortes do modo manual cujo horário chegou (baixar vídeo, copiar texto, marcar como postado) e os envios que falharam. **Agendados**: os aprovados esperando o horário. **Publicados**: o que já foi ao ar, com botão para apagar os vídeos do computador |
| **Resultados** | Views dos cortes publicados, metas de monetização, o que rende mais e o que a IA aprendeu |
| **Dark** | Só aparece se houver um canal em `dark.canais` no `config.yaml`. **Novo vídeo** (tema + pesquisa), **Roteiros** (editor cena a cena, conferência dos fatos), **Produção** (andamento) e **Revisar** (vídeo pronto, miniatura, textos) |
| **Produtos** | Só aparece com a pasta `garimpo/` no projeto: a tela do Garimpo (produtos validados) dentro do AutoClips. Desliga com `garimpo: {ativo: false}` |
| **Ajustes** | **Podcasts** (permissão, prova da liberação, pausados pela vigia, avisos), **Nichos e horários**, **Sistema** (o mesmo que o `verificar`, contas conectadas, disco) e **Log** |

Embaixo da barra lateral (no celular, no topo) fica a situação da rodada ao vivo, mesmo a que foi
começada pelo terminal ou pelo agendamento: porcentagem, episódio e etapa. Clique nela para abrir
a aba Cortar. O botão de tema ao lado troca entre automático, claro e escuro.

**Cortar.** Clique em **Buscar episódios novos**: o AutoClips procura nos podcasts acompanhados
(inclusive nas lives, onde alguns lançam o episódio completo). A lista já vem marcada com os pausados,
os pedidos por você e os melhores novos; a barra embaixo mostra quantos estão marcados e quanto tempo
leva. Ajuste e clique em **Cortar os episódios marcados**. Enquanto corta, a página mostra cada fase
(baixar, transcrever, IA, editar), o tempo que falta e a atividade recente. **Pausar** e **Continuar**
valem no próximo ponto seguro; **Parar depois deste episódio** termina o episódio atual e para; **Parar
agora** deixa o episódio como "pausado", e ele continua de onde estava na próxima vez.

Avisos importantes (um podcast mudou a regra de cortes, um vídeo foi derrubado) aparecem no topo do
**Revisar** até você clicar em **Ok, visto**; o histórico fica em Ajustes → Podcasts.

**Revisando um corte**
- À vista ficam só o gancho, o título e a legenda. Descrição, hashtags e comentário fixado ficam em
  **Descrição, hashtags e comentário fixado** (a IA já preencheu; abra só se quiser mudar).
- Os textos são salvos sozinhos enquanto você edita. A aba **Prévia** mostra exatamente o que vai
  para o YouTube, o TikTok e o comentário fixado, com botões de copiar. Os textos seguem os modelos de
  `publicacao.modelos` no `config.yaml` (crédito, canal, hashtags, livro citado no vídeo).
- A IA dá 4 notas a cada corte (gancho, se entende sozinho, valor e final); a nota grande é a média
  ponderada. **Comentário fixado**: a pergunta e até 3 opções que a pessoa responde com o número.
- Embaixo do gancho e do título aparecem **outras opções da IA**. Clique numa para usar no lugar
  (dá para editar depois).
- A aba **Transcrição** mostra o que é dito no corte e as frases de antes e depois. Use
  "começar aqui" e "terminar aqui" para mudar o trecho: o vídeo é refeito sem chamar a IA.
- Mudou o gancho? Clique em **Refazer vídeo** no aviso que aparece. Até o vídeo novo ficar pronto,
  aprovar fica bloqueado (senão iria ao ar o gancho antigo).
- Vídeos longos e compilados trazem **opções de miniatura** (aba Miniatura): a primeira é a do estilo do canal (a pessoa
  recortada e 3 linhas de texto; dá para mudar o texto, **Refazer miniatura com este texto** e
  **Espelhar pessoa**); as outras usam quadros do vídeo. O YouTube só aceita miniatura própria em canal
  verificado.
- **Rejeitar** abre os motivos (começo fraco, termina mal, sem contexto...): um clique escolhe o motivo e
  rejeita. É assim que a IA aprende o que você não quer. Rejeitar apaga o vídeo do computador (o registro
  fica, para a IA não repetir o corte).
- O botão **⋯** tem **Postar agora**, **Refazer o vídeo** e **Já postei à mão** (marca como publicado e
  libera o espaço).
- Aprovou ou rejeitou sem querer? Use **Desfazer** na linha que fica no lugar do corte.
- Avisos em amarelo mostram riscos. Conta não conectada aparece uma vez no topo e como "não
  conectado" na plataforma do cartão (o envio iria falhar).

**Atalhos de teclado** (fora dos campos de texto): `J`/`K` próximo e anterior, `Espaço` toca,
`I` início, `F` últimos 8 segundos, `1` `2` `3` velocidade, `A` aprova, `R` abre os motivos de rejeitar
(depois `1` a `6` escolhe o motivo), `O` liga o modo "um por vez", `?` mostra todos.

## 3. Deixar rodando sozinho

```bash
cd ~/Documents/AutoClips && uv run autoclips instalar-agendamento
```

O AutoClips passa a abrir sozinho quando o computador liga (no Mac, LaunchAgent; no Linux, um
serviço do `systemd --user`). Nos horários de `agenda.rodar_pipeline_as` ele procura episódios novos;
com `agenda.cortar_sozinho: false` (o padrão) você confirma na aba Cortar quais cortar, e com `true` ele
corta sozinho os melhores. Os aprovados são publicados nos horários de `agenda.horarios_postagem`. O computador precisa estar ligado (pode
estar com a tela bloqueada) nesses horários. Se ele estiver dormindo, a rodada acontece quando ele
acordar (até 6 h depois do horário marcado). No Linux, para rodar sem ninguém logado:
`sudo loginctl enable-linger $USER`.

Com a tela aberta ele também busca os números dos cortes publicados a cada 6 h e relê as regras dos
podcasts a cada 3 dias.

Só uma rodada roda por vez, mesmo que você peça pelo chat enquanto a tela está aberta. Se pedir
uma segunda, o AutoClips avisa e não começa outra.

## 4. Regras de cortes

- Cada podcast tem uma permissão: `liberado`, `parceria`, `campanha`, `proibido` ou `desconhecido`.
- O sistema lê a descrição do canal e dos episódios procurando frases como "cortes liberados",
  "não autorizamos cortes" ou "campanha de cortes". Isso é uma pista, não uma garantia.
- Só entram no pipeline podcasts acompanhados com permissão liberado, parceria ou campanha.
- Um episódio cuja descrição proíbe cortes é pulado mesmo se o canal for liberado.
- Todo corte leva o crédito do podcast e o link do episódio no topo da descrição (`publicacao.credito`).
- O sistema espera o episódio ter 48 h antes de cortar (`limites.carencia_horas`). Alguns podcasts
  dão strike em quem corta antes. Vale também para episódios pedidos pelo link: eles ficam em
  Cortar → Todos os episódios como "esperando" e entram na fila quando a carência acaba.
- A IA é proibida de escrever títulos que acusem, diagnostiquem, prometam ganho garantido ou
  pareçam o canal oficial.
- Guarde a liberação por escrito (e-mail ou DM) de cada podcast e cole o link em Ajustes → Podcasts.
- Podcasts escritos no `config.yaml` são reaplicados só quando a permissão escrita lá muda. O que
  você muda na tela (ignorar, mudar a permissão) continua valendo até lá.

**Vigia.** A cada 3 dias (ou com `autoclips vigiar`, ou o botão **Reler as regras agora** em Ajustes →
Podcasts) o AutoClips relê a
descrição dos podcasts acompanhados. Se a regra passou a proibir cortes, ou se um corte foi
derrubado por direitos autorais, o podcast vai para **pausado**: sai das rodadas, os cortes dele que
estavam agendados voltam para Revisar e aparece um aviso no topo do Revisar. Ele só volta com você:
confira a regra nova e clique em **Voltar a acompanhar** (Ajustes → Podcasts → Pausados).

## 5. Conectar o YouTube (postagem automática)

1. Entre em https://console.cloud.google.com, crie um projeto e ative a **YouTube Data API v3** e a
   **YouTube Analytics API** (a segunda é para o painel mostrar quanto do vídeo as pessoas assistem).
2. Em "Tela de consentimento OAuth", escolha *Externo* e adicione seu e-mail como usuário de teste.
3. Em "Credenciais", crie um **ID do cliente OAuth** do tipo **App para computador**.
   Baixe o JSON e salve como `secrets/youtube_client_secret.json`.
4. Para cada nicho, conecte o canal certo:
   ```bash
   cd ~/Documents/AutoClips && uv run autoclips login-youtube negocios
   ```

Já tinha conectado antes de 05/11? Rode o `login-youtube` de novo uma vez para liberar a leitura de
retenção (o resto funciona sem isso).

**Importante:** projetos novos da API do YouTube sobem vídeos como **privados** até passarem pela
auditoria do Google (formulário gratuito "YouTube API Services Audit"). Até lá, use
`publicacao.youtube.modo: manual` ou torne os vídeos públicos no YouTube Studio.

## 6. TikTok

O padrão é `modo: manual`: quando chega o horário, o corte aprovado vai para
`data/exportar/tiktok/<conta>/` junto com um `.txt` com a legenda pronta, aparece em
**Postar → Para postar** e o computador mostra uma notificação. Lá estão os 4 passos: baixar o vídeo,
copiar o texto, postar pelo app ou pelo site e clicar em **Já postei** (cole o link do vídeo: é com ele
que o painel acompanha as views). Dá para fazer tudo pelo celular, abrindo a tela por ele.

Para postar pela API, crie um app em https://developers.tiktok.com com Login Kit e Content Posting
API, preencha `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET` e `TIKTOK_REDIRECT_URI` no `.env` e rode
`uv run autoclips login-tiktok negocios`. Modos:
- `rascunho`: o vídeo chega na caixa de entrada do app e você publica no celular.
- `direto`: publica direto. Sem a auditoria do TikTok, os posts ficam visíveis só para você.

Para o painel ler views e seguidores do TikTok, ative `publicacao.tiktok.coletar_metricas: true`
(o app precisa dos escopos `video.list` e `user.info.stats`) e rode o `login-tiktok` de novo.

## 7. Formatos: curto, longo e compilado

Cada nicho escolhe os formatos em `formatos: [curto, longo]` (no `config.yaml` ou em Ajustes → Nichos e
horários). O compilado é feito em Cortar → Compilado.

| | Curto | Longo | Compilado |
|---|---|---|---|
| Imagem | vertical 1080×1920, segue o rosto | horizontal 1920×1080, quadro original | horizontal, capítulos com cartela |
| Duração | 30–90 s | 8–12 min (depois de tirar as pausas: o YouTube põe anúncio no meio a partir de 8:00) | 18–28 min, no máximo 10 min por episódio |
| Onde posta | YouTube Shorts + TikTok | YouTube (vídeo normal) | YouTube |
| Por episódio | até 8 | até 2 | uma pessoa, de 2 a 4 episódios |
| Horários | `horarios_postagem.curto` | `horarios_postagem.longo` | `horarios_postagem.longo` |
| Miniatura | a do YouTube | opções para escolher | opções para escolher |

O vídeo longo pode ser um bloco contínuo (uma história ou um debate inteiro) ou um compilado de
"melhores momentos" com 3 a 8 trechos do episódio. No compilado, cada trecho vira um capítulo
na descrição do YouTube. Para desligar compilados, use `permitir_compilado: false`.

Tudo é ajustável em `formatos:` (duração, quantidade, plataformas). A transcrição fica em cache
entre a análise do formato curto e a do longo, então o segundo formato custa bem menos.

## 8. Edição

Tudo em `edicao:` no `config.yaml`:

- **Rosto e tela dividida:** o corte vertical segue o rosto de quem fala. Quando duas pessoas estão
  em quadro (a câmera aberta do podcast), mostra as duas, uma em cima e outra embaixo
  (`tela_dividida`). A escolha é feita a cada mudança de câmera, sem ficar piscando.
- **Legenda:** a palavra falada fica amarela (`cor_destaque`) e as palavras-chave que a IA marcou
  ficam verdes (`cor_palavra_chave`), com um emoji acima (`emoji`).
- **Zoom:** um zoom leve nas palavras-chave e nos pontos onde uma pausa foi cortada (`zoom`).
- **Pausas:** silêncios e hesitações são cortados na mesma passada da edição (`remover_pausas`;
  `pausa_maxima_s` geral e por formato: 0,35 s no curto, 0,6 s no longo e no compilado). Isso dá ritmo
  e conta como edição própria, que o YouTube exige para monetizar canais de cortes.
- **Voz:** grave de fundo cortado e volume nivelado (`limpar_voz`), o que iguala podcasts diferentes.
- **Marca do canal:** logo no vídeo inteiro (`logo`) e vinheta no fim (`vinheta`; nos Shorts dá para
  trocar por um selo "Siga @canal" nos últimos segundos, que mantém o loop).
- **Longos e compilados (16:9):** legenda de documentário, com a frase inteira e menor, sem piscar palavra
  por palavra (`legenda_horizontal`); tarja com o nome de quem fala e o podcast por 4 s (`tarja`); no longo
  feito de várias partes, cartela "PARTE 02" com uma frase-ponte da IA antes de cada parte a partir da 2ª
  (`formatos.longo.cartela_s`).
- **Curtos:** a palavra dita fica 12% maior (`palavra_ativa_escala`), um "whoosh" quando o gancho entra
  (`efeito_gancho`, volume de 0 a 1) e até 2 cartões amarelos com um número forte que o convidado disse
  (`cartoes`; a IA sugere e o Python só aceita se o número foi mesmo dito ali).
- **Miniaturas:** para os longos e compilados, a do estilo do canal (pessoa recortada e 3 linhas de texto
  da IA) e opções com quadros do vídeo (`miniaturas`).
- **Dois jeitos de montar o vídeo** (`render`): no Mac, quadro a quadro em Python; no PC, tudo dentro do
  ffmpeg, com o mesmo visual e bem mais rápido. A tela dividida usa sempre o jeito em Python, e se o
  ffmpeg falhar num corte ele é refeito em Python sozinho.
- **Codificador:** escolhido sozinho (`codificador: auto`): acelerador do Mac, placa NVIDIA no PC ou
  o processador. Mesma qualidade nos três. `renders_simultaneos` diz quantos cortes editar ao mesmo tempo.

## 9. Agendamento e publicação

- Ao aprovar, o corte vai para a próxima vaga livre do canal, evitando ficar colado em outro corte
  do mesmo episódio (e, se der, do mesmo podcast). O botão **Espalhar episódios** em Postar → Agendados redistribui os
  agendados de um canal nos mesmos horários para espalhar episódios e podcasts (aparece com 3 ou mais
  agendados).
- Com o YouTube pela API e `agendar_no_youtube: true`, o vídeo sobe logo depois de aprovar e o próprio
  YouTube publica no horário (o computador não precisa estar ligado nessa hora). O TikTok espera o horário.
- Um corte nunca é enviado duas vezes: só uma publicação roda por vez e o corte é marcado como
  "publicando" antes do envio.
- Se o envio falhar, o AutoClips tenta de novo depois de 5 min e de 30 min. Depois de 3 tentativas
  (ou na hora, se a conta não estiver conectada), o corte aparece em **Postar → Para postar** (Falhou ao enviar) com o
  motivo e o botão **Tentar de novo**.
- Se o programa fechar no meio de um envio, o corte vai para "com falha" com um aviso para conferir
  no YouTube/TikTok se o vídeo subiu antes de tentar de novo.
- Os vídeos dos cortes já publicados podem ser apagados do computador em Postar → Publicados (um a um ou todos):
  eles continuam no YouTube e no TikTok.
- Para testar a conexão com o YouTube sem mexer em nada: `uv run autoclips teste-youtube <corte>` (sobe
  como não listado; apague depois no YouTube Studio).

## 10. Resultados e a IA que aprende

A aba **Resultados** lê as views, curtidas e retenção dos cortes publicados (YouTube pela API; TikTok
pela API se `coletar_metricas` estiver ligado). Mostra, por nicho:

- views em 7 e 28 dias e quanto falta para as metas de monetização (`monetizacao:` no `config.yaml`;
  são estimativas, confira as regras atuais de cada plataforma);
- views por podcast, por horário de postagem e por nota da IA (a nota está acertando?);
- os melhores e os piores cortes.

Com dados suficientes, ela **sugere horários de postagem** que rendem mais. O botão **Usar estes
horários** grava no `config.yaml`.

A IA também aprende com você: antes de cada análise ela recebe um resumo das suas decisões naquele
canal e formato (quanto você aprova, os motivos das rejeições e os títulos que mais deram views).
O resumo aparece no fim da aba Resultados. Começa a valer depois de 6 cortes decididos.

Os números são buscados a cada 6 h com a tela aberta, ou agora com `autoclips coletar`.

## 11. Nichos

Cada nicho é um canal: uma conta no YouTube e outra no TikTok, alimentadas por podcasts do mesmo tema.
Em **Ajustes → Nichos e horários** dá para:

- criar um nicho novo: escreva o tema e clique em **Sugerir buscas e hashtags com a IA**; depois
  **Procurar podcasts** traz sugestões para Ajustes → Podcasts;
- editar buscas, hashtags, formatos e contas de um nicho;
- mudar os horários das rodadas e das postagens.

Tudo é gravado no `config.yaml` (os comentários ficam) com uma cópia de segurança em
`data/config-backups/`.

## 12. PC com Linux e placa NVIDIA

O mesmo código roda no Linux. A transcrição usa o faster-whisper (na placa NVIDIA quando houver) e a
edição usa o codificador da placa (NVENC).

1. Driver NVIDIA recente (570 ou mais novo para a série RTX 50). Confira com `nvidia-smi`.
2. Pacotes: `sudo apt install ffmpeg git fonts-dejavu fonts-noto-color-emoji`.
3. Instale o `uv` e o Claude Code (faça login), clone o projeto, copie o `.env` e a pasta `models/`
   do Mac (o modelo de rosto não está no GitHub).
4. Instale (no Linux, já vêm as bibliotecas da placa para o Whisper):
   ```bash
   uv sync
   ```
5. `uv run autoclips verificar` mostra a placa, a transcrição na placa e o codificador NVENC.

No PC (Ryzen 5 5500X3D + RTX 5060) um episódio de 77 min leva cerca de 7 min de máquina: 2 min de
transcrição e 5 min de edição dos 7 cortes (`benchmark/relatorio.md`).

**Benchmark Mac × PC** (ver `benchmark.md`): com o mesmo commit nas duas máquinas, rode em cada uma
```bash
uv run autoclips benchmark --repeticoes 3
```
Ele baixa o episódio de teste, transcreve e edita os mesmos 7 cortes 3 vezes, mede cada etapa e
salva em `benchmark/resultados/` (os do PC já estão lá; falta o do Mac). Envie esse arquivo para o GitHub, puxe na outra máquina e gere a
comparação:
```bash
uv run autoclips benchmark-relatorio
```
O relatório fica em `benchmark/relatorio.md`. Feche outros programas pesados antes; no Mac, deixe
na tomada.

## 13. Comandos

| Comando | O que faz |
|---|---|
| `autoclips iniciar` | Tela de revisão + agendador |
| `autoclips rodar` | Uma rodada agora, sem abrir a tela: procura episódios e corta os melhores |
| `autoclips descobrir` | Só procura podcasts e episódios |
| `autoclips processar URL --nicho negocios` | Põe um episódio específico na frente da fila e corta (respeita a carência) |
| `autoclips status` | Como está a rodada, a previsão, a fila, o que falta revisar e os avisos |
| `autoclips parar` | A rodada em andamento para depois do episódio atual |
| `autoclips pausar` / `continuar` | Pausa a rodada no próximo ponto seguro / continua |
| `autoclips publicar` | Publica os aprovados cujo horário chegou |
| `autoclips coletar` | Busca agora os números dos cortes publicados |
| `autoclips vigiar` | Relê agora a regra de cortes dos podcasts acompanhados |
| `autoclips limpar` | Apaga vídeos que não serão mais usados |
| `autoclips verificar` | Confere instalação e contas |
| `autoclips login-youtube NICHO` / `login-tiktok NICHO` | Conecta a conta de um nicho |
| `autoclips teste-youtube CORTE` | Sobe um corte como não listado, só para testar a conexão |
| `autoclips instalar-agendamento` / `remover-agendamento` | Liga o AutoClips sozinho quando o computador inicia / desliga |
| `autoclips benchmark` / `benchmark-relatorio` | Mede esta máquina / compara as máquinas |
| `autoclips dark "tema" --minutos 5` | Vídeo de canal dark pelo terminal (roteiro, voz local, cenas, trilha). `--roteiro pasta/roteiro.json` refaz a partir de um roteiro; `--fontes arquivo.txt` passa a pesquisa. O normal é pela aba **Dark** |

(Na pasta do projeto, use `uv run autoclips ...`.)

## 14. Onde fica cada coisa

- `config.yaml`: nichos, formatos, buscas, podcasts, horários, limites, estilo da edição, metas, limpeza.
- `data/cortes/`: vídeos prontos (e miniaturas). `data/exportar/`: pacotes para subir manualmente.
- `data/episodios/<id>/`: transcrição e resposta da IA de cada episódio (o áudio e o vídeo completo
  são apagados no fim).
- `data/config-backups/`: cópias do `config.yaml` antes de cada mudança feita pela tela.
- `data/autoclips.log`: tudo o que o sistema fez (também em Ajustes → Log).
- `benchmark/`: resultados do benchmark de cada máquina e o relatório.
- `marca/`: identidade visual do canal (logo, banner, modelo de miniatura) e o script que gera as imagens.
  `marca/ruptura/`: a do canal dark Ruptura (regras do canal em `biblia-ruptura.md`).
- `data/dark/`: os vídeos do canal dark (roteiro, voz e vídeo por cena, imagens). `data/sons/`: trilhas e
  efeitos com licença livre (lista em `data/sons/LICENCAS.md`). `data/modelos/`: voz local (Chatterbox) e a
  voz de referência.
- `docs/` e os estudos na raiz (`estudo-*.md`, `tecnicas-edicao.md`): pesquisas e decisões do projeto.
- `secrets/`: logins do YouTube e TikTok. Não compartilhe esta pasta.
- Limpeza diária: vídeos de cortes rejeitados somem depois de 7 dias e de publicados depois de 30
  (`limpeza:` no `config.yaml`). Nada que ainda falte você postar é apagado.

Para quem mexe no código: `uv run pytest` roda os testes (sem internet, sem Mac e sem placa).

## Custos

- Transcrição e edição rodam no seu computador, de graça.
- Pelo Claude Code: sem custo extra, conta no limite de uso do seu plano. Um episódio de 2 h
  tem cerca de 40 mil tokens de transcrição por formato analisado.
- Pela API (opcional): por volta de US$ 0,30 a 0,50 por episódio.
