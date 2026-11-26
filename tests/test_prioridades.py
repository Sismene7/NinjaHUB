"""Testes para as prioridades P1–P4 (estilo por corte, painel de lives, Brand Kit e servidor MCP)."""
import json

import pytest

from autoclips import config_yaml, db, lives, mcp_server
from autoclips.app import app
from autoclips.config import CONFIG_PATH

from conftest import novo_corte, novo_episodio, novo_podcast


@pytest.fixture(autouse=True)
def _preservar_config():
    cfg_orig = CONFIG_PATH.read_bytes()
    yield
    CONFIG_PATH.write_bytes(cfg_orig)


def test_p1_trocar_estilo_corte_salva_e_pede_refazer():
    pid = novo_podcast()
    novo_episodio(pid)
    cid = novo_corte()

    with app.test_client() as cl:
        resp = cl.post(
            f"/corte/{cid}/estilo",
            data={"legenda_preset": "hormozi", "layout": "split_fundo"},
            headers={"HX-Request": "true", "Host": "localhost:8765"},
        )
        assert resp.status_code == 200

    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    assert c["status"] == "refazer"
    analise = json.loads(c["analise"])
    assert analise["edicao"] == {"legenda_preset": "hormozi", "layout": "split_fundo"}


def test_p2_painel_lives_e_capturar(monkeypatch):
    monkeypatch.setattr(lives, "lives_ativas_podcasts", lambda _p: [])
    with app.test_client() as cl:
        r_vazio = cl.get("/lives/painel")
        assert r_vazio.status_code == 200
        assert "Nenhum podcast acompanhado está ao vivo" in r_vazio.get_data(as_text=True)

        monkeypatch.setattr(lives, "lives_ativas_podcasts", lambda _p: [
            {"id": "live99", "titulo": "Live Papo de Dono", "podcast_nome": "Papo de Dono", "url": "https://youtube.com/watch?v=live99"},
        ])
        r_ativo = cl.get("/lives/painel")
        assert r_ativo.status_code == 200
        assert "Live Papo de Dono" in r_ativo.get_data(as_text=True)
        assert "Monitorar ao vivo" in r_ativo.get_data(as_text=True)

        r_sem_url = cl.post("/lives/capturar", data={}, headers={"HX-Request": "true", "Host": "localhost:8765"})
        assert r_sem_url.status_code == 200


def test_p3_brand_kit_ajustes_e_yaml():
    err = config_yaml.definir_brand_kit("papo_de_dono", "split_fundo", "dados/fundos")
    assert err is None

    with app.test_client() as cl:
        r_post = cl.post(
            "/nichos/brand-kit",
            data={"legenda_preset": "hormozi", "layout": "rosto", "fundo_pasta": "dados/broll"},
            headers={"HX-Request": "true", "Host": "localhost:8765"},
        )
        assert r_post.status_code == 200

        r_page = cl.get("/ajustes/nichos")
        assert r_page.status_code == 200
        html = r_page.get_data(as_text=True)
        assert "Visual e Brand Kit padrão" in html
        assert "dados/broll" in html


def test_p4_mcp_server_jsonrpc():
    init = mcp_server.processar_mensagem({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init["result"]["serverInfo"]["name"] == "autoclips-mcp"

    lista = mcp_server.processar_mensagem({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    nomes = {t["name"] for t in lista["result"]["tools"]}
    assert {
        "status_rodada", "listar_revisao", "aprovar_corte",
        "rejeitar_corte", "cortar_por_link", "criar_roteiro_dark", "listar_presets_legenda",
    } <= nomes

    presets = mcp_server.processar_mensagem({
        "jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "listar_presets_legenda", "arguments": {}},
    })
    dados = json.loads(presets["result"]["content"][0]["text"])
    assert any(p["id"] == "papo_de_dono" for p in dados["presets"])

    status = mcp_server.processar_mensagem({
        "jsonrpc": "2.0", "id": 4, "method": "tools/call",
        "params": {"name": "status_rodada", "arguments": {}},
    })
    st_dados = json.loads(status["result"]["content"][0]["text"])
    assert "rodada" in st_dados and "cortes" in st_dados
