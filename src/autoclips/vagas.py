"""Agenda inteligente de postagem.

- Ao aprovar, a vaga escolhida evita dois cortes do mesmo episódio em seguida e prefere alternar
  podcasts (olha as próximas vagas livres, não só a primeira).
- "Reorganizar" redistribui os agendados de um canal nos mesmos horários para espalhar episódios
  e podcasts.
- Com dados do painel, sugere os horários de postagem que mais rendem.
"""
from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import datetime, timedelta

from . import db

OCUPA_VAGA = ("aprovado", "publicando", "publicado", "falhou")
OLHAR_VAGAS = 6  # quantas vagas livres considerar ao escolher


def _ocupados(nicho: str, formato: str, exceto: int | None = None) -> dict[str, dict]:
    """horário → corte (episódio e podcast) já agendado ou publicado nesse canal."""
    marcas = ",".join("?" * len(OCUPA_VAGA))
    rows = db.q("SELECT c.id, c.agendado_para, c.episodio_id, e.podcast_id FROM cortes c"
                " JOIN episodios e ON e.id = c.episodio_id WHERE c.nicho = ? AND COALESCE(c.formato, 'curto') = ?"
                f" AND c.status IN ({marcas}) AND c.agendado_para IS NOT NULL", nicho, formato, *OCUPA_VAGA)
    return {r["agendado_para"]: r for r in rows if r["id"] != exceto}


def _grade(cfg: dict, formato: str, dias: int = 60, antes: int = 2) -> list[str]:
    """Todas as vagas de postagem em ordem (de 2 dias atrás até 60 dias à frente)."""
    hp = cfg["agenda"]["horarios_postagem"]
    horarios = sorted(hp.get(formato) or hp.get("curto") or ["12:00"])
    agora = datetime.now()
    out = []
    for dia in range(-antes, dias):
        d = (agora + timedelta(days=dia)).date()
        for h in horarios:
            hh, mm = (int(x) for x in h.split(":"))
            out.append(datetime(d.year, d.month, d.day, hh, mm).isoformat(timespec="seconds"))
    return out


def _custo(corte: dict, vizinhos: list[dict]) -> int:
    custo = 0
    for v in vizinhos:
        if v["episodio_id"] == corte["episodio_id"]:
            custo += 10  # mesmo episódio em seguida: evita
        elif v["podcast_id"] == corte["podcast_id"]:
            custo += 3   # mesmo podcast em seguida: melhor alternar
    return custo


def proxima_vaga(nicho: str, cfg: dict, formato: str = "curto", corte_id: int | None = None) -> str:
    """Próximo horário de postagem livre para o nicho e formato (cada nicho é uma conta).

    Com `corte_id`, escolhe entre as próximas vagas livres a que não fica colada (vaga
    vizinha na grade) a outro corte do mesmo episódio ou do mesmo podcast.
    """
    ocupados = _ocupados(nicho, formato, exceto=corte_id)
    grade = _grade(cfg, formato)
    agora = datetime.now()
    agora_iso = agora.isoformat(timespec="seconds")
    livres = [i for i, iso in enumerate(grade) if iso > agora_iso and iso not in ocupados][:OLHAR_VAGAS]
    if not livres:
        return (agora + timedelta(hours=1)).isoformat(timespec="seconds")
    corte = corte_id and db.one("SELECT c.episodio_id, e.podcast_id FROM cortes c"
                                " JOIN episodios e ON e.id = c.episodio_id WHERE c.id = ?", corte_id)
    if not corte:
        return grade[livres[0]]

    def custo(i):
        return _custo(corte, [ocupados[grade[j]] for j in (i - 1, i + 1) if 0 <= j < len(grade) and grade[j] in ocupados])
    return grade[min(livres, key=lambda i: (custo(i), i))]  # empate: a vaga mais cedo


def reorganizar(nicho: str, formato: str) -> int:
    """Redistribui os agendados do canal nos mesmos horários para espalhar episódios e podcasts.

    Devolve quantos cortes mudaram de horário.
    """
    agora = db.now()
    fila = db.q("SELECT c.id, c.agendado_para, c.episodio_id, e.podcast_id, c.nota FROM cortes c"
                " JOIN episodios e ON e.id = c.episodio_id WHERE c.status = 'aprovado' AND c.nicho = ?"
                " AND COALESCE(c.formato, 'curto') = ? AND c.agendado_para > ? ORDER BY c.agendado_para",
                nicho, formato, agora)
    if len(fila) < 3:
        return 0
    horarios = [c["agendado_para"] for c in fila]
    anterior = db.one("SELECT c.episodio_id, e.podcast_id FROM cortes c JOIN episodios e ON e.id = c.episodio_id"
                      " WHERE c.nicho = ? AND COALESCE(c.formato, 'curto') = ? AND c.status IN ('publicado', 'publicando')"
                      " ORDER BY c.agendado_para DESC LIMIT 1", nicho, formato)
    restantes, ordem = list(fila), []
    for _ in horarios:
        vizinho = [ordem[-1]] if ordem else ([anterior] if anterior else [])
        escolhido = min(restantes, key=lambda c: (_custo(c, vizinho), restantes.index(c)))
        restantes.remove(escolhido)
        ordem.append(escolhido)
    mudou = 0
    for c, h in zip(ordem, horarios):
        if c["agendado_para"] != h and db.update_se("cortes", c["id"], ("aprovado",), agendado_para=h):
            mudou += 1
    return mudou


def sugerir_horarios(cortes: list[dict], cfg: dict, formato: str, minimo: int = 10) -> dict | None:
    """Horários que mais rendem (mediana de views por horário), a partir do painel.

    `cortes` vem de metricas.painel()["cortes"]. Devolve None se houver poucos dados ou se os
    horários atuais já forem os melhores.
    """
    atuais = sorted(cfg["agenda"]["horarios_postagem"].get(formato) or [])
    lista = [c for c in cortes if c["formato"] == formato and c["hora"] and c["dias"] and c["dias"] >= 2]
    if len(lista) < minimo or not atuais:
        return None
    por_hora = defaultdict(list)
    for c in lista:
        por_hora[c["hora"]].append(c["views"])
    medianas = {h: statistics.median(v) for h, v in por_hora.items() if len(v) >= 3}
    if len(medianas) < 2:
        return None
    melhores = sorted(medianas, key=lambda h: -medianas[h])[:len(atuais)]
    if sorted(melhores) == atuais:
        return None
    pior_atual = min((medianas.get(h, 0) for h in atuais), default=0)
    melhor = medianas[melhores[0]]
    return {"formato": formato, "atuais": atuais, "sugeridos": sorted(melhores),
            "melhor": melhores[0], "vezes": round(melhor / pior_atual, 1) if pior_atual else None,
            "medianas": {h: int(v) for h, v in sorted(medianas.items())}}
