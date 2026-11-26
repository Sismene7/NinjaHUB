"""Testes para o motor de presets de legendas dinâmicas e layout split_fundo."""
from pathlib import Path

from autoclips import edit, legendas
from autoclips.config import load as carregar_cfg


def test_listar_presets_e_resolver_com_override():
    presets = legendas.listar_presets()
    ids = {p["id"] for p in presets}
    assert {"padrao", "papo_de_dono", "hormozi", "caixa_destaque", "neon", "minimalista", "alto_contraste"} <= ids

    cfg = {"edicao": {"legenda_preset": "hormozi", "cor_destaque": "#00FFAA"}}
    est = legendas.resolver_estilo_legenda(cfg)
    assert est["preset_id"] == "hormozi"
    assert est["palavras_por_legenda"] == 2
    assert est["cor_destaque"] == "#00FFAA"
    assert est["sombra"] == 6


def test_captions_renderiza_presets_sem_erro():
    cfg_base = carregar_cfg()
    words = [
        {"w": "Isso", "s": 0.0, "e": 0.3},
        {"w": "muda", "s": 0.3, "e": 0.6},
        {"w": "tudo", "s": 0.6, "e": 1.0},
    ]
    for preset_id in ("padrao", "papo_de_dono", "hormozi", "caixa_destaque", "minimalista"):
        cfg = {**cfg_base, "edicao": {**cfg_base["edicao"], "legenda_preset": preset_id}}
        caps = edit.Captions(words, cfg, edit.ESTILO["vertical"])
        img = caps.imagem(caps.blocks[0], 1)
        assert img.size[0] == edit.ESTILO["vertical"]["W"]
        assert img.size[1] > 0


def test_escolher_fundo_loop(tmp_path: Path):
    f1 = tmp_path / "gameplay_a.mp4"
    f2 = tmp_path / "gameplay_b.mp4"
    f1.write_bytes(b"0")
    f2.write_bytes(b"1")

    assert edit._escolher_fundo_loop({"edicao": {"fundo_video": str(f1)}}) == f1
    escolhido = edit._escolher_fundo_loop({"edicao": {"fundo_pasta": str(tmp_path)}}, seed="corte_12")
    assert escolhido in (f1, f2)
    assert edit._escolher_fundo_loop({"edicao": {"fundo_pasta": str(tmp_path / "nao_existe")}}) is None


def test_aplicar_exclusoes_remove_miolo_e_remapeia_palavras():
    words = [
        {"w": "inicio", "s": 1.0, "e": 1.5, "o": 101.0},
        {"w": "hesitacao", "s": 5.0, "e": 5.5, "o": 105.0},
        {"w": "final", "s": 10.0, "e": 10.5, "o": 110.0},
    ]
    res = edit.aplicar_exclusoes(15.0, words, [[0.0, 15.0]], [(4.0, 8.0)], offset_ep=100.0)
    assert res is not None
    segs, novas, total = res
    assert segs == [[0.0, 4.0], [8.0, 15.0]]
    assert round(total, 2) == 11.0
    assert [w["w"] for w in novas] == ["inicio", "final"]
    assert novas[0]["s"] == 1.0
    assert round(novas[1]["s"], 2) == 6.0  # 10.0 - 8.0 + 4.0

