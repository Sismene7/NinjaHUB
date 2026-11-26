"""Textos amigáveis para a tela e para o terminal: datas, durações e números."""
from __future__ import annotations

from datetime import datetime

DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]


def _dt(v) -> datetime | None:
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v
    try:
        return datetime.fromisoformat(str(v))
    except ValueError:
        return None


def quando(v, agora: datetime | None = None) -> str:
    """'hoje 18:00', 'amanhã 11:30', 'qui 06/11 11:30'."""
    d = _dt(v)
    if not d:
        return "–"
    agora = agora or datetime.now()
    hora = d.strftime("%H:%M")
    dias = (d.date() - agora.date()).days
    if dias == 0:
        return f"hoje {hora}"
    if dias == 1:
        return f"amanhã {hora}"
    if dias == -1:
        return f"ontem {hora}"
    if -6 <= dias <= 6:
        return f"{DIAS[d.weekday()]} {d:%d/%m} {hora}"
    if d.year == agora.year:
        return f"{d:%d/%m} {hora}"
    return f"{d:%d/%m/%Y} {hora}"


def _intervalo(seg: float) -> str:
    if seg < 90:
        return "1 min"
    if seg < 3600:
        return f"{round(seg / 60)} min"
    if seg < 2 * 86400:
        return f"{round(seg / 3600)} h"
    return f"{round(seg / 86400)} dias"


def ha_quanto(v, agora: datetime | None = None) -> str:
    d = _dt(v)
    if not d:
        return "–"
    seg = ((agora or datetime.now()) - d).total_seconds()
    if seg < 60:
        return "agora"
    return "há " + _intervalo(seg)


def em_quanto(v, agora: datetime | None = None) -> str:
    d = _dt(v)
    if not d:
        return "–"
    seg = (d - (agora or datetime.now())).total_seconds()
    if seg <= 60:
        return "agora"
    return "em " + _intervalo(seg)


def duracao(s) -> str:
    """'45 s', '1:12', '1 h 17 min'."""
    if s is None or s == "":
        return "–"
    s = round(float(s))
    if s < 60:
        return f"{s} s"
    if s < 3600:
        return f"{s // 60}:{s % 60:02d}"
    h, m = divmod(s // 60, 60)
    return f"{h} h {m:02d} min"


def tempo(s) -> str:
    """Posição dentro do episódio: '12:31' ou '1:02:03'."""
    if s is None:
        return "–"
    s = int(float(s))
    h, resto = divmod(s, 3600)
    m, seg = divmod(resto, 60)
    return f"{h}:{m:02d}:{seg:02d}" if h else f"{m}:{seg:02d}"


def numero(n) -> str:
    return f"{int(n or 0):,}".replace(",", ".")


def compacto(n) -> str:
    """'950', '12,9 mil', '1,2 mi' (números grandes em pouco espaço)."""
    n = float(n or 0)
    if abs(n) < 1000:
        return str(int(round(n)))
    if abs(n) < 1_000_000:
        v, sufixo = n / 1000, "mil"
    else:
        v, sufixo = n / 1_000_000, "mi"
    texto = f"{v:.1f}".rstrip("0").rstrip(".") if v < 100 else f"{v:.0f}"
    return f"{texto.replace('.', ',')} {sufixo}"


def tamanho(b) -> str:
    b = float(b or 0)
    for un in ("B", "KB", "MB", "GB"):
        if b < 1024 or un == "GB":
            return f"{b:.0f} {un}" if un in ("B", "KB") else f"{b:.1f} {un}".replace(".", ",")
        b /= 1024
    return f"{b:.1f} TB"


def registrar(app):
    app.jinja_env.filters.update(quando=quando, ha_quanto=ha_quanto, em_quanto=em_quanto, duracao=duracao,
                                 tempo=tempo, numero=numero, tamanho=tamanho, compacto=compacto)
