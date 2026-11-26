"""Descoberta, fila, travas entre processos, retomada de episódio e ajuste de trecho."""
import json
import threading
from datetime import datetime, timedelta

from autoclips import db, discover, estado, pipeline, ui

from conftest import novo_corte, novo_episodio, novo_podcast, transcricao


# ---------------------------------------------------------------- nota dos episódios
def test_nota_nao_satura_e_ordena():
    pub = datetime.now() - timedelta(days=8)  # depois de 7 dias o canal já está na média
    n = lambda v, c=None: discover._nota_episodio(v, pub, 100_000, c)  # noqa: E731
    assert n(100_000) == 5.0 and n(200_000) == 6.5 and n(400_000) == 8.0
    assert n(800_000) == 9.5 and n(5_000_000) == 10  # só um ponto fora da curva chega a 10
    assert n(100_000, 2_000) == 6.5  # muitos comentários por view: debate forte, bom para cortes
    novo = datetime.now() - timedelta(hours=12)  # episódio novo: compara com o que o canal faz nessa idade
    assert discover._nota_episodio(60_000, novo, 100_000) > 6  # 60 mil em 12 h = 2× o normal do canal
    assert discover._nota_episodio(1000, pub, None) == 5.0  # canal sem views conhecidas: neutra
    assert discover._nota_episodio(1000, pub, 0, 50) == 6.5


def test_mediana_ignora_videos_sem_views(cfg):
    pid = novo_podcast()
    p = {"id": pid, "media_views": 777}
    entries = [{"view_count": None}] * 2 + [{"view_count": 1000}, {"view_count": 3000}, {"view_count": 2000}]
    assert discover._mediana_canal(p, entries) == 2000  # antes dava 0 e todo episódio virava nota 10
    assert discover._mediana_canal(p, [{}, {}]) == 777  # sem views na listagem: a média guardada
    # canal que esconde as views (G4): usa as dos episódios já registrados
    for i, v in enumerate([10_000, 30_000, 20_000]):
        novo_episodio(pid, f"g{i}", views=v)
    assert discover._mediana_canal(p, [{"view_count": None}] * 6) == 20_000


# ---------------------------------------------------------------- config.yaml x tela
def test_sync_do_config_nao_desfaz_o_que_a_tela_mudou(cfg):
    discover.sync_config_podcasts(cfg)
    p = db.one("SELECT * FROM podcasts WHERE nome = 'PrimoCast'")
    assert p["status"] == "acompanhando" and p["permissao_config"] == "liberado"
    # você muda na tela
    db.update("podcasts", p["id"], status="ignorado", permissao_config="proibido")
    discover.sync_config_podcasts(cfg)
    p = db.one("SELECT * FROM podcasts WHERE id = ?", p["id"])
    assert p["status"] == "ignorado" and p["permissao_config"] == "proibido"
    # alguém muda o config.yaml: aí ele vale
    cfg["nichos"]["negocios"]["podcasts"][0]["permissao"] = "parceria"
    discover.sync_config_podcasts(cfg)
    p = db.one("SELECT * FROM podcasts WHERE id = ?", p["id"])
    assert p["permissao_config"] == "parceria" and p["status"] == "acompanhando"


# ---------------------------------------------------------------- fila
def test_fila_pedidos_primeiro_e_limite_so_nos_automaticos(cfg):
    pid = novo_podcast()
    proibido = novo_podcast("Fechado", permissao="proibido")
    for i, nota in enumerate([9, 8, 7, 6]):
        novo_episodio(pid, f"a{i}", status="novo", nota=nota)
    novo_episodio(pid, "pedido", status="novo", nota=1, prioridade=1)
    novo_episodio(proibido, "x", status="novo", nota=10, prioridade=1)
    novo_episodio(pid, "espera", status="aguardando", nota=10)
    ids = [e["id"] for e in discover.fila(cfg, 2)]
    assert ids == ["pedido", "a0", "a1"]


# ---------------------------------------------------------------- travas
def test_trava_e_exclusiva_entre_threads():
    resultados = []
    with estado.trava("rodada", espera=0) as ok:
        assert ok
        t = threading.Thread(target=lambda: resultados.append(estado.ocupada("rodada")))
        t.start()
        t.join()
    assert resultados == [True]
    assert not estado.ocupada("rodada")


def test_rodar_nao_roda_com_outra_rodada_em_andamento(cfg):
    with estado.trava("rodada", espera=0):
        assert pipeline.rodar(cfg) is False


def test_recuperar_so_mexe_sem_rodada(cfg):
    pid = novo_podcast()
    novo_episodio(pid, status="processando")
    cid = novo_corte(status="cortando")
    with estado.trava("rodada", espera=0):
        assert pipeline.recuperar_interrompidos() is False
        assert db.one("SELECT status FROM episodios WHERE id = 'ep1'")["status"] == "processando"
    assert pipeline.recuperar_interrompidos() is True
    # o episódio retoma de onde parou; o corte dele continua para ser terminado na retomada
    assert db.one("SELECT status FROM episodios WHERE id = 'ep1'")["status"] == "pausado"
    assert db.one("SELECT status FROM cortes WHERE id = ?", cid)["status"] == "cortando"
    # corte que estava sendo refeito (episódio já pronto) volta para a fila de refazer
    novo_episodio(pid, "ep2", status="pronto")
    outro = novo_corte("ep2", status="cortando")
    assert pipeline.recuperar_interrompidos() is True
    assert db.one("SELECT status FROM cortes WHERE id = ?", outro)["status"] == "refazer"


def test_parada_e_progresso():
    estado.pedir_parada()
    assert estado.parada_pedida()
    estado.pedir_parada(False)
    assert not estado.parada_pedida()
    estado.iniciar_progresso()
    estado.progresso(etapa="transcrevendo")
    assert estado.ler_progresso() is None  # sem trava, nada está rodando
    with estado.trava("rodada", espera=0):
        assert estado.ler_progresso()["etapa"] == "transcrevendo"


# ---------------------------------------------------------------- retomar episódio sem repetir cortes
def test_registrar_corte_nao_repete(cfg):
    pid = novo_podcast()
    novo_episodio(pid)
    ep = db.one("SELECT * FROM episodios WHERE id = 'ep1'")
    c = {"partes": [{"inicio": 10.0, "fim": 70.0, "titulo": "T"}], "inicio": 10.0, "fim": 70.0, "nota": 8,
         "motivo": "", "riscos": "", "gancho": "G", "titulo_youtube": "T", "legenda_tiktok": "", "descricao": "",
         "hashtags": []}
    cid = pipeline._registrar_corte(ep, "curto", c, ["youtube"])
    assert cid
    db.update("cortes", cid, status="revisar")
    assert pipeline._registrar_corte(ep, "curto", c, ["youtube"]) is None  # já existe
    db.update("cortes", cid, status="erro")
    assert pipeline._registrar_corte(ep, "curto", c, ["youtube"]) == cid  # edição falhou: refaz o mesmo


def test_resposta_da_ia_fica_em_cache(cfg, monkeypatch, tmp_path):
    chamadas = []
    monkeypatch.setattr(pipeline.analyze, "consultar_ia", lambda *a: chamadas.append(1) or {"resumo_episodio": "r", "cortes": []})
    for _ in range(2):
        pipeline._resposta_ia({}, {}, {}, cfg, "curto", tmp_path)
    assert len(chamadas) == 1


# ---------------------------------------------------------------- ajuste de trecho
def test_definir_trecho(cfg):
    pid = novo_podcast()
    novo_episodio(pid)
    transcricao()
    cid = novo_corte()
    ok, msg = pipeline.definir_trecho(cid, 20.0, 64.0, cfg)
    assert ok, msg
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    assert c["status"] == "refazer" and abs(c["inicio"] - 19.85) < 0.01
    assert json.loads(c["partes"])[0]["titulo"] == "Título"


def test_definir_trecho_recusa_longo_demais_e_compilado(cfg):
    pid = novo_podcast()
    novo_episodio(pid)
    transcricao()
    cid = novo_corte()
    ok, msg = pipeline.definir_trecho(cid, 0.0, 195.0, cfg)  # Shorts aceita até 3 min
    assert not ok and "máximo" in msg
    partes = [{"inicio": 0.0, "fim": 50.0, "titulo": "a"}, {"inicio": 60.0, "fim": 120.0, "titulo": "b"}]
    cid2 = novo_corte(partes=partes, formato="longo")
    assert not pipeline.definir_trecho(cid2, 0.0, 100.0, cfg)[0]


def test_enfileirar_respeita_carencia_e_permissao(cfg, monkeypatch):
    agora = datetime.now()
    info = {"id": "novo1", "title": "Ep novo", "uploader_url": "https://www.youtube.com/@pod", "channel": "Pod",
            "timestamp": (agora - timedelta(hours=10)).timestamp(), "duration": 3600, "description": ""}
    monkeypatch.setattr(pipeline.yt, "video_info", lambda url: dict(info))
    r = pipeline.enfileirar_url("https://youtu.be/novo1", "negocios", cfg)
    assert not r["ok"] and r.get("precisa_confirmar")
    r = pipeline.enfileirar_url("https://youtu.be/novo1", "negocios", cfg, confirmo=True)
    assert r["ok"] and not r["pronto"] and "carência" in r["msg"]
    e = db.one("SELECT * FROM episodios WHERE id = 'novo1'")
    assert e["status"] == "aguardando" and e["prioridade"] == 1
    p = db.one("SELECT * FROM podcasts WHERE canal_url = 'https://www.youtube.com/@pod'")
    assert p["permissao_config"] == "liberado" and "confirmou" in p["prova"]
    # episódio antigo: entra direto na fila
    info.update(id="velho1", timestamp=(agora - timedelta(days=3)).timestamp())
    r = pipeline.enfileirar_url("https://youtu.be/velho1", "negocios", cfg)
    assert r["ok"] and r["pronto"]
    # descrição que proíbe cortes
    info.update(id="bloq1", description="Não autorizamos cortes deste episódio")
    assert not pipeline.enfileirar_url("https://youtu.be/bloq1", "negocios", cfg)["ok"]


def test_textos_amigaveis():
    agora = datetime(2026, 11, 5, 10, 0)
    assert ui.quando("2026-11-05T18:00:00", agora) == "hoje 18:00"
    assert ui.quando("2026-11-06T11:30:00", agora) == "amanhã 11:30"
    assert ui.quando("2026-11-07T11:30:00", agora) == "sáb 07/11 11:30"
    assert ui.duracao(45) == "45 s" and ui.duracao(72) == "1:12" and ui.duracao(4620) == "1 h 17 min"
    assert ui.numero(1234567) == "1.234.567"
