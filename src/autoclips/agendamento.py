"""Horários das rodadas automáticas.

Antes, a rodada só começava se o programa olhasse o relógio exatamente no minuto
marcado. Agora vale "o último horário que passou e ainda não rodou", com até
algumas horas de atraso (Mac dormindo, publicação demorada no mesmo minuto).
"""
from __future__ import annotations

from datetime import datetime, timedelta

JANELA_H = 6  # depois disso o horário perdido é esquecido e o próximo vale


def _horarios(dia, horarios: list[str]) -> list[datetime]:
    out = []
    for h in horarios:
        hh, mm = (int(x) for x in h.split(":"))
        out.append(datetime(dia.year, dia.month, dia.day, hh, mm))
    return out


def ultimo_horario(agora: datetime, horarios: list[str]) -> datetime | None:
    """O horário marcado mais recente que já passou (hoje ou ontem)."""
    passados = [t for d in (agora.date() - timedelta(days=1), agora.date())
                for t in _horarios(d, horarios) if t <= agora]
    return max(passados) if passados else None


def rodada_devida(agora: datetime, horarios: list[str], ultima: str | None,
                  janela_h: float = JANELA_H) -> datetime | None:
    """Horário que deve rodar agora, ou None. `ultima` é o último horário já tratado."""
    t = ultimo_horario(agora, horarios)
    if t is None or agora - t > timedelta(hours=janela_h):
        return None
    if ultima and datetime.fromisoformat(ultima) >= t:
        return None
    return t


def proxima_rodada(agora: datetime, horarios: list[str]) -> datetime | None:
    futuros = [t for d in (agora.date(), agora.date() + timedelta(days=1))
               for t in _horarios(d, horarios) if t > agora]
    return min(futuros) if futuros else None
