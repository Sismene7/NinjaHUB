"""Coletor da Amazon BR pelas páginas públicas de "Mais vendidos" e "Em alta" (sem login).

Cuidados para não ser bloqueado:
- pausa longa e aleatória entre páginas (padrão 8–20 s) e limite de páginas por rodada;
- cache em disco: a mesma página não é baixada de novo antes de `cache_horas`;
- se aparecer captcha ou erro, para a fonte na hora (não tenta contornar).
"""
from __future__ import annotations

import hashlib
import random
import re
import time
from collections.abc import Iterable
from pathlib import Path

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from ..modelos import RAIZ, Consulta, Oferta

BASE = "https://www.amazon.com.br"
LISTAS = {"bestsellers": "mais_vendidos", "movers-and-shakers": "em_alta"}
CACHE = RAIZ / "data" / "cache" / "amazon"


class Bloqueado(RuntimeError):
    pass


def _numero(txt: str) -> float | None:
    m = re.search(r"\d[\d.]*(?:,\d+)?", txt or "")
    return float(m.group().replace(".", "").replace(",", ".")) if m else None


def eh_bloqueio(html: str) -> bool:
    return any(s in html for s in ("validateCaptcha", "Insira os caracteres", "api-services-support@amazon"))


def parse_lista(html: str, lista: str, categoria: str) -> list[Oferta]:
    """Lê uma página de Mais vendidos / Em alta (separado para testar com HTML salvo)."""
    arv = HTMLParser(html)
    ofertas = []
    for item in arv.css("#gridItemRoot"):
        no_asin = item.css_first("[data-asin]")
        asin = no_asin.attributes.get("data-asin") if no_asin else None
        if not asin:
            continue
        rank = item.css_first(".zg-bdg-text")
        img = item.css_first("img")
        titulo_no = item.css_first("[class*=line-clamp]")
        aval = item.css_first("a[aria-label*=estrelas]")
        preco = item.css_first("[class*=p13n-sc-price], .a-color-price")
        alta = item.css_first(".zg-percent-change, [class*=percent-change]")
        nota = n_aval = None
        if aval:
            rotulo = aval.attributes.get("aria-label", "")   # "4,7 de 5 estrelas, 4.999 classificações"
            nota = _numero(rotulo.split(" de ")[0])
            partes = rotulo.split(",", 2)
            n_aval = int(_numero(partes[-1]) or 0) if len(partes) == 3 else None
        ofertas.append(Oferta(
            fonte="amazon",
            id_externo=asin,
            titulo=(titulo_no.text(strip=True) if titulo_no else (img.attributes.get("alt") if img else "")) or "",
            url=f"{BASE}/dp/{asin}",
            preco=_numero(preco.text()) or 0.0 if preco else 0.0,
            categoria=categoria,
            imagem=(img.attributes.get("src") if img else "") or "",
            nota=nota,
            n_avaliacoes=n_aval,
            posicao_rank=int(_numero(rank.text()) or 0) or None if rank and lista == "bestsellers" else None,
            extra={"lista": LISTAS[lista], **({"alta_24h": alta.text(strip=True)} if alta else {})},
        ))
    return ofertas


class Amazon:
    nome = "amazon"

    def __init__(self, pausa=(8.0, 20.0), max_paginas=12, cache_horas=20):
        self.pausa, self.max_paginas, self.cache_horas = pausa, max_paginas, cache_horas
        self._pw = self._nav = self._pg = None
        self._baixadas = 0

    def _abrir(self):
        if self._pg is None:
            from playwright.sync_api import sync_playwright
            self._pw = sync_playwright().start()
            self._nav = self._pw.chromium.launch()
            self._pg = self._nav.new_page(locale="pt-BR")
        return self._pg

    def fechar(self):
        if self._nav:
            self._nav.close()
            self._pw.stop()
        self._pw = self._nav = self._pg = None

    def _html(self, url: str) -> str:
        CACHE.mkdir(parents=True, exist_ok=True)
        arq = CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".html")
        if arq.exists() and time.time() - arq.stat().st_mtime < self.cache_horas * 3600:
            return arq.read_text(encoding="utf-8")
        if self._baixadas >= self.max_paginas:
            raise Bloqueado(f"limite de {self.max_paginas} páginas por rodada atingido (proteção)")
        if self._baixadas:
            time.sleep(random.uniform(*self.pausa))
        pg = self._abrir()
        r = pg.goto(url, wait_until="domcontentloaded", timeout=60_000)
        pg.wait_for_timeout(random.randint(2000, 4000))
        pg.mouse.wheel(0, 20_000)                       # a lista carrega os itens 31–50 ao rolar
        pg.wait_for_timeout(random.randint(2000, 4000))
        html = pg.content()
        self._baixadas += 1
        if (r and r.status >= 400) or eh_bloqueio(html):
            raise Bloqueado(f"Amazon recusou {url} (status {r.status if r else '?'}); parando por hoje")
        arq.write_text(html, encoding="utf-8")
        return html

    def buscar(self, consulta: Consulta) -> Iterable[Oferta]:
        """`consulta.categorias`: caminhos da Amazon, ex. "kitchen" ou "kitchen/17125356011"."""
        vistos: set[str] = set()
        try:
            for cat in consulta.categorias:
                for lista in LISTAS:
                    for pagina in (1, 2) if lista == "bestsellers" else (1,):
                        url = f"{BASE}/gp/{lista}/{cat}" + (f"?pg={pagina}" if pagina > 1 else "")
                        for o in parse_lista(self._html(url), lista, cat):
                            if o.id_externo not in vistos:
                                vistos.add(o.id_externo)
                                yield o
        finally:
            self.fechar()


# ---------- mapa de categorias ----------
MAPA = RAIZ / "data" / "categorias_amazon.json"
_LINK_SUB = re.compile(r'href="/gp/bestsellers/([\w-]+(?:/\d+)?)/?(?:ref=zg_bs_nav_[^"]*)?"[^>]*>\s*([^<]{2,120}?)\s*<')


def parse_subcategorias(html: str, atual: str = "") -> dict[str, str]:
    """Subcategorias listadas no menu de uma página de Mais vendidos: {caminho: nome}."""
    subs = {}
    for caminho, nome in _LINK_SUB.findall(html):
        nome = nome.replace("&amp;", "&").strip()
        if caminho.strip("/") == atual.strip("/") or nome.startswith(("Qualquer", "Próxima", "Anterior")):
            continue
        subs[caminho] = nome
    return subs


def ler_mapa() -> dict[str, str]:
    import json
    return json.loads(MAPA.read_text(encoding="utf-8")) if MAPA.exists() else {}


def explorar_categorias(caminho: str = "", amazon: "Amazon | None" = None) -> dict[str, str]:
    """Baixa (com cache) a página de `caminho` e grava as subcategorias no mapa local."""
    import json
    amz = amazon or Amazon(max_paginas=3)
    try:
        url = f"{BASE}/gp/bestsellers/{caminho}".rstrip("/")
        subs = parse_subcategorias(amz._html(url), caminho)
    finally:
        amz.fechar()
    mapa = {**ler_mapa(), **subs}
    MAPA.parent.mkdir(parents=True, exist_ok=True)
    MAPA.write_text(json.dumps(mapa, ensure_ascii=False, indent=1), encoding="utf-8")
    return subs


# ---------- página do produto ----------
def compras_mes(texto: str) -> int | None:
    """'Mais de 1 mil compras no mês passado' -> 1000; '50+ compras' -> 50."""
    t = texto.lower().replace("\xa0", " ")
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(mil)?\s*\+?\s*compra", t)
    if not m:
        return None
    n = float(m.group(1).replace(".", "").replace(",", "."))
    return int(n * 1000) if m.group(2) else int(n)


def _limpar_review(t: str) -> str:
    t = re.sub(r"(Brief|Full) content visible, double tap to read (full|brief) content\.", " ", t)
    return re.sub(r"\s+", " ", t.replace("Ler mais", "").replace("Ler menos", "")).strip()


def parse_produto(html: str) -> dict:
    """Selo de compras, tópicos, fotos, vídeos e avaliações em destaque de /dp/ASIN."""
    arv = HTMLParser(html)
    selo_no = arv.css_first("#social-proofing-faceout-title-tk_bought")
    selo = re.sub(r"\s+", " ", selo_no.text()).strip() if selo_no else ""
    topicos = [li.text(strip=True) for li in arv.css("#feature-bullets li") if li.text(strip=True)]
    fotos = list(dict.fromkeys(re.findall(r'"hiRes":"(https[^"]+)"', html)))
    videos = list(dict.fromkeys(re.findall(r'"videoUrl"\s*:\s*"([^"]+)"', html)))
    reviews = []
    for r in arv.css('[data-hook="review"]'):
        estrela = r.css_first('[data-hook="review-star-rating"], [data-hook="cmps-review-star-rating"]')
        classe = (estrela.attributes.get("class") or "") if estrela else ""
        m = re.search(r"a-star-(\d)", classe)
        titulo = r.css_first('[data-hook="review-title"] span:not(.a-icon-alt), [data-hook="reviewTitle"]')
        texto = r.css_first('[data-hook="review-body"], [data-hook="reviewText"]')
        reviews.append({
            "estrelas": int(m.group(1)) if m else None,
            "titulo": re.sub(r"^\d,\d de 5 estrelas", "", titulo.text(strip=True)).strip() if titulo else "",
            "texto": _limpar_review(texto.text()) if texto else "",
        })
    return {"selo": selo, "compras_mes": compras_mes(selo), "topicos": topicos,
            "fotos": fotos, "videos": videos, "reviews": [r for r in reviews if r["texto"]]}


def detalhar_produto(asin: str, amazon: "Amazon | None" = None) -> dict:
    amz = amazon or Amazon(max_paginas=1)
    try:
        return parse_produto(amz._html(f"{BASE}/dp/{asin}"))
    finally:
        if amazon is None:
            amz.fechar()
