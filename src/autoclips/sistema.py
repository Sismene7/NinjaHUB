"""Diferenças entre Mac e Linux: abrir pasta, notificar, codificador de vídeo, fontes e placa NVIDIA."""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from .config import log

MAC = sys.platform == "darwin"
LINUX = sys.platform.startswith("linux")

# Fontes da legenda (a primeira que existir). Mac primeiro, depois Linux.
FONTES = (
    "/System/Library/Fonts/Supplemental/Arial Black.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Arial_Black.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)
FONTES_EMOJI = (
    "/System/Library/Fonts/Apple Color Emoji.ttc",
    "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
    "/usr/share/fonts/noto/NotoColorEmoji.ttf",
    "/usr/share/fonts/google-noto-emoji/NotoColorEmoji.ttf",
)


def abrir(caminho: str | Path):
    """Abre uma pasta ou endereço no Finder/navegador."""
    cmd = ["open", str(caminho)] if MAC else ["xdg-open", str(caminho)]
    try:
        subprocess.run(cmd, check=False, capture_output=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as ex:
        log.warning("Não consegui abrir %s: %s", caminho, ex)


def revelar(arquivo: str | Path):
    """Mostra o arquivo selecionado no Finder (no Linux, abre a pasta)."""
    if MAC:
        subprocess.run(["open", "-R", str(arquivo)], check=False, capture_output=True, timeout=15)
    else:
        abrir(Path(arquivo).parent)


def notificar(titulo: str, mensagem: str):
    """Notificação do macOS (no Linux, notify-send se existir)."""
    try:
        if MAC:
            script = ["-e", "on run argv", "-e", "display notification (item 2 of argv) with title (item 1 of argv)",
                      "-e", "end run"]
            subprocess.run(["osascript", *script, titulo, mensagem[:200]], check=False, capture_output=True,
                           timeout=10)
        elif shutil.which("notify-send"):
            subprocess.run(["notify-send", titulo, mensagem[:200]], check=False, capture_output=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        pass


# ---------------------------------------------------------------- fontes
def fonte(preferida: str | list | None = None, candidatas: tuple = FONTES) -> str | None:
    """Primeira fonte que existe: a do config.yaml (texto ou lista) e depois as padrão."""
    lista = [preferida] if isinstance(preferida, str) else list(preferida or [])
    for c in [*lista, *candidatas]:
        if c and Path(c).exists():
            return str(c)
    return None


def fonte_emoji(preferida: str | None = None) -> str | None:
    return fonte(preferida, FONTES_EMOJI)


# ---------------------------------------------------------------- placa de vídeo e codificador
@lru_cache(maxsize=1)
def _encoders_ffmpeg() -> str:
    try:
        return subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True,
                              timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


@lru_cache(maxsize=1)
def versao_ffmpeg() -> int:
    """Versão principal do ffmpeg (ex.: 7). 0 se não der para saber."""
    try:
        saida = subprocess.run(["ffmpeg", "-hide_banner", "-version"], capture_output=True, text=True,
                               timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return 0
    m = re.match(r"ffmpeg version n?(\d+)\.", saida)
    return int(m.group(1)) if m else 0


def args_filtro_arquivo(arquivo) -> list[str]:
    """Filtro grande lido de um arquivo: `-/filter_complex` no ffmpeg 7+; no 6 (Ubuntu 24.04), o nome antigo."""
    v = versao_ffmpeg()
    return ["-filter_complex_script", str(arquivo)] if 0 < v < 7 else ["-/filter_complex", str(arquivo)]


@lru_cache(maxsize=1)
def placa_nvidia() -> str | None:
    """Nome da placa NVIDIA, ou None se não houver (ou o driver não responder)."""
    if not shutil.which("nvidia-smi"):
        return None
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                           capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip().splitlines()[0] if r.returncode == 0 and r.stdout.strip() else None


def codificador(preferido: str = "auto") -> str:
    """videotoolbox (Mac), nvenc (NVIDIA) ou libx264 (processador). `preferido` vem de edicao.codificador."""
    enc = _encoders_ffmpeg()
    nomes = {"videotoolbox": "h264_videotoolbox", "nvenc": "h264_nvenc", "libx264": "libx264"}
    if preferido in nomes:
        return nomes[preferido]
    if MAC and "h264_videotoolbox" in enc:
        return "h264_videotoolbox"
    if placa_nvidia() and "h264_nvenc" in enc:
        return "h264_nvenc"
    return "libx264"


def args_codificador(bitrate: str | None = None, preferido: str = "auto") -> list[str]:
    """Argumentos do ffmpeg para codificar em H.264 com o mesmo bitrate em qualquer máquina."""
    nome = codificador(preferido)
    taxa = ["-b:v", bitrate] if bitrate else []
    if nome == "h264_nvenc":
        return ["-c:v", "h264_nvenc", "-preset", "p5", *taxa]
    if nome == "libx264":
        return ["-c:v", "libx264", "-preset", "veryfast", *taxa]
    return ["-c:v", nome, *taxa]
