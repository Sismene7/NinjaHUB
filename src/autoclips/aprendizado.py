"""A IA aprende com as suas escolhas.

Antes de cada análise, a IA recebe um resumo por nicho e formato: quantos cortes você aprova, os
motivos das rejeições, exemplos de títulos aprovados (os de mais views primeiro, quando o painel
tiver dados) e títulos que você reescreveu. O mesmo texto aparece na aba Resultados.
"""
from __future__ import annotations

import json
from collections import Counter

from . import db, ui

MOTIVOS = {
    "comeco": "começo fraco",
    "final": "termina mal",
    "contexto": "sem contexto",
    "tema": "tema fraco",
    "risco": "risco para o canal",
    "video": "vídeo ruim",
}
# o que a IA deve fazer diferente para cada motivo ("vídeo ruim" é da edição, não da escolha)
DICAS = {
    "comeco": "comece cada corte numa frase forte, nunca em resposta solta, cumprimento ou \"então\"",
    "final": "termine quando a ideia fecha: sem cortar a conclusão e sem emendar outro assunto",
    "contexto": "escolha trechos que se entendem sem o resto do episódio",
    "tema": "prefira os temas com mais apelo para o público deste canal",
    "risco": "seja mais conservador com falas e temas arriscados",
}
DECIDIDOS = ("aprovado", "publicando", "publicado", "falhou", "rejeitado")


def _json(texto) -> dict:
    try:
        return json.loads(texto) if texto else {}
    except ValueError:
        return {}


def _mais_vistos(nicho: str, formato: str) -> list[dict]:
    """Cortes do canal com mais views (dados do painel). Vazio se ainda não houver dados."""
    rows = db.q("SELECT c.id, c.titulo_youtube, MAX(m.views) AS views FROM cortes c"
                " JOIN metricas m ON m.corte_id = c.id WHERE c.nicho = ? AND COALESCE(c.formato, 'curto') = ?"
                " AND m.views IS NOT NULL GROUP BY c.id ORDER BY views DESC LIMIT 5", nicho, formato)
    return rows if len(rows) >= 3 else []


def resumo(nicho: str | None, formato: str, minimo: int = 6, janela: int = 80) -> str | None:
    """Texto para a IA, ou None enquanto houver poucas decisões para aprender."""
    if not nicho:
        return None
    marcas = ",".join("?" * len(DECIDIDOS))
    cortes = db.q(f"SELECT id, status, titulo_youtube, motivo_rejeicao, textos_ia FROM cortes"
                  f" WHERE nicho = ? AND COALESCE(formato, 'curto') = ? AND status IN ({marcas})"
                  f" AND decidido_em IS NOT NULL ORDER BY decidido_em DESC LIMIT ?",
                  nicho, formato, *DECIDIDOS, janela)
    if len(cortes) < minimo:
        return None
    aprovados = [c for c in cortes if c["status"] != "rejeitado"]
    rejeitados = [c for c in cortes if c["status"] == "rejeitado"]
    linhas = [f"Preferências do editor deste canal ({formato}), aprendidas com as últimas {len(cortes)} decisões:",
              f"- Aprovou {len(aprovados)} e rejeitou {len(rejeitados)}."]
    motivos = Counter(c["motivo_rejeicao"] for c in rejeitados if c["motivo_rejeicao"] in MOTIVOS)
    if motivos:
        linhas.append("- Motivos das rejeições: " + ", ".join(f"{MOTIVOS[m]} ({n})" for m, n in motivos.most_common())
                      + ".")
        linhas += [f"  → {DICAS[m]}." for m, _ in motivos.most_common(3) if m in DICAS]
    vistos = _mais_vistos(nicho, formato)
    exemplos = [c for c in (vistos or aprovados) if c["titulo_youtube"]][:5]
    if exemplos:
        cab = "- Títulos com mais views (siga o estilo, sem copiar):" if vistos else \
            "- Títulos aprovados (siga o estilo, sem copiar):"
        linhas.append(cab)
        linhas += [f"  • \"{c['titulo_youtube']}\"" + (f" ({ui.numero(c['views'])} views)" if c.get("views") else "")
                   for c in exemplos]
    reescritos = []
    for c in aprovados:
        da_ia = (_json(c["textos_ia"]).get("titulo_youtube") or "").strip()
        if da_ia and c["titulo_youtube"] and da_ia != c["titulo_youtube"].strip():
            reescritos.append((da_ia, c["titulo_youtube"].strip()))
    if reescritos:
        linhas.append("- Títulos que o editor reescreveu (o seu → o dele):")
        linhas += [f"  • \"{a}\" → \"{b}\"" for a, b in reescritos[:3]]
    if len(cortes) >= 10 and len(rejeitados) > len(aprovados):
        linhas.append("- O editor rejeita a maioria: seja mais exigente e devolva menos cortes, só os melhores.")
    return "\n".join(linhas)


def motivos_contagem(nicho: str | None = None) -> dict[str, int]:
    """Quantas rejeições por motivo (todas, ou de um nicho)."""
    sql = "SELECT motivo_rejeicao AS m, COUNT(*) AS n FROM cortes WHERE status = 'rejeitado' AND motivo_rejeicao IS NOT NULL"
    args = []
    if nicho:
        sql += " AND nicho = ?"
        args.append(nicho)
    return {r["m"]: r["n"] for r in db.q(sql + " GROUP BY motivo_rejeicao", *args) if r["m"] in MOTIVOS}
