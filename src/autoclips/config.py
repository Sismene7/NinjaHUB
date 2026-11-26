"""Carrega config.yaml, .env e define as pastas do projeto."""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(os.environ.get("AUTOCLIPS_HOME", Path(__file__).resolve().parents[2]))
CONFIG_PATH = ROOT / "config.yaml"
DATA = ROOT / "data"
EPISODES_DIR = DATA / "episodios"
CLIPS_DIR = DATA / "cortes"
EXPORTS_DIR = DATA / "exportar"
SECRETS = ROOT / "secrets"
MODELS = ROOT / "models"
DB_PATH = DATA / "autoclips.db"
LOG_PATH = DATA / "autoclips.log"
FACE_MODEL = MODELS / "face_detection_yunet_2023mar.onnx"

for d in (DATA, EPISODES_DIR, CLIPS_DIR, EXPORTS_DIR, SECRETS):
    d.mkdir(parents=True, exist_ok=True)

load_dotenv(ROOT / ".env")

ALLOWED_PERMISSIONS = {"liberado", "parceria", "campanha"}

SISTEMA = "mac" if sys.platform == "darwin" else "linux"


def por_sistema(valor):
    """Valores do config.yaml podem ser separados por sistema: {mac: ..., linux: ...}."""
    if isinstance(valor, dict) and SISTEMA in valor:
        return valor[SISTEMA]
    return valor


def primeiro_existente(caminhos) -> str:
    """Aceita um caminho ou uma lista e devolve o primeiro que existe no computador."""
    lista = [os.path.expanduser(c) for c in ([caminhos] if isinstance(caminhos, str) else caminhos)]
    return next((c for c in lista if Path(c).exists()), lista[0])


def load() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if "whisper_modelo" in cfg:
        cfg["whisper_modelo"] = por_sistema(cfg["whisper_modelo"])
    if (cfg.get("edicao") or {}).get("fonte"):
        cfg["edicao"]["fonte"] = primeiro_existente(cfg["edicao"]["fonte"])
    cfg.setdefault("nichos", {})
    for nicho in cfg["nichos"].values():
        nicho.setdefault("podcasts", [])
        nicho.setdefault("buscas", [])
        nicho.setdefault("hashtags", [])
        nicho.setdefault("contas", {})
        nicho.setdefault("formatos", ["curto"])
    cfg.setdefault("formatos", {"curto": {"orientacao": "vertical", "duracao_min_s": 30, "duracao_max_s": 90,
                                          "max_por_episodio": 8}})
    hp = cfg["agenda"].get("horarios_postagem")
    if isinstance(hp, list):  # formato antigo: uma lista só
        cfg["agenda"]["horarios_postagem"] = {"curto": hp, "longo": hp[-1:]}
    limpeza = cfg.setdefault("limpeza", {}) or {}
    limpeza.setdefault("rejeitados_dias", 7)
    limpeza.setdefault("publicados_dias", 30)
    cfg["limpeza"] = limpeza
    mon = cfg.get("monetizacao") or {}
    mon.setdefault("youtube", {"inscritos": 1000, "views_shorts_90d": 10_000_000, "horas_longos_12m": 4000})
    mon.setdefault("tiktok", {"seguidores": 10_000, "views_30d": 100_000})
    cfg["monetizacao"] = mon
    cfg.setdefault("edicao", {})
    dark = cfg.get("dark") or {}
    dark.setdefault("canais", {})
    for canal in dark["canais"].values():
        canal.setdefault("canal", "@canaldark")
        canal.setdefault("minutos", 5)
        canal.setdefault("motor_voz", "chatterbox")
        canal.setdefault("voz", "")
        canal.setdefault("cores", {})
        canal.setdefault("contas", {})
    cfg["dark"] = dark
    return cfg


def setup_logging() -> logging.Logger:
    log = logging.getLogger("autoclips")
    if log.handlers:
        return log
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S")
    for h in (logging.StreamHandler(), logging.FileHandler(LOG_PATH, encoding="utf-8")):
        h.setFormatter(fmt)
        log.addHandler(h)
    return log


log = setup_logging()
