"""Teste de vendas: registro dos posts e regra de decisão das 3 semanas.

Regras (por produto, somando os posts):
- views >= 500 e cliques >= 1% das views        -> "fazer vídeo" (vencedor)
- views >= 500 e cliques < 0,3% das views       -> "trocar produto"
- 3+ posts com números e menos de 300 views no total -> "rever gancho/conta" (problema não é o produto)
- senão                                         -> "coletando"
Sem cliques medidos, usa comentários "LINK" (>= 5 por mil views) como sinal de interesse.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

PLATAFORMAS = {"instagram": "Instagram", "tiktok": "TikTok", "shorts": "YouTube Shorts"}
FORMATOS = {"carrossel": "Carrossel", "video": "Vídeo"}
CAMPOS = ("views", "retencao", "comentarios", "cliques", "vendas")


def registrar(con, oferta_id: int, plataforma: str, formato: str, gancho: int | None, url: str = "",
              dia: str | None = None) -> int:
    if plataforma not in PLATAFORMAS or formato not in FORMATOS:
        raise ValueError("plataforma ou formato inválido")
    cur = con.execute("INSERT INTO posts (oferta_id, data, plataforma, formato, gancho, url) VALUES (?,?,?,?,?,?)",
                      (oferta_id, dia or date.today().isoformat(), plataforma, formato, gancho, url.strip() or None))
    con.commit()
    return cur.lastrowid


def _num(v, tipo=int):
    if v in (None, ""):
        return None
    v = str(v).strip().replace(".", "").replace(",", ".") if tipo is int else str(v).strip().replace(",", ".").rstrip("%")
    try:
        return tipo(float(v))
    except ValueError:
        return None


def atualizar_numeros(con, post_id: int, dados: dict) -> None:
    valores = {c: _num(dados.get(c), float if c == "retencao" else int) for c in CAMPOS}
    con.execute(f"UPDATE posts SET {', '.join(f'{c}=?' for c in CAMPOS)}, numeros_em=? WHERE id=?",
                (*valores.values(), datetime.now().isoformat(timespec="seconds"), post_id))
    con.commit()


def apagar(con, post_id: int) -> None:
    con.execute("DELETE FROM posts WHERE id=?", (post_id,))
    con.commit()


def posts_do_produto(con, oferta_id: int) -> list[dict]:
    return [dict(r) for r in con.execute("SELECT * FROM posts WHERE oferta_id=? ORDER BY data DESC, id DESC", (oferta_id,))]


def veredito(views: int, cliques: int | None, comentarios: int | None, posts_com_numeros: int) -> tuple[str, str]:
    """(texto, tipo) com tipo em bom | ruim | alerta | neutro."""
    if posts_com_numeros >= 3 and views < 300:
        return "rever gancho/conta", "alerta"
    if views >= 500:
        if cliques is not None:
            taxa = (cliques or 0) / views
            if taxa >= 0.01:
                return "fazer vídeo", "bom"
            if taxa < 0.003:
                return "trocar produto", "ruim"
        elif comentarios is not None:
            if comentarios / views * 1000 >= 5:
                return "fazer vídeo", "bom"
            return "trocar produto", "ruim"
    return "coletando", "neutro"


def resumo(con, nicho: str | None = None) -> dict:
    """Tabela do painel: por produto (com linhas por gancho) + totais + pendências."""
    filtro, args = ("AND o.nicho = ?", (nicho,)) if nicho else ("", ())
    linhas = [dict(r) for r in con.execute(
        f"""SELECT p.*, o.titulo, o.nicho, o.imagem FROM posts p JOIN ofertas o ON o.id = p.oferta_id
            WHERE 1=1 {filtro} ORDER BY p.data""", args)]
    produtos: dict[int, dict] = {}
    for p in linhas:
        prod = produtos.setdefault(p["oferta_id"], {"id": p["oferta_id"], "titulo": p["titulo"], "imagem": p["imagem"],
                                                    "nicho": p["nicho"], "ganchos": {}, "posts": 0})
        prod["posts"] += 1
        for alvo in (prod, prod["ganchos"].setdefault(p["gancho"], {"posts": 0})):
            if alvo is not prod:
                alvo["posts"] += 1
            for c in ("views", "comentarios", "cliques", "vendas"):
                if p[c] is not None:
                    alvo[c] = alvo.get(c, 0) + p[c]
            if p["retencao"] is not None:
                alvo.setdefault("_ret", []).append(p["retencao"])
            if p["numeros_em"]:
                alvo["com_numeros"] = alvo.get("com_numeros", 0) + 1
    for prod in produtos.values():
        for alvo in (prod, *prod["ganchos"].values()):
            v = alvo.get("views", 0)
            alvo["retencao"] = sum(alvo["_ret"]) / len(alvo["_ret"]) if alvo.get("_ret") else None
            alvo["cliques_mil"] = (alvo["cliques"] / v * 1000) if v and alvo.get("cliques") is not None else None
            alvo["coment_mil"] = (alvo["comentarios"] / v * 1000) if v and alvo.get("comentarios") is not None else None
            alvo["veredito"] = veredito(v, alvo.get("cliques"), alvo.get("comentarios"), alvo.get("com_numeros", 0))
    limite = (date.today() - timedelta(days=2)).isoformat()
    sem_numeros = [p for p in linhas if not p["numeros_em"] and p["data"] <= limite]
    ordem = {"bom": 0, "neutro": 1, "alerta": 2, "ruim": 3}
    lista = sorted(produtos.values(), key=lambda x: (ordem[x["veredito"][1]], -x.get("views", 0)))
    total = {"posts": len(linhas), "views": sum(p["views"] or 0 for p in linhas),
             "cliques": sum(p["cliques"] or 0 for p in linhas), "vendas": sum(p["vendas"] or 0 for p in linhas),
             "inicio": linhas[0]["data"] if linhas else None}
    return {"produtos": lista, "total": total, "sem_numeros": sem_numeros}
