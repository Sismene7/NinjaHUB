"""Testes para as entregas da Onda 2: presets Dark, monitoramento de lives e dublagem."""
from autoclips import dublagem, lives
from autoclips.app import app
from autoclips.config import load as carregar_cfg
from autoclips.dark import roteiro


def test_presets_dark_e_injecao_no_pedido(monkeypatch):
    presets = roteiro.listar_presets()
    ids = {p["id"] for p in presets}
    assert {"padrao", "business", "investigativo", "curiosidade_rapida", "historia_ilustrada"} <= ids

    capturado = {}

    def fake_chamar(_vazio, pedido, _cfg, **_kw):
        capturado["pedido"] = pedido
        return {"contrato": "ok", "titulo_video": "t", "titulos_alt": [], "miniatura_texto": "m",
                "miniatura_destaque": "d", "descricao": "desc", "capitulos": []}

    monkeypatch.setattr(roteiro, "_chamar", fake_chamar)
    roteiro.escrever("Tema X", carregar_cfg(), minutos=4, estilo="business")
    assert "Negócios & Bastidores" in capturado["pedido"]


def test_lives_deteccao_e_url(monkeypatch):
    assert lives.url_live_canal("https://www.youtube.com/@papodedono") == "https://www.youtube.com/@papodedono/live"
    assert lives.url_live_canal("https://www.youtube.com/watch?v=abc") == "https://www.youtube.com/watch?v=abc"
    assert lives.url_live_canal("https://www.twitch.tv/furq") == "https://www.twitch.tv/furq"
    assert lives.url_live_canal("https://kick.com/jonvlogs") == "https://kick.com/jonvlogs"
    assert lives.detectar_plataforma("https://twitch.tv/furq") == "twitch"
    assert lives.detectar_plataforma("https://kick.com/jonvlogs") == "kick"
    assert lives.identificador_live("https://www.twitch.tv/furq") == "twitch_furq"
    assert lives.identificador_live("https://kick.com/jonvlogs") == "kick_jonvlogs"

    monkeypatch.setattr(lives.yt, "video_info", lambda _u: {
        "id": "live123", "title": "Podcast Ao Vivo", "channel": "Canal X",
        "is_live": True, "webpage_url": "https://www.twitch.tv/furq",
    })
    ativas = lives.lives_ativas_podcasts([{"id": 1, "nome": "Furq", "url": "https://www.twitch.tv/furq"}])
    assert len(ativas) == 1
    assert ativas[0]["id"] == "live123"
    assert ativas[0]["plataforma"] == "twitch"

    monkeypatch.setattr(lives.yt, "video_info", lambda _u: {"id": "vod", "is_live": False, "live_status": "was_live"})
    assert lives.checar_live("https://www.youtube.com/@x") is None


def test_dublagem_validacao_e_rota_lives(monkeypatch):
    cfg = carregar_cfg()
    r = dublagem.dublar_corte(999999, "fr", cfg)
    assert r["ok"] is False
    r2 = dublagem.dublar_corte(999999, "en", cfg)
    assert r2["ok"] is False

    monkeypatch.setattr(lives, "lives_ativas_podcasts", lambda _p: [])
    with app.test_client() as cl:
        resp = cl.get("/lives/ativas")
        assert resp.status_code == 200
        assert resp.get_json() == {"ativas": [], "monitores": []}
