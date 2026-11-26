"""Cada teste roda num AutoClips de mentira: pasta temporária, banco vazio e o config.yaml do projeto."""
import json
import os
import shutil
import tempfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
_HOME = Path(tempfile.mkdtemp(prefix="autoclips-teste-"))
shutil.copy(RAIZ / "config.yaml", _HOME / "config.yaml")
os.environ["AUTOCLIPS_HOME"] = str(_HOME)  # precisa vir antes de importar o autoclips

from autoclips import db, estado  # noqa: E402
from autoclips.config import CLIPS_DIR, EPISODES_DIR, load  # noqa: E402


@pytest.fixture(autouse=True)
def banco_limpo():
    for tabela in ("metricas", "canais", "alertas", "cortes", "episodios", "podcasts", "estado", "videos_dark"):
        db.execute(f"DELETE FROM {tabela}")
    for pasta in (CLIPS_DIR, EPISODES_DIR):
        for p in pasta.iterdir():
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    yield


@pytest.fixture
def cfg():
    return load()


def novo_podcast(nome="PrimoCast", permissao="liberado", status="acompanhando", canal=None, **extra):
    canal = canal or f"https://www.youtube.com/channel/{nome.replace(' ', '')}"
    pid = db.run("INSERT INTO podcasts (nicho, nome, canal_url, permissao_config, status) VALUES ('negocios',?,?,?,?)",
                 nome, canal, permissao, status)
    if extra:
        db.update("podcasts", pid, **extra)
    return pid


def novo_episodio(pid, ep_id="ep1", status="pronto", **extra):
    db.run("INSERT INTO episodios (id, podcast_id, nicho, titulo, url, publicado_em, duracao, status, criado_em)"
           " VALUES (?,?, 'negocios', ?, ?, '2026-11-01T10:00:00', 3600, ?, ?)",
           ep_id, pid, f"Episódio {ep_id}", f"https://www.youtube.com/watch?v={ep_id}", status, db.now())
    if extra:
        db.update("episodios", ep_id, **extra)
    return ep_id


def novo_corte(ep_id="ep1", status="revisar", formato="curto", gancho="GANCHO", com_video=True, **extra):
    partes = extra.pop("partes", [{"inicio": 10.0, "fim": 70.0, "titulo": "Título"}])
    cid = db.run("INSERT INTO cortes (episodio_id, nicho, formato, partes, inicio, fim, nota, motivo, riscos, gancho,"
                 " titulo_youtube, legenda_tiktok, descricao, hashtags, plataformas, status, criado_em)"
                 " VALUES (?, 'negocios', ?, ?, ?, ?, 8, 'motivo', 'nenhum', ?, 'Título', 'Legenda', 'Descrição',"
                 " '[\"#teste\"]', ?, ?, ?)",
                 ep_id, formato, json.dumps(partes), partes[0]["inicio"], partes[-1]["fim"], gancho,
                 json.dumps(["youtube", "tiktok"] if formato == "curto" else ["youtube"]), status, db.now())
    if com_video:
        arq = CLIPS_DIR / f"corte_{cid}.mp4"
        arq.write_bytes(b"video")
        db.update("cortes", cid, arquivo=str(arq), analise={"duracao": 55.0, "gancho_renderizado": gancho})
    if extra:
        db.update("cortes", cid, **extra)
    return cid


def transcricao(ep_id="ep1", frases=None):
    """Transcrição de mentira: uma frase a cada 5 s, palavras de 0,4 s."""
    frases = frases or [f"Frase número {i} do episódio." for i in range(40)]
    segs = []
    for i, texto in enumerate(frases):
        t = i * 5.0
        palavras = [{"w": w, "s": round(t + k * 0.5, 2), "e": round(t + k * 0.5 + 0.4, 2)}
                    for k, w in enumerate(texto.split())]
        segs.append({"start": t, "end": palavras[-1]["e"], "text": texto, "words": palavras})
    pasta = EPISODES_DIR / ep_id
    pasta.mkdir(parents=True, exist_ok=True)
    tr = {"segments": segs}
    (pasta / "transcricao.json").write_text(json.dumps(tr), encoding="utf-8")
    return tr


def trava_ocupada(nome):
    """Segura a trava como se outro processo estivesse rodando."""
    return estado.trava(nome, espera=0)
