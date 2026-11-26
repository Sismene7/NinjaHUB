"""Tela de revisão: páginas, ações, salvamento automático e proteção contra pedidos de fora."""
import json
from pathlib import Path

import pytest

from autoclips import db, discover, estado, limpeza, pipeline
from autoclips.app import app

from conftest import novo_corte, novo_episodio, novo_podcast, transcricao

HX = {"HX-Request": "true"}


@pytest.fixture
def cliente():
    app.testing = True
    return app.test_client()


@pytest.fixture
def corte():
    pid = novo_podcast()
    novo_episodio(pid)
    transcricao()
    return novo_corte()


def _form(**extra):
    base = {"gancho": "GANCHO", "titulo_youtube": "Novo título", "legenda_tiktok": "Leg", "descricao": "Desc",
            "hashtags": "teste #outra", "plat_presente": "1", "plat": ["youtube", "tiktok"]}
    base.update(extra)
    return base


def test_todas_as_paginas_abrem(cliente, corte):
    novo_corte(status="aprovado", agendado_para="2030-01-01T11:30:00")
    novo_corte(status="erro", erro="ffmpeg falhou")
    novo_corte(status="refazer")
    for url in ["/", "/?formato=longo", "/?ver=problemas", "/?ver=rejeitados", "/cortar", "/cortar/compilado",
                "/cortar/episodios", "/cortar/episodios?ver=todos", "/postar", "/postar/agenda", "/postar/publicados",
                "/resultados", "/ajustes/podcasts", "/ajustes/podcasts?ver=todos", "/ajustes/nichos", "/ajustes/sistema",
                "/ajustes/log", "/ajustes/log?so=erros", "/parcial/status", f"/corte/{corte}",
                f"/corte/{corte}/transcricao", f"/corte/{corte}/previa"]:
        r = cliente.get(url)
        assert r.status_code == 200, url
    html = cliente.get("/").get_data(as_text=True)
    assert "Revisar" in html and 'id="badge-revisar"' in html and "Aprovar" in html


def test_enderecos_antigos_levam_para_as_abas_novas(cliente):
    for antigo, novo in [("/rodada", "/cortar"), ("/episodios?ver=erro", "/cortar/episodios?ver=erro"),
                         ("/compilado", "/cortar/compilado"), ("/agenda", "/postar/agenda"), ("/fila", "/postar/agenda"),
                         ("/desempenho", "/resultados"), ("/podcasts?ver=pausado", "/ajustes/podcasts?ver=pausado"),
                         ("/nichos", "/ajustes/nichos"), ("/contas", "/ajustes/sistema"), ("/log?so=erros", "/ajustes/log?so=erros"),
                         ("/ajustes", "/ajustes/podcasts")]:
        r = cliente.get(antigo)
        assert r.status_code == 302 and r.headers["Location"].endswith(novo), antigo


def test_rejeitar_com_motivo_num_clique(cliente, corte):
    html = cliente.get("/").get_data(as_text=True)
    assert 'value="rejeitar:comeco"' in html  # o menu de rejeitar já traz os motivos
    r = cliente.post(f"/corte/{corte}", data=_form(acao="rejeitar:comeco"), headers=HX)
    c = db.one("SELECT status, motivo_rejeicao, arquivo FROM cortes WHERE id = ?", corte)
    assert c["status"] == "rejeitado" and c["motivo_rejeicao"] == "comeco" and c["arquivo"] is None
    assert "opcao on" in r.get_data(as_text=True)
    cliente.post(f"/corte/{corte}/revisar", headers=HX)  # desfazer tira o motivo
    assert db.one("SELECT motivo_rejeicao FROM cortes WHERE id = ?", corte)["motivo_rejeicao"] is None
    cid = novo_corte()
    cliente.post(f"/corte/{cid}", data=_form(acao="rejeitar:inventado"), headers=HX)  # motivo que não existe: rejeita sem motivo
    c = db.one("SELECT status, motivo_rejeicao FROM cortes WHERE id = ?", cid)
    assert c["status"] == "rejeitado" and c["motivo_rejeicao"] is None


def test_alertas_so_no_revisar(cliente):
    from autoclips import alertas
    alertas.criar("regra", "Alerta só na revisão", "warn", notificar=False)
    assert "Alerta só na revisão" in cliente.get("/").get_data(as_text=True)
    assert "Alerta só na revisão" not in cliente.get("/postar").get_data(as_text=True)
    assert "Alerta só na revisão" in cliente.get("/ajustes/podcasts").get_data(as_text=True)  # no histórico da vigia


def test_aprovar_sem_plataforma_avisa_e_salva_textos(cliente, corte):
    r = cliente.post(f"/corte/{corte}", data=_form(plat=[], acao="aprovar"), headers=HX)
    assert "Marque pelo menos uma plataforma" in r.get_data(as_text=True)
    c = db.one("SELECT * FROM cortes WHERE id = ?", corte)
    assert c["status"] == "revisar" and c["titulo_youtube"] == "Novo título"
    assert json.loads(c["hashtags"]) == ["#teste", "#outra"]


def test_gancho_mudado_bloqueia_aprovar(cliente, corte):
    r = cliente.post(f"/corte/{corte}", data=_form(gancho="OUTRO GANCHO", acao="aprovar"), headers=HX)
    assert "Você mudou o gancho" in r.get_data(as_text=True)
    assert db.one("SELECT status FROM cortes WHERE id = ?", corte)["status"] == "revisar"


def test_aprovar_e_desfazer(cliente, corte):
    r = cliente.post(f"/corte/{corte}", data=_form(acao="aprovar"), headers=HX)
    assert "agendado para" in r.get_data(as_text=True)
    assert "vagas" in json.loads(r.headers["HX-Trigger"])
    c = db.one("SELECT * FROM cortes WHERE id = ?", corte)
    assert c["status"] == "aprovado" and c["agendado_para"]
    # aprovar de novo (clique duplo) não muda nada
    r = cliente.post(f"/corte/{corte}", data=_form(acao="aprovar"), headers=HX)
    assert "já tinha sido decidido" in r.headers["HX-Trigger"].encode().decode("unicode_escape")
    r = cliente.post(f"/corte/{corte}/desfazer", headers=HX)
    c = db.one("SELECT * FROM cortes WHERE id = ?", corte)
    assert c["status"] == "revisar" and c["agendado_para"] is None
    assert 'class="corte curto' in r.get_data(as_text=True)


def test_rejeitar_apaga_o_video_e_reabrir_refaz(cliente, corte):
    arquivo = Path(db.one("SELECT arquivo FROM cortes WHERE id = ?", corte)["arquivo"])
    assert arquivo.exists()
    cliente.post(f"/corte/{corte}", data=_form(acao="rejeitar"), headers=HX)
    c = db.one("SELECT status, arquivo FROM cortes WHERE id = ?", corte)
    assert c["status"] == "rejeitado" and c["arquivo"] is None and not arquivo.exists()
    cliente.post(f"/corte/{corte}/revisar", headers=HX)  # sem o vídeo, reabrir põe na fila para refazer
    assert db.one("SELECT status FROM cortes WHERE id = ?", corte)["status"] == "refazer"


def test_ja_postei_marca_publicado_e_apaga(cliente, corte):
    arquivo = Path(db.one("SELECT arquivo FROM cortes WHERE id = ?", corte)["arquivo"])
    r = cliente.post(f"/corte/{corte}", data=_form(acao="postado"), headers=HX)
    c = db.one("SELECT * FROM cortes WHERE id = ?", corte)
    assert c["status"] == "publicado" and not arquivo.exists() and "postado" in r.headers["HX-Trigger"]
    resultado = json.loads(c["resultado"])
    assert resultado["youtube"]["manual"] and resultado["tiktok"]["postado"]


def test_comentario_fixado_e_previa(cliente, corte):
    cliente.post(f"/corte/{corte}/salvar", data=_form(comentario_pergunta="Quem tem razão?",
                                                      comentario_opcoes="O sócio\nO dono"), headers=HX)
    assert json.loads(db.one("SELECT comentario FROM cortes WHERE id = ?", corte)["comentario"]) == {
        "pergunta": "Quem tem razão?", "opcoes": ["O sócio", "O dono"]}
    html = cliente.get(f"/corte/{corte}/previa").get_data(as_text=True)
    assert "Comentário fixado" in html and "1️⃣ O sócio" in html and "Responde com o número" in html


def test_apagar_videos_dos_publicados(cliente):
    pid = novo_podcast()
    novo_episodio(pid)
    cid = novo_corte(status="publicado")
    arquivo = Path(db.one("SELECT arquivo FROM cortes WHERE id = ?", cid)["arquivo"])
    assert "Apagar vídeos dos publicados" in cliente.get("/postar/publicados").get_data(as_text=True)
    cliente.post("/apagar-publicados", headers=HX)
    assert not arquivo.exists() and db.one("SELECT arquivo FROM cortes WHERE id = ?", cid)["arquivo"] is None
    assert "vídeo apagado" in cliente.get("/postar/publicados").get_data(as_text=True)


def test_rodada_lista_e_controle(cliente, cfg, monkeypatch):
    pid = novo_podcast()
    novo_episodio(pid, "ep1", status="novo", nota=8)
    novo_episodio(pid, "ep2", status="pausado", nota=5)
    html = cliente.get("/cortar").get_data(as_text=True)
    assert "Cortar os episódios marcados" in html and "pausado: continua de onde parou" in html
    assert 'data-estimativa="' in html  # o tempo estimado aparece ao marcar
    assert html.index("Episódio ep2") < html.index("Episódio ep1")  # o pausado vem primeiro
    pedidos = []
    monkeypatch.setattr(pipeline, "cortar_em_segundo_plano", lambda ids: pedidos.append(ids) or True)
    cliente.post("/rodada/cortar", data={"ep": ["ep2", "ep1"]}, headers=HX)
    assert pedidos == [["ep2", "ep1"]]
    r = cliente.post("/rodada/pausar", headers=HX)  # sem rodada: só avisa
    assert r.status_code == 200 and not estado.get("pausar")
    assert cliente.get("/rodada/estado").get_json()["rodando"] is False


def test_compilado_pagina(cliente):
    html = cliente.get("/cortar/compilado").get_data(as_text=True)
    assert "Compilado de uma pessoa" in html and "Buscar episódios com essa pessoa" in html


def test_salvamento_automatico(cliente, corte):
    r = cliente.post(f"/corte/{corte}/salvar", data=_form(titulo_youtube="Salvo sozinho"), headers=HX)
    assert r.headers["HX-Reswap"] == "none"
    assert db.one("SELECT titulo_youtube FROM cortes WHERE id = ?", corte)["titulo_youtube"] == "Salvo sozinho"
    db.update("cortes", corte, status="aprovado")
    cliente.post(f"/corte/{corte}/salvar", data=_form(titulo_youtube="Depois de aprovado"), headers=HX)
    assert db.one("SELECT titulo_youtube FROM cortes WHERE id = ?", corte)["titulo_youtube"] == "Salvo sozinho"


def test_refazer_e_ajuste_de_trecho(cliente, corte):
    r = cliente.post(f"/corte/{corte}/trecho", data={"inicio": "15", "fim": "60"}, headers=HX)
    assert r.status_code == 200
    c = db.one("SELECT * FROM cortes WHERE id = ?", corte)
    assert c["status"] == "refazer" and c["inicio"] < 16
    assert "Na fila para refazer" in r.get_data(as_text=True)


def test_transcricao_mostra_frases_e_contexto(cliente, corte):
    html = cliente.get(f"/corte/{corte}/transcricao").get_data(as_text=True)
    assert "começar aqui" in html and "frase dentro" in html and "frase fora" in html


def test_bloqueia_pedidos_de_outro_site(cliente, corte):
    r = cliente.post(f"/corte/{corte}", data=_form(acao="aprovar"), headers={"Origin": "https://site-malicioso.com"})
    assert r.status_code == 403
    r = cliente.post(f"/corte/{corte}", data=_form(acao="aprovar"), headers={"Sec-Fetch-Site": "cross-site"})
    assert r.status_code == 403
    r = cliente.get("/", headers={"Host": "malicioso.com:8765"})
    assert r.status_code == 403
    assert db.one("SELECT status FROM cortes WHERE id = ?", corte)["status"] == "revisar"
    r = cliente.post(f"/corte/{corte}", data=_form(acao="aprovar"), headers={"Origin": "http://localhost", **HX})
    assert r.status_code == 200


def test_agenda_mudar_horario_e_voltar(cliente, corte):
    db.update("cortes", corte, status="aprovado", agendado_para="2030-01-01T11:30:00")
    r = cliente.post(f"/agenda/{corte}/horario", data={"quando": "2030-01-02T09:15"}, headers=HX)
    assert r.headers.get("HX-Refresh") == "true"
    assert db.one("SELECT agendado_para FROM cortes WHERE id = ?", corte)["agendado_para"] == "2030-01-02T09:15:00"
    cliente.post(f"/agenda/{corte}/voltar", headers=HX)
    assert db.one("SELECT status FROM cortes WHERE id = ?", corte)["status"] == "revisar"


def test_postar_a_mao_pela_agenda(cliente, corte):
    db.update("cortes", corte, status="aprovado", agendado_para="2030-01-01T11:30:00",
              resultado={"youtube": {"erro": "sem conta", "tentativas": 1}})
    assert f"/agenda/{corte}/manual" in cliente.get("/postar/agenda").get_data(as_text=True)
    r = cliente.post(f"/agenda/{corte}/manual", headers=HX)
    assert r.headers.get("HX-Redirect") == "/postar"
    c = db.one("SELECT * FROM cortes WHERE id = ?", corte)
    res = json.loads(c["resultado"])
    assert c["status"] == "publicado" and res["youtube"]["manual"] and res["tiktok"]["manual"]
    html = cliente.get("/postar").get_data(as_text=True)
    assert f"/postar/{corte}/tiktok" in html and f"#{corte}<" in html and f"corte_{corte}.mp4" in html
    cliente.post(f"/postar/{corte}/youtube", data={"postado": "1"}, headers=HX)
    cliente.post(f"/postar/{corte}/tiktok", data={"postado": "1"}, headers=HX)
    assert f"/postar/{corte}/tiktok" not in cliente.get("/postar").get_data(as_text=True)


def test_podcast_mudado_na_tela_continua_depois_da_rodada(cliente, cfg):
    discover.sync_config_podcasts(cfg)
    p = db.one("SELECT * FROM podcasts WHERE nome = 'G4 Podcasts'")
    cliente.post(f"/podcast/{p['id']}", data={"status": "ignorado"}, headers=HX)
    cliente.post(f"/podcast/{p['id']}", data={"permissao": "liberado", "prova": "https://print"}, headers=HX)
    discover.sync_config_podcasts(cfg)
    p = db.one("SELECT * FROM podcasts WHERE id = ?", p["id"])
    assert p["status"] == "ignorado" and p["prova"] == "https://print" and p["prova_em"]


def test_episodio_tirar_da_fila_e_voltar(cliente):
    pid = novo_podcast()
    novo_episodio(pid, "e9", status="novo")
    cliente.post("/episodio/e9", data={"acao": "tirar"}, headers=HX)
    assert db.one("SELECT status FROM episodios WHERE id = 'e9'")["status"] == "ignorado"
    cliente.post("/episodio/e9", data={"acao": "fila"}, headers=HX)
    e = db.one("SELECT * FROM episodios WHERE id = 'e9'")
    assert e["status"] == "novo" and e["prioridade"] == 1


def test_parar_sem_rodada(cliente):
    r = cliente.post("/parar", data={"sim": "1"}, headers=HX)
    assert "Nenhuma rodada" in r.headers["HX-Trigger"].encode().decode("unicode_escape")


def test_limpeza_apaga_so_o_que_pode(cfg):
    pid = novo_podcast()
    novo_episodio(pid)
    velho = "2020-01-01T00:00:00"
    rej = novo_corte(status="rejeitado", decidido_em=velho)
    pend = novo_corte(status="publicado", publicado_em=velho,
                      resultado={"tiktok": {"manual": "/nao/existe.mp4"}})  # falta você postar: fica
    pub = novo_corte(status="publicado", publicado_em=velho, resultado={"youtube": {"ok": True}})
    rev = novo_corte(status="revisar", criado_em=velho)
    r = limpeza.limpar(cfg)
    assert r["arquivos"] == 2
    arquivos = {c["id"]: c["arquivo"] for c in db.q("SELECT id, arquivo FROM cortes")}
    assert arquivos[rej] is None and arquivos[pub] is None
    assert arquivos[pend] and arquivos[rev]


# ---------------------------------------------------------------- páginas e ações novas
def test_paginas_novas_abrem(cliente, corte, cfg):
    from autoclips import alertas
    alertas.criar("regra", "PrimoCast foi pausado: teste.", "bad", "/podcasts", notificar=False)
    for url in ["/resultados", "/ajustes/nichos", "/ajustes/podcasts?ver=pausado"]:
        r = cliente.get(url)
        assert r.status_code == 200, url
    assert "PrimoCast foi pausado" in cliente.get("/").get_data(as_text=True)  # alerta no topo


def test_motivo_da_rejeicao(cliente, corte):
    cliente.post(f"/corte/{corte}", data=_form(acao="rejeitar"), headers=HX)
    html = cliente.post(f"/corte/{corte}/motivo", data={"motivo": "comeco"}, headers=HX).get_data(as_text=True)
    assert db.one("SELECT motivo_rejeicao FROM cortes WHERE id = ?", corte)["motivo_rejeicao"] == "comeco"
    assert "opcao on" in html
    cliente.post(f"/corte/{corte}/motivo", data={"motivo": "invalido"}, headers=HX)
    assert db.one("SELECT motivo_rejeicao FROM cortes WHERE id = ?", corte)["motivo_rejeicao"] == "comeco"


def test_escolher_miniatura(cliente, tmp_path):
    pid = novo_podcast()
    novo_episodio(pid)
    minis = []
    for k in range(3):
        m = tmp_path / f"m{k}.jpg"
        m.write_bytes(b"jpg")
        minis.append(str(m))
    cid = novo_corte(formato="longo", miniaturas=minis, miniatura=minis[0])
    assert "minis-grade" in cliente.get("/").get_data(as_text=True)
    cliente.post(f"/corte/{cid}/miniatura", data={"escolha": "3"}, headers=HX)
    assert db.one("SELECT miniatura FROM cortes WHERE id = ?", cid)["miniatura"] == minis[2]
    assert cliente.get(f"/miniatura/{cid}/0").status_code == 200
    cliente.post(f"/corte/{cid}/miniatura", data={"escolha": "0"}, headers=HX)
    assert db.one("SELECT miniatura FROM cortes WHERE id = ?", cid)["miniatura"] == ""
    assert cliente.get(f"/miniatura/{cid}/0").status_code == 404


def test_alternativas_aparecem(cliente):
    pid = novo_podcast()
    novo_episodio(pid)
    novo_corte(alternativas={"titulos": ["Outro título A", "Outro título B"], "ganchos": ["OUTRO GANCHO"]})
    html = cliente.get("/").get_data(as_text=True)
    assert "Outro título A" in html and 'data-valor="OUTRO GANCHO"' in html


def test_alerta_visto(cliente):
    from autoclips import alertas
    aid = alertas.criar("regra", "Teste de alerta", "warn", notificar=False)
    r = cliente.post(f"/alerta/{aid}/visto", headers=HX)
    assert r.status_code == 200 and "HX-Reswap" not in r.headers
    assert alertas.abertos() == []


def test_nicho_pela_tela(cliente):
    from autoclips.config import CONFIG_PATH, load
    antes = CONFIG_PATH.read_text(encoding="utf-8")
    try:
        r = cliente.post("/nichos/salvar", data={"novo": "1", "nome": "financas", "descricao": "finanças pessoais",
                                                 "buscas": "podcast finanças\npodcast investimentos",
                                                 "hashtags": "#financas investimentos", "formatos": ["curto"]},
                         headers=HX)
        assert r.headers.get("HX-Refresh") == "true"
        assert load()["nichos"]["financas"]["buscas"] == ["podcast finanças", "podcast investimentos"]
        r = cliente.post("/nichos/salvar", data={"novo": "1", "nome": "Ruim Demais", "descricao": "x", "buscas": "y"},
                         headers=HX)
        assert "letra" in r.get_data(as_text=True)
        r = cliente.post("/nichos/postagem", data={"formato": "curto", "horarios": "07:00, 19:30"}, headers=HX)
        assert load()["agenda"]["horarios_postagem"]["curto"] == ["07:00", "19:30"]
    finally:
        CONFIG_PATH.write_text(antes, encoding="utf-8")


def test_sugerir_nicho_com_ia(cliente, monkeypatch):
    monkeypatch.setattr("autoclips.analyze.sugerir_nicho",
                        lambda d, cfg: {"buscas": ["podcast finanças pessoais episódio completo"], "hashtags": ["#financas"]})
    html = cliente.post("/nichos/sugerir", data={"novo": "1", "nome": "financas", "descricao": "finanças"},
                        headers=HX).get_data(as_text=True)
    assert "podcast finanças pessoais episódio completo" in html and "A IA sugeriu" in html


def test_reorganizar_pela_agenda(cliente):
    pid = novo_podcast()
    novo_episodio(pid)
    r = cliente.post("/agenda/reorganizar/negocios/curto", headers=HX)
    assert r.headers.get("HX-Refresh") == "true"


def test_abrir_pasta_do_video(cliente, monkeypatch):
    from autoclips import sistema
    pid = novo_podcast()
    novo_episodio(pid)
    cid = novo_corte(status="publicado", resultado={"tiktok": {"manual": "/nao/existe.mp4"}})
    abertos = []
    monkeypatch.setattr(sistema, "revelar", lambda arq: abertos.append(arq))
    assert "Abrir a pasta" in cliente.get("/postar/publicados").get_data(as_text=True)
    r = cliente.post(f"/postar/{cid}/tiktok/mostrar", headers=HX)
    arquivo = db.one("SELECT arquivo FROM cortes WHERE id = ?", cid)["arquivo"]
    assert abertos == [arquivo] and "aberta" in r.headers["HX-Trigger"]  # o exportado sumiu: usa o vídeo do corte
    Path(arquivo).unlink()
    r = cliente.post(f"/postar/{cid}/tiktok/mostrar", headers=HX)
    assert len(abertos) == 1 and "computador" in r.headers["HX-Trigger"]


def test_cartao_mostra_andamento_do_refazer(cliente, corte, cfg, monkeypatch):
    outro = novo_corte()
    pipeline.pedir_refazer(corte)
    pipeline.pedir_refazer(outro)
    html = cliente.get(f"/corte/{outro}", headers=HX).get_data(as_text=True)
    assert "2º da fila" in html

    vistos = []

    def falso_render(cid, ep, tr, cfg, avulso=False, aviso=None, **k):
        aviso("editando o vídeo", 0.5, 0.6)
        vistos.append(cliente.get(f"/corte/{cid}", headers=HX).get_data(as_text=True))
        db.update("cortes", cid, status="revisar")

    monkeypatch.setattr(pipeline, "renderizar_corte", falso_render)
    assert pipeline.refazer_pendentes(cfg) == 2
    assert "Refazendo: <b>editando o vídeo</b> · 50%" in vistos[0] and "60%" in vistos[0]
    assert estado.get("refazendo") is None  # some quando termina


def test_apagar_publicados_nao_apaga_o_que_falta_postar(cliente, corte, cfg):
    from autoclips import publish
    db.update("cortes", corte, status="aprovado", agendado_para="2030-01-01T11:30:00")
    assert publish.postar_a_mao(corte)
    arq = Path(db.one("SELECT arquivo FROM cortes WHERE id = ?", corte)["arquivo"])
    assert "Falta postar" in cliente.get("/postar/publicados").get_data(as_text=True)
    cliente.post("/apagar-publicados", headers=HX)
    cliente.post(f"/apagar-video/{corte}", headers=HX)
    assert arq.exists()  # ainda vai ser postado

    arq.unlink()  # sumiu do computador antes de postar: dá para refazer
    html = cliente.get("/postar").get_data(as_text=True)
    assert f"/postar/{corte}/refazer" in html
    cliente.post(f"/postar/{corte}/refazer", headers=HX)
    c = db.one("SELECT * FROM cortes WHERE id = ?", corte)
    assert c["status"] == "refazer" and json.loads(c["resultado"]) == {} and not c["agendado_para"]
    assert f"/postar/{corte}/" not in cliente.get("/postar").get_data(as_text=True)


def test_cartoes_de_numero_na_revisao(cliente, corte):
    db.update("cortes", corte, cartoes=[{"texto": "90% quebram", "o": 12.0}, {"texto": "5 anos", "o": 20.0}])
    html = cliente.get(f"/corte/{corte}", headers=HX).get_data(as_text=True)
    assert 'name="cartao_0"' in html and 'value="90% quebram"' in html
    cliente.post(f"/corte/{corte}/salvar", data={"cartoes_presente": "1", "cartao_0": "90% das empresas", "cartao_1": ""},
                 headers=HX)
    assert json.loads(db.one("SELECT cartoes FROM cortes WHERE id = ?", corte)["cartoes"]) == \
        [{"texto": "90% das empresas", "o": 12.0}]


def test_rodada_mostra_os_que_esperam_a_carencia(cliente):
    from conftest import novo_episodio, novo_podcast
    pid = novo_podcast()
    novo_episodio(pid, "esp1", status="aguardando", nota=5, duracao=3600)
    db.update("episodios", "esp1", libera_em="2099-01-01T10:00:00")
    html = cliente.get("/cortar").get_data(as_text=True)
    assert "1 episódio novo esperando" in html and "ver=aguardando" in html


def test_liberar_nao_descarta_por_falha_de_rede(cfg, monkeypatch):
    pid = novo_podcast()
    novo_episodio(pid, "esp2", status="aguardando", libera_em="2020-01-01T00:00:00")
    def falha(url):
        raise RuntimeError("Unable to download webpage: <urlopen error [Errno -3] Temporary failure>")
    monkeypatch.setattr(discover.yt, "video_info", falha)
    discover.liberar_aguardando(cfg)
    assert db.one("SELECT status FROM episodios WHERE id = 'esp2'")["status"] == "aguardando"
    monkeypatch.setattr(discover.yt, "video_info", lambda url: (_ for _ in ()).throw(RuntimeError("Video unavailable")))
    discover.liberar_aguardando(cfg)
    assert db.one("SELECT status FROM episodios WHERE id = 'esp2'")["status"] == "ignorado"


def test_episodio_antigo_posto_na_fila_por_voce_nao_volta_para_ignorados(cliente, cfg):
    pid = novo_podcast()
    novo_episodio(pid, "velho", status="ignorado", publicado_em="2020-01-01T10:00:00")
    db.update("episodios", "velho", erro="episódio antigo")
    cliente.post("/episodio/velho", data={"acao": "fila"})
    discover.expirar_antigos(cfg)
    e = db.one("SELECT status, prioridade FROM episodios WHERE id = 'velho'")
    assert e["status"] == "novo" and e["prioridade"] == 1
    assert "velho" in [x["id"] for x in pipeline.candidatos(cfg)]
