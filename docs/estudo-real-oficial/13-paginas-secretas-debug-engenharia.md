# 13. Dissecação das 4 Páginas Secretas de Debug dos Engenheiros (`/debug/*`)

**Rotas analisadas:** `/debug/ae-captions-compare`, `/debug/auto-cta`, `/debug/watermark-preview`, `/debug/camera-3d-captions`  
**Assets internos revelados:** `https://cdn.realoficial.com.br/tiru.mp4?v=1`, `https://cdn.realoficial.com.br/diversos/faixa_vermelha_2.png?v4`, `https://cdn.realoficial.com.br/logobranco.png?v1`, `https://cdn.realoficial.com.br/tse.jpeg`

---

## 1. Como Descobrimos Essas Páginas?

Ao inspecionar o manifesto de rotas do pacote de telemetria `@sentry/nextjs` (`1yxgqzwsink0d.js`), encontramos 4 rotas sob o prefixo `/debug/*` que os engenheiros da Real Oficial utilizam internamente para calibrar animações do Remotion, testar fontes, medir *timing* de marca d'água e comparar versões ("Antes × Depois") de componentes visuais — e que permaneceram acessíveis no build de produção sem trava de permissão administrativa:

1. `/debug/ae-captions-compare` (**Comparador A/B de Legendas After Effects e Curadoria de 18 Fontes Virais**)
2. `/debug/auto-cta` (**Comparador A/B de Tarjas de Manchete / Call-To-Action Automática**)
3. `/debug/watermark-preview` (**Simulador da Função de Timing de Marca d'Água, FastPass, Mercado Livre e Aviso Eleitoral TSE**)
4. `/debug/camera-3d-captions` *(Rota legada que hoje retorna 404 após a migração do preview de `camera-presence-3d` para `/docs/caption-templates`)*

Abaixo está a dissecação completa do que cada laboratório interno revela sobre a engenharia visual da plataforma.

---

## 2. Laboratório 1: `/debug/ae-captions-compare` (Legendas After Effects — Antes × Depois)

### 2.1. O Que a Página Faz
Exibe dois players lado a lado rodando exatamente o mesmo trecho de vídeo de referência (`https://cdn.realoficial.com.br/tiru.mp4?v=1#t=0,7.2` — um corte de 7,2 segundos do humorista Tirullipa sincronizado pelo mesmo relógio de frame) com controles para alternar o fundo entre:
* `Vídeo real` (`tiru.mp4`)
* `Fundo claro` (para testar contraste e legibilidade de legendas brancas/amarelas em vídeos estourados)
* `Fundo escuro` (para testar *glow*, sombras e contornos escuros)

### 2.2. A Curadoria Oficial das 18 Fontes Virais da Plataforma
O maior achado dentro de `/debug/ae-captions-compare` é a barra de botões de teste tipográfico, onde a equipe de design documentou **quais são as 18 fontes mais eficientes para retenção em vídeos curtos** e o papel psicológico de cada uma (testadas com a frase de impacto `"PRESTA ATENÇÃO / NO FINAL, NINGUÉM"`):

| # | Fonte (`fontFamily`) | Peso / Estilo | Classificação Interna da Equipe Real Oficial | Melhor Uso no AutoClips |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **Montserrat Black** | `900` Normal | **`padrão viral (Hormozi)`** | Cortes de negócios, finanças e vendas (*Papo de Dono*) |
| **2** | **Montserrat Black Itálico** | `900` Italic | **`viral com movimento`** | Cortes dinâmicos de ritmo rápido e ganchos agressivos |
| **3** | **Komika Axis** | `400/700` | **`quadrinho, clássico de corte`** | Clássica fonte de cortes do YouTube Brasil (estilo MrBeast/Flow) |
| **4** | **Anton** | `400` Condensed | **`condensada de impacto`** | Títulos de topo (`Branco Podpah` / `Choquei`) e cartelas |
| **5** | **Archivo Black** | `900` | **`grotesca pesada`** | Legendas de autoridade / afirmações fortes |
| **6** | **Inter Tight Black** | `900` Tight | **`limpa e moderna`** | Estética SaaS / tecnologia / startups (estilo G4) |
| **7** | **Figtree Black** | `900` | **`amigável e redonda`** | Conversas leves e storytelling |
| **8** | **Rubik Black** | `900` | **`cantos suaves`** | Legendas modernas de alta legibilidade no celular |
| **9** | **Plus Jakarta Sans ExtraBold** | `800` | **`premium, estilo app`** | Cortes corporativos e B2B |
| **10** | **Bricolage Grotesque ExtraBold** | `800` | **`tendência editorial`** | Documentários e vídeos dark sofisticados (*Ruptura*) |
| **11** | **Unbounded ExtraBold** | `800` Wide | **`larga e futurista`** | Temas de IA, cripto, geopolítica e futuro |
| **12** | **Big Shoulders Black** | `900` Tall | **`condensada esportiva`** | Ganchos numéricos gigantes e estatísticas |
| **13** | **Lilita One** | `400` Display | **`divertida e gorda`** | Estilo template `Billy` (uma palavra por vez em alto impacto) |
| **14** | **Luckiest Guy** | `400` Display | **`cartoon/meme`** | Usada oficialmente no motor `tilted-3d` (*3D Inclinado*) |
| **15** | **Titan One** | `400` Display | **`arredondada chunky`** | Destaque volumétrico e sombras duras |
| **16** | **Dela Gothic One** | `400` Wide | **`pesada e marcante`** | Títulos de impacto máximo / estética japonesa/brutalista |
| **17** | **Poppins ExtraBold** | `800` | **`geométrica limpa`** | Usada no motor `three` (`chrome-depth`) |
| **18** | **Outfit ExtraBold** | `800` | **`geométrica suave`** | Legendas minimalistas e limpas |

### 2.3. Os 234 Templates After Effects Listados no Seletor de Debug
No `<select>` de `/debug/ae-captions-compare`, estão listados os templates da família `after-effects-02` (`Golden Layers`) até `after-effects-249` (`Vanishing Point`). Notamos que os IDs pulam do `ae-11` para o `ae-26` no seletor de curadoria porque os IDs `ae-12` a `ae-25` (*Deep Focus*, *Side Focus*, *Soft Fade*, *Vertical Reveal*, *Center Zoom*, etc., que encontramos no código de `2z4kupvh4fixf.js`) são transições puras de entrada que já foram consolidadas.

---

## 3. Laboratório 2: `/debug/auto-cta` (CTA Automática / Tarja de Manchete — Antes × Depois)

### 3.1. O Que a Página Revela
Apesar do nome interno `auto-cta`, a página `/debug/auto-cta` mostra que essa feature na verdade é a **Tarja Superior de Manchete Viral (Hook Banner)** que aparece nos primeiros 3 segundos do corte (`tiru.mp4?v=1#t=0,3`) para prender o espectador no feed!

* **Comparação Antes × Depois**:
  * **Esquerda (`ANTES`)**: *"faixa vermelha atual (onboarding)"* — usava uma imagem PNG estática de fundo (`https://cdn.realoficial.com.br/diversos/faixa_vermelha_2.png?v4`) com o texto por cima. O problema da imagem PNG estática era que títulos grandes estouravam ou ficavam desalinhados.
  * **Direita (`DEPOIS`)**: *"faixa animada com as mesmas cores, texto medido até 3 linhas"* — componente programático no Remotion que mede automaticamente o comprimento da frase, divide em até **3 linhas balanceadas em caixa alta** e anima a entrada da faixa vermelha com efeito elástico!
* **Os 4 Ganchos de Teste Usados pela Equipe**:
  1. `"Monark revela nova condenação e risco de prisão"` → Quebrado automaticamente em 3 linhas:
     ```text
     MONARK REVELA
     NOVA CONDENAÇÃO
     E RISCO DE PRISÃO
     ```
  2. `"Ele não esperava essa resposta"`
  3. `"O jogador que recusou 100 milhões para ficar no time do coração"`
  4. `"Casimiro reage ao gol mais bonito do ano e não acredita no que viu"`

### 3.2. Como Aplicar Isso no AutoClips (`Papo de Dono`)
No **AutoClips**, você já gera o `gancho` de cada corte e toca o efeito sonoro *whoosh* quando o gancho entra (`edit.efeito_no_gancho`). Combinar esse *whoosh* nos primeiros **3,0 segundos** com uma **faixa animada de 2 a 3 linhas no topo superior** (nas cores preto/amarelo do *Papo de Dono* ou vermelho de urgência) usando exatamente essa regra de quebra em até 3 linhas balanceadas é uma melhoria de altíssimo retorno para a retenção dos Shorts!

---

## 4. Laboratório 3: `/debug/watermark-preview` (Engenharia de Marca d'Água, FastPass, Cupom ML e Aviso TSE)

Esta página é uma mina de ouro porque expõe a **função exata de timing de produção** das marcas d'água, parcerias comerciais e avisos legais da plataforma.

```mermaid
gantt
    title Linha do Tempo de um Corte de 30s no Plano Grátis / FastPass (/debug/watermark-preview)
    dateFormat  s
    axisFormat  %Ss
    section Vídeo & Gancho
    Gancho Inicial Limpo (Sem Marca d'Água) :a1, 0, 3s
    section Marca d'Água Lateral
    Assinatura "Feito no Real Oficial" (Tamanho Integral) :a2, 3, 24s
    section Tela Final (Outro)
    Marca Final Central / CTA "crie o seu também" :a3, 24, 30s
    section Compliance TSE (Opcional)
    Tarja "ATENÇÃO: CONTEÚDO ELEITORAL" :a4, 0, 30s
```

### 4.1. Os 3 Tratamentos de Marca d'Água (`TRATAMENTO`)
O laboratório possui 3 botões de modo de marca d'água:
1. **`FastPass`**: Exibe o selo `FASTPASS` + `"Feito no Real Oficial / crie o seu também, aproveite"` (usado quando o usuário processa vídeos gratuitamente pela fila patrocinada).
2. **`Assinatura`**: Marca d'água padrão do plano gratuito (`https://cdn.realoficial.com.br/logobranco.png?v1`), com suporte a dois idiomas/marcas:
   * `PT · Real Oficial` (Brasil)
   * `EN · Viral Day` (Marca americana da mesma empresa: `Viral Day LLC`)
3. **`Cupom ML` (Mercado Livre!)**:
   * Revela um modo dedicado para **afiliados de achadinhos / cupons do Mercado Livre**! Criadores que usam a plataforma para gerar vídeos de ofertas/produtos com cupom do Mercado Livre têm um overlay nativo calibrado nessa mesma engine.

### 4.2. A Regra Matemática de Timing (`TIMING DE PRODUÇÃO`)
Para um corte de **30 segundos** (controlável por um `<input type="range">` na página):
* **0,0s até 3,0s (`Aparece em: 3.0s`)**: Os primeiros 3 segundos saem **sem a marca d'água principal** para não atrapalhar o gancho visual nem derrubar a retenção inicial no algoritmo do TikTok/Reels/Shorts.
* **3,0s até 24,0s**: A marca d'água entra aos `3.0s` e permanece em tamanho integral até `24.0s`.
* **24,0s até 30,0s (`Marca final em: 24.0s`)**: Nos últimos 6 segundos do corte (20% finais), entra o fechamento de marca (`"Feito no Real Oficial — crie o seu também, aproveite"`).

### 4.3. O Aviso Legal Eleitoral (`AVISO ELEITORAL` / `tse.jpeg`)
Quando a flag `is_electoral_content` está ativa (usada nas eleições brasileiras de 2026), o renderizador injeta o asset `https://cdn.realoficial.com.br/tse.jpeg` com o disclaimer jurídico:
> *"ATENÇÃO: CONTEÚDO ELEITORAL. O conteúdo deste vídeo é de responsabilidade do usuário que fez sua divulgação. A Real Oficial é uma ferramenta de edição de vídeos. O uso da ferramenta não representa apoio, endosso, vínculo ou preferência da Real Oficial por qualquer candidatura, partido, federação ou coligação."*
Isso protege juridicamente a empresa (`Real Oficial Ltda`) contra representações no TSE por vídeos gerados por usuários em ano eleitoral.
