"""Transcrição local com Whisper, com tempo de cada palavra.

- Mac: mlx-whisper (roda no chip Apple).
- Linux: faster-whisper na placa NVIDIA (CUDA); sem placa, no processador (bem mais lento).
As duas gravam o mesmo JSON: segments → start/end/text/words[w, s, e].
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .config import SISTEMA, log

MODELO_LINUX = "large-v3-turbo"  # o mesmo modelo do Mac, no formato do faster-whisper


def modelo(cfg: dict) -> str:
    """`whisper_modelo` pode ser um nome só ou {mac: ..., linux: ...} (o config.load já escolhe)."""
    m = cfg.get("whisper_modelo") or ""
    if isinstance(m, dict):
        return m.get(SISTEMA) or (m.get("mac") if SISTEMA == "mac" else MODELO_LINUX)
    if SISTEMA != "mac" and str(m).startswith("mlx-community/"):  # nome do Mac usado no Linux
        return MODELO_LINUX
    return m


def motor() -> str:
    return "mlx-whisper" if SISTEMA == "mac" else "faster-whisper"


def transcribe(audio: Path, cfg: dict, progresso=None) -> dict:
    """Transcreve (ou lê a transcrição já feita). `progresso(0–1)` informa o avanço (Linux)."""
    out = audio.parent / "transcricao.json"
    if out.exists():
        return json.loads(out.read_text(encoding="utf-8"))
    log.info("Transcrevendo %s com %s (pode levar alguns minutos)", audio.name, motor())
    segs = _mlx(audio, cfg) if SISTEMA == "mac" else _faster_whisper(audio, cfg, progresso)
    data = {
        "segments": [
            {
                "start": round(s["start"], 2), "end": round(s["end"], 2), "text": s["text"].strip(),
                "words": [{"w": w["word"].strip(), "s": round(w["start"], 2), "e": round(w["end"], 2)}
                          for w in s.get("words", []) if w["word"].strip()],
            }
            for s in segs
        ]
    }
    out.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def _mlx(audio: Path, cfg: dict) -> list[dict]:
    import mlx_whisper  # importa só quando precisa (carrega o MLX)

    res = mlx_whisper.transcribe(
        str(audio),
        path_or_hf_repo=modelo(cfg),
        language=cfg.get("idioma", "pt"),
        word_timestamps=True,
        condition_on_previous_text=False,  # evita repetições em áudios longos
    )
    return res["segments"]


def _carregar_cuda():
    """O CTranslate2 procura cuBLAS/cuDNN no sistema; carrega os que vêm pelo pip (pacotes nvidia-*)."""
    import ctypes
    import importlib.util

    for pacote, libs in (("nvidia.cublas", ["libcublasLt.so.12", "libcublas.so.12"]),
                         ("nvidia.cudnn", ["libcudnn.so.9"])):
        try:
            spec = importlib.util.find_spec(pacote)
        except ModuleNotFoundError:
            continue
        if not spec or not spec.submodule_search_locations:
            continue
        pasta = Path(list(spec.submodule_search_locations)[0]) / "lib"
        for lib in libs:
            if (pasta / lib).exists():
                ctypes.CDLL(str(pasta / lib), mode=ctypes.RTLD_GLOBAL)


@lru_cache(maxsize=1)
def dispositivo() -> tuple[str, str]:
    """(device, compute_type) do faster-whisper: placa NVIDIA se houver, senão processador."""
    try:
        _carregar_cuda()
        import ctranslate2
        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda", "float16"
    except Exception:  # sem CUDA ou biblioteca ausente
        pass
    return "cpu", "int8"


@lru_cache(maxsize=2)
def modelo_faster_whisper(nome: str, device: str | None = None, compute: str | None = None):
    """Carrega o modelo uma vez por processo (a rodada transcreve vários episódios)."""
    if device is None:
        device, compute = dispositivo()
    if device == "cuda":
        _carregar_cuda()
    from faster_whisper import WhisperModel

    log.info("Carregando o Whisper %s (%s, %s)", nome, device, compute)
    return WhisperModel(nome, device=device, compute_type=compute or "int8")


def _faster_whisper(audio: Path, cfg: dict, progresso=None) -> list[dict]:
    nome = modelo(cfg)
    device, compute = dispositivo()
    try:
        return _transcrever_faster(audio, cfg, progresso, modelo_faster_whisper(nome, device, compute))
    except Exception as ex:
        if device == "cpu":
            raise
        log.warning("A placa de vídeo falhou no Whisper (%s). Usando o processador (bem mais lento).", ex)
        return _transcrever_faster(audio, cfg, progresso, modelo_faster_whisper(nome, "cpu", "int8"))


def _transcrever_faster(audio: Path, cfg: dict, progresso, model) -> list[dict]:
    import subprocess

    import numpy as np

    # decodifica com o ffmpeg (o PyAV novo não é compatível com o decode_audio do faster-whisper)
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    lote = int(cfg.get("whisper_lote", 0))
    if lote > 1:  # vários pedaços do áudio de uma vez na GPU (corta o áudio nas falas, com VAD)
        from faster_whisper import BatchedInferencePipeline

        segs, _ = BatchedInferencePipeline(model).transcribe(
            np.frombuffer(pcm, np.float32), language=cfg.get("idioma", "pt"), word_timestamps=True,
            batch_size=lote)
    else:
        segs, _ = model.transcribe(
            np.frombuffer(pcm, np.float32),
            language=cfg.get("idioma", "pt"),
            word_timestamps=True,
            condition_on_previous_text=False,  # evita repetições em áudios longos
        )
    duracao = len(pcm) / 4 / 16000  # f32 mono 16 kHz
    out = []
    for s in segs:  # o faster-whisper entrega os trechos aos poucos: dá para medir o avanço
        out.append({"start": s.start, "end": s.end, "text": s.text,
                    "words": [{"word": w.word, "start": w.start, "end": w.end} for w in (s.words or [])]})
        if progresso and duracao:
            progresso(s.end / duracao)
    return out


def words_between(tr: dict, start: float, end: float) -> list[dict]:
    return [w for s in tr["segments"] for w in s["words"] if w["s"] >= start - 0.05 and w["e"] <= end + 0.05]


def all_words(tr: dict) -> list[dict]:
    return [w for s in tr["segments"] for w in s["words"]]
