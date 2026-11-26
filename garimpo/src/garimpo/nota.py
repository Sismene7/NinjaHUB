"""Filtros duros e nota de validação (0–100) com classes A/B/C."""
from __future__ import annotations

import json
import math
import unicodedata
from datetime import date, timedelta

from .modelos import Nicho

DIAS_TRACAO = 7
CLASSES = [(75, "A"), (55, "B"), (0, "C")]


def _sem_acento(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def motivo_descarte(s: dict, titulo: str, f: dict) -> str | None:
    """Retorna o motivo se a oferta não passa nos filtros do nicho; None se passa.
    Campo que a fonte não informa (None) não reprova."""
    if s["preco"] == 0:
        return "sem preço (indisponível)"
    if s["preco"] is not None and not (f["preco_min"] <= s["preco"] <= f["preco_max"]):
        return f"preço R$ {s['preco']:.2f} fora da faixa"
    if s["vendidos"] is not None and s["vendidos"] < f["vendidos_min"]:
        return f"só {s['vendidos']} vendidos"
    if s["nota"] is not None and s["nota"] < f["nota_min"]:
        return f"nota {s['nota']:.1f}"
    if s["n_avaliacoes"] is not None and s["n_avaliacoes"] < f["avaliacoes_min"]:
        return f"só {s['n_avaliacoes']} avaliações"
    if s.get("compras_mes") is not None and s["compras_mes"] < f.get("compras_mes_min", 0):
        return f"só {s['compras_mes']} compras no mês"
    if s["comissao"] is not None and s["comissao"] < f["comissao_min"]:
        return f"comissão {s['comissao']:.0%}"
    t = _sem_acento(titulo)
    for p in f["bloquear"]:
        if _sem_acento(p) in t:
            return f"palavra bloqueada: {p}"
    return None


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def componentes(atual: dict, antigo: dict | None, max_vendidos: int, comissao: float | None,
                video: dict | None = None) -> dict:
    """Cada sinal de 0 a 1 (None = sem dado; não entra na conta)."""
    c: dict[str, float | None] = {}
    if atual["vendidos"]:
        c["vendas"] = _clamp(math.log10(atual["vendidos"] + 1) / math.log10(max(max_vendidos, 10) + 1))
    elif atual["posicao_rank"]:
        c["vendas"] = _clamp(1 - (atual["posicao_rank"] - 1) / 100)   # top 100 de mais vendidos
    else:
        c["vendas"] = None

    c["tracao"] = c["saturacao"] = None
    if antigo:
        if atual["vendidos"] is not None and antigo["vendidos"] is not None:
            cresc = (atual["vendidos"] - antigo["vendidos"]) / max(antigo["vendidos"], 1)
        elif atual["posicao_rank"] and antigo["posicao_rank"]:
            cresc = (antigo["posicao_rank"] - atual["posicao_rank"]) / 20   # subiu no ranking
        else:
            cresc = None
        if cresc is not None:
            c["tracao"] = _clamp(cresc / 0.5)            # +50% em 7 dias = nota cheia
            c["saturacao"] = 1.0 if cresc < 0 else 0.0   # caindo = penalidade

    if atual["nota"] is not None:
        conf = _clamp(math.log10((atual["n_avaliacoes"] or 0) + 1) / 3)   # 1.000 avaliações = confiança cheia
        c["satisfacao"] = _clamp(atual["nota"] - 4.0) * conf
    else:
        c["satisfacao"] = None

    if comissao is not None and atual["preco"]:
        c["comissao"] = _clamp(comissao * atual["preco"] / 15)   # R$ 15 por venda = nota cheia
    else:
        c["comissao"] = None
    c["multiloja"] = None   # fase 3
    c["video"] = None
    if video:
        # 100 mil views somadas no mês = nota cheia; nenhum vídeo = 0 (produto sem prova em vídeo)
        c["video"] = _clamp(math.log10((video["views_mes"] or 0) + 1) / 5)
        # 10+ vídeos novos do produto numa semana = mercado lotado
        sat = _clamp(((video["n_semana"] or 0) - 4) / 6)
        c["saturacao"] = max(c["saturacao"] or 0.0, sat) or c["saturacao"]
    return c


def calcular(comp: dict, pesos: dict) -> float:
    # "video" é bônus: soma até o peso dele, sem prejudicar produto que ainda não foi medido
    pos = {k: p for k, p in pesos.items() if p > 0 and k != "video" and comp.get(k) is not None}
    if not pos:
        return 0.0
    bruto = sum(comp[k] * p for k, p in pos.items()) / sum(pos.values()) * 100
    if comp.get("video"):
        bruto += comp["video"] * pesos.get("video", 0)
    for k, p in pesos.items():
        if p < 0 and comp.get(k):
            bruto += comp[k] * p
    return round(max(0.0, min(100.0, bruto)), 1)


def classe(nota: float, tem_historico: bool) -> str:
    if not tem_historico:
        return "observacao"
    return next(c for corte, c in CLASSES if nota >= corte)


def motivo_texto(s: dict, antigo: dict | None, comissao: float | None, video: dict | None = None) -> str:
    partes = []
    if s["vendidos"]:
        partes.append(f"{s['vendidos']:,} vendidos".replace(",", "."))
    if s.get("compras_mes"):
        partes.append(f"+{s['compras_mes']:,} compras no mês".replace(",", "."))
    if s["posicao_rank"]:
        partes.append(f"#{s['posicao_rank']} em mais vendidos")
    if antigo and s["vendidos"] is not None and antigo["vendidos"]:
        partes.append(f"{(s['vendidos'] - antigo['vendidos']) / antigo['vendidos']:+.0%} em {DIAS_TRACAO} dias")
    if s["nota"] is not None:
        partes.append(f"{s['nota']:.1f}★ ({s['n_avaliacoes'] or 0} avaliações)")
    if comissao is not None and s["preco"]:
        partes.append(f"R$ {comissao * s['preco']:.2f} de comissão")
    if video:
        views = f"{video['views_mes']:,}".replace(",", ".")
        partes.append(f"{video['n_mes']} vídeos no mês ({views} views), {video['n_semana']} na semana")
    return ", ".join(partes)


def classificar(con, nicho: Nicho, hoje: str | None = None) -> dict:
    """Aplica filtros e nota em todas as ofertas do nicho vistas hoje."""
    hoje = hoje or date.today().isoformat()
    limite_antigo = (date.fromisoformat(hoje) - timedelta(days=DIAS_TRACAO - 1)).isoformat()
    linhas = con.execute(
        """SELECT o.id, o.titulo, o.fonte, o.categoria, o.status, s.* FROM ofertas o
           JOIN snapshots s ON s.oferta_id = o.id AND s.data = ?
           WHERE o.nicho = ? AND o.status NOT IN ('escolhido', 'ignorado')""", (hoje, nicho.nome)).fetchall()
    max_vend = max([r["vendidos"] or 0 for r in linhas] or [0])
    resumo = {"A": 0, "B": 0, "C": 0, "observacao": 0, "descartado": 0}
    for r in linhas:
        s = dict(r)
        comissao = s["comissao"]
        if comissao is None:
            cp = nicho.comissao_padrao
            comissao = cp.get(f"{s['fonte']}:{s['categoria']}", cp.get(s["fonte"]))
        det = con.execute("SELECT compras_mes FROM detalhes WHERE oferta_id=? ORDER BY data DESC LIMIT 1",
                          (s["id"],)).fetchone()
        s["compras_mes"] = det[0] if det else None
        motivo = motivo_descarte({**s, "comissao": comissao}, s["titulo"] or "", nicho.filtros)
        if motivo:
            con.execute("UPDATE ofertas SET status='descartado', motivo_descarte=? WHERE id=?", (motivo, s["id"]))
            resumo["descartado"] += 1
            continue
        antigo = con.execute(
            "SELECT * FROM snapshots WHERE oferta_id=? AND data <= ? ORDER BY data DESC LIMIT 1",
            (s["id"], limite_antigo)).fetchone()
        antigo = dict(antigo) if antigo else None
        video = con.execute("SELECT * FROM videos WHERE oferta_id=? AND data <= ? ORDER BY data DESC LIMIT 1",
                            (s["id"], hoje)).fetchone()
        video = dict(video) if video else None
        comp = componentes(s, antigo, max_vend, comissao, video)
        n = calcular(comp, nicho.pesos)
        cl = classe(n, antigo is not None)
        detalhe = {"componentes": comp, "motivo": motivo_texto(s, antigo, comissao, video)}
        con.execute("INSERT OR REPLACE INTO notas (oferta_id, data, nota, classe, detalhe) VALUES (?,?,?,?,?)",
                    (s["id"], hoje, n, cl, json.dumps(detalhe, ensure_ascii=False)))
        con.execute("UPDATE ofertas SET status=?, motivo_descarte=NULL WHERE id=?", (cl, s["id"]))
        resumo[cl] += 1
    con.commit()
    return resumo
