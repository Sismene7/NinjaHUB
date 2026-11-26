"""Estado compartilhado entre a tela e os comandos do terminal (ex.: `autoclips rodar` pelo chat).

- Travas em arquivo: só uma rodada e só uma publicação por vez, mesmo em processos
  diferentes. O sistema solta a trava sozinho se o processo morrer.
- Tabela `estado`: progresso da rodada, pedido de parada e horários já rodados.
"""
from __future__ import annotations

import fcntl
import json
import os
import time
from contextlib import contextmanager

from . import db
from .config import DATA

TRAVAS = {"rodada": DATA / "rodada.lock", "publicacao": DATA / "publicacao.lock", "busca": DATA / "busca.lock",
          "gpu": DATA / "gpu.lock", "dark": DATA / "dark.lock"}


@contextmanager
def trava(nome: str, espera: float = 1.0):
    """Pega a trava `nome` e entrega True; entrega False se outro processo (ou thread) já tem.

    `espera` cobre o instante em que a tela confere a trava ao mesmo tempo.
    """
    f = open(TRAVAS[nome], "a+")
    try:
        fim = time.monotonic() + espera
        while True:
            try:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= fim:
                    yield False
                    return
                time.sleep(0.05)
        try:
            f.seek(0)
            f.truncate()
            f.write(str(os.getpid()))
            f.flush()
            yield True
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    finally:
        f.close()


@contextmanager
def esperar_trava(nome: str, aviso=None, intervalo: float = 5.0):
    """Espera a trava `nome` ficar livre (ex.: a placa de vídeo) e segura enquanto o bloco roda.

    `aviso()` é chamado uma vez se precisar esperar (ex.: mostrar "aguardando a placa" na tela)."""
    avisou = False
    while True:
        with trava(nome, espera=0.2) as ok:
            if ok:
                yield
                return
        if aviso and not avisou:
            aviso()
            avisou = True
        time.sleep(intervalo)


def ocupada(nome: str) -> bool:
    """True se há uma rodada (ou publicação) em andamento em qualquer processo."""
    with trava(nome, espera=0.15) as ok:
        return not ok


# ---------------------------------------------------------------- chave/valor
def get(chave: str, padrao=None):
    r = db.one("SELECT valor FROM estado WHERE chave = ?", chave)
    if not r or r["valor"] is None:
        return padrao
    try:
        return json.loads(r["valor"])
    except ValueError:
        return padrao


def put(chave: str, valor):
    db.run("INSERT INTO estado (chave, valor, atualizado_em) VALUES (?,?,?) "
           "ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor, atualizado_em = excluded.atualizado_em",
           chave, json.dumps(valor, ensure_ascii=False), db.now())


def apagar(chave: str):
    db.execute("DELETE FROM estado WHERE chave = ?", chave)


# ---------------------------------------------------------------- progresso da rodada
def iniciar_progresso(tipo: str = "rodada"):
    put("progresso", {"tipo": tipo, "pid": os.getpid(), "inicio": db.now(), "etapa": "começando"})


def progresso(**campos):
    """Atualiza campos do progresso (ex.: etapa='transcrevendo')."""
    p = get("progresso") or {}
    p.update(campos)
    p["atualizado_em"] = db.now()
    put("progresso", p)


def ler_progresso() -> dict | None:
    """Progresso da rodada em andamento, ou None se nada está rodando."""
    if not ocupada("rodada"):
        return None
    return get("progresso") or {"tipo": "rodada", "etapa": "em andamento"}


def limpar_progresso():
    apagar("progresso")


# ---------------------------------------------------------------- parada
def pedir_parada(sim: bool = True):
    if sim:
        put("parar", True)
    else:
        apagar("parar")


def parada_pedida() -> bool:
    return bool(get("parar"))
