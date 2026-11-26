"""Vigia: avisa (e protege o canal) quando um podcast muda a regra de cortes ou um vídeo é derrubado.

- A cada 3 dias relê a descrição dos podcasts acompanhados. Se um passar a proibir cortes, ele
  fica "pausado" (sai das rodadas) e os cortes dele que estavam agendados voltam para revisão.
- Junto com a coleta do painel, vídeos rejeitados, removidos ou bloqueados viram alerta. Se o
  motivo for direitos autorais, o podcast também é pausado.
"""
from __future__ import annotations

import json

from . import alertas, db, discover, rules
from .config import log

MOTIVOS_DIREITOS = ("copyright", "claim", "legal", "trademark")


def pausar_podcast(pid: int, motivo: str) -> int:
    """Tira o podcast das rodadas e devolve para revisão os cortes dele que estavam agendados."""
    p = db.one("SELECT * FROM podcasts WHERE id = ?", pid)
    if not p or p["status"] == "pausado":
        return 0
    db.update("podcasts", pid, status="pausado", pausa_motivo=motivo)
    retidos = 0
    for c in db.q("SELECT c.id, c.analise FROM cortes c JOIN episodios e ON e.id = c.episodio_id"
                  " WHERE e.podcast_id = ? AND c.status = 'aprovado'", pid):
        analise = json.loads(c["analise"] or "{}")
        analise.setdefault("alertas", []).insert(0, f"o podcast foi pausado: {motivo}. Confira antes de aprovar")
        if db.update_se("cortes", c["id"], ("aprovado",), status="revisar", agendado_para=None, decidido_em=None,
                        analise=analise):
            retidos += 1
    texto = f"{p['nome']} foi pausado: {motivo}."
    if retidos:
        texto += f" {retidos} corte(s) agendado(s) voltaram para revisão."
    alertas.criar("regra", texto, "bad", "/ajustes/podcasts?ver=pausado", ref=f"pausa:{pid}")
    return retidos


def checar_regras(cfg: dict) -> dict:
    """Relê a descrição dos podcasts acompanhados e reage a mudanças na regra de cortes."""
    min_dur = cfg["limites"]["duracao_minima_episodio_min"] * 60
    resumo = {"lidos": 0, "pausados": 0, "falhas": 0}
    for p in db.q("SELECT * FROM podcasts WHERE status = 'acompanhando'"):
        try:
            info = discover._avaliar_canal(p["canal_url"], min_dur)
        except Exception as ex:
            log.warning("Vigia: não consegui ler %s: %s", p["nome"], ex)
            resumo["falhas"] += 1
            continue
        resumo["lidos"] += 1
        primeira = not p.get("vigia_em")  # primeira leitura da vigia: ainda não dá para dizer que mudou
        antes, agora = p.get("permissao_detectada") or "desconhecido", info["permissao_detectada"]
        db.update("podcasts", p["id"], permissao_detectada=agora, evidencia=info["evidencia"],
                  media_views=info["media_views"] or p.get("media_views"), seguidores=info["seguidores"],
                  atualizado_em=db.now(), vigia_em=db.now())
        if agora == "proibido" and antes != "proibido" and rules.allowed(p):
            if primeira:  # primeira leitura: avisa em vez de pausar (pode ser um aviso genérico de direitos)
                alertas.criar("regra", f"A descrição de {p['nome']} parece proibir cortes: “{info['evidencia']}”. "
                              "Ele continua acompanhado porque você confirmou a liberação; confira a regra.",
                              "warn", "/ajustes/podcasts", ref=f"confira:{p['id']}")
            else:
                pausar_podcast(p["id"], f"a descrição agora diz “{info['evidencia']}”")
                resumo["pausados"] += 1
        elif agora == "campanha" and antes != "campanha":
            alertas.criar("regra", f"{p['nome']} parece ter aberto uma campanha de cortes: “{info['evidencia']}”",
                          "info", "/ajustes/podcasts", ref=f"campanha:{p['id']}")
    log.info("Vigia de regras: %(lidos)d podcast(s) lidos, %(pausados)d pausado(s), %(falhas)d falha(s)", resumo)
    return resumo


def derrubado(corte_id: int, plataforma: str, motivo: str) -> bool:
    """Registra que um vídeo publicado saiu do ar. Devolve True se era novidade."""
    c = db.one("SELECT c.*, e.podcast_id, p.nome AS podcast FROM cortes c JOIN episodios e ON e.id = c.episodio_id"
               " JOIN podcasts p ON p.id = e.podcast_id WHERE c.id = ?", corte_id)
    if not c:
        return False
    resultado = json.loads(c["resultado"] or "{}")
    r = resultado.get(plataforma) or {}
    if r.get("derrubado"):
        return False
    r["derrubado"] = {"motivo": motivo, "em": db.now()}
    resultado[plataforma] = r
    db.update("cortes", corte_id, resultado=resultado)
    nome = {"youtube": "YouTube", "tiktok": "TikTok"}.get(plataforma, plataforma)
    alertas.criar("derrubada", f"{nome}: “{c['titulo_youtube']}” ({c['podcast']}) saiu do ar: {motivo}.", "bad",
                  "/postar/publicados", ref=f"derrubada:{corte_id}:{plataforma}")
    if any(m in motivo.lower() for m in MOTIVOS_DIREITOS):
        pausar_podcast(c["podcast_id"], f"um corte foi derrubado por direitos autorais no {nome}")
    return True
