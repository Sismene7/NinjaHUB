# 14. Dissecação do Teste Real de Corte (`PrimoCast 541`), Arquitetura do Editor (`/editor/[id]`) e Comparativo com o AutoClips

**Vídeo Real Testado:** `https://www.youtube.com/watch?v=h7M61gcooHI` (*POR QUE TANTAS EMPRESAS ESTÃO FECHANDO? (E COMO SALVAR A SUA) | PrimoCast 541*)  
**Endpoints e Pacotes Inspecionados:** `POST /api/v1/videoMetadata`, `POST /api/v1/createShorts`, `/v1/editor/clipboard-assets`, `35vt7ipidfc-9.js`, `0dslknccdr5ya.js`, `13kf0am517k7r.js`, `2jm9mqvtnkb6w.js`

---

## 1. Teste Prático na Plataforma com Episódio do Seu Banco (`PrimoCast 541`)

Para comparar diretamente a inteligência do **Real Oficial** com o seu **AutoClips**, pegamos um episódio real do nicho `negocios` que já foi processado e cortado pelo AutoClips no seu banco SQLite (`data/autoclips.db`, gerando 8 cortes):
* **ID do Episódio:** `h7M61gcooHI`
* **Título:** *POR QUE TANTAS EMPRESAS ESTÃO FECHANDO? (E COMO SALVAR A SUA) | PrimoCast 541*
* **Duração:** `6.630 segundos` (`01:50:30` — 110,5 minutos)

### 1.1. O Retorno Real de `POST /api/v1/videoMetadata`
Ao submeter a URL do PrimoCast 541 para `POST https://api.realoficial.com.br/api/v1/videoMetadata` autenticado na conta `Papo de Dono`, o backend retornou em menos de 800ms o seguinte JSON completo:

```json
{
  "message": "Dados do vídeo obtidos com sucesso.",
  "data": {
    "url": "https://www.youtube.com/watch?v=h7M61gcooHI",
    "platform": "youtube",
    "video_id": "h7M61gcooHI",
    "published_at": "2026-10-23T04:57:30.000000Z",
    "title": "POR QUE TANTAS EMPRESAS ESTÃO FECHANDO? (E COMO SALVAR A SUA) | PrimoCast 541",
    "description": "FALE COM O TIME DO MARCOS PELOZATO: https://r.oprimorico.com.br/5a74c3b641\n\nPOR QUE TANTAS EMPRESAS ESTÃO FECHANDO? E COMO SALVAR A SUA | PrimoCast 541...\n0:00 O cenário atual das empresas no Brasil\n2:01 Desmistificando a recuperação judicial\n5:09 O que acontece quando uma empresa pede socorro?\n7:53 O perigo de perder o timing do negócio\n13:01 O peso do psicológico na gestão empresarial\n15:52 A cultura de parecer em vez de ser\n19:12 Vender a empresa: fracasso ou estratégia?\n24:35 O impacto da nova reforma tributária\n29:06 Os problemas mais comuns que levam à crise",
    "thumbnail_url": "https://i.ytimg.com/vi/h7M61gcooHI/maxresdefault.jpg",
    "channel_title": "PrimoCast",
    "channel_id": "UCfMA8s_QXPPcuOTjTDFb4vA",
    "views": "25520",
    "comments": "8",
    "likes": "390",
    "duration": "01:50:30",
    "tags": [
      "primocast", "grupo primo", "marcos pelosato", "empreendedorismo",
      "gestão de empresas", "gestão financeira", "recuperação judicial",
      "reestruturação de empresas", "empresas endividadas", "empresas fechando",
      "crise nas empresas", "como salvar minha empresa", "como sair das dívidas",
      "como não quebrar", "fluxo de caixa", "faturamento e lucro"
    ]
  }
}
```

### 1.2. Como o Backend Obtém Esses Dados Sem Bloqueio do YouTube?
* Repare nos campos `views`, `comments`, `likes`, `tags`, `channel_id` e `published_at`: para links do YouTube, o endpoint `/api/v1/videoMetadata` **não usa `yt-dlp` raspando a página HTML** (que é lento e sofre rate-limit em IPs da AWS); ele consulta diretamente a **YouTube Data API v3 (`videos.list?part=snippet,contentDetails,statistics`)**, que responde em ~150ms com os capítulos da descrição, tags exatas e estatísticas!
* Além disso, a presença dos capítulos na `description` (`0:00`, `2:01`, `5:09`, `7:53`, `13:01`...) serve como insumo semântico para o LLM segmentar os tópicos do episódio.

### 1.3. Regras do Teste Grátis (`TTFC`) vs. Saldo Zero na Conta `Papo de Dono`
Quando testamos o envio do vídeo na conta `Papo de Dono` (que tem `balance: 0` e `is_free_tier: true`):
* O cálculo no componente `oy` (`0dslknccdr5ya.js`) verifica:
  * `duration`: `01:50:30` = **111 minutos** = **111 créditos necessários** se enviado inteiro.
  * No modo `TTFC` (*Time-To-First-Clip* do teste grátis), a plataforma permite ao usuário sem créditos testar uma janela curta para gerar os **3 clipes gratuitos com marca d'água**, ou exige selecionar um intervalo (`timeRange`) compatível / adquirir créditos quando o evento `FastPass` está encerrado (`/api/v1/fastpass/me` retornou `"eligible": false, "reason": "event_ended"`).

---

## 2. Dissecação Completa do Editor de Vídeo Web (`/editor/[id]` e `/mobile/editor/[id]`)

Através da engenharia reversa dos pacotes do editor (`35vt7ipidfc-9.js`, `2jm9mqvtnkb6w.js`, `13kf0am517k7r.js`, `1vvk4alluvvkn.js`) e das ferramentas de edição via API/MCP (`ro_get_auto_edit`, `ro_edit_clip`, `ro_cut_clip`, `/v1/editor/clipboard-assets`), mapeamos toda a arquitetura interna do editor de cortes da Real Oficial:

```mermaid
flowchart TB
    subgraph BrowserEditor["Editor Web no Navegador (/editor/[id])"]
        Timeline["Timeline Multi-Track & Transcrição Editável Palavra por Palavra"]
        CropUI["Seletor de Layout por Cena (Single, Split, React, Gaming, Branco Podpah, Choquei)"]
        CaptionUI["Seletor Real Pulse (320 estilos + Fontes + Cores + Posição Y)"]
        AssetsUI["Overlays, Stickers, Auto-CTA, B-Roll e Clipboard Assets (/v1/editor/clipboard-assets)"]
        RemotionCanvas["Canvas Interativo @remotion/player + WebCodecs + Three.js (60 fps)"]
    end

    subgraph CloudRender["Renderização Final em Nuvem (/v1/renders)"]
        JSONProps["Serialização de inputProps (remotion_inputProps)"]
        Workers["Cluster Remotion SSR (Headless Chromium + FFmpeg)"]
        CDN["MP4 Final Exportado (cdn.realoficial.com.br)"]
    end

    Timeline --> RemotionCanvas
    CropUI --> RemotionCanvas
    CaptionUI --> RemotionCanvas
    AssetsUI --> RemotionCanvas
    RemotionCanvas -->|"Clique em Exportar / Renderizar"| JSONProps --> Workers --> CDN
```

### 2.1. Como o Editor Funciona Internamente (Sem Renderizar Vídeo a Cada Clique)
1. **Arquitetura Baseada em `@remotion/player` (`35vt7ipidfc-9.js`)**:
   * No pacote `35vt7ipidfc-9.js`, encontramos todas as primitivas internas do **Remotion v4**:
     * `remotion_isPlayer`, `remotion_isStudio`, `remotion_inputProps`, `remotion_setFrame`, `remotion_initialFrame`, `_remotionInternalIsPremounting`, `_remotionInternalStack`, `_remotionInternalEffects`, `remotion_delayRenderHandles`.
   * Isso significa que **o corte dentro do editor não é um vídeo MP4 pré-renderizado**: é uma **composição React/Remotion viva** rodando a 30/60 quadros por segundo dentro do navegador!
2. **As 6 Camadas da Composição Remotion no Editor**:
   * **Camada 0 (Fundo / Moldura)**: Cor sólida, vídeo original com `backgroundBlur` ou template do Brand Kit.
   * **Camada 1 (Slots de Vídeo Reenquadrados)**: Recortes `<Video>` do vídeo original posicionados segundo a geometria ativa (`Single`, `Split`, `React`, `Gaming + Brainrot 30s`, `Branco Podpah` ou `Choquei`), com curvas de *zoom* interpoladas por frame.
   * **Camada 2 (Máscara de Primeiro Plano para Legendas 3D)**: Quando o estilo `camera-presence-3d` está ativo (`subjectMode: "behind"`), a legenda é desenhada **abaixo** da camada recortada do sujeito e **acima** do fundo!
   * **Camada 3 (Motor de Legendas Real Pulse)**: Renderiza em SVG/HTML/Three.js as palavras sincronizadas aos timestamps da transcrição, aplicando `paint-order: stroke fill` (`getCaptionStrokeTarget` em `2jm9mqvtnkb6w.js`) para que o contorno nunca invada o preenchimento da letra.
   * **Camada 4 (Auto-CTA, Stickers e Clipboard Assets)**: Permite colar imagens/memes da área de transferência direto no canvas (`/v1/editor/clipboard-assets`) e posicionar a tarja animada de CTA.
   * **Camada 5 (Marca d'Água Condicional)**: Se `should_show_watermark === true`, renderiza o componente de marca d'água obedecendo à função de timing (`3.0s` a `24.0s` + tela final).
3. **Corte Manual Livre de 1s a 3 min (`ro_cut_clip`)**:
   * Além dos cortes sugeridos pela IA, o usuário pode selecionar qualquer trecho da transcrição do vídeo completo (entre **1 segundo e 3 minutos**) e criar um corte manual **sem gastar nenhum crédito adicional**!
4. **Plano de Edição Automática com IA (`ro_get_auto_edit` / `ro_edit_clip`)**:
   * O editor possui um "piloto automático de edição" que gera um plano JSON de cortes de câmera, zooms, B-rolls e efeitos sonoros para o clipe, podendo ser aplicado ou revertido para o corte limpo original a qualquer momento.

---

## 3. Comparativo Técnico Profundo: Pipeline de Cortes Real Oficial vs. AutoClips

Analisando lado a lado o que acontece quando o mesmo episódio (*PrimoCast 541*) passa pelo **Real Oficial** vs. pelo seu **AutoClips**:

| Etapa do Pipeline | Como o Real Oficial Faz | Como o Seu AutoClips Faz (`src/autoclips/`) | Quem Leva Vantagem e Por Quê? |
| :--- | :--- | :--- | :--- |
| **1. Descoberta e Triagem do Episódio** | Manual (o usuário precisa ir ao YouTube, escolher o vídeo e colar o link) | **Automática (`discover.py`)**: Varre `/videos` e `/streams` dos canais liberados, calcula nota pela curva de views por idade (7 dias) + bônus de comentários/view e respeita **carência de 48h**. | **AutoClips vence de lavada**: Você não perde tempo procurando vídeos nem corre risco de tomar strike por cortar episódio antes de 48h. |
| **2. Custo de Processamento (1h50m)** | **111 créditos** (~R$ 3,70 a R$ 4,44 por episódio) + expira em 30 dias. | **R$ 0,00** (roda local na RTX 5060 em ~6–7 min via `faster-whisper` + `NVENC`). | **AutoClips vence**: Custo zero e armazenamento permanente. |
| **3. Critério de Seleção da IA** | Nota única de "viralidade" + motivo da seleção (`ro_get_clip`). Não aprende com as suas rejeições anteriores. | **4 Notas Ponderadas (`analyze.py`)**: Avalia `gancho`, `autonomia`, `valor` e `fechamento` (descarta se gancho/autonomia `< 6`), injeta o histórico de decisões do canal (`aprendizado.resumo`) e pula muletas de abertura (`_snap`). | **AutoClips vence em curadoria editorial**: Seus cortes têm início limpo sem muletas ("então", "cara") e aprendem o gosto do canal *Papo de Dono*. |
| **4. Formatos Gerados por Episódio** | Apenas **Shorts Verticais (`9:16`)** de até 3 minutos. | **Shorts (`9:16`) + Vídeos Longos (`16:9`) multi-partes** (com cartela `PARTE 02` e frase-ponte da IA) + **Compilados temáticos por pessoa (`compilado.py`)**. | **AutoClips vence em monetização de canal próprio**: Vídeos longos 16:9 e compilados geram AdSense alto e autoridade de canal que Shorts sozinhos não geram. |
| **5. Variedade de Títulos e Ganchos** | 1 título por corte + sugestão de legenda/hashtags sob demanda (`ro_suggest_caption`). | **3 títulos alternativos (1 por ângulo) + 2 ganchos alternativos** prontos para trocar com 1 clique na tela de revisão + pergunta e opções de comentário fixado (`cortes.comentario`). | **AutoClips vence em engenharia de CTR e engajamento nos comentários**. |
| **6. Efeitos Visuais na Legenda e Editor Interativo** | **320 estilos no `@remotion/player`** (After Effects, 3D atrás do rosto, 3D inclinado, Chrome Depth) + editor visual drag-and-drop no navegador. | Legenda com palavra ativa 12% maior, palavra-chave verde com emoji, cartões amarelos de números auditados (`cartoes.conferir`) e tarja de quem fala (`edit.imagem_tarja`). | **Real Oficial vence em variedade estética de legendas e edição interativa no browser** (e podemos trazer os melhores estilos 3D/After Effects para o `edit.py` do AutoClips!). |

---

## 4. Melhorias Diretas que Podemos Portar para a Tela de Revisão do AutoClips (`localhost:8765`)

1. **Regra `paint-order: stroke fill` nas Legendas (`2jm9mqvtnkb6w.js`)**:
   * No Real Oficial, eles garantem que o contorno escuro (`stroke`) seja sempre desenhado **atrás** do preenchimento da fonte (`fill`), nunca "comendo" a espessura interna das letras. No Pillow (`ImageDraw.text`), usar `stroke_width` nativo já faz isso, mas adicionar uma **segunda camada de sombra sólida deslocada (`offset shadow`)** igual aos templates `Bobby`, `Sara`, `Beast` e `Tilted 3D` deixa a leitura muito mais destacada sobre fundos claros.
2. **Corte Manual Rápido pela Transcrição (Estilo `ro_cut_clip`)**:
   * Na tela do AutoClips (`http://localhost:8765`), como o episódio já está transcrito e salvo no banco, adicionar um botão **"Criar corte manual por trecho"** (onde você escolhe o minuto inicial/final ou seleciona os parágrafos da transcrição) permite extrair um corte extra sem precisar rodar a IA novamente!
