"""Animação de imagens estáticas (I2V plugável + Ken Burns local) para o módulo Dark.

Suporta:
- `ken_burns` (100% local, sem custo): aplica zoom/pan cinematográfico via FFmpeg/Pillow;
- `fal`: chama fal.ai Image-to-Video usando `FAL_KEY` (com fallback seguro para `ken_burns`);
- `replicate`: chama Replicate API usando `REPLICATE_API_TOKEN` (com fallback para `ken_burns`).
"""
from __future__ import annotations

import base64
import os
import subprocess
from pathlib import Path

import requests

from .. import sistema
from ..config import log
from . import cenas


def _encode_data_uri(img_path: Path) -> str:
    ext = img_path.suffix.lower().lstrip(".") or "jpeg"
    mime = "image/png" if ext == "png" else "image/jpeg"
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _ken_burns_local(img_path: Path, saida_mp4: Path, duracao: float) -> Path:
    """Gera vídeo `1920x1080` a `cenas.FPS` com movimento Ken Burns suave em uma imagem."""
    tmp = saida_mp4.with_suffix(".parcial.mp4")
    frames = max(1, round(duracao * cenas.FPS))
    L, A, FPS = cenas.L, cenas.A, cenas.FPS
    vf = (
        f"scale={L * 2}:{A * 2}:force_original_aspect_ratio=increase,"
        f"crop={L * 2}:{A * 2},"
        f"zoompan=z='1.0+0.10*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={L}x{A}:fps={FPS},"
        f"format=yuv420p"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(img_path),
            "-vf", vf, "-t", f"{frames / FPS:.3f}",
            *sistema.args_codificador("14M"), str(tmp),
        ],
        capture_output=True, check=True, timeout=max(60, int(duracao * 8)),
    )
    tmp.rename(saida_mp4)
    return saida_mp4


def _normalizar_para_cena(video_in: Path, saida_mp4: Path, duracao: float) -> Path:
    """Ajusta resolução, FPS e duração de um clipe I2V externo para encaixar em `juntar()`."""
    tmp = saida_mp4.with_suffix(".parcial.mp4")
    L, A, FPS = cenas.L, cenas.A, cenas.FPS
    frames = max(1, round(duracao * FPS))
    vf = f"scale={L}:{A}:force_original_aspect_ratio=increase,crop={L}:{A},fps={FPS},format=yuv420p"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", str(video_in),
            "-an", "-vf", vf, "-t", f"{frames / FPS:.3f}",
            *sistema.args_codificador("14M"), str(tmp),
        ],
        capture_output=True, check=True, timeout=90,
    )
    tmp.rename(saida_mp4)
    return saida_mp4


def _chamar_fal(img_path: Path, saida_mp4: Path, duracao: float, prompt: str, i2v_cfg: dict) -> Path:
    chave = os.environ.get(i2v_cfg.get("api_key_env") or "FAL_KEY", "").strip()
    if not chave:
        raise RuntimeError("FAL_KEY não configurada")
    modelo = i2v_cfg.get("modelo") or "fal-ai/kling-video/v1.6/standard/image-to-video"
    resp = requests.post(
        f"https://fal.run/{modelo}",
        headers={"Authorization": f"Key {chave}", "Content-Type": "application/json"},
        json={
            "prompt": prompt or "subtle natural camera movement, documentary cinematography",
            "image_url": _encode_data_uri(img_path),
            "duration": "5",
        },
        timeout=180,
    )
    resp.raise_for_status()
    vurl = ((resp.json().get("video") or {}).get("url") or "").strip()
    if not vurl:
        raise RuntimeError("Resposta da fal.ai sem URL de vídeo")
    bruto = saida_mp4.with_suffix(".bruto.mp4")
    bruto.write_bytes(requests.get(vurl, timeout=120).content)
    try:
        return _normalizar_para_cena(bruto, saida_mp4, duracao)
    finally:
        bruto.unlink(missing_ok=True)


def _chamar_replicate(img_path: Path, saida_mp4: Path, duracao: float, prompt: str, i2v_cfg: dict) -> Path:
    token = os.environ.get(i2v_cfg.get("api_key_env") or "REPLICATE_API_TOKEN", "").strip()
    if not token:
        raise RuntimeError("REPLICATE_API_TOKEN não configurado")
    versao = i2v_cfg.get("modelo") or "minimax/video-01"
    resp = requests.post(
        f"https://api.replicate.com/v1/models/{versao}/predictions",
        headers={"Authorization": f"Bearer {token}", "Prefer": "wait", "Content-Type": "application/json"},
        json={"input": {"prompt": prompt or "subtle documentary motion", "first_frame_image": _encode_data_uri(img_path)}},
        timeout=180,
    )
    resp.raise_for_status()
    out = resp.json().get("output")
    vurl = out[0] if isinstance(out, list) and out else (out if isinstance(out, str) else "")
    if not vurl:
        raise RuntimeError("Resposta do Replicate sem URL de vídeo")
    bruto = saida_mp4.with_suffix(".bruto.mp4")
    bruto.write_bytes(requests.get(vurl, timeout=120).content)
    try:
        return _normalizar_para_cena(bruto, saida_mp4, duracao)
    finally:
        bruto.unlink(missing_ok=True)


def animar_cena_imagem(img_path: Path, saida_mp4: Path, duracao: float, prompt: str = "",
                       i2v_cfg: dict | None = None) -> Path:
    """Gera vídeo para uma imagem de cena usando provedor externo (`fal`/`replicate`) ou Ken Burns local."""
    cfg_d = i2v_cfg or {}
    provedor = (cfg_d.get("provedor") or "ken_burns").strip().lower()
    if provedor == "fal":
        try:
            return _chamar_fal(img_path, saida_mp4, duracao, prompt, cfg_d)
        except Exception as ex:
            log.warning("I2V fal.ai falhou (%s); usando Ken Burns local.", ex)
    elif provedor == "replicate":
        try:
            return _chamar_replicate(img_path, saida_mp4, duracao, prompt, cfg_d)
        except Exception as ex:
            log.warning("I2V Replicate falhou (%s); usando Ken Burns local.", ex)
    return _ken_burns_local(img_path, saida_mp4, duracao)
