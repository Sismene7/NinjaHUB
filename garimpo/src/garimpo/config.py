"""Lê config.yaml (afiliados, exportação, CTAs)."""
from __future__ import annotations

import urllib.parse

import yaml

from .modelos import RAIZ

PADRAO = {"afiliados": {"amazon": ""},
          "exportar": {"pasta": "data/exportar", "max_fotos": 10, "baixar_video": True},
          "video": {"voz": "pt-BR-FranciscaNeural", "velocidade": "+12%", "musica": "", "sfx": True},
          "cta": {"tiktok": "", "instagram": "Comenta {palavra} que eu te mando o link no Direct.", "shorts": "", "carrossel": "Link na bio"}}


def carregar() -> dict:
    arq = RAIZ / "config.yaml"
    d = yaml.safe_load(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    return {k: {**v, **(d.get(k) or {})} for k, v in PADRAO.items()}


def link_afiliado(fonte: str, url: str, cfg: dict | None = None) -> str:
    """Põe o seu ID de afiliado no link (Amazon: ?tag=). Sem ID, devolve o link limpo."""
    cfg = cfg or carregar()
    tag = (cfg["afiliados"].get(fonte) or "").strip()
    if fonte == "amazon":
        base = url.split("?")[0]
        return f"{base}?{urllib.parse.urlencode({'tag': tag})}" if tag else base
    return url
