"""DLC Garimpo: a tela de produtos do módulo ../garimpo dentro do AutoClips (aba "Produtos").

O Garimpo continua um programa separado (ambiente Python próprio, servidor na porta 8766).
O AutoClips só: detecta a pasta, liga o servidor se precisar e repassa as páginas, que vêm
"embutidas" (só o miolo, já com as cores do AutoClips) e com os endereços em /produtos/...
Sem a pasta, nada aparece e o AutoClips funciona como sempre.
"""
from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path

import requests

from .config import load, log

PREFIXO = "/produtos"
_RAIZ = Path(__file__).resolve().parents[2]
_processo: subprocess.Popen | None = None


def _cfg() -> dict:
    g = load().get("garimpo") or {}
    return {"pasta": g.get("pasta", "../garimpo"), "porta": int(g.get("porta", 8766)),
            "ativo": g.get("ativo", True)}


def pasta() -> Path:
    return (_RAIZ / _cfg()["pasta"]).resolve()


def instalado() -> bool:
    c = _cfg()
    return bool(c["ativo"]) and (pasta() / "pyproject.toml").exists() and (pasta() / "src" / "garimpo").exists()


def base() -> str:
    return f"http://127.0.0.1:{_cfg()['porta']}"


def no_ar() -> bool:
    try:
        return requests.get(base() + "/saude", timeout=1.5).json().get("app") == "garimpo"
    except Exception:
        return False


def garantir_servidor(espera: float = 25) -> bool:
    """Liga `garimpo tela` em segundo plano se ainda não estiver rodando."""
    global _processo
    if no_ar():
        return True
    if not instalado() or not shutil.which("uv"):
        return False
    if _processo is None or _processo.poll() is not None:
        logs = pasta() / "data"
        logs.mkdir(exist_ok=True)
        saida = open(logs / "tela.log", "a")
        _processo = subprocess.Popen(
            ["uv", "run", "-q", "--project", str(pasta()), "garimpo", "tela", "--porta", str(_cfg()["porta"])],
            cwd=pasta(), stdout=saida, stderr=subprocess.STDOUT, start_new_session=True)
        log.info("Garimpo: servidor ligado (porta %s)", _cfg()["porta"])
    fim = time.time() + espera
    while time.time() < fim:
        if no_ar():
            return True
        time.sleep(0.5)
    return False


def repassar(caminho: str, metodo: str, args, form, cabecalhos) -> requests.Response:
    """Envia o pedido para o Garimpo pedindo a versão embutida."""
    h = {"X-Garimpo-Embed": "1", "X-Garimpo-Prefixo": PREFIXO}
    if cabecalhos.get("X-Requested-With"):
        h["X-Requested-With"] = cabecalhos["X-Requested-With"]
    return requests.request(metodo, base() + "/" + caminho.lstrip("/"), params=args, data=form, headers=h,
                            timeout=900, allow_redirects=False)


def produto_do_corte(corte: dict) -> dict | None:
    """Produto citado no corte (já calculado por publish.produto_citado), para a revisão."""
    import json
    try:
        p = json.loads(corte.get("produto") or "null")
    except ValueError:
        return None
    return p or None
