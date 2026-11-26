"""Roteiro do vídeo dark pela IA (o mesmo Claude Code/API que o AutoClips já usa).

A IA devolve capítulos → cenas. Cada cena tem a fala (o que a voz lê) e um modelo de cena com os dados
que vão na tela. Ideias de `estudo-video-fable-edicao.md`: contrato da premissa, uma pergunta só,
corpo em cadeia (porque/então/só que), cada número com escala e origem, fim que responde em vez de repetir.
"""
from ..analyze import _chamar
from .cenas import TIPOS

SYSTEM = """Você é roteirista de um canal brasileiro sem rosto (canal dark) de documentários curtos \
narrados por voz. Escreve em português do Brasil falado, frases curtas e concretas, para ser lido por \
uma voz sintética. Seu trabalho é transformar um tema numa explicação que prende e que a pessoa \
entende do começo ao fim — não uma coleção de frases de efeito."""

PEDIDO = """Tema: {tema}

Duração alvo: {minutos} minutos de narração (~{palavras} palavras no total).
{fontes}
Antes de escrever, defina o CONTRATO numa linha: qual é a única pergunta que o espectador saberá \
responder no fim, e qual é a resposta.

ESTRUTURA
- Capítulo 1 = gancho + introdução. A 1ª cena começa no meio do conflito ou no resultado mais \
surpreendente (nada de "olá", "neste vídeo", "você já se perguntou"). Até a 3ª cena, diga o que o vídeo \
vai responder. Entregar um pedaço da resposta cedo é bom: a pessoa passa a querer entender o COMO.
- Capítulos do meio: cada um responde uma pergunta menor que leva à próxima. A ligação entre cenas \
precisa ser "porque", "então", "só que" ou um contraste — nunca "e tem mais isso".
- No fim de cada capítulo (menos o último), uma frase-ponte curta que abre a próxima pergunta.
- Último capítulo: responde a pergunta do contrato, diz o limite ou a lição, e termina com UMA \
pergunta para o público comentar. Sem despedida, sem "se inscreva".
- {capitulos} capítulos.

CENAS (cada cena = 1 a 3 frases da narração, de 4 a 15 segundos)
- `fala`: o texto lido pela voz. Escreva números e siglas como se fala: "quatro bilhões de reais", \
"dois mil e dezenove", "CEO" vira "cê-i-ô" só se for sigla lida letra a letra. Sem emojis, sem parênteses.
- `tipo`: o modelo de tela que melhor EXPLICA aquela fala:
  abertura (só a 1ª cena: título grande), numero (um número com legenda), frase (frase de impacto \
escrita na tela), lista (2 a 5 itens), linha_tempo (3 a 5 datas), grafico (2 a 6 barras da MESMA grandeza \
e unidade — nunca misture preço, faturamento e venda), comparacao (dois lados A × B), citacao (frase dita por alguém, com autor), \
foto (foto real em tela cheia, com título e legenda curtos), manchete (uma notícia da época: `titulo` = a \
manchete, `legenda` = veículo e data, `destaque` = as palavras com marca-texto).
  Use `foto` em cerca de 1 de cada 3 cenas — o vídeo precisa de imagem real, não só gráfico — e sempre na \
abertura (a abertura também mostra uma foto de fundo).
  Varie: no máximo 2 cenas seguidas do mesmo tipo. Use `frase` só quando nenhum outro explica melhor.
- Campos da tela (texto CURTO, a tela não repete a narração inteira):
  `titulo` (até 8 palavras), `destaque` (1 ou 2 palavras do título/frase que ganham marca-texto), \
`valor` (no tipo numero: compacto, ex. "R$ 4,2 bi", "73%"), `legenda` (até 8 palavras), \
`tom` ("queda" para perda/perigo, "" no resto), `itens` (lista), `pontos` (rotulo + valor, para \
linha_tempo, grafico e comparacao; rotulo até 3 palavras; no grafico, valor com a unidade, ex. "320 mi"). Campos que não se aplicam: "" ou [].
- `busca_imagem`: nas cenas `abertura`, `foto` e `manchete`, termos em INGLÊS para achar uma foto real no \
Wikimedia Commons, específicos e visuais (ex.: "Kodak Tower Rochester", "Blockbuster video store interior", \
"Concorde Air France takeoff"); prédio, loja, produto, fábrica, lugar ou pessoa pública. Nunca logotipo isolado. \
Nas outras cenas, "".
- `checar`: se a cena afirma um fato, número ou data que precisa ser conferido, escreva aqui o que \
conferir; senão "".

REGRAS
- Fatos: use só o que você tem segurança; quando for estimativa, diga na fala ("cerca de", "segundo a \
empresa"). Nunca invente citações: `citacao` só para frases públicas conhecidas, senão use `frase`.
- Não acuse pessoas de crime sem condenação; diga "foi acusado", "a investigação apontou".
- Nada de conselho financeiro, médico ou jurídico.
- Embalagem: `miniatura_texto` (até 4 palavras, mostra a consequência), `miniatura_destaque` (a palavra \
em cor), `titulo_video` (até 70 caracteres, complementa a miniatura sem repetir as palavras dela), \
`titulos_alt` (3 títulos com ângulos diferentes: consequência, escala/contraste, pergunta), \
`descricao` (2 frases dizendo o que a pessoa vai entender)."""

_PONTO = {"type": "object", "properties": {"rotulo": {"type": "string"}, "valor": {"type": "string"}},
          "required": ["rotulo", "valor"], "additionalProperties": False}
_CENA = {
    "type": "object",
    "properties": {
        "fala": {"type": "string"},
        "tipo": {"type": "string", "enum": TIPOS},
        "titulo": {"type": "string"}, "destaque": {"type": "string"}, "valor": {"type": "string"},
        "legenda": {"type": "string"}, "tom": {"type": "string", "enum": ["", "queda"]},
        "itens": {"type": "array", "items": {"type": "string"}},
        "pontos": {"type": "array", "items": _PONTO},
        "busca_imagem": {"type": "string"},
        "checar": {"type": "string"},
    },
    "required": ["fala", "tipo", "titulo", "destaque", "valor", "legenda", "tom", "itens", "pontos", "busca_imagem",
                 "checar"],
    "additionalProperties": False,
}
SCHEMA = {
    "type": "object",
    "properties": {
        "contrato": {"type": "string"},
        "titulo_video": {"type": "string"},
        "titulos_alt": {"type": "array", "items": {"type": "string"}},
        "miniatura_texto": {"type": "string"},
        "miniatura_destaque": {"type": "string"},
        "descricao": {"type": "string"},
        "capitulos": {"type": "array", "items": {
            "type": "object",
            "properties": {"titulo": {"type": "string"}, "cenas": {"type": "array", "items": _CENA}},
            "required": ["titulo", "cenas"], "additionalProperties": False}},
    },
    "required": ["contrato", "titulo_video", "titulos_alt", "miniatura_texto", "miniatura_destaque",
                 "descricao", "capitulos"],
    "additionalProperties": False,
}


def escrever(tema: str, cfg: dict, minutos: float = 5, fontes: str = "", estilo: str = "padrao") -> dict:
    palavras = int(minutos * 145)
    capitulos = "3 a 4" if minutos <= 4 else ("4 a 5" if minutos <= 8 else "5 a 7")
    bloco = (f"\nMATERIAL DE PESQUISA (use como base dos fatos; prefira ele à sua memória):\n{fontes}\n"
             if fontes else "\nSem material de pesquisa: use só fatos de que tem segurança e marque `checar`.\n")
    preset = PRESETS_DARK.get((estilo or "padrao").strip(), PRESETS_DARK["padrao"])
    guia_estilo = f"\nESTILO NARRATIVO E VISUAL ({preset['nome']}): {preset['instrucao']}\n" if preset["instrucao"] else ""
    pedido = PEDIDO.format(tema=tema, minutos=minutos, palavras=palavras, fontes=bloco + guia_estilo, capitulos=capitulos)
    return _chamar("", pedido, cfg, system=SYSTEM, schema=SCHEMA, esforco="high")


PRESETS_DARK: dict[str, dict] = {
    "padrao": {
        "nome": "Documentário Padrão",
        "descricao": "Equilibrado, foco em clareza, fatos e progressão lógica.",
        "instrucao": "",
    },
    "business": {
        "nome": "Negócios & Bastidores",
        "descricao": "Tom executivo; prioriza números, margens, comparações e decisões estratégicas.",
        "instrucao": "Adote tom analítico de negócios (estilo Papo de Dono). Priorize cenas de `numero`, `grafico` e `comparacao` para mostrar margem, escala, custo e lucro.",
    },
    "investigativo": {
        "nome": "Investigativo & Mistério",
        "descricao": "Suspense factual com pistas em ordem cronológica e manchetes.",
        "instrucao": "Construa tensão investigativa com perguntas abertas entre capítulos. Priorize cenas de `manchete`, `linha_tempo` e `foto` com pistas visuais.",
    },
    "curiosidade_rapida": {
        "nome": "Ritmo Rápido & Impacto",
        "descricao": "Cenas curtas (4-8s), contraste imediato e gancho agressivo nos 5s iniciais.",
        "instrucao": "Use frases ainda mais curtas e diretas (4 a 8 segundos por cena). Abra com o dado mais chocante possível e alterne rápido entre `numero`, `frase` e `foto`.",
    },
    "historia_ilustrada": {
        "nome": "História Ilustrada",
        "descricao": "Narrativa cronológica com citações reais e fotos de época.",
        "instrucao": "Conte como uma história cronológica envolvente. Priorize `linha_tempo`, `citacao` (apenas falas públicas reais) e `foto` histórica.",
    },
}


def listar_presets() -> list[dict]:
    """Lista os presets narrativos e visuais do módulo Dark."""
    return [{"id": k, "nome": v["nome"], "descricao": v["descricao"]} for k, v in PRESETS_DARK.items()]
