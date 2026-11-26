from autoclips.dark import cenas, montar, som


def _cena(tipo, **k):
    d = dict(fala="texto de teste", tipo=tipo, titulo="Título", destaque="", valor="", legenda="", tom="",
             itens=[], pontos=[], checar="")
    d.update(k)
    return d


def test_valor_numerico_respeita_unidade():
    assert cenas._valor_num("1,1 bi") == 1.1e9
    assert cenas._valor_num("820 mi") == 820e6
    assert cenas._valor_num("R$ 4.200") == 4200
    assert cenas._valor_num("45%") == 45


def test_plano_poe_abertura_e_cartelas():
    roteiro = {"titulo_video": "X", "capitulos": [
        {"titulo": "A", "cenas": [_cena("numero", valor="10"), _cena("frase")]},
        {"titulo": "B", "cenas": [_cena("lista", itens=["a", "b"])]},
    ]}
    seq = montar.plano(roteiro)
    assert [c["tipo"] for c in seq] == ["abertura", "frase", "capitulo", "lista"]
    assert seq[3]["_muda_assunto"] and not seq[1]["_muda_assunto"]


def test_todos_os_modelos_desenham():
    est = cenas.Estilo()
    info = {"capitulo_n": 1, "capitulo": "A", "capitulos": 3, "progresso": 0.5}
    pontos = [{"rotulo": "2020", "valor": "10 mi"}, {"rotulo": "2021", "valor": "20 mi"}]
    for tipo in cenas.MODELOS:
        img = cenas.quadro(_cena(tipo, itens=["a", "b"], pontos=pontos, numero=2), 1.0, 4.0, info, est, 1.0)
        assert img.size == (cenas.L, cenas.A)


def test_efeitos_e_trilha_no_tamanho_certo():
    faixa = som.faixa_efeitos([(0.5, "pop"), (2.0, "riser")], 3.0)
    assert len(faixa) == 3 * som.TAXA
    assert len(som.trilha([1.0, 2.0])) == 3 * som.TAXA


# ---------------------------------------------------------------- fila e aba Dark

import pytest  # noqa: E402

from autoclips import db  # noqa: E402
from autoclips.dark import fila  # noqa: E402

HX = {"HX-Request": "true"}


def _roteiro():
    return {"contrato": "c", "titulo_video": "Vídeo teste", "titulos_alt": ["a", "b", "c"], "miniatura_texto": "Teste",
            "miniatura_destaque": "", "descricao": "d", "capitulos": [
                {"titulo": "Um", "cenas": [fila.limpar_cena(_cena("frase", fala="Primeira.", checar="conferir data")),
                                           fila.limpar_cena(_cena("numero", fala="Segunda.", valor="10"))]},
                {"titulo": "Dois", "cenas": [fila.limpar_cena(_cena("frase", fala="Terceira."))]}]}


@pytest.fixture
def cliente():
    from autoclips.app import app
    app.testing = True
    return app.test_client()


@pytest.fixture
def video():
    vid = fila.criar("dark", "Tema de teste", 2)
    fila.salvar_roteiro(vid, _roteiro())
    db.update("videos_dark", vid, status="revisar_roteiro")
    return vid


def test_criar_e_produzir_exige_fatos_conferidos(video):
    assert fila.produzir(video) == "Faltam 1 fato(s) para conferir."
    assert fila.produzir(video, mesmo_sem_conferir=True) is None
    assert fila.video(video)["status"] == "produzir"
    assert fila.produzir(video) == "Este vídeo já está na fila ou foi decidido."


def test_limpar_cena_corrige_campos():
    c = fila.limpar_cena({"fala": "x", "tipo": "lista", "itens": ["a", " ", "b"], "pontos": [{"rotulo": "", "valor": ""}]})
    assert c["itens"] == ["a", "b"] and c["pontos"] == [] and c["destaque"] == ""


def test_paginas_da_aba_dark(cliente, video):
    for url in ("/dark", "/dark/roteiros", "/dark/producao", "/dark/revisar", f"/dark/{video}",
                f"/dark/{video}/previa/0/1.jpg"):
        assert cliente.get(url).status_code == 200, url
    assert "Dark" in cliente.get("/").get_data(as_text=True)


def test_salvar_cena_e_conferir_fato(cliente, video):
    form = {"fala": "Fala nova.", "tipo": "frase", "titulo": "Na tela", "checar": "conferir data", "conferido": "1",
            "itens": "", "pontos": ""}
    r = cliente.post(f"/dark/{video}/cena/0/0", data=form, headers=HX)
    assert r.status_code == 200
    assert "dark-pendentes" in r.headers["HX-Trigger"]
    c = fila.video(video)["roteiro_d"]["capitulos"][0]["cenas"][0]
    assert c["fala"] == "Fala nova." and c["conferido"] is True
    assert fila.fatos_pendentes(fila.video(video)["roteiro_d"]) == 0


def test_mover_apagar_e_nova_cena(cliente, video):
    cliente.post(f"/dark/{video}/cena/0/0/descer", headers=HX)
    cenas_ = fila.video(video)["roteiro_d"]["capitulos"][0]["cenas"]
    assert [c["fala"] for c in cenas_] == ["Segunda.", "Primeira."]
    cliente.post(f"/dark/{video}/cena/0/1/nova", headers=HX)
    assert len(fila.video(video)["roteiro_d"]["capitulos"][0]["cenas"]) == 3
    cliente.post(f"/dark/{video}/cena/1/0/apagar", headers=HX)  # única cena do capítulo: não apaga
    assert len(fila.video(video)["roteiro_d"]["capitulos"][1]["cenas"]) == 1


def test_nao_edita_fora_da_revisao(cliente, video):
    db.update("videos_dark", video, status="produzindo")
    cliente.post(f"/dark/{video}/cena/0/0", data={"fala": "mudou", "tipo": "frase"}, headers=HX)
    assert fila.video(video)["roteiro_d"]["capitulos"][0]["cenas"][0]["fala"] == "Primeira."


def test_aprovar_e_postei(cliente, video):
    db.update("videos_dark", video, status="revisar")
    cliente.post(f"/dark/{video}/aprovar", headers=HX)
    assert fila.video(video)["status"] == "aprovado"
    cliente.post(f"/dark/{video}/postei", headers=HX)
    assert fila.video(video)["status"] == "publicado"


def test_arquivo_nao_sai_da_pasta(cliente, video):
    assert cliente.get(f"/dark/{video}/arquivo/../../config.yaml").status_code == 404


def test_produzir_reaproveita_cenas(tmp_path, monkeypatch, cfg):
    """Mudar uma fala refaz só a voz e o vídeo daquela cena (motor de voz falso, sem placa)."""
    import numpy as np

    from autoclips.dark import montar, voz
    geradas = []

    def falar_lote(textos, *a, **k):
        geradas.extend(textos)
        return [np.zeros(int(0.4 * voz.TAXA), dtype=np.float32) for _ in textos]
    monkeypatch.setattr(voz, "falar_lote", falar_lote)
    monkeypatch.setattr(montar, "conferir", lambda *a, **k: {"taxa": 1.0, "suspeitas": [], "fatos": [], "erro": ""})
    r = _roteiro()
    canal = {"motor_voz": "kokoro"}
    montar.produzir_pasta(tmp_path, r, cfg, canal)
    assert len(geradas) == 3 and (tmp_path / "final.mp4").exists()
    feitas = {p.name for p in (tmp_path / "cenas").glob("*.mp4")}
    r["capitulos"][1]["cenas"][0]["fala"] = "Terceira, mudada."
    geradas.clear()
    montar.produzir_pasta(tmp_path, r, cfg, canal)
    assert geradas == ["Terceira, mudada."]
    novas = {p.name for p in (tmp_path / "cenas").glob("*.mp4")} - feitas
    assert len(novas) == 1


# ---------------------------------------------------------------- imagens
def _foto_falsa(pasta):
    from PIL import Image

    from autoclips.dark import imagens
    pasta.mkdir(parents=True, exist_ok=True)
    buf = pasta / "x.png"
    Image.new("RGB", (1600, 900), (200, 50, 50)).save(buf)
    return imagens.enviada(buf.read_bytes(), pasta, "x.png")


def test_imagem_tratada_e_creditos(tmp_path):
    from PIL import Image

    from autoclips.dark import imagens
    im = _foto_falsa(tmp_path)
    with Image.open(imagens.absoluto(im["arquivo"])) as f:
        assert f.size == (1600, 900)  # não recorta
        r, g, b = f.getpixel((10, 10))
        assert abs(r - g) < 60  # dessaturada
    rot = {"capitulos": [{"titulo": "x", "cenas": [
        {"tipo": "foto", "imagem": {"arquivo": im["arquivo"], "origem": "commons", "titulo": "Torre", "autor": "Fulano",
                                    "licenca": "CC BY 4.0", "pagina": "https://commons.wikimedia.org/wiki/File:T.jpg"}}]}]}
    assert "Fulano, CC BY 4.0" in imagens.creditos(rot)[0]


def test_cenas_de_foto_desenham(tmp_path):
    est = cenas.Estilo()
    im = _foto_falsa(tmp_path)
    info = {"capitulo_n": 1, "capitulo": "A", "capitulos": 3, "progresso": 0}
    for tipo in ("foto", "manchete", "abertura"):
        q = cenas.quadro(_cena(tipo, titulo="Teste", legenda="2012", imagem=im), 2.0, 4.0, info, est, 2.0)
        assert q.size == (cenas.L, cenas.A)


def test_editar_texto_mantem_a_foto(cliente, video, tmp_path):
    r = fila.video(video)["roteiro_d"]
    r["capitulos"][0]["cenas"][0].update(tipo="foto", busca_imagem="torre", imagem=_foto_falsa(tmp_path))
    fila.salvar_roteiro(video, r)
    form = {"fala": "Outra fala.", "tipo": "foto", "titulo": "T", "busca_imagem": "torre", "itens": "", "pontos": ""}
    cliente.post(f"/dark/{video}/cena/0/0", data=form, headers=HX)
    c = fila.video(video)["roteiro_d"]["capitulos"][0]["cenas"][0]
    assert c["fala"] == "Outra fala." and c["imagem"]["arquivo"]


def test_escolher_so_aceita_sites_de_imagem(cliente, video):
    r = cliente.post(f"/dark/{video}/cena/0/0/escolher", data={"url": "http://192.168.0.1/x.jpg", "origem": "commons"},
                     headers=HX)
    assert r.status_code == 400


def test_foto_nunca_corta_o_assunto():
    """Foto em pé, quadrada, 4:3 ou panorâmica aparece inteira; só a de formato perto de 16:9 cobre a tela."""
    from PIL import Image
    for w, h, cobre in ((900, 1200, False), (1000, 1000, False), (1600, 1200, False), (3000, 1000, False),
                        (1920, 1080, True)):
        pedaco, (x, y), c = cenas._enquadrar(Image.new("RGB", (w, h)), 0.5, 7, "direita")
        assert c == cobre
        if not cobre:
            assert x >= 0 and y >= 0 and x + pedaco.width <= cenas.L and y + pedaco.height <= cenas.A


def test_biblioteca_de_som_usa_arquivos_reais_e_credita():
    import json
    import shutil

    import numpy as np
    base = som.pasta_sons()
    try:
        (base / "efeitos" / "rachadura").mkdir(parents=True)
        som.salvar(np.full(4800, 0.3, dtype=np.float32), base / "efeitos" / "rachadura" / "a.wav")
        tr = base / "trilhas" / "auge"
        tr.mkdir(parents=True)
        som.salvar(np.sin(np.linspace(0, 300, som.TAXA * 2)).astype(np.float32), tr / "faixa.wav")
        (tr / "creditos.json").write_text(json.dumps({"faixa.wav": "Autor — Faixa (CC0)"}), encoding="utf-8")
        audio, arq = som.efeito("rachadura")
        assert arq and arq.name == "a.wav"
        musica, creditos = som.trilha_biblioteca([3.0, 2.0, 2.0])  # auge (arquivo) + sintetizadas
        assert len(musica) == 7 * som.TAXA and creditos == ["Autor — Faixa (CC0)"]
        assert som.climas_por_capitulo(5) == ["auge", "investigacao", "tensao", "queda", "resolucao"]
    finally:
        shutil.rmtree(base, ignore_errors=True)
