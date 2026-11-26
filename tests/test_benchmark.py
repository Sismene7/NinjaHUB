"""Benchmark Mac × PC: medição (com download, transcrição e edição de mentira) e relatório."""
import json
import shutil
import sys
import time
from pathlib import Path

import pytest

from autoclips import benchmark

RESULTADOS_PC = Path(__file__).resolve().parents[1] / "benchmark" / "resultados"


@pytest.fixture
def pasta(tmp_path, monkeypatch):
    monkeypatch.setattr(benchmark, "RESULTADOS", tmp_path / "resultados")
    monkeypatch.setattr(benchmark, "ROOT", tmp_path)
    (tmp_path / "benchmark").mkdir()
    return tmp_path


def test_rodar_mede_cada_etapa(pasta, monkeypatch):
    from conftest import transcricao
    tr = transcricao("bench", [f"Frase número {i} do episódio." for i in range(1000)])  # 5000 s
    renders = []

    def baixar_audio(url, destino, progresso=None):
        arq = destino / "audio.m4a"
        arq.write_bytes(b"audio")
        return arq

    def transcrever(audio, cfg, progresso=None):
        assert not (audio.parent / "transcricao.json").exists(), "cada repetição transcreve de novo"
        time.sleep(0.01)  # o benchmark divide pelo tempo medido
        return tr

    def baixar_video(url, destino, max_height=1080, progresso=None):
        arq = destino / "video.mp4"
        arq.write_bytes(b"video")
        return arq

    def render(src, out, offset, dur, words, gancho, cfg, orientacao="vertical", segs=None, **kw):
        renders.append((out.name, orientacao, bool(segs)))
        time.sleep(0.01)
        out.write_bytes(b"x" * 1000)
        return {"layout": "rosto" if orientacao == "vertical" else "original", "duracao": dur - 2}

    monkeypatch.setattr(benchmark.yt, "download_audio", baixar_audio)
    monkeypatch.setattr(benchmark.yt, "download_video", baixar_video)
    monkeypatch.setattr(benchmark.transcribe, "transcribe", transcrever)
    monkeypatch.setattr(benchmark.transcribe, "modelo_faster_whisper", lambda *a, **k: None)
    monkeypatch.setattr(benchmark.edit, "render", render)
    monkeypatch.setattr(benchmark.edit, "probe", lambda p: {"w": 1080, "h": 1920, "fps": 30.0, "dur": 60.0})
    monkeypatch.setattr(benchmark, "_duracao_audio", lambda arq: 5000.0)

    benchmark.rodar_benchmark(repeticoes=2, maquina="pc-teste", simultaneos=2)

    r = json.loads((benchmark.RESULTADOS / f"pc-teste-{benchmark.datetime.now():%Y-%m-%d}.json").read_text())
    assert r["maquina"] == "pc-teste" and r["simultaneos"] == 2 and r["audio_s"] == 5000.0
    assert len(r["maquina_s"]["transcribe"]["valores"]) == 2
    assert set(r["por_corte"]) == {str(c["id"]) for c in benchmark.CORTES}
    assert r["por_corte"]["11"]["video"]["layout"] == "original"
    assert len(renders) == 2 * len(benchmark.CORTES)  # cada corte, em cada repetição
    assert all(com_segs for _, _, com_segs in renders)  # as pausas são cortadas no próprio render
    transcr = json.loads((benchmark.RESULTADOS / f"pc-teste-{benchmark.datetime.now():%Y-%m-%d}-transcricao.json").read_text())
    assert len(transcr) == 5000


def test_relatorio_com_os_resultados_do_pc(pasta):
    shutil.copytree(RESULTADOS_PC, benchmark.RESULTADOS)
    benchmark.gerar_relatorio()
    texto = (pasta / "benchmark" / "relatorio.md").read_text(encoding="utf-8")
    assert "| | pc-linux-v1 | pc-linux-v2-python | pc-linux |" in texto
    assert "6 min 52 s" in texto and "16 min 39 s" in texto  # tempo de máquina do PC, antes e agora
    assert "2.4× mais rápido" in texto
    assert "Referência do Mac pelo `rodada.log`" in texto  # ainda sem resultado do Mac


def test_relatorio_compara_mac_e_pc(pasta):
    benchmark.RESULTADOS.mkdir()
    pc = json.loads((RESULTADOS_PC / "pc-linux-2026-10-28.json").read_text(encoding="utf-8"))
    mac = json.loads(json.dumps(pc))
    mac["maquina"], mac["data"] = "mac", "2026-11-06T10:00:00"
    for k in mac["maquina_s"]:  # o Mac 3× mais lento em tudo
        mac["maquina_s"][k] = {**mac["maquina_s"][k], "mediana": mac["maquina_s"][k]["mediana"] * 3}
    (benchmark.RESULTADOS / "pc-linux-2026-10-28.json").write_text(json.dumps(pc), encoding="utf-8")
    (benchmark.RESULTADOS / "mac-2026-11-06.json").write_text(json.dumps(mac), encoding="utf-8")
    for nome in ("pc-linux-2026-10-28", "mac-2026-11-06"):
        shutil.copy(RESULTADOS_PC / "pc-linux-2026-10-28-transcricao.json", benchmark.RESULTADOS / f"{nome}-transcricao.json")
    benchmark.gerar_relatorio()
    texto = (pasta / "benchmark" / "relatorio.md").read_text(encoding="utf-8")
    assert "**Resumo:** o pc-linux processou o episódio 3.0× mais rápido que o mac" in texto
    assert "| | mac | pc-linux |" in texto  # o Mac aparece primeiro
    assert "100.0% das palavras iguais" in texto
    assert "Rodar no **pc-linux**" in texto


def test_qualidade_da_transcricao(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps([["Olá,", 0.0, 0.4], ["mundo", 0.5, 0.9], ["bonito", 1.0, 1.4], ["hoje", 1.5, 1.9]]))
    b.write_text(json.dumps([["olá", 0.05, 0.4], ["mundo", 0.55, 0.9], ["feio", 1.0, 1.4], ["hoje", 1.6, 1.9]]))
    q = benchmark._qualidade_transcricao(a, b)
    assert q["pct_iguais"] == 75.0 and q["palavras_a"] == 4
    assert q["dif_media_tempo_s"] == pytest.approx(0.067, abs=0.001)
    assert benchmark._qualidade_transcricao(a, tmp_path / "nao-existe.json") is None


def test_comando_benchmark(monkeypatch):
    import autoclips
    recebido = {}
    monkeypatch.setattr(benchmark, "rodar_benchmark", lambda *a: recebido.update(args=a))
    monkeypatch.setattr(sys, "argv", ["autoclips", "benchmark", "--repeticoes", "2", "--maquina", "pc", "--simultaneos", "1"])
    autoclips.main()
    assert recebido["args"] == (2, False, "pc", 1)
