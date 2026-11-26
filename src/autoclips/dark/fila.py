"""Fila do canal dark: os vídeos pedidos na tela (tabela `videos_dark`) e o trabalhador que os produz.

Status: `roteiro` (IA vai escrever) → `revisar_roteiro` (você revisa) → `produzir` (na fila) → `produzindo`
→ `revisar` (vídeo pronto) → `aprovado` → `publicado`. Também `rejeitado` e `erro`.
Só um trabalho por vez (trava `dark`); a placa de vídeo é dividida com as rodadas de cortes (trava `gpu`).
"""
from __future__ import annotations

import json
import logging
import time
import traceback
from pathlib import Path

from .. import db, estado
from ..config import DATA, ROOT
from . import montar
from . import roteiro as rot

log = logging.getLogger("autoclips")

PASTA = DATA / "dark"
EDITAVEL = ("revisar_roteiro", "revisar", "erro")   # o roteiro pode ser mexido nesses status
CAMPOS_CENA = ("fala", "tipo", "titulo", "destaque", "valor", "legenda", "tom", "itens", "pontos", "busca_imagem",
               "checar")


# ---------------------------------------------------------------- consultas
def canais(cfg: dict) -> dict:
    return (cfg.get("dark") or {}).get("canais") or {}


def ativo(cfg: dict) -> bool:
    return bool(canais(cfg))


def video(vid: int) -> dict | None:
    v = db.one("SELECT * FROM videos_dark WHERE id = ?", vid)
    if v:
        v["roteiro_d"] = json.loads(v["roteiro"]) if v.get("roteiro") else None
        v["conferencia_d"] = json.loads(v["conferencia"]) if v.get("conferencia") else None
    return v


def lista(*status: str) -> list[dict]:
    marcas = ", ".join("?" for _ in status)
    return db.q(f"SELECT * FROM videos_dark WHERE status IN ({marcas}) ORDER BY id DESC", *status)


def contagem() -> dict:
    por = {r["status"]: r["n"] for r in db.q("SELECT status, COUNT(*) AS n FROM videos_dark GROUP BY status")}
    return {"roteiros": por.get("revisar_roteiro", 0), "revisar": por.get("revisar", 0),
            "fila": sum(por.get(s, 0) for s in ("roteiro", "produzir", "produzindo")),
            "erro": por.get("erro", 0), "aprovados": por.get("aprovado", 0)}


def pasta(v: dict) -> Path:
    if v.get("pasta"):
        p = Path(v["pasta"])
        return p if p.is_absolute() else ROOT / p
    return PASTA / f"{v['id']:04d}-{montar._slug(v.get('tema') or 'video')}"


def bloco_canal(v: dict, cfg: dict) -> dict:
    c = dict(canais(cfg).get(v["canal"]) or {})
    if v.get("voz"):
        c["voz"] = v["voz"]
    return c


# ---------------------------------------------------------------- pedidos da tela
def criar(canal: str, tema: str, minutos: float, fontes: str = "", voz: str = "") -> int:
    vid = db.run("INSERT INTO videos_dark (canal, tema, minutos, fontes, voz, status, criado_em) "
                 "VALUES (?, ?, ?, ?, ?, 'roteiro', ?)", canal, tema.strip(), minutos, fontes.strip(), voz, db.now())
    v = video(vid)
    db.update("videos_dark", vid, pasta=str(pasta(v)))
    return vid


def salvar_roteiro(vid: int, roteiro: dict):
    db.update("videos_dark", vid, roteiro=roteiro, titulo=roteiro.get("titulo_video", ""))


def fatos_pendentes(roteiro: dict) -> int:
    return sum(1 for cap in roteiro["capitulos"] for c in cap["cenas"] if c.get("checar") and not c.get("conferido"))


def produzir(vid: int, mesmo_sem_conferir: bool = False) -> str | None:
    """Manda para a fila de produção. Devolve um motivo se não puder."""
    v = video(vid)
    if not v or not v["roteiro_d"]:
        return "Este vídeo ainda não tem roteiro."
    if v["status"] not in EDITAVEL:
        return "Este vídeo já está na fila ou foi decidido."
    pend = fatos_pendentes(v["roteiro_d"])
    if pend and not mesmo_sem_conferir:
        return f"Faltam {pend} fato(s) para conferir."
    db.update("videos_dark", vid, status="produzir", erro=None)
    return None


def decidir(vid: int, status: str) -> bool:
    return db.update_se("videos_dark", vid, ("revisar",), status=status, decidido_em=db.now())


def nova_cena() -> dict:
    return {"fala": "", "tipo": "frase", "titulo": "", "destaque": "", "valor": "", "legenda": "", "tom": "",
            "itens": [], "pontos": [], "busca_imagem": "", "checar": ""}


def limpar_cena(c: dict) -> dict:
    """Garante todos os campos e tipos certos (dados vindos do formulário ou da IA)."""
    base = nova_cena()
    base.update({k: c.get(k, base[k]) for k in CAMPOS_CENA})
    base["itens"] = [str(i).strip() for i in base["itens"] if str(i).strip()]
    base["pontos"] = [{"rotulo": str(p.get("rotulo", "")).strip(), "valor": str(p.get("valor", "")).strip()}
                      for p in base["pontos"] if str(p.get("rotulo", "")).strip() or str(p.get("valor", "")).strip()]
    if c.get("conferido"):
        base["conferido"] = True
    if isinstance(c.get("imagem"), dict) and c["imagem"].get("arquivo"):
        base["imagem"] = c["imagem"]
    return base


# ---------------------------------------------------------------- andamento (tela) e parada
def andamento() -> dict | None:
    return estado.get("dark_andamento")


def _avisar(vid: int, frac: float, texto: str, inicio: float):
    estado.put("dark_andamento", {"id": vid, "frac": round(frac, 3), "texto": texto, "inicio": inicio,
                                  "agora": time.time()})


def pedir_parada(vid: int):
    estado.put("dark_parar", vid)


def _parada_pedida(vid: int) -> bool:
    return estado.get("dark_parar") == vid


# ---------------------------------------------------------------- trabalhador
def recuperar_interrompidos():
    """Produção cortada (tela fechada): volta para a fila; as cenas prontas ficam no cache."""
    db.execute("UPDATE videos_dark SET status = 'produzir' WHERE status = 'produzindo'")
    estado.apagar("dark_andamento")


def trabalhar(cfg: dict) -> bool:
    """Faz UM trabalho da fila (roteiro primeiro, depois produção). True se fez algo."""
    with estado.trava("dark", espera=0.2) as ok:
        if not ok:
            return False
        v = db.one("SELECT * FROM videos_dark WHERE status = 'roteiro' ORDER BY id LIMIT 1")
        if v:
            _escrever(v, cfg)
            return True
        v = db.one("SELECT * FROM videos_dark WHERE status = 'produzir' ORDER BY id LIMIT 1")
        if v:
            _produzir(v, cfg)
            return True
    return False


def _escrever(v: dict, cfg: dict):
    inicio = time.time()
    _avisar(v["id"], 0.05, "a IA está escrevendo o roteiro", inicio)
    try:
        estilo_arq = pasta(v) / "estilo.txt"
        estilo = estilo_arq.read_text(encoding="utf-8").strip() if estilo_arq.exists() else "padrao"
        r = rot.escrever(v["tema"], cfg, v["minutos"] or 5, v.get("fontes") or "", estilo=estilo)
        for cap in r["capitulos"]:
            cap["cenas"] = [limpar_cena(c) for c in cap["cenas"]]
        salvar_roteiro(v["id"], r)
        from . import imagens
        imagens.resolver(r, pasta(v), avisar=lambda f, t: _avisar(v["id"], 0.6 + 0.4 * f, t, inicio))
        salvar_roteiro(v["id"], r)
        db.update("videos_dark", v["id"], status="revisar_roteiro", erro=None)
    except Exception as ex:
        log.error("Dark %s: roteiro falhou: %s\n%s", v["id"], ex, traceback.format_exc())
        db.update("videos_dark", v["id"], status="erro", erro=f"Roteiro: {ex}")
    finally:
        estado.apagar("dark_andamento")


def _produzir(v: dict, cfg: dict):
    vid, inicio = v["id"], time.time()
    if not db.update_se("videos_dark", vid, ("produzir",), status="produzindo"):
        return
    estado.apagar("dark_parar")
    _avisar(vid, 0, "começando", inicio)
    try:
        r = json.loads(v["roteiro"])
        res = montar.produzir_pasta(pasta(v), r, cfg, bloco_canal(v, cfg),
                                    avisar=lambda f, t: _avisar(vid, f, t, inicio),
                                    parar=lambda: _parada_pedida(vid))
        salvar_roteiro(vid, r)  # a produção pode ter escolhido fotos que faltavam
        db.update("videos_dark", vid, status="revisar", duracao=round(res["duracao"], 1),
                  conferencia={**res["conferencia"], "capitulos": res["capitulos"],
                                                  "musicas": res.get("musicas", [])}, produzido_em=db.now(), erro=None)
    except montar.Parado:
        db.update("videos_dark", vid, status="revisar_roteiro", erro="Produção parada por você.")
    except Exception as ex:
        log.error("Dark %s: produção falhou: %s\n%s", vid, ex, traceback.format_exc())
        db.update("videos_dark", vid, status="erro", erro=f"Produção: {ex}")
    finally:
        estado.apagar("dark_andamento")
        estado.apagar("dark_parar")


# ---------------------------------------------------------------- ações de uma cena
def ouvir(v: dict, pos: tuple[int, int], cfg: dict) -> Path:
    """Gera (ou reaproveita) a voz de uma cena e devolve o .wav. O arquivo entra no cache da produção."""
    canal = bloco_canal(v, cfg)
    c = v["roteiro_d"]["capitulos"][pos[0]]["cenas"][pos[1]]
    motor, nome_voz = canal.get("motor_voz", "chatterbox"), canal.get("voz", "")
    arq = pasta(v) / "voz" / f"{montar._codigo_voz(c, motor, nome_voz)}.wav"
    if not arq.exists():
        arq.parent.mkdir(parents=True, exist_ok=True)
        from . import voz
        if motor == "chatterbox":
            with estado.esperar_trava("gpu"):
                audio = voz.falar_lote([c["fala"]], motor, nome_voz)[0]
        else:
            audio = voz.falar_lote([c["fala"]], motor, nome_voz)[0]
        voz.salvar(audio, arq)
    return arq


SYSTEM_CENA = rot.SYSTEM + " Agora você reescreve UMA cena de um roteiro já aprovado, mantendo o contexto."


def reescrever(v: dict, pos: tuple[int, int], pedido: str, cfg: dict) -> dict:
    r = v["roteiro_d"]
    cap = r["capitulos"][pos[0]]
    c = cap["cenas"][pos[1]]
    contexto = json.dumps({"titulo": r.get("titulo_video"), "contrato": r.get("contrato"),
                           "capitulo": cap["titulo"],
                           "cena_anterior": cap["cenas"][pos[1] - 1]["fala"] if pos[1] > 0 else "",
                           "cena_seguinte": cap["cenas"][pos[1] + 1]["fala"] if pos[1] + 1 < len(cap["cenas"]) else "",
                           "cena_atual": c}, ensure_ascii=False, indent=1)
    pedido = (f"Reescreva a cena_atual. Pedido: {pedido or 'deixe mais clara e mais curta'}.\n"
              "Mantenha as mesmas regras do roteiro (fala para voz sintética, números por extenso na fala, "
              "campos da tela curtos, `checar` quando houver fato a conferir). Devolva só a cena.")
    nova = rot._chamar(contexto, pedido, cfg, system=SYSTEM_CENA, schema=rot._CENA, esforco="medium")
    return limpar_cena(nova)
