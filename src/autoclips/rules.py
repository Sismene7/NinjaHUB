"""Regras de cortes: descobre se um podcast libera, proíbe ou paga por cortes.

Lê a descrição do canal e dos episódios procurando frases comuns.
O resultado é uma evidência, não uma garantia: na dúvida o podcast fica
como "desconhecido" e não entra no pipeline.
"""
from __future__ import annotations

import re

from .config import ALLOWED_PERMISSIONS

ALLOWED = ALLOWED_PERMISSIONS
PERMISSOES = ["desconhecido", "liberado", "parceria", "campanha", "proibido"]

PROIBIDO = [
    r"proibid[oa]s?\s+(?:os\s+|a\s+)?(?:cortes|clipes|reuploads?|reprodu[cç][aã]o)",
    r"n[aã]o\s+(?:autorizamos|permitimos|liberamos|aceitamos)\s+(?:os\s+|nenhum\s+)?(?:cortes|clipes)",
    r"(?:cortes|clipes)\s+(?:s[aã]o\s+|est[aã]o\s+)?(?:proibid|n[aã]o\s+(?:s[aã]o\s+|est[aã]o\s+)?(?:liberad|autorizad|permitid))",
    r"sem\s+autoriza[cç][aã]o\s+(?:para|pra)\s+(?:cortes|clipes)",
]
CAMPANHA = [
    r"content\s+rewards", r"whop\.com", r"campanha\s+de\s+cortes",
    r"(?:ganhe|receba|pagamos)\s+.{0,40}(?:por\s+(?:mil|1k|1\.000)\s+views|cortes)",
    r"programa\s+de\s+(?:cortes|clipadores|clippers)",
]
LIBERADO = [
    r"(?:cortes|clipes)\s+(?:s[aã]o\s+|est[aã]o\s+)?(?:liberad|autorizad|permitid)",
    r"liberad[oa]s?\s+(?:para|pra)\s+(?:fazer\s+)?(?:cortes|clipes)",
    r"(?:autorizamos|liberamos|permitimos)\s+(?:os\s+)?(?:cortes|clipes)",
    r"pode(?:m)?\s+(?:fazer\s+)?(?:cortes|clipes|cortar)",
    r"fa[cç]a\s+(?:seus|os\s+seus)\s+(?:cortes|clipes)",
    r"cortes\s+livres",
]


def _search(patterns, text):
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            a, b = max(0, m.start() - 60), min(len(text), m.end() + 60)
            return text[a:b].replace("\n", " ").strip()
    return None


def detect(*texts: str) -> tuple[str, str | None]:
    """Retorna (permissao, trecho_de_evidencia). Proibição sempre vence."""
    text = "\n".join(t for t in texts if t)
    for status, patterns in (("proibido", PROIBIDO), ("campanha", CAMPANHA), ("liberado", LIBERADO)):
        ev = _search(patterns, text)
        if ev:
            return status, ev
    return "desconhecido", None


def effective(podcast: dict) -> str:
    """Permissão que vale: a que você configurou manda; se não houver, a detectada."""
    cfg = podcast.get("permissao_config") or "desconhecido"
    if cfg != "desconhecido":
        return cfg
    return podcast.get("permissao_detectada") or "desconhecido"


def allowed(podcast: dict) -> bool:
    return effective(podcast) in ALLOWED_PERMISSIONS


def episode_blocked(description: str) -> str | None:
    """Um episódio específico pode proibir cortes mesmo com o canal liberado."""
    status, ev = detect(description)
    return ev if status == "proibido" else None
