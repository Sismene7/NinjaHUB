"""Narração local, sem assinatura.

- **chatterbox** (padrão, licença MIT): a mais natural em português. Roda num ambiente próprio em
  data/modelos/chatterbox/.venv (PyTorch com CUDA), chamado por `chatterbox_worker.py`. `voz` pode ser o
  caminho de um .wav de 10–20 s: o modelo imita essa voz (use a sua própria gravação).
- **kokoro** (Apache 2.0): leve e rápida, mas o português soa estrangeiro. Vozes: pm_alex, pm_santa, pf_dora.
"""
import json
import logging
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..config import DATA

log = logging.getLogger("autoclips")

TAXA = 24000
PASTA_KOKORO = DATA / "modelos" / "kokoro"
URL_KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
ARQUIVOS_KOKORO = ("kokoro-v1.0.onnx", "voices-v1.0.bin")
PYTHON_CHATTERBOX = DATA / "modelos" / "chatterbox" / ".venv" / "bin" / "python"
WORKER = Path(__file__).with_name("chatterbox_worker.py")
# voz padrão: 18 s do "jeff", gravação real de um brasileiro, domínio público (CC0), do projeto
# OHF-Voice/voice-datasets (pt_BR-jeff). Sem referência, o Chatterbox fala com sotaque de inglês.
VOZ_PADRAO = DATA / "modelos" / "vozes-ref" / "jeff.wav"

INSTALAR_CHATTERBOX = """O Chatterbox não está instalado. No PC Linux com NVIDIA:
  uv venv -p 3.11 data/modelos/chatterbox/.venv
  uv pip install -p data/modelos/chatterbox/.venv chatterbox-tts
  uv pip install -p data/modelos/chatterbox/.venv torch==2.7.1 torchaudio==2.7.1 --index-url https://download.pytorch.org/whl/cu128
Ou use --motor-voz kokoro."""


# ---------------------------------------------------------------- kokoro
def baixar_kokoro() -> None:
    import urllib.request

    PASTA_KOKORO.mkdir(parents=True, exist_ok=True)
    for nome in ARQUIVOS_KOKORO:
        destino = PASTA_KOKORO / nome
        if not destino.exists():
            tmp = destino.with_suffix(".parcial")
            urllib.request.urlretrieve(URL_KOKORO + nome, tmp)
            tmp.rename(destino)


@lru_cache(maxsize=1)
def _kokoro():
    from kokoro_onnx import Kokoro

    baixar_kokoro()
    return Kokoro(str(PASTA_KOKORO / ARQUIVOS_KOKORO[0]), str(PASTA_KOKORO / ARQUIVOS_KOKORO[1]))


def _falar_kokoro(texto: str, voz: str, velocidade: float) -> np.ndarray:
    audio, taxa = _kokoro().create(texto, voice=voz, speed=velocidade, lang="pt-br")
    assert taxa == TAXA
    return np.asarray(audio, dtype=np.float32)


# ---------------------------------------------------------------- chatterbox
def _ler(caminho: Path) -> np.ndarray:
    """Lê um wav e devolve mono float32 a 24 kHz."""
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(caminho), "-f", "f32le", "-ac", "1",
                          "-ar", str(TAXA), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(pcm, dtype=np.float32).copy()


def _cortar_silencio(a: np.ndarray, limiar: float = 0.01) -> np.ndarray:
    """Tira o silêncio do começo e do fim (o respiro entre cenas é colocado na montagem)."""
    ativo = np.flatnonzero(np.abs(a) > limiar)
    if not len(ativo):
        return a
    margem = int(0.05 * TAXA)
    return a[max(0, ativo[0] - margem): ativo[-1] + margem]


def _lote_chatterbox(textos: list[str], referencia: str | None, exagero: float, progresso=None) -> list[np.ndarray]:
    if not PYTHON_CHATTERBOX.exists():
        raise RuntimeError(INSTALAR_CHATTERBOX)
    if referencia and not Path(referencia).exists():
        raise FileNotFoundError(f"gravação de referência não encontrada: {referencia}")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        falas = [{"texto": t, "saida": str(tmp / f"{i:03d}.wav")} for i, t in enumerate(textos)]
        pedido = tmp / "pedido.json"
        pedido.write_text(json.dumps({"falas": falas, "referencia": referencia, "exagero": exagero},
                                     ensure_ascii=False), encoding="utf-8")
        # erros e barras de progresso vão para um arquivo: num pipe eles enchem e travam os dois processos
        log_erro = tmp / "erro.log"
        with open(log_erro, "w") as err:
            proc = subprocess.Popen([str(PYTHON_CHATTERBOX), "-I", str(WORKER), str(pedido)],
                                    stdout=subprocess.PIPE, stderr=err, text=True)
            for linha in proc.stdout:
                if linha.startswith("OK "):
                    feitas = int(linha.split()[1])
                    log.info("  voz %d/%d", feitas, len(textos))
                    if progresso:
                        progresso(feitas, len(textos))
            codigo = proc.wait()
        if codigo:
            raise RuntimeError(f"o Chatterbox falhou: {log_erro.read_text(errors='replace')[-500:]}")
        return [_cortar_silencio(_ler(Path(f["saida"]))) for f in falas]


# ---------------------------------------------------------------- uso
def falar_lote(textos: list[str], motor: str = "chatterbox", voz: str = "", velocidade: float = 1.0,
               exagero: float = 0.4, progresso=None) -> list[np.ndarray]:
    """Uma fala por texto (mono, 24 kHz). Textos vazios voltam vazios."""
    indices = [i for i, t in enumerate(textos) if t.strip()]
    saida = [np.zeros(0, dtype=np.float32) for _ in textos]
    if motor == "kokoro":
        for i in indices:
            saida[i] = _falar_kokoro(textos[i], voz or "pm_alex", velocidade)
            if progresso:
                progresso(indices.index(i) + 1, len(indices))
    else:
        ref = voz or (str(VOZ_PADRAO) if VOZ_PADRAO.exists() else None)
        if not ref:
            log.warning("Sem gravação de referência: a voz vai sair com sotaque estrangeiro (veja voz.VOZ_PADRAO)")
        audios = _lote_chatterbox([textos[i] for i in indices], ref, exagero, progresso)
        for i, a in zip(indices, audios):
            saida[i] = a
    return saida


def falar(texto: str, voz: str = "pm_alex", velocidade: float = 1.0) -> np.ndarray:
    """Atalho do Kokoro para uma frase só."""
    return _falar_kokoro(texto, voz, velocidade)


def salvar(audio: np.ndarray, caminho: Path, taxa: int = TAXA) -> None:
    import soundfile as sf

    sf.write(str(caminho), audio, taxa)
