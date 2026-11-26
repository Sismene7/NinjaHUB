"""Coletor do Mercado Livre pela API oficial (exige app + login OAuth).

Credenciais em secrets/mercadolivre.json:
  {"client_id": "...", "client_secret": "...", "redirect_uri": "https://..."}
O login (`garimpo login-ml`) acrescenta access_token/refresh_token no mesmo arquivo.
"""
from __future__ import annotations

import json
import random
import time
import urllib.parse
from collections.abc import Iterable

import requests

from ..modelos import RAIZ, Consulta, Oferta

API = "https://api.mercadolibre.com"
AUTH = "https://auth.mercadolivre.com.br/authorization"
SEGREDO = RAIZ / "secrets" / "mercadolivre.json"


class SemLogin(RuntimeError):
    pass


def _ler() -> dict:
    if not SEGREDO.exists():
        raise SemLogin(f"Crie {SEGREDO} com client_id, client_secret e redirect_uri.")
    return json.loads(SEGREDO.read_text())


def _gravar(d: dict) -> None:
    SEGREDO.write_text(json.dumps(d, indent=2))
    SEGREDO.chmod(0o600)


def url_login() -> str:
    d = _ler()
    q = urllib.parse.urlencode({"response_type": "code", "client_id": d["client_id"],
                                "redirect_uri": d["redirect_uri"]})
    return f"{AUTH}?{q}"


def trocar_codigo(codigo: str) -> None:
    d = _ler()
    _token({"grant_type": "authorization_code", "code": codigo.strip(),
            "redirect_uri": d["redirect_uri"]}, d)


def _token(params: dict, d: dict) -> None:
    r = requests.post(f"{API}/oauth/token", timeout=30, headers={"accept": "application/json"},
                      data={"client_id": d["client_id"], "client_secret": d["client_secret"], **params})
    r.raise_for_status()
    t = r.json()
    d.update(access_token=t["access_token"], refresh_token=t.get("refresh_token", d.get("refresh_token")),
             expira_em=time.time() + t.get("expires_in", 21600) - 300)
    _gravar(d)


class MercadoLivre:
    nome = "mercadolivre"

    def __init__(self, pausa=(1.0, 2.5), sessao: requests.Session | None = None):
        self.pausa = pausa
        self.s = sessao or requests.Session()

    # ---- HTTP ----
    def _cabecalho(self) -> dict:
        d = _ler()
        if "refresh_token" not in d:
            raise SemLogin("Faça o login antes: garimpo login-ml")
        if time.time() > d.get("expira_em", 0):
            _token({"grant_type": "refresh_token", "refresh_token": d["refresh_token"]}, d)
        return {"Authorization": f"Bearer {d['access_token']}"}

    def _get(self, caminho: str, **params) -> dict | list | None:
        time.sleep(random.uniform(*self.pausa))
        r = self.s.get(f"{API}{caminho}", params=params, headers=self._cabecalho(), timeout=30)
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.json()

    # ---- coleta ----
    def buscar(self, consulta: Consulta) -> Iterable[Oferta]:
        vistos: set[str] = set()
        # 1) "Mais vendidos" de cada categoria: o sinal mais forte de produto validado
        for cat in consulta.categorias:
            dest = self._get(f"/highlights/MLB/category/{cat}") or {}
            itens = [c for c in dest.get("content", []) if c.get("type") == "ITEM"]
            pos = {c["id"]: c.get("position") for c in itens}
            for o in self._detalhar([c["id"] for c in itens], pos):
                if o.id_externo not in vistos:
                    vistos.add(o.id_externo)
                    yield o
        # 2) Busca por palavra-chave
        for palavra in consulta.palavras:
            res = self._get("/sites/MLB/search", q=palavra, limit=consulta.limite) or {}
            ids = [r["id"] for r in res.get("results", []) if r["id"] not in vistos]
            for o in self._detalhar(ids, {}):
                vistos.add(o.id_externo)
                yield o

    def _detalhar(self, ids: list[str], posicoes: dict) -> Iterable[Oferta]:
        for i in range(0, len(ids), 20):           # multiget aceita até 20 ids
            lote = self._get("/items", ids=",".join(ids[i:i + 20])) or []
            for item in lote:
                if item.get("code") != 200:
                    continue
                b = item["body"]
                if b.get("status") not in (None, "active"):
                    continue
                av = self._get(f"/reviews/item/{b['id']}") or {}
                yield oferta_de_item(b, av, posicoes.get(b["id"]))


def oferta_de_item(b: dict, avaliacoes: dict, posicao: int | None) -> Oferta:
    """Converte a resposta de /items e /reviews/item num Oferta (separado para testar)."""
    fotos = b.get("pictures") or []
    return Oferta(
        fonte="mercadolivre",
        id_externo=b["id"],
        titulo=b.get("title", ""),
        url=b.get("permalink", ""),
        preco=float(b.get("price") or 0),
        categoria=b.get("category_id", ""),
        imagem=(fotos[0].get("secure_url") if fotos else b.get("thumbnail", "")) or "",
        vendidos=b.get("sold_quantity"),
        nota=avaliacoes.get("rating_average"),
        n_avaliacoes=(avaliacoes.get("paging") or {}).get("total"),
        posicao_rank=posicao,
        extra={"frete_gratis": (b.get("shipping") or {}).get("free_shipping"),
               "vendedor": b.get("seller_id"), "condicao": b.get("condition"),
               "fotos": [f.get("secure_url") for f in fotos[:10]]},
    )
