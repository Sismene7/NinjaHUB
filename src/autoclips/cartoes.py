"""Cartões de número dos curtos: a IA sugere ("90% quebram em 5 anos") e aqui o Python confere.

Regra: o cartão só entra se TODO número do texto foi dito na fala, perto do instante que a IA indicou.
Números na transcrição vêm com algarismo ("90", "6,7") ou por extenso ("noventa", "dois mil"); os dois são
lidos. Na dúvida o cartão sai: melhor sem cartão do que com número errado.
"""
from __future__ import annotations

import re
import unicodedata

UNIDADES = {
    "zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7,
    "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13, "catorze": 14, "quatorze": 14,
    "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19, "vinte": 20, "trinta": 30,
    "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80, "noventa": 90, "cem": 100,
    "cento": 100, "duzentos": 200, "duzentas": 200, "trezentos": 300, "trezentas": 300, "quatrocentos": 400,
    "quatrocentas": 400, "quinhentos": 500, "quinhentas": 500, "seiscentos": 600, "seiscentas": 600,
    "setecentos": 700, "setecentas": 700, "oitocentos": 800, "oitocentas": 800, "novecentos": 900,
    "novecentas": 900,
}
MULTIPLOS = {"mil": 1_000, "milhao": 1_000_000, "milhoes": 1_000_000, "bilhao": 1_000_000_000,
             "bilhoes": 1_000_000_000, "trilhao": 10 ** 12, "trilhoes": 10 ** 12}
JANELA = (-2.0, 8.0)   # segundos em volta do instante da IA em que o número precisa ter sido dito
DURACAO = 2.5          # quanto tempo o cartão fica na tela
MAXIMO = 2             # cartões por corte


def _limpa(w: str) -> str:
    w = unicodedata.normalize("NFKD", w.lower())
    return re.sub(r"[^\w]", "", "".join(c for c in w if not unicodedata.combining(c)))


def digitos(txt: str) -> list[str]:
    """Números de um texto só com os algarismos: "R$ 4,2 bi e 90%" → ["42", "90"]."""
    return [re.sub(r"\D", "", n) for n in re.findall(r"\d+(?:[.,]\d+)*", txt)]


def numeros_na_fala(words: list[dict]) -> list[tuple[str, float]]:
    """(algarismos, tempo no episódio) de cada número dito. Junta pedaços ("6" ",7" → "67") e lê o extenso
    ("dois mil e vinte" → "2020"). Antes de "mil/milhões" também guarda o número sozinho ("quatro milhões" →
    "4" e "4000000"), porque a tela escreve "4 milhões"."""
    out: list[tuple[str, float]] = []
    pedaco, t_pedaco, anterior = "", None, ""   # número com algarismos em andamento e o último pedaço dele
    total = atual = 0
    t_ext, tem_ext = None, False           # número por extenso em andamento

    def fecha_extenso():
        nonlocal total, atual, t_ext, tem_ext
        if tem_ext:
            out.append((str(total + atual), t_ext))
        total = atual = 0
        t_ext, tem_ext = None, False

    for i, w in enumerate(words):
        bruto = w["w"].strip()
        t = w.get("o", w["s"])
        if re.search(r"\d", bruto):
            fecha_extenso()
            # "6" + ",7" (ou "6," + "7") é um número quebrado em dois pedaços; "90%," + "93%" são dois números
            continua = pedaco and (re.match(r"^[.,]\d", bruto) or (re.search(r"\d[.,]$", anterior)
                                                                     and bruto[:1].isdigit()))
            if pedaco and not continua:
                out.append((pedaco, t_pedaco))
                pedaco, t_pedaco = "", None
            pedaco += re.sub(r"\D", "", bruto)
            t_pedaco = t if t_pedaco is None else t_pedaco
            anterior = bruto
            continue
        if pedaco:
            out.append((pedaco, t_pedaco))
            pedaco, t_pedaco = "", None
        p = _limpa(bruto)
        if p in UNIDADES:
            atual += UNIDADES[p]
            t_ext = t if t_ext is None else t_ext
            tem_ext = True
        elif p in MULTIPLOS and (tem_ext or p == "mil"):
            if atual:
                out.append((str(atual), t_ext if t_ext is not None else t))
            total += (atual or 1) * MULTIPLOS[p]
            atual = 0
            t_ext = t if t_ext is None else t_ext
            tem_ext = True
        elif p == "e" and tem_ext and i + 1 < len(words) and _limpa(words[i + 1]["w"]) in UNIDADES:
            continue                       # "vinte e cinco"
        else:
            fecha_extenso()
    if pedaco:
        out.append((pedaco, t_pedaco))
    fecha_extenso()
    return out


def conferir(sugeridos: list[dict], words: list[dict]) -> list[dict]:
    """Só os cartões cujos números foram ditos perto do instante sugerido. Devolve [{texto, o}], com `o` = o
    instante (no episódio) em que o primeiro número do texto é dito; no máximo `MAXIMO`, a 3 s um do outro."""
    falados = numeros_na_fala(words)
    ok = []
    for c in sugeridos or []:
        texto = " ".join(str(c.get("texto") or "").split())[:60]
        try:
            t = float(c.get("tempo"))
        except (TypeError, ValueError):
            continue
        nums = digitos(texto)
        if not texto or not nums:
            continue                       # cartão é para número
        perto = [(d, tt) for d, tt in falados if t + JANELA[0] <= tt <= t + JANELA[1]]
        if not all(any(d == n for d, _ in perto) for n in nums):
            continue                       # algum número do cartão não foi dito ali
        o = min(tt for d, tt in perto if d == nums[0])
        if any(abs(o - x["o"]) < 3 for x in ok):
            continue
        ok.append({"texto": texto, "o": round(o, 2)})
        if len(ok) >= MAXIMO:
            break
    return ok
