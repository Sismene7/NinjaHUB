"""DLC Garimpo: aba Produtos aparece só com o módulo instalado e repassa as páginas embutidas."""
import json

import pytest

from autoclips import dlc_garimpo, db
from autoclips.app import app

from conftest import novo_corte, novo_episodio, novo_podcast


@pytest.fixture
def cliente():
    app.testing = True
    return app.test_client()


class Resp:
    def __init__(self, texto="", status=200, tipo="text/html; charset=utf-8", location=None):
        self.text, self.content, self.status_code = texto, texto.encode(), status
        self.headers = {"Content-Type": tipo, **({"Location": location} if location else {})}
        self.is_redirect = location is not None


def test_sem_garimpo_nao_aparece(cliente, monkeypatch):
    monkeypatch.setattr(dlc_garimpo, "instalado", lambda: False)
    assert "Produtos" not in cliente.get("/").get_data(as_text=True)
    assert cliente.get("/produtos").status_code == 404


def test_com_garimpo_mostra_miolo_e_repassa(cliente, monkeypatch):
    monkeypatch.setattr(dlc_garimpo, "instalado", lambda: True)
    monkeypatch.setattr(dlc_garimpo, "garantir_servidor", lambda: True)
    pedidos = []

    def repassar(caminho, metodo, args, form, cab):
        pedidos.append((caminho, metodo))
        if caminho == "":
            return Resp(status=302, location="/produtos/nicho/achadinhos-casa")
        if metodo == "POST":
            return Resp(json.dumps({"ok": True}), tipo="application/json")
        return Resp('<div class="gp">RANKING-DO-GARIMPO</div>')

    monkeypatch.setattr(dlc_garimpo, "repassar", repassar)
    assert cliente.get("/produtos").headers["Location"].endswith("/produtos/nicho/achadinhos-casa")
    html = cliente.get("/produtos/nicho/achadinhos-casa").get_data(as_text=True)
    assert "RANKING-DO-GARIMPO" in html and 'href="/produtos"' in html     # dentro da moldura, com a aba
    assert cliente.post("/produtos/produto/1/escolher").get_json() == {"ok": True}
    assert ("produto/1/escolher", "POST") in pedidos


def test_produto_citado_no_cartao(cliente, monkeypatch):
    monkeypatch.setattr(dlc_garimpo, "instalado", lambda: True)
    pid = novo_podcast()
    novo_episodio(pid)
    cid = novo_corte(produto=json.dumps({"id": 7, "titulo": "Hábitos Atômicos: um método", "link": "https://x/dp/1",
                                         "imagem": ""}))
    html = cliente.get("/").get_data(as_text=True)
    assert "Produto citado:" in html and "Hábitos Atômicos" in html and "/produtos/produto/7" in html
    assert db.one("SELECT produto FROM cortes WHERE id = ?", cid)
