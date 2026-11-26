"""Análise com Claude: escolhe os trechos e escreve título, legenda e gancho.

Roda uma vez por formato (curto vertical, longo horizontal). A transcrição fica
num bloco com cache, então a segunda chamada do mesmo episódio sai bem mais barata.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import anthropic
import requests

from .config import DATA, log
from .transcribe import all_words

SYSTEM = """Você é o editor-chefe de um canal de cortes de podcast no Brasil, com Shorts e TikTok \
e também vídeos longos no YouTube. Você lê a transcrição de um episódio, escolhe os trechos com \
maior chance de prender a audiência e escreve os textos que acompanham cada vídeo. O pedido de \
cada vez diz qual formato produzir.

Regras que valem para todo formato:
- Use apenas tempos que existem na transcrição. Em cada parte, "inicio" é o tempo da primeira \
frase e "fim" o tempo em que a última frase termina. Partes não podem se sobrepor, e cortes \
diferentes também não.
- Cada parte começa numa frase que se entende sozinha (nunca em "então", "é isso aí", \
cumprimentos ou resposta sem a pergunta) e termina quando a ideia fecha.
- Evite trechos que dependam de imagem que não aparece ("olha isso aqui", gráfico na tela), \
trechos com música tocando, propaganda ou patrocínio lido no episódio, e trechos que acusem \
pessoas reais de crimes sem prova, incentivem violência, tenham discurso de ódio, \
desinformação de saúde ou conteúdo sexual. Se um trecho bom tiver algum risco desses, \
descreva em "riscos"; se o risco for alto, não escolha.
- Textos em português do Brasil, fiéis ao que é dito. Curiosidade sim, promessa falsa não.
- Títulos, ganchos e legendas nunca podem: atribuir a alguém algo que não foi dito, acusar \
alguém de crime, golpe ou mentira, diagnosticar pessoas (doença, transtorno), prometer ganho \
financeiro garantido, associar os apresentadores a investimentos duvidosos ou cripto, nem \
parecer o canal oficial do podcast. Esses erros geram derrubada do vídeo pelo podcast.
- Em saúde e treino, nada que incentive automedicação ou tire conselho médico do contexto.
- Títulos começam forte: as 4 primeiras palavras trazem o conflito, o número ou a afirmação. Nunca \
comece pelo nome do podcast, por "Como o..." ou por "Neste episódio". Se o nome do convidado aparecer \
na transcrição, ele pode fechar o título ("... | Fulano"). Mostre o resultado ou a regra e esconda o \
mecanismo (quem quer saber como, assiste). Varie o ângulo: nem todo título precisa falar de erro ou quebra.
- Título, gancho na tela e miniatura se completam e NÃO repetem a mesma frase: a miniatura choca \
(contradição, emoção), o título dá contexto e promessa, o gancho abre a pergunta ou o conflito que o \
vídeo responde logo no começo. No máximo 1 palavra em comum entre a miniatura e o título.
- titulos_alternativos: 3 títulos diferentes do titulo_youtube, um em cada ângulo, nesta ordem: \
1) curiosidade/segredo, 2) erro/alerta, 3) número ou direto ao ponto. Mesmas regras do título.
- legenda_tiktok: termine com UMA pergunta que faça a pessoa comentar, num destes formatos: \
dilema de dois lados ("foi erro do sócio ou do dono?"), autoavaliação ("você sabe quanto sobra \
na sua empresa ou só olha o faturamento?") ou contraponto ("ele exagerou ou falou o que ninguém \
aceita?"). Nunca "curta e comente". A pergunta não pode atacar ninguém.
- hashtags: 3 a 6, começando com #, específicas do assunto.
- ganchos_alternativos: 2 outros ganchos, até 8 palavras cada, diferentes do principal e entre si.
- destaques: de 3 a 8 palavras ditas no trecho que merecem destaque na legenda (números, valores, \
nomes de coisas, palavras fortes), escritas exatamente como aparecem na transcrição, cada uma com um \
emoji que combine ("" se nenhum combinar). Sem emoji em tema delicado (doença, morte, crime, tragédia).
- comentario_pergunta e comentario_opcoes: o comentário fixado. A pergunta (até 100 caracteres) é \
diferente da pergunta da legenda_tiktok e fácil de responder; as opções são 2 ou 3 respostas curtas \
(até 6 palavras cada), uma delas pode ser a posição de quem fala no vídeo. A pessoa responde só com o \
número. Nada que ataque alguém ou peça voto político.
- quem_fala e quem_fala_s: o nome da pessoa principal do corte (em geral o convidado), escrito como \
aparece no título do episódio ou na transcrição, e o tempo (segundos do episódio, como na transcrição) \
em que começa a primeira frase dita por ELA dentro do corte. Vira uma tarja com o nome na tela: se não \
tiver certeza do nome OU de quem está falando naquela frase, devolva quem_fala "" e quem_fala_s 0.
- cartoes: só nos cortes curtos (nos outros formatos, lista vazia). De 0 a 2 momentos em que alguém diz um \
número forte (porcentagem, valor, quantidade, prazo). `texto`: até 6 palavras com o número EXATAMENTE como foi \
dito, sem arredondar nem converter (ex.: "90% quebram em 5 anos", "R$ 100 vendidos, 23 centavos de lucro"); \
`tempo`: o segundo do episódio (como na transcrição) da frase em que o número é dito. Sem número forte no \
trecho, lista vazia. O número aparece num cartão na tela: nunca invente."""

RUBRICA = """
Notas (inteiros de 0 a 10, honestas e exigentes: 9-10 é raro, 5 é mediano):
- notas.gancho: a primeira frase segura quem está rolando o feed nos primeiros 3 segundos?
- notas.autonomia: o trecho se entende 100% sozinho, sem o contexto do episódio?
- notas.valor: tem história real, dado concreto, conselho prático ou opinião forte bem defendida?
- notas.fechamento: termina no auge da ideia, sem arrastar nem cortar a conclusão?"""

# peso de cada nota na nota final (a soma dá 1) e o mínimo de gancho e autonomia
PESOS = {"gancho": 0.35, "autonomia": 0.25, "valor": 0.25, "fechamento": 0.15}
MINIMO_RUBRICA = {"gancho": 6, "autonomia": 6}


def comentario_json(c: dict) -> str:
    """Pergunta e opções do comentário fixado, como a coluna `cortes.comentario` guarda."""
    return json.dumps({"pergunta": (c.get("comentario_pergunta") or "").strip(),
                       "opcoes": [o.strip() for o in c.get("comentario_opcoes") or [] if o.strip()][:3]},
                      ensure_ascii=False)


def nota_da_rubrica(notas: dict) -> float | None:
    """Nota final ponderada; None se gancho ou autonomia ficarem abaixo do mínimo."""
    if any(int(notas.get(k, 0)) < v for k, v in MINIMO_RUBRICA.items()):
        return None
    return round(sum(float(notas.get(k, 0)) * p for k, p in PESOS.items()), 1)

FORMATO_CURTO = """Formato: CORTE CURTO VERTICAL (YouTube Shorts e TikTok).

Escolha até {n} cortes, cada um com UMA parte contínua de {dmin} a {dmax} segundos. {pref}
Um bom corte curto prende nos 3 primeiros segundos (frase forte, pergunta, revelação ou tensão), \
conta uma ideia completa que se entende sem o episódio e tem um motor claro: história pessoal, \
número surpreendente, opinião polêmica bem defendida, conselho prático, humor, emoção ou conflito.

Textos:
- gancho: texto na tela nos primeiros segundos, até 8 palavras: a pergunta ou o conflito do corte.
- titulo_youtube: até 90 caracteres, chamativo e fiel ao trecho.
- legenda_tiktok: 1 ou 2 frases curtas, terminando na pergunta para comentar.
- miniatura: lista vazia (Shorts e TikTok não usam miniatura).
- descricao: 2 a 3 frases sobre o corte e quem fala (se o nome aparecer).
- titulo da parte: repita o titulo_youtube. ponte da parte: "".

Ordene do melhor para o pior. Se houver poucos momentos bons, devolva menos cortes."""

FORMATO_LONGO = """Formato: VÍDEO LONGO HORIZONTAL para o YouTube, de {dmin_min} a {dmax_min} minutos no total.

Escolha até {n} vídeos. Cada vídeo pode ser:
- um BLOCO CONTÍNUO: uma conversa inteira sobre um tema, com começo, desenvolvimento e conclusão \
(uma história completa, um debate, uma explicação aprofundada); ou
{compilado}
O vídeo precisa justificar a duração: quem assiste deve sentir que ganhou a parte boa do episódio \
sem enrolação. Prefira temas que alguém pesquisaria no YouTube ou clicaria vendo a miniatura.

Textos:
- gancho: texto exibido na tela no início do vídeo, até 8 palavras: a pergunta ou o conflito.
- titulo_youtube: até 90 caracteres, no estilo de vídeo longo do YouTube (tema + promessa \
concreta), fiel ao conteúdo.
- miniatura: exatamente 3 linhas curtas em MAIÚSCULAS (até 4 palavras cada) com choque ou \
contradição; a linha do meio é a de destaque. Ex.: "PARECE NEGÓCIO" / "DE POBRE" / "MAS DÁ MILHÕES".
- legenda_tiktok: 1 ou 2 frases, caso o vídeo também seja postado no TikTok.
- descricao: 3 a 5 frases explicando o que a pessoa vai ver e quem fala.
- titulo de cada parte: nome curto do assunto daquela parte (vira capítulo no YouTube).
- ponte de cada parte: na 1ª parte, "". Da 2ª em diante, uma frase curta (até 10 palavras) que aparece \
numa cartela antes da parte e liga a anterior a esta, abrindo a curiosidade (ex.: "Só que o pequeno \
empregador não tem essa saída", "E aí veio a pergunta que ninguém fez"). Use só o que a própria parte \
diz: sem inventar fato ou número, sem acusar ninguém e sem entregar a conclusão da parte.

Regras de retenção:
- O título, o gancho e a miniatura precisam ser entregues nos 2 primeiros minutos do vídeo: \
escolha-os a partir do que aparece no começo do trecho. Quem clica e não vê a promessa logo, sai.
- Termine na frase de impacto final, antes de qualquer despedida ("bom, pra gente encerrar", \
"obrigado por vir"): tom de despedida faz o público fechar o vídeo.
- Os silêncios são cortados depois e o vídeo encurta um pouco: não fique perto do mínimo.

Ordene do melhor para o pior. Se o episódio não sustentar um vídeo longo bom, devolva lista vazia."""

COMPILADO = """- um COMPILADO "melhores momentos": de 3 a 8 partes do episódio, em ordem cronológica, \
sobre um mesmo fio condutor (um tema, um convidado, as histórias mais engraçadas). Cada parte \
precisa se entender sozinha, com pelo menos 40 segundos."""

SCHEMA = {
    "type": "object",
    "properties": {
        "resumo_episodio": {"type": "string"},
        "cortes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "partes": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"inicio": {"type": "number"}, "fim": {"type": "number"},
                                           "titulo": {"type": "string"}, "ponte": {"type": "string"}},
                            "required": ["inicio", "fim", "titulo", "ponte"],
                            "additionalProperties": False,
                        },
                    },
                    "notas": {
                        "type": "object",
                        "properties": {k: {"type": "integer"} for k in ("gancho", "autonomia", "valor", "fechamento")},
                        "required": ["gancho", "autonomia", "valor", "fechamento"],
                        "additionalProperties": False,
                    },
                    "titulos_alternativos": {"type": "array", "items": {"type": "string"}},
                    "miniatura": {"type": "array", "items": {"type": "string"}},
                    "motivo": {"type": "string"},
                    "riscos": {"type": "string"},
                    "gancho": {"type": "string"},
                    "titulo_youtube": {"type": "string"},
                    "legenda_tiktok": {"type": "string"},
                    "descricao": {"type": "string"},
                    "hashtags": {"type": "array", "items": {"type": "string"}},
                    "ganchos_alternativos": {"type": "array", "items": {"type": "string"}},
                    "destaques": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"palavra": {"type": "string"}, "emoji": {"type": "string"}},
                            "required": ["palavra", "emoji"],
                            "additionalProperties": False,
                        },
                    },
                    "comentario_pergunta": {"type": "string"},
                    "comentario_opcoes": {"type": "array", "items": {"type": "string"}},
                    "quem_fala": {"type": "string"},
                    "quem_fala_s": {"type": "number"},
                    "cartoes": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"texto": {"type": "string"}, "tempo": {"type": "number"}},
                            "required": ["texto", "tempo"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["partes", "notas", "titulos_alternativos", "ganchos_alternativos", "destaques",
                             "miniatura", "motivo", "riscos", "gancho", "titulo_youtube", "legenda_tiktok",
                             "descricao", "hashtags", "comentario_pergunta", "comentario_opcoes", "quem_fala",
                             "quem_fala_s", "cartoes"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["resumo_episodio", "cortes"],
    "additionalProperties": False,
}


def _fmt(t: float) -> str:
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:04.1f}"


def _transcript_text(tr: dict) -> str:
    return "\n".join(f"[{s['start']:.1f}-{s['end']:.1f}] {s['text']}" for s in tr["segments"])


MULETAS = {"então", "bom", "cara", "olha", "assim", "tipo", "é", "né", "veja", "basicamente", "enfim", "pois",
           "bem", "ah", "eh", "hum", "aí", "gente", "galera"}


def _limpa(w: str) -> str:
    return w.lower().strip(" ,.!?;:…\"'“”")


def _pular_muletas(words: list[dict], i: int, fim: float) -> int:
    """Pula até 3 muletas de abertura ("Bom, então, olha só, ...") quando vêm com vírgula, pausa
    ou outra muleta em seguida. Sem esse sinal a palavra faz parte da frase ("é isso que quebra")."""
    for _ in range(3):
        if i + 1 >= len(words) or words[i + 1]["e"] > fim:
            break
        w, prox = words[i], words[i + 1]
        if _limpa(w["w"]) == "olha" and _limpa(prox["w"]) == "só":  # "olha só"
            if i + 2 < len(words) and (prox["w"].endswith(",") or words[i + 2]["s"] - prox["e"] > 0.25):
                i += 2
                continue
            break
        sinal = w["w"].rstrip().endswith(",") or prox["s"] - w["e"] > 0.25 or _limpa(prox["w"]) in MULETAS
        if _limpa(w["w"]) not in MULETAS or not sinal:
            break
        i += 1
    return i


def _snap(inicio: float, fim: float, words: list[dict], dmax: float) -> tuple[float, float] | None:
    """Alinha início e fim às palavras reais. Se passar de dmax, corta no último fim de frase.

    O começo pula as muletas de abertura: os 3 primeiros segundos seguram (ou perdem) o Short."""
    i = next((k for k, w in enumerate(words) if w["s"] >= inicio - 0.4), None)
    if i is None:
        return None
    start_w = words[_pular_muletas(words, i, fim)]
    ends = [w for w in words if start_w["s"] <= w["s"] and w["e"] <= fim + 0.4]
    if not ends:
        return None
    end_w = ends[-1]
    if end_w["e"] - start_w["s"] > dmax:
        dentro = [w for w in ends if w["e"] - start_w["s"] <= dmax]
        frase = [w for w in dentro if w["w"].endswith((".", "!", "?"))]
        end_w = (frase or dentro or [end_w])[-1]
    return round(max(0, start_w["s"] - 0.15), 2), round(end_w["e"] + 0.35, 2)


def _ajustar(c: dict, words: list[dict], fmt: dict) -> dict | None:
    """Valida as partes de um corte e garante a duração total do formato."""
    dmin, dmax = fmt["duracao_min_s"], fmt["duracao_max_s"]
    partes = sorted(c["partes"], key=lambda p: p["inicio"])
    if len(partes) > 1 and not fmt.get("permitir_compilado"):
        partes = partes[:1]
    ok, total = [], 0.0
    for p in partes:
        s = _snap(p["inicio"], p["fim"], words, dmax - total)
        if not s or s[1] - s[0] < (dmin if len(partes) == 1 else 15):
            continue
        if ok and s[0] < ok[-1]["fim"]:
            continue
        parte = {"inicio": s[0], "fim": s[1], "titulo": p["titulo"]}
        if (p.get("ponte") or "").strip():
            parte["ponte"] = p["ponte"].strip()
        ok.append(parte)
        total += s[1] - s[0]
        if total >= dmax - 5:
            break
    if not ok or total < dmin:
        return None
    return {**c, "partes": ok, "inicio": ok[0]["inicio"], "fim": ok[-1]["fim"], "duracao": round(total, 1)}


def _duracao_sem_pausas(partes: list[dict], words: list[dict], cfg: dict, formato: str) -> float:
    """Duração que o vídeo terá depois de cortar as pausas (o render corta, a IA escolhe antes)."""
    from .edit import pausa_maxima, pausas
    if not cfg["edicao"].get("remover_pausas", True):
        return sum(p["fim"] - p["inicio"] for p in partes)
    total = 0.0
    for p in partes:
        rel = [{"w": w["w"], "s": w["s"] - p["inicio"], "e": w["e"] - p["inicio"]}
               for w in words if w["s"] >= p["inicio"] and w["e"] <= p["fim"]]
        r = pausas(p["fim"] - p["inicio"], rel, pausa_maxima(cfg, formato))
        total += r[2] if r else p["fim"] - p["inicio"]
    return total


def analisar(ep: dict, tr: dict, nicho: dict, cfg: dict, formato: str) -> dict:
    """Pede os cortes à IA e aplica os filtros (nota mínima, durações, sobreposição)."""
    return selecionar(consultar_ia(ep, tr, nicho, cfg, formato), tr, cfg, formato)


def consultar_ia(ep: dict, tr: dict, nicho: dict, cfg: dict, formato: str) -> dict:
    """Resposta crua da IA. A rodada guarda em cache por episódio e formato."""
    fmt = cfg["formatos"][formato]
    n = fmt.get("max_por_episodio", 5)
    if formato == "longo":
        # pede um pouco acima do mínimo: o corte das pausas encurta o vídeo depois
        pedido = FORMATO_LONGO.format(n=n, dmin_min=min(round(fmt["duracao_min_s"] * 1.15 / 60),
                                                        round(fmt["duracao_max_s"] / 60)),
                                      dmax_min=round(fmt["duracao_max_s"] / 60),
                                      compilado=COMPILADO if fmt.get("permitir_compilado") else "")
    else:
        pref = ("Prefira cortes com mais de 60 segundos quando o trecho sustentar a atenção "
                "(o TikTok só remunera vídeos acima de 1 minuto)." if fmt.get("preferir_acima_de_60s") else "")
        pedido = FORMATO_CURTO.format(n=n, dmin=fmt["duracao_min_s"], dmax=fmt["duracao_max_s"], pref=pref)
    pedido += RUBRICA

    contexto = f"""Episódio: {ep['titulo']}
Podcast: {ep.get('podcast', '')}
Nicho do canal: {nicho.get('descricao', '')}
Duração do episódio: {_fmt(ep.get('duracao') or 0)}

Transcrição (tempos em segundos, [início-fim] de cada frase):
<transcricao>
{_transcript_text(tr)}
</transcricao>"""

    from .aprendizado import resumo  # o que você aprovou e rejeitou neste canal
    gosto = resumo(ep.get("nicho"), formato)
    if gosto:
        pedido = f"{pedido}\n\n{gosto}"

    motor = motor_ia(cfg)
    log.info("Analisando episódio (%s) via %s", formato, motor)
    return _chamar(contexto, pedido, cfg)


def _registrar_status_ia(motor: str, erro: str | None = None):
    try:
        from . import db, estado
        estado.put("ia_erro", {"motor": motor, "msg": erro[:240], "quando": db.now()} if erro else None)
    except Exception:
        pass


def _chamar(contexto: str, pedido: str, cfg: dict, system: str = SYSTEM, schema: dict = SCHEMA,
            esforco: str = "high", max_tokens: int = 32000) -> dict:
    m = motor_ia(cfg)
    try:
        if m == "claude-code":
            res = _via_claude_code(contexto, pedido, cfg, system, schema, esforco)
        elif m == "agy":
            res = _via_agy(contexto, pedido, cfg, system, schema, esforco)
        elif m == "gemini":
            res = _via_gemini(contexto, pedido, cfg, system, schema, max_tokens)
        elif m in _OPENAI_COMPAT:
            res = _via_openai_compat(m, contexto, pedido, cfg, system, schema, max_tokens)
        else:
            res = _via_api(contexto, pedido, cfg, system, schema, esforco, max_tokens)
        _registrar_status_ia(m, None)
        return res
    except Exception as ex:
        _registrar_status_ia(m, str(ex))
        raise


# ---------------------------------------------------------------- sugestões para um nicho novo
SYSTEM_NICHO = """Você ajuda a montar canais de cortes de podcast no Brasil (YouTube Shorts, TikTok e \
vídeos longos). A partir do tema de um canal, você sugere como achar podcasts brasileiros desse tema \
no YouTube e quais hashtags usar."""

SCHEMA_NICHO = {
    "type": "object",
    "properties": {
        "buscas": {"type": "array", "items": {"type": "string"}},
        "hashtags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["buscas", "hashtags"],
    "additionalProperties": False,
}


def sugerir_nicho(descricao: str, cfg: dict) -> dict:
    """Buscas no YouTube e hashtags para um tema de canal (Ajustes → Nichos)."""
    pedido = f"""Tema do canal: {descricao.strip()}

Sugira:
- buscas: 6 buscas para o YouTube que encontrem EPISÓDIOS COMPLETOS de podcasts brasileiros desse tema \
(use palavras como "podcast", "episódio completo", "entrevista"; varie os subtemas). Não inclua buscas \
por canais de cortes.
- hashtags: 6 hashtags em português, começando com #, do tema e do formato (ex.: #podcast, #cortes)."""
    data = _chamar("", pedido, cfg, system=SYSTEM_NICHO, schema=SCHEMA_NICHO, esforco="low", max_tokens=4000)
    buscas = [b.strip() for b in data.get("buscas", []) if b.strip()][:8]
    tags = [t if t.startswith("#") else f"#{t}" for t in (x.strip().replace(" ", "") for x in data.get("hashtags", []))
            if t.strip("#")][:8]
    return {"buscas": buscas, "hashtags": tags}


def selecionar(data: dict, tr: dict, cfg: dict, formato: str) -> dict:
    """Aplica nota mínima, ajusta tempos às palavras e descarta cortes sobrepostos."""
    fmt = cfg["formatos"][formato]
    words = all_words(tr)
    cortes, usados, notas_fora = [], [], []
    for c in data["cortes"]:
        c["nota"] = nota_da_rubrica(c["notas"])
        if c["nota"] is None or c["nota"] < cfg["limites"]["nota_minima"]:
            log.info("Corte descartado pela rubrica %s: %s", c["notas"], c["titulo_youtube"])
            notas_fora.append(round(sum(float(c["notas"].get(k, 0)) * p for k, p in PESOS.items()), 1))
            continue
        a = _ajustar(c, words, fmt)
        if a and formato == "longo":
            # o mínimo vale para o vídeo pronto, sem as pausas (8:00 libera o anúncio no meio)
            final = _duracao_sem_pausas(a["partes"], words, cfg, formato)
            if final < fmt["duracao_min_s"]:
                log.info("Longo descartado: %.1f min depois de tirar as pausas (mínimo %.0f)", final / 60,
                         fmt["duracao_min_s"] / 60)
                continue
        if not a or any(p["inicio"] < b and p["fim"] > x for p in a["partes"] for x, b in usados):
            continue
        usados += [(p["inicio"], p["fim"]) for p in a["partes"]]
        cortes.append(a)
    log.info("IA sugeriu %d cortes (%s), %d passaram nos filtros", len(data["cortes"]), formato, len(cortes))
    return {"resumo": data["resumo_episodio"], "cortes": cortes, "sugeridos": len(data["cortes"]),
            "melhor_fora": max(notas_fora, default=None)}


def ajustar_trecho(inicio: float, fim: float, tr: dict, dmax: float) -> tuple[float, float] | None:
    """Novo início e fim escolhidos na tela, alinhados às palavras (mesma regra da IA)."""
    return _snap(inicio, fim, all_words(tr), dmax)


# ---------------------------------------------------------------- motores
_OPENAI_COMPAT: dict[str, tuple[str, str]] = {
    "openrouter": ("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY"),
    "openai": ("https://api.openai.com/v1/chat/completions", "OPENAI_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY"),
    "deepseek": ("https://api.deepseek.com/v1/chat/completions", "DEEPSEEK_API_KEY"),
    "ollama": ("http://localhost:11434/v1/chat/completions", ""),
    "openai-compat": ("", "OPENAI_API_KEY"),
    "custom": ("", "OPENAI_API_KEY"),
}

MOTORES_IA = [
    ("auto", "Automático (detecta chave ou CLI)"),
    ("agy", "Antigravity CLI (agy)"),
    ("openrouter", "OpenRouter API"),
    ("gemini", "Google Gemini API"),
    ("openai", "OpenAI API"),
    ("groq", "Groq API"),
    ("deepseek", "DeepSeek API"),
    ("ollama", "Ollama local (sem chave)"),
    ("openai-compat", "Outro servidor compatível OpenAI"),
    ("claude-code", "Claude Code CLI (claude -p)"),
    ("api", "Anthropic API (ANTHROPIC_API_KEY)"),
]


def motor_ia(cfg: dict) -> str:
    """Resolve o motor de IA configurado (`auto`, `agy`, `openrouter`, `gemini`, `openai-compat`, `ollama`, `claude-code`, `api`)."""
    m = (cfg.get("motor_ia") or "auto").strip().lower()
    if m == "anthropic":
        return "api"
    if m == "auto":
        if os.environ.get("ANTHROPIC_API_KEY"):
            return "api"
        if os.environ.get("OPENROUTER_API_KEY"):
            return "openrouter"
        if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
            return "gemini"
        if os.environ.get("OPENAI_API_KEY"):
            return "openai"
        if shutil.which("claude"):
            return "claude-code"
        if _achar_agy():
            return "agy"
        return "claude-code"
    return m


def _achar_agy() -> str | None:
    return shutil.which("agy") or (
        "/home/mateus/.local/bin/agy" if Path("/home/mateus/.local/bin/agy").is_file() else None
    )


def _extrair_json(texto: str) -> dict:
    txt = (texto or "").strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt, flags=re.S).strip()
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", txt, flags=re.S)
        if not m:
            raise RuntimeError(f"A IA não devolveu JSON válido: {txt[:300]}")
        return json.loads(m.group(0))


def _via_agy(contexto: str, pedido: str, cfg: dict, system: str = SYSTEM, schema: dict = SCHEMA,
             esforco: str = "high") -> dict:
    """Executa via Antigravity CLI (`agy --output-format json --json-schema ... -p=...`)."""
    exe = _achar_agy()
    if not exe:
        raise RuntimeError("CLI `agy` não encontrada. Instale ou escolha outro motor em Ajustes → Sistema.")
    esforco_agy = {"low": "low", "medium": "medium", "high": "high", "xhigh": "xhigh", "max": "max"}.get(esforco, "high")
    modelo = (cfg.get("modelo_ia") or "gemini-4-hydrogen-high").strip()
    if modelo.startswith("claude-") and "low" not in modelo and "medium" not in modelo and "high" not in modelo:
        # Modelo legado sem sufixo de esforço na CLI agy
        modelo = "gemini-4-hydrogen-high"

    DATA.mkdir(parents=True, exist_ok=True)
    entrada = (f"{system}\n\n{contexto}\n\n{pedido}" if contexto else f"{system}\n\n{pedido}").strip()
    schema_f = tempfile.NamedTemporaryFile("w", suffix=".json", dir=DATA, delete=False, encoding="utf-8")
    entrada_f = None
    try:
        json.dump(schema, schema_f, ensure_ascii=False)
        schema_f.close()
        if len(entrada.encode("utf-8")) > 90_000:
            entrada_f = tempfile.NamedTemporaryFile("w", suffix=".txt", dir=DATA, delete=False, encoding="utf-8")
            entrada_f.write(entrada)
            entrada_f.close()
            prompt_arg = (
                f"Leia integralmente o arquivo `{entrada_f.name}` e responda SOMENTE seguindo o JSON Schema solicitado."
            )
        else:
            prompt_arg = entrada

        cmd = [exe, "--output-format", "json", "--disable-slash-commands", "--model", modelo]
        if not re.search(r"-(?:low|medium|high|xhigh|max)$", modelo):
            cmd += ["--effort", esforco_agy]
        cmd += ["--json-schema", schema_f.name, f"--print={prompt_arg}"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800, cwd=DATA)
    finally:
        Path(schema_f.name).unlink(missing_ok=True)
        if entrada_f is not None:
            Path(entrada_f.name).unlink(missing_ok=True)

    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"agy não respondeu JSON: {(r.stderr or r.stdout)[:300]}")
    if d.get("status") not in (None, "SUCCESS"):
        raise RuntimeError(f"agy falhou ({d.get('status')}): {str(d.get('error') or d.get('response'))[:300]}")
    out = d.get("structured_output")
    if isinstance(out, dict):
        return out
    return _extrair_json(d.get("response") or "")


def _limpar_schema_gemini(obj):
    if isinstance(obj, dict):
        return {k: _limpar_schema_gemini(v) for k, v in obj.items() if k != "additionalProperties"}
    if isinstance(obj, list):
        return [_limpar_schema_gemini(x) for x in obj]
    return obj


def _via_gemini(contexto: str, pedido: str, cfg: dict, system: str = SYSTEM, schema: dict = SCHEMA,
                max_tokens: int = 32000) -> dict:
    """Chama a Google Gemini REST API com Structured Output (`responseSchema`)."""
    ia_cfg = cfg.get("ia") or {}
    env_nome = (ia_cfg.get("api_key_env") or "GEMINI_API_KEY").strip()
    chave = (ia_cfg.get("api_key") or os.environ.get(env_nome) or os.environ.get("GOOGLE_API_KEY") or "").strip()
    if not chave:
        raise RuntimeError(f"Defina {env_nome} (ou GOOGLE_API_KEY) no .env para usar motor_ia: gemini.")
    modelo = (cfg.get("modelo_ia") or "gemini-2.5-flash").strip()
    if modelo.startswith("claude-"):
        modelo = "gemini-2.5-flash"
    base = (ia_cfg.get("base_url") or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
    prompt = f"{contexto}\n\n{pedido}" if contexto else pedido
    payload = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": _limpar_schema_gemini(schema),
            "maxOutputTokens": min(max_tokens, 65536),
        },
    }
    resp = requests.post(f"{base}/models/{modelo}:generateContent", params={"key": chave}, json=payload, timeout=300)
    if resp.status_code >= 400:
        raise RuntimeError(f"Gemini API erro {resp.status_code}: {resp.text[:300]}")
    data = resp.json()
    texto = "".join(
        p.get("text", "")
        for p in (((data.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
    )
    return _extrair_json(texto)


def _via_openai_compat(motor: str, contexto: str, pedido: str, cfg: dict, system: str = SYSTEM,
                       schema: dict = SCHEMA, max_tokens: int = 16000) -> dict:
    """Chama OpenRouter, OpenAI, Groq, DeepSeek, Ollama ou qualquer servidor `/v1/chat/completions`."""
    ia_cfg = cfg.get("ia") or {}
    default_url, default_env = _OPENAI_COMPAT[motor]
    url = (ia_cfg.get("base_url") or default_url).strip()
    if not url:
        raise RuntimeError(f"Configure ia.base_url no config.yaml para usar motor_ia: {motor}.")
    if not url.endswith("/chat/completions"):
        url = url.rstrip("/") + "/chat/completions"

    env_nome = (ia_cfg.get("api_key_env") or default_env).strip()
    chave = (ia_cfg.get("api_key") or (os.environ.get(env_nome) if env_nome else "") or "").strip()
    if motor != "ollama" and env_nome and not chave:
        raise RuntimeError(f"Defina {env_nome} no .env (ou ia.api_key no config.yaml) para usar {motor}.")

    modelo = (cfg.get("modelo_ia") or "").strip()
    if not modelo or (motor != "openrouter" and modelo.startswith("claude-")):
        modelo = {
            "openrouter": "google/gemini-2.5-flash",
            "openai": "gpt-4o-mini",
            "groq": "llama-3.3-70b-versatile",
            "deepseek": "deepseek-chat",
            "ollama": "llama3.1",
        }.get(motor, modelo or "gpt-4o-mini")

    headers = {"Content-Type": "application/json"}
    if chave:
        headers["Authorization"] = f"Bearer {chave}"
    if motor == "openrouter":
        headers["HTTP-Referer"] = "https://github.com/autoclips"
        headers["X-Title"] = "AutoClips"

    sys_txt = f"{system}\n\nResponda EXCLUSIVAMENTE um JSON válido obedecendo este schema:\n{json.dumps(schema)}"
    user_txt = f"{contexto}\n\n{pedido}" if contexto else pedido
    body = {
        "model": modelo,
        "messages": [{"role": "system", "content": sys_txt}, {"role": "user", "content": user_txt}],
        "max_tokens": min(max_tokens, 16384),
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "autoclips_output", "strict": True, "schema": schema},
        },
    }
    resp = requests.post(url, headers=headers, json=body, timeout=300)
    if resp.status_code == 400:  # nem todo provedor/modelo aceita json_schema strict
        body["response_format"] = {"type": "json_object"}
        resp = requests.post(url, headers=headers, json=body, timeout=300)
    if resp.status_code >= 400:
        raise RuntimeError(f"{motor} API erro {resp.status_code}: {resp.text[:300]}")
    data = resp.json()
    conteudo = (((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
    return _extrair_json(conteudo)


def env_padrao_motor(motor: str, cfg: dict | None = None) -> str:
    """Nome padrão da variável de ambiente para a chave do motor selecionado."""
    ia_cfg = (cfg or {}).get("ia") or {}
    if ia_cfg.get("api_key_env"):
        return str(ia_cfg["api_key_env"]).strip()
    if motor == "api":
        return "ANTHROPIC_API_KEY"
    if motor == "gemini":
        return "GEMINI_API_KEY"
    if motor in _OPENAI_COMPAT:
        return _OPENAI_COMPAT[motor][1]
    return ""


def status_ia(cfg: dict) -> dict:
    """Diagnostica rapidamente se o motor de IA configurado está pronto para responder."""
    m = motor_ia(cfg)
    ia_cfg = cfg.get("ia") or {}
    modelo = cfg.get("modelo_ia") or ""
    aviso = ""
    if m == "api" and not os.environ.get("ANTHROPIC_API_KEY"):
        aviso = "Chave ANTHROPIC_API_KEY não configurada."
    elif m == "agy" and not _achar_agy():
        aviso = "CLI `agy` não encontrada neste computador."
    elif m == "claude-code" and not shutil.which("claude"):
        aviso = "CLI `claude` não encontrada. Troque para agy, OpenRouter ou Gemini."
    elif m == "gemini":
        env_n = env_padrao_motor("gemini", cfg)
        if not (ia_cfg.get("api_key") or os.environ.get(env_n) or os.environ.get("GOOGLE_API_KEY")):
            aviso = f"Chave {env_n} não configurada."
    elif m in _OPENAI_COMPAT:
        def_url, def_env = _OPENAI_COMPAT[m]
        url = (ia_cfg.get("base_url") or def_url).strip()
        env_n = (ia_cfg.get("api_key_env") or def_env).strip()
        if not url:
            aviso = f"Informe a URL da API para o motor {m}."
        elif m != "ollama" and env_n and not (ia_cfg.get("api_key") or os.environ.get(env_n)):
            aviso = f"Chave {env_n} não configurada."

    err_rec = None
    try:
        from . import estado
        rec = estado.get("ia_erro")
        if isinstance(rec, dict) and rec.get("motor") == m and rec.get("msg"):
            err_rec = rec["msg"]
            if not aviso:
                aviso = f"A IA ({m}) falhou na última tentativa: {err_rec}"
    except Exception:
        pass

    return {
        "ok": not bool(aviso),
        "motor": m,
        "modelo": modelo,
        "aviso": aviso,
        "erro_recente": err_rec,
        "env_nome": env_padrao_motor(m, cfg),
        "tem_chave_env": bool(env_padrao_motor(m, cfg) and os.environ.get(env_padrao_motor(m, cfg))),
    }


def testar_motor(cfg: dict) -> dict:
    """Executa uma chamada mínima de sanidade para testar o motor de IA configurado."""
    schema_ok = {
        "type": "object",
        "properties": {"ok": {"type": "boolean"}},
        "required": ["ok"],
        "additionalProperties": False,
    }
    res = _chamar("", 'Responda JSON estrito com {"ok": true}.', cfg,
                  system="Responda apenas o JSON pedido.", schema=schema_ok, esforco="low", max_tokens=200)
    return {"ok": bool(res.get("ok", True)), "motor": motor_ia(cfg), "modelo": cfg.get("modelo_ia")}


def _via_api(contexto: str, pedido: str, cfg: dict, system: str = SYSTEM, schema: dict = SCHEMA,
             esforco: str = "high", max_tokens: int = 32000) -> dict:
    client = anthropic.Anthropic()
    conteudo = [{"type": "text", "text": pedido}]
    if contexto:  # a transcrição fica num bloco com cache: o segundo formato do episódio sai mais barato
        conteudo.insert(0, {"type": "text", "text": contexto, "cache_control": {"type": "ephemeral"}})
    with client.beta.messages.stream(
        model=cfg["modelo_ia"],
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": conteudo}],
        thinking={"type": "adaptive"},
        output_config={"effort": esforco, "format": {"type": "json_schema", "schema": schema}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    ) as stream:
        resp = stream.get_final_message()
    if resp.stop_reason == "refusal":
        cat = resp.stop_details.category if resp.stop_details else None
        raise RuntimeError(f"A IA recusou o pedido (categoria: {cat})")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("Resposta da IA cortada por limite de tamanho")
    u = resp.usage
    log.info("Tokens: %s entrada (%s do cache), %s saída", u.input_tokens, u.cache_read_input_tokens, u.output_tokens)
    return json.loads(next(b.text for b in resp.content if b.type == "text"))


def _via_claude_code(contexto: str, pedido: str, cfg: dict, system: str = SYSTEM, schema: dict = SCHEMA,
                     esforco: str = "high") -> dict:
    """Roda o Claude Code sem interface (claude -p), sem ferramentas, só para responder o JSON."""
    exe = shutil.which("claude") or "/opt/homebrew/bin/claude"
    cmd = [exe, "-p", "--output-format", "json", "--no-session-persistence", "--tools", "",
           "--model", cfg["modelo_ia"], "--effort", esforco,
           "--system-prompt", system, "--json-schema", json.dumps(schema)]
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}  # garante o uso do seu plano
    entrada = f"{contexto}\n\n{pedido}" if contexto else pedido
    r = subprocess.run(cmd, input=entrada, capture_output=True, text=True, timeout=1800, cwd=DATA, env=env)
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"Claude Code não respondeu como esperado: {(r.stderr or r.stdout)[:300]}")
    if d.get("is_error") or not d.get("structured_output"):
        raise RuntimeError(f"Claude Code falhou: {str(d.get('result'))[:300]}")
    return d["structured_output"]


# ---------------------------------------------------------------- compilado de uma pessoa
FORMATO_COMPILADO = """Formato: COMPILADO DE UMA PESSOA para o YouTube (vídeo longo horizontal, estilo \
"as lições de Fulano").

Pessoa: {pessoa}. Você recebe as transcrições de {k} episódio(s) em que {pessoa} participa, \
marcadas como fonte A, B, C... Monte UM vídeo de {dmin_min} a {dmax_min} minutos com {cmin} a {cmax} capítulos.

Regras dos capítulos:
- Cada capítulo é um trecho contínuo de UMA fonte, de {smin} a {smax} segundos, em que {pessoa} \
está falando. A transcrição não diz quem fala: deduza pelo conteúdo (histórias em primeira pessoa \
da trajetória de {pessoa}, respostas às perguntas do apresentador). Nunca use trechos do apresentador \
ou de outro convidado, a não ser uma pergunta curta logo no começo que dê contexto.
- No máximo {max_fonte_min} minutos de uma mesma fonte: o vídeo não pode substituir nenhum episódio.
- Cada capítulo traz UMA ideia forte e completa (conselho, segredo, erro, hábito, história com lição). \
Sem repetir ideias. Ordene para construir o vídeo: o capítulo 1 precisa entregar o que o título e a \
miniatura prometem (quem clica e não vê a promessa nos 2 primeiros minutos, sai) e o último fecha \
com uma mensagem forte; a ordem não precisa ser cronológica.
- Cada capítulo termina na frase de impacto da ideia, nunca numa despedida ("obrigado por vir").
- titulo de cada capítulo: "<Palavra> N: <ideia em até 7 palavras>", com N começando em 1 e uma \
palavra coerente entre {palavras} (use a mesma palavra em todos os capítulos).
- "fonte" é a letra da fonte; "inicio" e "fim" são tempos daquela fonte.

Textos:
- titulo_youtube: até 95 caracteres, no estilo destes exemplos do canal (troque o tema e a pessoa): \
{exemplos_titulo}
- gancho: a pergunta ou o conflito central do vídeo em até 7 palavras, sem repetir o título.
- descricao: um parágrafo de 3 a 4 frases em terceira pessoa contando quem é {pessoa} e de onde vem \
a autoridade dela (só fatos ditos nas transcrições), depois um parágrafo começando com \
"Neste vídeo, nas palavras de {pessoa}, você vai entender" listando as ideias dos capítulos.
- miniatura: exatamente 3 linhas curtas em MAIÚSCULAS (até 4 palavras cada) que provoquem \
curiosidade sem repetir o título; a linha do meio é a de destaque. Exemplos: {exemplos_miniatura}
- legenda_tiktok: 1 frase. titulos_alternativos, nota, motivo, riscos, hashtags e comentario como sempre. \
nota: 0 a 10, sua estimativa honesta do potencial do vídeo (9-10 é raro).

Se as transcrições não tiverem falas suficientes de {pessoa} para um vídeo bom, devolva capitulos vazio."""

SCHEMA_COMPILADO = {
    "type": "object",
    "properties": {
        "capitulos": {"type": "array", "items": {
            "type": "object",
            "properties": {"fonte": {"type": "string"}, "inicio": {"type": "number"}, "fim": {"type": "number"},
                           "titulo": {"type": "string"}},
            "required": ["fonte", "inicio", "fim", "titulo"], "additionalProperties": False}},
        "miniatura": {"type": "array", "items": {"type": "string"}},
        "nota": {"type": "integer"}, "motivo": {"type": "string"}, "riscos": {"type": "string"},
        "gancho": {"type": "string"}, "titulo_youtube": {"type": "string"}, "legenda_tiktok": {"type": "string"},
        "descricao": {"type": "string"}, "hashtags": {"type": "array", "items": {"type": "string"}},
        "titulos_alternativos": {"type": "array", "items": {"type": "string"}},
        "comentario_pergunta": {"type": "string"},
        "comentario_opcoes": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["capitulos", "miniatura", "nota", "motivo", "riscos", "gancho", "titulo_youtube",
                 "legenda_tiktok", "descricao", "hashtags", "titulos_alternativos", "comentario_pergunta",
                 "comentario_opcoes"],
    "additionalProperties": False,
}


def analisar_compilado(pessoa: str, eps: list[dict], trs: list[dict], nicho: dict, cfg: dict) -> dict | None:
    """Escolhe os capítulos de um compilado de uma pessoa em várias fontes. None se não der um vídeo bom."""
    fmt = cfg["formatos"]["compilado"]
    est = nicho.get("compilado") or {}
    letras = "ABCDEFGHIJ"
    blocos = [f"<fonte letra=\"{letras[i]}\" titulo=\"{ep['titulo']}\">\n{_transcript_text(tr)}\n</fonte>"
              for i, (ep, tr) in enumerate(zip(eps, trs))]
    contexto = (f"Pessoa do compilado: {pessoa}\nNicho do canal: {nicho.get('descricao', '')}\n\n"
                "Transcrições (tempos em segundos, [início-fim] de cada frase):\n" + "\n\n".join(blocos))
    pedido = FORMATO_COMPILADO.format(
        pessoa=pessoa, k=len(eps), dmin_min=round(fmt["duracao_min_s"] / 60), dmax_min=round(fmt["duracao_max_s"] / 60),
        cmin=fmt["capitulos"]["min"], cmax=fmt["capitulos"]["max"], smin=fmt["capitulo_s"]["min"],
        smax=fmt["capitulo_s"]["max"], max_fonte_min=round(fmt["max_por_fonte_s"] / 60),
        palavras=", ".join(est.get("palavras_capitulo", ["Lição"])),
        exemplos_titulo=" / ".join(t.replace("{pessoa}", "Fulano") for t in est.get("exemplos_titulo", [])),
        exemplos_miniatura=" / ".join(" | ".join(m) for m in est.get("exemplos_miniatura", [])))
    motor = motor_ia(cfg)
    log.info("Analisando compilado de %s (%d fontes) via %s", pessoa, len(eps), motor)
    data = _chamar(contexto, pedido, cfg, schema=SCHEMA_COMPILADO)

    # valida: tempos reais, duração de cada capítulo, limite por fonte e total
    words = {letras[i]: all_words(tr) for i, tr in enumerate(trs)}
    por_fonte: dict[str, float] = {}
    partes, total = [], 0.0
    for c in data["capitulos"]:
        f = c["fonte"].strip().upper()[:1]
        if f not in words:
            continue
        s = _snap(c["inicio"], c["fim"], words[f], fmt["capitulo_s"]["max"] + 20)
        if not s or s[1] - s[0] < fmt["capitulo_s"]["min"] * 0.7:
            continue
        d = s[1] - s[0]
        if por_fonte.get(f, 0) + d > fmt["max_por_fonte_s"] or total + d > fmt["duracao_max_s"]:
            continue
        if any(p["_f"] == f and s[0] < p["fim"] and s[1] > p["inicio"] for p in partes):
            continue  # sobrepõe outro capítulo da mesma fonte
        partes.append({"_f": f, "inicio": s[0], "fim": s[1], "titulo": c["titulo"],
                       "episodio": eps[letras.index(f)]["id"]})
        por_fonte[f] = por_fonte.get(f, 0) + d
        total += d
    log.info("IA sugeriu %d capítulos, %d passaram (%.1f min)", len(data["capitulos"]), len(partes), total / 60)
    if len(partes) < fmt["capitulos"]["min"] or total < fmt["duracao_min_s"] * 0.8:
        return None
    for i, p in enumerate(partes):  # renumera os capítulos que sobraram (1, 2, 3...)
        p.pop("_f")
        palavra, _, resto = p["titulo"].partition(" ")
        if resto[:1].isdigit() and ":" in resto:
            p["titulo"] = f"{palavra} {i + 1}:{resto.split(':', 1)[1]}"
    mini = [m.strip().upper() for m in data["miniatura"] if m.strip()][:3]
    return {**{k: data[k] for k in ("nota", "motivo", "riscos", "gancho", "titulo_youtube", "legenda_tiktok",
                                    "descricao", "hashtags", "titulos_alternativos", "comentario_pergunta",
                                    "comentario_opcoes")},
            "partes": partes, "duracao": round(total, 1), "miniatura": (mini + ["", "", ""])[:3]}
