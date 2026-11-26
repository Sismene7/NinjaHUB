"""Sinal de vídeo: quanto o produto aparece em vídeos recentes do YouTube (Shorts e normais).

Para cada produto faz 2 buscas públicas (sem login): último mês e última semana.
- muitas views no mês  = o produto "viraliza" (bom);
- muitos vídeos novos na semana = já está saturado (penalidade).
Pausa aleatória entre buscas e para na hora se o YouTube recusar.
"""
from __future__ import annotations

import random
import re
import time
import unicodedata
import urllib.parse

from rapidfuzz import fuzz

FILTRO = {"mes": "EgIIBA%3D%3D", "semana": "EgIIAw%3D%3D"}   # filtros "Este mês" / "Esta semana"
PARADAS = {"de", "da", "do", "das", "dos", "com", "para", "e", "em", "a", "o", "kit", "unidades", "un",
           "original", "novo", "preto", "branco", "cinza", "inox", "127v", "220v", "bivolt"}


def consulta_do_titulo(titulo: str, palavras: int = 5) -> str:
    """'Mixer de mão Electrolux Preto 400W com Tecnologia TruFlow' -> 'mixer mão electrolux 400w tecnologia'."""
    t = re.sub(r"[^\w\s]", " ", titulo.lower())
    out = [w for w in t.split() if w not in PARADAS and not w.isdigit() and len(w) > 1]
    return " ".join(out[:palavras])


def _norm(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def relevantes(entradas: list[dict], consulta: str, corte: int = 60) -> list[dict]:
    """Fica só com vídeos cujo título fala do produto (a busca traz concorrentes também)."""
    q = _norm(consulta)
    return [e for e in entradas if fuzz.token_set_ratio(q, _norm(e.get("title") or "")) >= corte]


def resumir(mes: list[dict], semana: list[dict]) -> dict:
    views = [e.get("view_count") or 0 for e in mes]
    top = sorted(mes, key=lambda e: e.get("view_count") or 0, reverse=True)[:3]
    return {
        "n_mes": len(mes),
        "views_mes": sum(views),
        "shorts_mes": sum(1 for e in mes if (e.get("duration") or 999) <= 180),
        "n_semana": len(semana),
        "top": [{"titulo": e.get("title"), "url": e.get("url"), "views": e.get("view_count")} for e in top],
    }


class Bloqueado(RuntimeError):
    pass


class SinalVideo:
    def __init__(self, pausa=(5.0, 12.0), por_busca: int = 20):
        self.pausa, self.por_busca = pausa, por_busca
        self._buscas = 0

    def _buscar(self, consulta: str, periodo: str) -> list[dict]:
        import yt_dlp
        if self._buscas:
            time.sleep(random.uniform(*self.pausa))
        self._buscas += 1
        url = ("https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(consulta)
               + "&sp=" + FILTRO[periodo])
        opts = {"quiet": True, "no_warnings": True, "extract_flat": True, "playlistend": self.por_busca}
        try:
            with yt_dlp.YoutubeDL(opts) as y:
                info = y.extract_info(url, download=False)
        except yt_dlp.utils.DownloadError as e:
            if any(s in str(e) for s in ("429", "Sign in to confirm", "captcha")):
                raise Bloqueado(f"YouTube recusou a busca; parando por hoje ({e})") from e
            return []
        return [e for e in (info.get("entries") or []) if e]

    def medir(self, titulo: str) -> dict:
        q = consulta_do_titulo(titulo)
        mes = relevantes(self._buscar(q, "mes"), q)
        semana = relevantes(self._buscar(q, "semana"), q)
        return {"consulta": q, **resumir(mes, semana)}
