"""Avisos que ficam no topo da tela até você marcar como visto (regra mudou, vídeo derrubado...)."""
from __future__ import annotations

from . import db, sistema
from .config import log

NIVEIS = ("info", "warn", "bad")


def criar(tipo: str, texto: str, nivel: str = "warn", link: str | None = None, ref: str | None = None,
          notificar: bool = True) -> int | None:
    """Cria um alerta. Com `ref`, não repete um alerta igual que ainda não foi visto."""
    if ref and db.one("SELECT id FROM alertas WHERE ref = ? AND visto_em IS NULL", ref):
        return None
    aid = db.run("INSERT INTO alertas (tipo, nivel, texto, link, ref, criado_em) VALUES (?,?,?,?,?,?)",
                 tipo, nivel if nivel in NIVEIS else "warn", texto, link, ref, db.now())
    (log.warning if nivel == "bad" else log.info)("Alerta: %s", texto)
    if notificar:
        sistema.notificar("AutoClips", texto)
    return aid


def abertos(limite: int = 20) -> list[dict]:
    return db.q("SELECT * FROM alertas WHERE visto_em IS NULL ORDER BY"
                " CASE nivel WHEN 'bad' THEN 0 WHEN 'warn' THEN 1 ELSE 2 END, id DESC LIMIT ?", limite)


def visto(aid: int | None = None):
    """Marca um alerta (ou todos) como visto."""
    if aid is None:
        db.execute("UPDATE alertas SET visto_em = ? WHERE visto_em IS NULL", db.now())
    else:
        db.execute("UPDATE alertas SET visto_em = ? WHERE id = ?", db.now(), aid)
