"""Rodada de ponta a ponta com download, Whisper, IA e edição simulados."""
import json
from pathlib import Path

import pytest

from autoclips import db, estado, pipeline
from autoclips.config import CLIPS_DIR

from conftest import novo_episodio, novo_podcast, transcricao


@pytest.fixture
def simulado(monkeypatch):
    """Troca as partes pesadas por versões instantâneas e conta as chamadas."""
    chamadas = {"ia": 0, "video": 0, "trecho": 0, "render": 0}

    def audio(url, pasta, progresso=None):
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / "audio.m4a").write_bytes(b"a")
        return pasta / "audio.m4a"

    def video(url, pasta, max_height=1080, progresso=None):
        chamadas["video"] += 1
        (pasta / "video.mp4").write_bytes(b"v")
        return pasta / "video.mp4"

    def trecho(url, ini, fim, out):
        chamadas["trecho"] += 1
        out.write_bytes(b"t")
        return out

    def transcrever(audio, cfg, progresso=None):
        return transcricao(audio.parent.name)

    def ia(ep, tr, nicho, cfg, formato):
        chamadas["ia"] += 1
        base = {"motivo": "m", "riscos": "nenhum", "gancho": "G", "titulo_youtube": "T", "legenda_tiktok": "L",
                "descricao": "D", "hashtags": ["#a"]}
        if formato == "curto":
            return {"resumo_episodio": "resumo", "cortes": [
                {**base, "notas": dict.fromkeys(("gancho", "autonomia", "valor", "fechamento"), 9),
                 "partes": [{"inicio": 10, "fim": 60, "titulo": "a"}]},
                {**base, "notas": dict.fromkeys(("gancho", "autonomia", "valor", "fechamento"), 8),
                 "partes": [{"inicio": 100, "fim": 160, "titulo": "b"}]}]}
        return {"resumo_episodio": "resumo", "cortes": []}

    def render(fonte, out, off, dur, words, gancho, cfg, orientacao="vertical", mostrar_gancho=True, segs=None,
               vinheta=True, fps=None, cartela=None, destaques=None, pulos=None, tarja=None, cartoes=None):
        chamadas.setdefault("destaques", []).append(destaques)
        chamadas.setdefault("cartelas", []).append(cartela)
        chamadas.setdefault("tarjas", []).append(tarja)
        chamadas["render"] += 1
        chamadas.setdefault("fontes", []).append(Path(fonte).name)
        out.write_bytes(b"pronto")
        return {"layout": "rosto", "rosto_visivel": 0.95, "duracao": round(dur, 1), "thumb": None}

    monkeypatch.setattr(pipeline.yt, "download_audio", audio)
    monkeypatch.setattr(pipeline.yt, "download_video", video)
    monkeypatch.setattr(pipeline.yt, "download_section", trecho)
    monkeypatch.setattr(pipeline.transcribe, "transcribe", transcrever)
    monkeypatch.setattr(pipeline.analyze, "consultar_ia", ia)
    monkeypatch.setattr(pipeline.edit, "pausas", lambda *a, **k: None)
    monkeypatch.setattr(pipeline.edit, "render", render)
    for nome in ("liberar_aguardando", "descobrir_episodios", "sync_config_podcasts"):
        monkeypatch.setattr(pipeline.discover, nome, lambda cfg: None)  # sem internet nos testes
    return chamadas


def test_rodada_processa_fila_e_baixa_o_episodio_uma_vez(cfg, simulado):
    pid = novo_podcast()
    novo_episodio(pid, "ep1", status="novo", nota=8, duracao=3600)
    assert pipeline.rodar(cfg, descobrir_podcasts=False, cortar=True) is True
    cortes = db.q("SELECT * FROM cortes ORDER BY id")
    assert [c["status"] for c in cortes] == ["revisar", "revisar"]
    assert simulado["video"] == 1 and simulado["trecho"] == 0  # um download só, usado pelos dois cortes
    assert set(simulado["fontes"]) == {"video.mp4"}
    ep = db.one("SELECT * FROM episodios WHERE id = 'ep1'")
    assert ep["status"] == "pronto" and ep["resumo"] == "resumo" and ep["processado_s"] is not None
    assert not (Path(cortes[0]["arquivo"]).parent.parent / "episodios" / "ep1" / "video.mp4").exists()
    palavras = json.loads((CLIPS_DIR / f"corte_{cortes[0]['id']}.json").read_text())["palavras"]
    assert palavras and all("o" in w for w in palavras)
    assert json.loads(cortes[0]["analise"])["gancho_renderizado"] == "G"
    assert estado.ler_progresso() is None and not estado.parada_pedida()


def test_retomar_episodio_nao_repete_cortes_nem_chama_a_ia(cfg, simulado):
    pid = novo_podcast()
    novo_episodio(pid, "ep1", status="novo", nota=8, duracao=3600)
    pipeline.rodar(cfg, descobrir_podcasts=False, cortar=True)
    primeiro = db.q("SELECT id FROM cortes")
    db.update("cortes", primeiro[1]["id"], status="erro", erro="falhou")
    db.update("episodios", "ep1", status="pausado")  # como se tivesse sido interrompido
    pipeline.rodar(cfg, descobrir_podcasts=False, cortar=True)
    cortes = db.q("SELECT id, status FROM cortes ORDER BY id")
    assert len(cortes) == 2 and all(c["status"] == "revisar" for c in cortes)
    assert simulado["ia"] == 2  # uma por formato na primeira vez; nenhuma na retomada (cache)


def test_parar_depois_do_episodio(cfg, simulado, monkeypatch):
    pid = novo_podcast()
    novo_episodio(pid, "ep1", status="novo", nota=9, duracao=3600)
    novo_episodio(pid, "ep2", status="novo", nota=8, duracao=3600)
    original = pipeline.processar_episodio

    def e_para(ep, cfg):
        original(ep, cfg)
        estado.pedir_parada()  # você clicou em "Parar depois deste episódio"
    monkeypatch.setattr(pipeline, "processar_episodio", e_para)
    pipeline.rodar(cfg, descobrir_podcasts=False, cortar=True)
    status = {e["id"]: e["status"] for e in db.q("SELECT id, status FROM episodios")}
    assert status == {"ep1": "pronto", "ep2": "novo"}
    assert not estado.parada_pedida()  # o pedido vale só para aquela rodada


def test_refazer_avulso_baixa_e_limpa(cfg, simulado):
    pid = novo_podcast()
    novo_episodio(pid, "ep1", status="pronto", duracao=3600)
    transcricao("ep1")
    cid = db.run("INSERT INTO cortes (episodio_id, nicho, formato, partes, inicio, fim, nota, gancho, titulo_youtube,"
                 " status, decidido_em) VALUES ('ep1', 'negocios', 'curto', ?, 10, 60, 8, 'NOVO', 'T', 'refazer', ?)",
                 json.dumps([{"inicio": 10, "fim": 60, "titulo": "T"}]), db.now())
    assert pipeline.refazer_avulso(cfg)
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    assert c["status"] == "revisar" and json.loads(c["analise"])["gancho_renderizado"] == "NOVO"
    # o episódio inteiro baixa mais rápido que um trecho (edicao.baixar_episodio_completo) e é apagado no fim
    assert simulado["video"] == 1 and simulado["trecho"] == 0
    assert not (CLIPS_DIR.parent / "episodios" / "ep1" / "video.mp4").exists()


def test_rodada_agendada_so_busca_sem_cortar_sozinho(cfg, simulado):
    """agenda.cortar_sozinho: false → o agendamento só procura; você confirma na tela Rodada."""
    pid = novo_podcast()
    novo_episodio(pid, "ep1", status="novo", nota=8, duracao=3600)
    cfg["agenda"]["cortar_sozinho"] = False
    assert pipeline.rodar(cfg, descobrir_podcasts=False) is True
    assert db.q("SELECT id FROM cortes") == [] and simulado["ia"] == 0
    assert pipeline.processar_lista(["ep1"], cfg) is True  # o botão "Cortar os episódios marcados"
    assert len(db.q("SELECT id FROM cortes WHERE status = 'revisar'")) == 2


def test_parar_agora_deixa_o_episodio_pausado_e_retoma(cfg, simulado, monkeypatch):
    """"Parar e guardar onde parou": o episódio fica pausado e continua sem repetir a IA."""
    pid = novo_podcast()
    novo_episodio(pid, "ep1", status="novo", nota=8, duracao=3600)
    original = pipeline.analyze.selecionar

    def para_no_meio(*a, **k):
        r = original(*a, **k)
        pipeline.CONTROLE.parar()  # clicou em parar enquanto a IA escolhia
        return r
    monkeypatch.setattr(pipeline.analyze, "selecionar", para_no_meio)
    pipeline.processar_lista(["ep1"], cfg)
    assert db.one("SELECT status FROM episodios WHERE id = 'ep1'")["status"] == "pausado"
    assert {c["status"] for c in db.q("SELECT status FROM cortes")} == {"cortando"}
    monkeypatch.setattr(pipeline.analyze, "selecionar", original)
    pipeline.processar_lista(["ep1"], cfg)
    assert db.one("SELECT status FROM episodios WHERE id = 'ep1'")["status"] == "pronto"
    assert [c["status"] for c in db.q("SELECT status FROM cortes")] == ["revisar", "revisar"]
    assert simulado["ia"] == 2  # curto e longo uma vez só (a retomada usa a resposta guardada)
    assert not estado.get("interromper") and not estado.get("pausar")


def test_estado_da_rodada_fica_no_banco(cfg, simulado, monkeypatch):
    """A tela (outro processo) lê o andamento da rodada pelo banco."""
    pid = novo_podcast()
    novo_episodio(pid, "ep1", status="novo", nota=8, duracao=3600)
    vistos = []
    original = pipeline.processar_episodio

    def olha(ep, cfg):
        vistos.append(pipeline.painel_rodada())
        original(ep, cfg)
    monkeypatch.setattr(pipeline, "processar_episodio", olha)
    pipeline.processar_lista(["ep1"], cfg)
    p = vistos[0]
    assert p["rodando"] and p["total"] == 1 and [f["chave"] for f in p["fases"]] == ["baixar", "transcrever",
                                                                                   "analisar", "editar"]
    assert pipeline.painel_rodada()["rodando"] is False
    ultima = estado.get("ultima_rodada")
    assert ultima["fila"][0]["estado"] == "pronto" and ultima["fila"][0]["cortes"] == 2


def test_longo_tem_cartela_com_ponte_e_tarja(monkeypatch, cfg):
    """Longo de 3 partes: cartela "Parte 2: <ponte>" da 2ª em diante e a tarja na primeira fala da pessoa."""
    from conftest import novo_corte, novo_episodio, novo_podcast, transcricao
    pid = novo_podcast(nome="Flow")
    novo_episodio(pid)
    transcricao()
    partes = [{"inicio": 10.0, "fim": 60.0, "titulo": "A"}, {"inicio": 80.0, "fim": 130.0, "titulo": "B", "ponte": "Só que o juro não cai"},
              {"inicio": 150.0, "fim": 190.0, "titulo": "C"}]
    cid = novo_corte(formato="longo", partes=partes, status="cortando", quem_fala="Olivia Carneiro", quem_fala_s=20.0)
    vistos = []

    def render(fonte, out, off, dur, words, gancho, cfg, cartela=None, tarja=None, **k):
        vistos.append((cartela, tarja))
        out.write_bytes(b"pronto")
        return {"layout": "original", "rosto_visivel": None, "duracao": round(dur, 1), "thumb": None}
    monkeypatch.setattr(pipeline.yt, "download_video", lambda url, pasta, **k: (pasta.mkdir(parents=True, exist_ok=True),
                                                                               (pasta / "video.mp4").write_bytes(b"v"),
                                                                               pasta / "video.mp4")[2])
    monkeypatch.setattr(pipeline.edit, "pausas", lambda *a, **k: None)
    monkeypatch.setattr(pipeline.edit, "render", render)
    monkeypatch.setattr(pipeline.edit, "juntar", lambda partes, final: final.write_bytes(b"junto"))
    monkeypatch.setattr(pipeline, "_miniaturas", lambda *a, **k: ([], None))
    ep = db.one(pipeline.CORTE_SQL, "ep1")
    pipeline.renderizar_corte(cid, ep, pipeline.transcricao("ep1"), cfg)
    assert db.one("SELECT status FROM cortes WHERE id = ?", cid)["status"] == "revisar"
    (c1, t1), (c2, t2), (c3, t3) = vistos
    assert c1 is None and c2 == ("Parte 2: Só que o juro não cai", "") and c3 == ("Parte 3: C", "")
    assert t1 and t1[:2] == ("Olivia Carneiro", "no Flow") and t2 is None and t3 is None


def test_curto_leva_os_cartoes_conferidos(monkeypatch, cfg):
    from conftest import novo_corte, novo_episodio, novo_podcast
    pid = novo_podcast()
    novo_episodio(pid)
    tr = {"segments": [{"start": 10.0, "end": 20.0, "text": "x", "words": [
        {"w": w, "s": 10.0 + i * 0.5, "e": 10.3 + i * 0.5} for i, w in enumerate(
            "e noventa por cento das empresas quebram em cinco anos sem caixa nenhum".split())]}]}
    c = {"inicio": 10.0, "fim": 20.0, "cartoes": [{"texto": "90% quebram em 5 anos", "tempo": 10.0},
                                                  {"texto": "70% quebram", "tempo": 10.0}]}
    assert pipeline._cartoes_conferidos(c, tr) == [{"texto": "90% quebram em 5 anos", "o": 10.5}]
    cid = novo_corte(cartoes=[{"texto": "90% quebram em 5 anos", "o": 10.5}])
    corte = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    words = [{"w": "noventa", "s": 0.2, "e": 0.5, "o": 10.5}]
    assert pipeline._cartoes_da_parte(corte, "curto", {"inicio": 10.0, "fim": 70.0}, words, cfg) == \
        [("90% quebram em 5 anos", 0.2)]
    assert pipeline._cartoes_da_parte(corte, "longo", {"inicio": 10.0, "fim": 70.0}, words, cfg) == []


def test_episodio_sem_cortes_avisa_o_motivo(cfg, simulado, monkeypatch):
    """A IA sugeriu, mas nenhum passou na nota: o episódio fica pronto com o motivo na tela (antes 'sumia')."""
    fracos = dict.fromkeys(("gancho", "autonomia", "valor", "fechamento"), 6)
    monkeypatch.setattr(pipeline.analyze, "consultar_ia", lambda ep, tr, nicho, cfg, formato: {
        "resumo_episodio": "r", "cortes": [] if formato != "curto" else [
            {"motivo": "m", "riscos": "nenhum", "gancho": "G", "titulo_youtube": "T", "legenda_tiktok": "L",
             "descricao": "D", "hashtags": ["#a"], "notas": fracos, "partes": [{"inicio": 10, "fim": 60, "titulo": "a"}]}]})
    pid = novo_podcast()
    novo_episodio(pid, "ep1", status="novo", nota=8, duracao=3600)
    pipeline.rodar(cfg, descobrir_podcasts=False, cortar=True)
    ep = db.one("SELECT * FROM episodios WHERE id = 'ep1'")
    assert ep["status"] == "pronto" and not db.q("SELECT id FROM cortes")
    assert "Nenhum corte passou na nota" in ep["erro"] and "1 curto" in ep["erro"] and "nenhum longo" in ep["erro"]
    assert "6,0" in ep["erro"]
    ultima = estado.get("ultima_rodada")["fila"][0]
    assert ultima["cortes"] == 0 and "Nenhum corte" in ultima["erro"]


def test_episodio_com_cortes_nao_tem_aviso(cfg, simulado):
    pid = novo_podcast()
    novo_episodio(pid, "ep1", status="novo", nota=8, duracao=3600)
    pipeline.rodar(cfg, descobrir_podcasts=False, cortar=True)
    assert db.one("SELECT erro FROM episodios WHERE id = 'ep1'")["erro"] is None
