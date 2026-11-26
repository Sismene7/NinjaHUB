"""Limpeza de disco: apaga vídeos que não serão mais usados.

Nunca mexe em cortes em revisão, aprovados, publicando, com falha ou na fila de
refazer, nem em vídeos exportados que você ainda não marcou como postados.
A transcrição dos episódios fica (é pequena e serve para refazer cortes).
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from . import db, estado
from .config import CLIPS_DIR, DATA, EPISODES_DIR, EXPORTS_DIR, log

SOBRAS_EPISODIO = ("video.mp4", "video.*.part", "trecho_*", "sempausa_*", "*.part", "*.ytdl")


def _apagar(p: Path, conta: dict):
    try:
        if p.is_file():
            conta["bytes"] += p.stat().st_size
            p.unlink()
            conta["arquivos"] += 1
    except OSError as ex:
        log.warning("Não consegui apagar %s: %s", p, ex)


def _arquivos_do_corte(c: dict) -> list[Path]:
    base = CLIPS_DIR / f"corte_{c['id']}"
    return [Path(c["arquivo"]) if c.get("arquivo") else base.with_suffix(".mp4"),
            Path(c["thumb"]) if c.get("thumb") else base.with_suffix(".jpg"),
            base.with_suffix(".json")]


def _velho(iso: str | None, dias: int, agora: datetime) -> bool:
    try:
        return bool(iso) and datetime.fromisoformat(iso) < agora - timedelta(days=dias)
    except ValueError:
        return False


def limpar(cfg: dict, agora: datetime | None = None) -> dict:
    """Apaga o que já não serve. Devolve {"arquivos": n, "bytes": total}."""
    agora = agora or datetime.now()
    lim = cfg.get("limpeza", {})
    conta = {"arquivos": 0, "bytes": 0}

    # 1. cortes rejeitados há mais de N dias
    for c in db.q("SELECT * FROM cortes WHERE status = 'rejeitado' AND arquivo IS NOT NULL"):
        if _velho(c.get("decidido_em") or c.get("criado_em"), lim.get("rejeitados_dias", 7), agora):
            for p in _arquivos_do_corte(c):
                _apagar(p, conta)
            db.update("cortes", c["id"], arquivo=None, thumb=None)

    # 2. cortes publicados há mais de N dias, sem nada pendente para você postar
    for c in db.q("SELECT * FROM cortes WHERE status = 'publicado' AND arquivo IS NOT NULL"):
        resultado = json.loads(c["resultado"] or "{}")
        if any(r.get("manual") and not r.get("postado") for r in resultado.values()):
            continue
        if _velho(c.get("publicado_em") or c.get("agendado_para"), lim.get("publicados_dias", 30), agora):
            for p in _arquivos_do_corte(c):
                _apagar(p, conta)
            for r in resultado.values():
                if r.get("manual"):
                    _apagar(Path(r["manual"]), conta)
                    _apagar(Path(r["manual"]).with_suffix(".txt"), conta)
            db.update("cortes", c["id"], arquivo=None, thumb=None)

    # 3. sobras dos episódios (vídeo completo, trechos, downloads pela metade)
    if not estado.ocupada("rodada"):
        for pasta in EPISODES_DIR.iterdir() if EPISODES_DIR.exists() else []:
            if not pasta.is_dir():
                continue
            for padrao in SOBRAS_EPISODIO:
                for p in pasta.glob(padrao):
                    _apagar(p, conta)
            ep = db.one("SELECT status, criado_em FROM episodios WHERE id = ?", pasta.name)
            if not ep or ep["status"] in ("pronto", "ignorado") or (
                    ep["status"] == "erro" and _velho(ep["criado_em"], 7, agora)):
                for p in pasta.glob("audio.*"):
                    _apagar(p, conta)
    if conta["arquivos"]:
        log.info("Limpeza: %d arquivo(s), %.1f GB liberados", conta["arquivos"], conta["bytes"] / 1e9)
    return conta


def uso_disco() -> dict[str, int]:
    """Bytes usados por pasta de dados."""
    def soma(p: Path) -> int:
        return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.exists() else 0
    return {"episodios": soma(EPISODES_DIR), "cortes": soma(CLIPS_DIR), "exportar": soma(EXPORTS_DIR),
            "total": soma(DATA)}
