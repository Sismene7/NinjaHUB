"""IA que aprende, painel de desempenho, vigia, agenda inteligente, config.yaml e transcrição no Linux."""
import json
import subprocess
import sys
import types
from datetime import datetime, timedelta

import pytest

from autoclips import (aprendizado, alertas, config_yaml, db, metricas, publish, transcribe, vagas, vigia)
from autoclips.config import CONFIG_PATH, load

from conftest import novo_corte, novo_episodio, novo_podcast


def _iso(**delta):
    return (datetime.now() + timedelta(**delta)).isoformat(timespec="seconds")


# ---------------------------------------------------------------- a IA aprende
def test_resumo_do_gosto_precisa_de_decisoes():
    pid = novo_podcast()
    novo_episodio(pid)
    for _ in range(3):
        novo_corte(status="rejeitado", decidido_em=_iso(), motivo_rejeicao="comeco")
    assert aprendizado.resumo("negocios", "curto") is None  # poucas decisões ainda


def test_resumo_do_gosto():
    pid = novo_podcast()
    novo_episodio(pid)
    for i in range(4):
        novo_corte(status="rejeitado", decidido_em=_iso(minutes=-i), motivo_rejeicao="comeco" if i < 3 else "risco")
    textos_ia = json.dumps({"titulo_youtube": "Título da IA", "gancho": "G"})
    novo_corte(status="aprovado", decidido_em=_iso(), titulo_youtube="Título do editor", textos_ia=textos_ia)
    novo_corte(status="publicado", decidido_em=_iso(), titulo_youtube="Outro aprovado")
    texto = aprendizado.resumo("negocios", "curto")
    assert "Aprovou 2 e rejeitou 4" in texto
    assert "começo fraco (3)" in texto and "comece cada corte numa frase forte" in texto
    assert '"Título da IA" → "Título do editor"' in texto
    assert aprendizado.resumo("negocios", "longo") is None  # cada formato aprende separado


def test_pedido_da_ia_leva_o_gosto(cfg, monkeypatch):
    pid = novo_podcast()
    novo_episodio(pid)
    for i in range(6):
        novo_corte(status="rejeitado", decidido_em=_iso(minutes=-i), motivo_rejeicao="contexto")
    visto = {}
    monkeypatch.setattr("autoclips.analyze._chamar", lambda ctx, pedido, cfg: visto.setdefault("pedido", pedido))
    from autoclips import analyze
    ep = {"titulo": "Ep", "podcast": "Pod", "duracao": 3600, "nicho": "negocios"}
    analyze.consultar_ia(ep, {"segments": []}, cfg["nichos"]["negocios"], cfg, "curto")
    assert "sem contexto (6)" in visto["pedido"] and "titulos_alternativos" not in visto["pedido"]


# ---------------------------------------------------------------- agenda inteligente
def test_vaga_evita_mesmo_episodio_em_seguida(cfg):
    pid, pid2 = novo_podcast(), novo_podcast("Outro")
    novo_episodio(pid, "e1")
    novo_episodio(pid2, "e2")
    v1 = vagas.proxima_vaga("negocios", cfg, "curto")
    novo_corte("e1", status="aprovado", agendado_para=v1)
    c2 = novo_corte("e1")
    c3 = novo_corte("e2")
    # o corte do mesmo episódio pula a vaga colada; o de outro podcast pode ficar nela
    assert vagas.proxima_vaga("negocios", cfg, "curto", c2) > vagas.proxima_vaga("negocios", cfg, "curto", c3)


def test_reorganizar_espalha_episodios():
    pid, pid2 = novo_podcast(), novo_podcast("Outro")
    novo_episodio(pid, "e1")
    novo_episodio(pid2, "e2")
    horas = [_iso(days=1, hours=h) for h in range(4)]
    for h, ep in zip(horas, ["e1", "e1", "e2", "e2"]):
        novo_corte(ep, status="aprovado", agendado_para=h)
    assert vagas.reorganizar("negocios", "curto") > 0
    ordem = [r["episodio_id"] for r in db.q("SELECT episodio_id FROM cortes ORDER BY agendado_para")]
    assert all(a != b for a, b in zip(ordem, ordem[1:]))
    assert sorted(r["agendado_para"] for r in db.q("SELECT agendado_para FROM cortes")) == horas


def test_sugestao_de_horarios(cfg):
    cortes = [{"formato": "curto", "hora": h, "dias": 5, "views": v}
              for h, v in [("11:30", 100), ("11:30", 120), ("11:30", 90), ("18:00", 1000), ("18:00", 900),
                           ("18:00", 1100), ("21:00", 500), ("21:00", 400), ("21:00", 600), ("07:00", 2000),
                           ("07:00", 2500), ("07:00", 1800)]]
    s = vagas.sugerir_horarios(cortes, cfg, "curto")
    assert s and "07:00" in s["sugeridos"] and "11:30" not in s["sugeridos"] and s["melhor"] == "07:00"
    assert vagas.sugerir_horarios(cortes[:5], cfg, "curto") is None  # poucos dados


# ---------------------------------------------------------------- vigia
def test_vigia_pausa_podcast_que_passou_a_proibir(cfg, monkeypatch):
    pid = novo_podcast(permissao_detectada="liberado", vigia_em="2026-11-01T10:00:00")
    novo_episodio(pid)
    cid = novo_corte(status="aprovado", agendado_para=_iso(days=1))
    monkeypatch.setattr("autoclips.discover._avaliar_canal", lambda url, d: {
        "nome": "PrimoCast", "seguidores": 1, "media_views": 10, "nota": 5,
        "permissao_detectada": "proibido", "evidencia": "Não autorizamos cortes"})
    r = vigia.checar_regras(cfg)
    assert r["pausados"] == 1
    p = db.one("SELECT * FROM podcasts WHERE id = ?", pid)
    assert p["status"] == "pausado" and "Não autorizamos" in p["pausa_motivo"]
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    assert c["status"] == "revisar" and "pausado" in json.loads(c["analise"])["alertas"][0]
    assert any("pausado" in a["texto"] for a in alertas.abertos())
    # pausado sai da fila mesmo com episódio pedido por você
    from autoclips import discover
    novo_episodio(pid, "e9", status="novo", prioridade=1)
    assert discover.fila(cfg, 5) == []


def test_derrubada_por_direitos_pausa_o_podcast():
    pid = novo_podcast()
    novo_episodio(pid)
    cid = novo_corte(status="publicado", resultado={"youtube": {"ok": True, "link": "https://youtube.com/shorts/abcdefghijk"}})
    assert vigia.derrubado(cid, "youtube", "rejected (copyright)")
    assert not vigia.derrubado(cid, "youtube", "rejected (copyright)")  # não repete
    assert db.one("SELECT status FROM podcasts WHERE id = ?", pid)["status"] == "pausado"
    assert len(alertas.abertos()) == 2  # derrubada + pausa
    alertas.visto()
    assert alertas.abertos() == []


# ---------------------------------------------------------------- painel
def test_extrair_id():
    assert publish.extrair_id("youtube", "https://youtube.com/shorts/abcdefghijk") == "abcdefghijk"
    assert publish.extrair_id("youtube", "https://www.youtube.com/watch?v=abcdefghijk&t=3") == "abcdefghijk"
    assert publish.extrair_id("tiktok", "https://www.tiktok.com/@canal/video/7312345678901234567") == "7312345678901234567"
    assert publish.extrair_id("tiktok", "TikTok: publish_complete") is None


class _FakeYT:
    """Imita o cliente do YouTube Data API: views de um vídeo, outro rejeitado, um terceiro sumiu."""

    def __init__(self):
        self.pedidos = []

    def videos(self):
        return self

    def channels(self):
        return self

    def list(self, part, id=None, mine=None):
        self.pedidos.append(id)
        if mine:
            return types.SimpleNamespace(execute=lambda: {"items": [{"statistics": {"subscriberCount": "321"}}]})
        itens = [{"id": "aaaaaaaaaaa", "statistics": {"viewCount": "1500", "likeCount": "90", "commentCount": "4"},
                  "status": {"uploadStatus": "processed"}},
                 {"id": "bbbbbbbbbbb", "statistics": {}, "status": {"uploadStatus": "rejected", "rejectionReason": "duplicate"}}]
        return types.SimpleNamespace(execute=lambda: {"items": itens})


def test_coleta_do_youtube(cfg, monkeypatch):
    pid = novo_podcast()
    novo_episodio(pid)
    ids = {}
    for vid in ("aaaaaaaaaaa", "bbbbbbbbbbb", "ccccccccccc"):
        ids[vid] = novo_corte(status="publicado", publicado_em=_iso(days=-3), agendado_para=_iso(days=-3),
                              resultado={"youtube": {"ok": True, "link": f"https://youtube.com/shorts/{vid}"}})
    fake = _FakeYT()
    creds = types.SimpleNamespace(has_scopes=lambda s: False)
    monkeypatch.setattr(publish, "yt_credenciais", lambda conta: creds)
    pacote = types.ModuleType("googleapiclient")
    pacote.__path__ = []
    monkeypatch.setitem(sys.modules, "googleapiclient", pacote)
    disc = types.ModuleType("googleapiclient.discovery")
    disc.build = lambda *a, **k: fake
    monkeypatch.setitem(sys.modules, "googleapiclient.discovery", disc)
    r = metricas.coletar(cfg)
    assert r["youtube"] == 1 and any("retenção" in a for a in r["avisos"])
    m = db.one("SELECT * FROM metricas WHERE corte_id = ?", ids["aaaaaaaaaaa"])
    assert m["views"] == 1500 and m["curtidas"] == 90
    for vid in ("bbbbbbbbbbb", "ccccccccccc"):
        res = json.loads(db.one("SELECT resultado FROM cortes WHERE id = ?", ids[vid])["resultado"])
        assert res["youtube"]["derrubado"]
    assert db.one("SELECT seguidores FROM canais WHERE plataforma = 'youtube'")["seguidores"] == 321


def test_coleta_sem_conta_avisa(cfg):
    pid = novo_podcast()
    novo_episodio(pid)
    novo_corte(status="publicado", publicado_em=_iso(days=-1), agendado_para=_iso(days=-1),
               resultado={"youtube": {"ok": True, "link": "https://youtube.com/shorts/aaaaaaaaaaa"}})
    r = metricas.coletar(cfg)
    assert r["youtube"] == 0 and any("não conectado" in a for a in r["avisos"])


def test_painel(cfg):
    pid, pid2 = novo_podcast(), novo_podcast("Outro")
    novo_episodio(pid, "e1")
    novo_episodio(pid2, "e2")
    for i, (ep, nota, views) in enumerate([("e1", 9, 5000), ("e1", 8, 3000), ("e2", 7, 800), ("e2", 9, 7000)]):
        cid = novo_corte(ep, status="publicado", nota=nota, publicado_em=_iso(days=-(i + 3)),
                         agendado_para=_iso(days=-(i + 3)).replace(_iso(days=-(i + 3))[11:16], "18:00"))
        db.run("INSERT INTO metricas (corte_id, plataforma, video_id, coletado_em, views) VALUES (?,?,?,?,?)",
               cid, "youtube", f"v{i}", db.now(), views)
    d = metricas.painel(cfg)
    assert d["top"][0]["views"] == 7000 and len(d["cortes"]) == 4
    assert {x["nome"] for x in d["por_podcast"]} == {"PrimoCast", "Outro"}
    assert d["nichos"]["negocios"]["views_28d"] == 15800
    assert d["correlacao_nota"] is not None and d["correlacao_nota"] > 0
    metas = {m["nome"]: m for m in d["nichos"]["negocios"]["metas"]}
    assert metas["YouTube: views de Shorts em 90 dias"]["atual"] == 15800


# ---------------------------------------------------------------- config.yaml
@pytest.fixture
def config_original():
    antes = CONFIG_PATH.read_text(encoding="utf-8")
    yield antes
    CONFIG_PATH.write_text(antes, encoding="utf-8")


def test_criar_nicho_mantem_comentarios(config_original):
    assert config_yaml.salvar_nicho("financas", "finanças pessoais", ["podcast finanças"], ["investimentos"],
                                    ["curto"], {}, novo=True) is None
    texto = CONFIG_PATH.read_text(encoding="utf-8")
    assert texto.startswith(config_original.split("nichos:")[0])  # tudo antes dos nichos ficou igual
    assert "# Quem escolhe os trechos:" in texto
    cfg = load()
    assert cfg["nichos"]["financas"]["hashtags"] == ["#investimentos"]
    assert cfg["nichos"]["financas"]["contas"] == {"youtube": "financas", "tiktok": "financas"}
    assert config_yaml.salvar_nicho("financas", "x", ["y"], [], [], {}, novo=True) == "Já existe um nicho com esse nome."
    assert "letra" in config_yaml.salvar_nicho("Finanças Pessoais", "x", ["y"], [], [], {}, novo=True)


def test_horarios_no_config(config_original):
    assert config_yaml.definir_horarios_postagem("curto", ["18:00", "07:30"]) is None
    assert load()["agenda"]["horarios_postagem"]["curto"] == ["07:30", "18:00"]  # strings, não números
    assert "inválido" in config_yaml.definir_horarios_rodada(["24:00"])
    assert config_yaml.definir_horarios_rodada(["05:00"]) is None
    assert load()["agenda"]["rodar_pipeline_as"] == ["05:00"]


# ---------------------------------------------------------------- transcrição no Linux
def test_modelo_whisper_por_sistema(monkeypatch):
    monkeypatch.setattr(transcribe, "SISTEMA", "linux")
    assert transcribe.modelo({"whisper_modelo": "mlx-community/whisper-large-v3-turbo"}) == "large-v3-turbo"
    assert transcribe.modelo({"whisper_modelo": {"mac": "a", "linux": "medium"}}) == "medium"
    monkeypatch.setattr(transcribe, "SISTEMA", "mac")
    assert transcribe.modelo({"whisper_modelo": {"mac": "a", "linux": "medium"}}) == "a"
    from autoclips import config
    monkeypatch.setattr(config, "SISTEMA", "linux")
    assert config.por_sistema({"mac": 1, "linux": 2}) == 2 and config.por_sistema(3) == 3


def test_faster_whisper_mesmo_formato_e_volta_para_processador(monkeypatch, tmp_path):
    usados = []

    class Modelo:
        def __init__(self, nome, device, compute_type):
            usados.append(device)
            self.device = device

        def transcribe(self, audio, **kw):
            assert kw["word_timestamps"] and kw["language"] == "pt"
            if self.device == "cuda":
                raise RuntimeError("Library libcudnn_ops.so.9 not found")
            p = types.SimpleNamespace
            seg = p(start=0.0, end=1.234, text=" Olá mundo ", words=[p(word=" Olá", start=0.0, end=0.5),
                                                                      p(word=" mundo", start=0.6, end=1.2)])
            return iter([seg]), None

    fw = types.ModuleType("faster_whisper")
    fw.WhisperModel = Modelo
    monkeypatch.setitem(sys.modules, "faster_whisper", fw)
    monkeypatch.setattr(transcribe, "SISTEMA", "linux")
    monkeypatch.setattr(transcribe, "dispositivo", lambda: ("cuda", "float16"))
    monkeypatch.setattr(transcribe, "_carregar_cuda", lambda: None)
    transcribe.modelo_faster_whisper.cache_clear()
    audio = tmp_path / "audio.m4a"  # o áudio é decodificado pelo ffmpeg (1 s de tom)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=330:duration=1",
                    "-c:a", "aac", str(audio)], check=True)
    andamento = []
    tr = transcribe.transcribe(audio, {"whisper_modelo": "x", "idioma": "pt"}, progresso=andamento.append)
    transcribe.modelo_faster_whisper.cache_clear()
    assert usados == ["cuda", "cpu"]
    assert andamento and andamento[-1] > 1  # a barra da Rodada recebe o avanço (fim / duração do áudio)
    assert tr == {"segments": [{"start": 0.0, "end": 1.23, "text": "Olá mundo",
                                "words": [{"w": "Olá", "s": 0.0, "e": 0.5}, {"w": "mundo", "s": 0.6, "e": 1.2}]}]}
    assert (tmp_path / "transcricao.json").exists()


# ---------------------------------------------------------------- miniatura na publicação
def test_miniatura_sobe_com_o_video_longo(cfg, monkeypatch, tmp_path):
    pid = novo_podcast()
    novo_episodio(pid)
    mini = tmp_path / "m.jpg"
    mini.write_bytes(b"jpg")
    cid = novo_corte(formato="longo", status="aprovado", agendado_para=_iso(days=-1), miniatura=str(mini))
    monkeypatch.setattr(publish, "youtube_upload", lambda *a, **k: "https://www.youtube.com/watch?v=abcdefghijk")
    subiu = []
    monkeypatch.setattr(publish, "youtube_miniatura", lambda conta, vid, arq: subiu.append((vid, arq)))
    publish.publicar_pendentes(cfg)
    r = json.loads(db.one("SELECT resultado FROM cortes WHERE id = ?", cid)["resultado"])["youtube"]
    assert subiu == [("abcdefghijk", str(mini))] and r["miniatura"] and r["video_id"] == "abcdefghijk"


def test_miniatura_que_falha_nao_derruba_a_publicacao(cfg, monkeypatch, tmp_path):
    pid = novo_podcast()
    novo_episodio(pid)
    mini = tmp_path / "m.jpg"
    mini.write_bytes(b"jpg")
    cid = novo_corte(formato="longo", status="aprovado", agendado_para=_iso(days=-1), miniatura=str(mini))
    monkeypatch.setattr(publish, "youtube_upload", lambda *a, **k: "https://www.youtube.com/watch?v=abcdefghijk")

    def falha(*a):
        raise RuntimeError("The authenticated user doesn't have permissions to upload custom thumbnails")
    monkeypatch.setattr(publish, "youtube_miniatura", falha)
    publish.publicar_pendentes(cfg)
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    assert c["status"] == "publicado" and "permissions" in json.loads(c["resultado"])["youtube"]["miniatura_erro"]


def test_vigia_na_primeira_leitura_so_avisa(cfg, monkeypatch):
    """Podcast que nunca foi lido pela vigia: uma frase de proibição vira aviso, não pausa."""
    pid = novo_podcast()  # liberado por você, sem leitura da descrição ainda
    monkeypatch.setattr("autoclips.discover._avaliar_canal", lambda url, d: {
        "nome": "PrimoCast", "seguidores": 1, "media_views": 10, "nota": 5,
        "permissao_detectada": "proibido", "evidencia": "É proibida a reprodução"})
    r = vigia.checar_regras(cfg)
    assert r["pausados"] == 0
    assert db.one("SELECT status FROM podcasts WHERE id = ?", pid)["status"] == "acompanhando"
    assert any("confira a regra" in a["texto"] for a in alertas.abertos())
    assert vigia.checar_regras(cfg)["pausados"] == 0  # continua "proibido": não mudou, não pausa
