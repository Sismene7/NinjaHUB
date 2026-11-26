"""Publicação: textos, tentativas, falhas, postagem manual e proteção contra post duplicado."""
import json
import threading
import time

from autoclips import db, estado, publish

from conftest import novo_corte, novo_episodio, novo_podcast


def _corte_aprovado(cfg, **extra):
    pid = novo_podcast()
    novo_episodio(pid)
    return novo_corte(status="aprovado", agendado_para="2026-01-01T10:00:00", **extra)


def test_textos_tem_credito_no_topo_e_shorts(cfg):
    pid = novo_podcast()
    novo_episodio(pid)
    c = db.one("SELECT * FROM cortes WHERE id = ?", novo_corte())
    t = publish.montar_textos(c, cfg)
    assert t["descricao_youtube"].startswith("🎙️ Corte do PrimoCast. Episódio completo: https://www.youtube.com/watch?v=ep1")
    assert t["descricao_youtube"].rstrip().endswith("#shorts")
    assert "Corte do PrimoCast" in t["legenda_tiktok"]
    assert len(t["tags"]) <= 10 and len(set(t["tags"])) == len(t["tags"])


def test_textos_do_longo_tem_capitulos(cfg):
    pid = novo_podcast()
    novo_episodio(pid)
    partes = [{"inicio": i * 100.0, "fim": i * 100.0 + 60, "titulo": f"Parte {i}"} for i in range(3)]
    c = db.one("SELECT * FROM cortes WHERE id = ?", novo_corte(formato="longo", partes=partes))
    t = publish.montar_textos(c, cfg)
    assert "Capítulos:\n0:00 Parte 0" in t["descricao_youtube"] and "#shorts" not in t["descricao_youtube"]


def test_erro_comum_espera_e_tenta_de_novo(cfg, monkeypatch):
    cid = _corte_aprovado(cfg)
    cfg["publicacao"]["tiktok"]["modo"] = "manual"
    monkeypatch.setattr(publish, "youtube_upload", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("quota")))
    publish.publicar_pendentes(cfg)
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    r = json.loads(c["resultado"])
    assert c["status"] == "aprovado" and r["youtube"]["tentativas"] == 1 and r["youtube"]["proxima"]
    assert r["tiktok"]["manual"]  # o TikTok manual foi exportado mesmo assim
    assert c["proxima_tentativa"] == r["youtube"]["proxima"]
    # ainda dentro da espera: nada acontece
    assert publish.publicar_pendentes(cfg) == 0


def test_conta_nao_conectada_vira_falha_na_hora(cfg):
    cid = _corte_aprovado(cfg)
    cfg["publicacao"]["tiktok"]["modo"] = "manual"
    publish.publicar_pendentes(cfg)  # YouTube em modo api e sem login
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    r = json.loads(c["resultado"])
    assert c["status"] == "falhou"
    assert "não conectado" in r["youtube"]["erro"] and r["youtube"]["tentativas"] == 3
    # tentar de novo zera só o que falhou
    assert publish.tentar_de_novo(cid)
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    r = json.loads(c["resultado"])
    assert c["status"] == "aprovado" and "youtube" not in r and r["tiktok"]["manual"]


def test_sucesso_marca_publicado(cfg, monkeypatch):
    cid = _corte_aprovado(cfg)
    cfg["publicacao"]["tiktok"]["modo"] = "manual"
    monkeypatch.setattr(publish, "youtube_upload", lambda *a, **k: "https://youtube.com/shorts/x")
    publish.publicar_pendentes(cfg)
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    assert c["status"] == "publicado" and c["publicado_em"]
    assert json.loads(c["resultado"])["youtube"]["link"] == "https://youtube.com/shorts/x"


def test_nunca_publica_duas_vezes_em_paralelo(cfg, monkeypatch):
    """A tela ("Postar agora") e o agendador chamando ao mesmo tempo: só um envio."""
    _corte_aprovado(cfg)
    cfg["publicacao"]["tiktok"]["modo"] = "manual"
    envios = []

    def lento(*a, **k):
        envios.append(1)
        time.sleep(0.5)
        return "https://youtube.com/shorts/x"
    monkeypatch.setattr(publish, "youtube_upload", lento)
    ts = [threading.Thread(target=publish.publicar_pendentes, args=(cfg,)) for _ in range(3)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert len(envios) == 1


def test_corte_marcado_como_publicando_nao_e_pego_de_novo(cfg, monkeypatch):
    cid = _corte_aprovado(cfg)
    db.update("cortes", cid, status="publicando")
    monkeypatch.setattr(publish, "youtube_upload", lambda *a, **k: 1 / 0)
    assert publish.publicar_pendentes(cfg) == 0


def test_envio_interrompido_vira_falha_com_aviso(cfg):
    cid = _corte_aprovado(cfg)
    db.update("cortes", cid, status="publicando")
    assert publish.recuperar_interrompidos() == 1
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    assert c["status"] == "falhou" and "Confira" in c["erro"]


def test_envio_em_andamento_nao_e_marcado_como_interrompido(cfg):
    cid = _corte_aprovado(cfg)
    db.update("cortes", cid, status="publicando")
    with estado.trava("publicacao", espera=0) as ok:
        assert ok
        assert publish.recuperar_interrompidos() == 0
    assert db.one("SELECT status FROM cortes WHERE id = ?", cid)["status"] == "publicando"


def test_postagem_manual(cfg):
    cid = _corte_aprovado(cfg)
    cfg["publicacao"]["youtube"]["modo"] = "manual"
    cfg["publicacao"]["tiktok"]["modo"] = "manual"
    publish.publicar_pendentes(cfg)
    assert db.one("SELECT status FROM cortes WHERE id = ?", cid)["status"] == "publicado"
    pend = publish.pendencias_manuais()
    assert {p["plataforma"] for p in pend} == {"youtube", "tiktok"}
    assert publish.marcar_postado(cid, "tiktok", "https://www.tiktok.com/@x/video/1")
    assert {p["plataforma"] for p in publish.pendencias_manuais()} == {"youtube"}
    r = json.loads(db.one("SELECT resultado FROM cortes WHERE id = ?", cid)["resultado"])
    assert r["tiktok"]["postado"] and r["tiktok"]["link"].startswith("https://")
    assert publish.marcar_postado(cid, "tiktok", postado=False)
    assert len(publish.pendencias_manuais()) == 2


def test_situacao():
    s = publish.situacao
    assert s({"youtube": {"ok": True}}, ["youtube"]) == ("publicado", None)
    assert s({"youtube": {"erro": "x", "tentativas": 3}}, ["youtube"]) == ("falhou", None)
    assert s({"youtube": {"erro": "x", "tentativas": 1, "proxima": "2026-01-01T10:05:00"}}, ["youtube"]) == \
        ("aprovado", "2026-01-01T10:05:00")
    assert s({"youtube": {"ok": True}, "tiktok": {"erro": "x", "tentativas": 3}}, ["youtube", "tiktok"])[0] == "falhou"


def test_youtube_agendado_sobe_antes_e_o_resto_espera(cfg, monkeypatch):
    """agendar_no_youtube: o vídeo sobe logo depois de aprovar e o próprio YouTube publica no horário;
    o TikTok (manual) só vai para "Para postar" quando o horário chega."""
    from datetime import datetime, timedelta
    cfg["publicacao"]["youtube"].update(modo="api", agendar_no_youtube=True)
    cfg["publicacao"]["tiktok"]["modo"] = "manual"
    pid = novo_podcast()
    novo_episodio(pid)
    futuro = (datetime.now() + timedelta(days=1)).isoformat(timespec="seconds")
    cid = novo_corte(status="aprovado", agendado_para=futuro)
    enviados = []

    def upload(arquivo, textos, conta, privacidade, publicar_em=None, categoria="22"):
        enviados.append((publicar_em, categoria))
        return "https://youtube.com/shorts/abcdefghijk"
    monkeypatch.setattr(publish, "youtube_upload", upload)
    publish.publicar_pendentes(cfg)
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    r = json.loads(c["resultado"])
    assert enviados == [(futuro, "27")]  # categoria do nicho (Educação)
    assert r["youtube"]["agendado"] == futuro and r["youtube"]["video_id"] == "abcdefghijk" and "tiktok" not in r
    assert c["status"] == "aprovado"
    publish.publicar_pendentes(cfg)  # antes da hora: nada a fazer, nada sobe de novo
    assert len(enviados) == 1
    db.update("cortes", cid, agendado_para="2026-01-01T10:00:00")  # chegou a hora
    publish.publicar_pendentes(cfg)
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    r = json.loads(c["resultado"])
    assert r["tiktok"]["manual"] and c["status"] == "publicado" and len(enviados) == 1


def test_textos_com_modelo_e_comentario_fixado(cfg):
    pid = novo_podcast()
    novo_episodio(pid)
    cid = novo_corte(comentario=json.dumps({"pergunta": "Quem tem razão?", "opcoes": ["O sócio", "O dono"]}))
    t = publish.montar_textos(db.one("SELECT * FROM cortes WHERE id = ?", cid), cfg)
    assert t["comentario_fixado"].startswith("Quem tem razão?\n\n1️⃣ O sócio\n2️⃣ O dono")
    assert "Papo de Dono" in t["descricao_youtube"] and "{" not in t["descricao_youtube"]
    sem = novo_corte(legenda_tiktok="Ele exagerou ou falou o que ninguém aceita?")
    t = publish.montar_textos(db.one("SELECT * FROM cortes WHERE id = ?", sem), cfg)
    assert t["comentario_fixado"].startswith("Ele exagerou ou falou o que ninguém aceita? 👇")


def test_postado_a_mao_pela_versao_anterior_nao_volta_para_postar(cfg):
    """Cortes marcados como postados antes da junção (resultado com ok + manual, sem "postado")."""
    pid = novo_podcast()
    novo_episodio(pid)
    novo_corte(status="publicado", resultado={"youtube": {"ok": True, "manual": "postado à mão"}})
    pendente = novo_corte(status="publicado", resultado={"tiktok": {"manual": "/x/corte.mp4"}})
    assert [x["corte"]["id"] for x in publish.pendencias_manuais()] == [pendente]
