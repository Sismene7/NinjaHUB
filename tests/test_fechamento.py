"""Testes de fechamento completo do plano: Launchers, lives contínuas, dublagem SRT/burn, zoom suave e Dark I2V."""
from pathlib import Path
from PIL import Image
import pytest

from autoclips import config_yaml, db, dublagem, edit, legendas, lives
from autoclips.app import app
from autoclips.config import CLIPS_DIR, CONFIG_PATH, load as carregar_cfg
from autoclips.dark import i2v

from conftest import novo_corte, novo_episodio, novo_podcast


@pytest.fixture(autouse=True)
def _preservar_config():
    cfg_orig = CONFIG_PATH.read_bytes()
    yield
    CONFIG_PATH.write_bytes(cfg_orig)


def test_launchers_crud_e_omnibox():
    err = config_yaml.salvar_launcher("Hormozi Shorts", "negocios", "hormozi", "rosto", ["tiktok"])
    assert err is None
    cfg = carregar_cfg()
    lista = legendas.launchers_disponiveis(cfg)
    assert any(l["nome"] == "Hormozi Shorts" and l["legenda_preset"] == "hormozi" for l in lista)

    with app.test_client() as cl:
        html = cl.get("/cortar").get_data(as_text=True)
        assert "Hormozi Shorts" in html
        html_aj = cl.get("/ajustes/nichos").get_data(as_text=True)
        assert "Launchers rápidos" in html_aj

    assert config_yaml.remover_launcher("Hormozi Shorts") is None


def test_lives_enfileira_episodio_e_para_monitor(monkeypatch):
    pid = novo_podcast()

    def fake_cap(_url, saida: Path, duracao_s: int = 300):
        saida.parent.mkdir(parents=True, exist_ok=True)
        saida.write_bytes(b"mp4")
        return saida

    def fake_audio(_v: Path, a: Path):
        a.write_bytes(b"m4a")
        return a

    monkeypatch.setattr(lives, "capturar_bloco_live", fake_cap)
    monkeypatch.setattr(lives, "extrair_audio", fake_audio)

    eid = lives.enfileirar_bloco_live("https://www.youtube.com/watch?v=abc123", pid, "negocios", "Live Teste", bloco_idx=1, duracao_s=120)
    ep = db.one("SELECT * FROM episodios WHERE id = ?", eid)
    assert ep is not None
    assert ep["status"] == "novo"
    assert ep["prioridade"] == 1
    assert "(ao vivo · bloco 1)" in ep["titulo"]

    with app.test_client() as cl:
        r = cl.post("/lives/parar", data={"chave": "abc123"}, headers={"HX-Request": "true", "Host": "localhost:8765"})
        assert r.status_code == 200


def test_dublagem_palavras_srt_e_download(tmp_path: Path):
    words = dublagem.distribuir_palavras("Hello world today", 3.0)
    assert len(words) == 3
    assert round(words[-1]["e"], 2) == 3.0
    srt = dublagem.gerar_srt(words, tmp_path / "dub.srt", por_bloco=2)
    conteudo = srt.read_text(encoding="utf-8")
    assert "00:00:00,000 -->" in conteudo
    assert "Hello world" in conteudo

    pid = novo_podcast()
    novo_episodio(pid)
    cid = novo_corte()
    with app.test_client() as cl:
        assert cl.get(f"/corte/{cid}/dublado/en").status_code == 404
        (CLIPS_DIR / f"corte_{cid}_en.mp4").write_bytes(b"dubmp4")
        assert cl.get(f"/corte/{cid}/dublado/en").status_code == 200


def test_zoom_suave_ken_burns():
    z0 = edit.zoom_em(0.0, [], [], suave=True)
    z6 = edit.zoom_em(6.0, [], [], suave=True)
    assert abs(z0 - 1.0) < 1e-6
    assert 1.04 <= z6 <= 1.06


def test_dark_i2v_fallback_ken_burns(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("FAL_KEY", raising=False)
    img = tmp_path / "foto.png"
    Image.new("RGB", (640, 360), (40, 80, 120)).save(img)
    out = tmp_path / "cena.mp4"
    res = i2v.animar_cena_imagem(img, out, duracao=1.0, prompt="test", i2v_cfg={"provedor": "fal"})
    assert res == out
    assert out.exists() and out.stat().st_size > 100


def test_usabilidade_stepper_lives_subaba_e_estilo():
    pid = novo_podcast()
    novo_episodio(pid)
    novo_corte()

    with app.test_client() as cl:
        for rota in ("/", "/cortar", "/cortar/lives", "/postar"):
            r = cl.get(rota)
            assert r.status_code == 200
            html = r.get_data(as_text=True)
            assert "flow-stepper" in html
        r_rev = cl.get("/").get_data(as_text=True)
        assert 'data-aba="estilo"' in r_rev
        assert "data-preview-legenda" in r_rev
        r_liv = cl.get("/cortar/lives").get_data(as_text=True)
        assert "YouTube, Twitch e Kick" in r_liv
