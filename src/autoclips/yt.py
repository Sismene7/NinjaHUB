"""Acesso ao YouTube via yt-dlp: busca, listagem de canal, metadados e download."""
from __future__ import annotations

import re

import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import yt_dlp
from yt_dlp.utils import download_range_func

from .config import log

BASE_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "noprogress": True,
    "js_runtimes": {"node": {}, "deno": {}},
    "retries": 5,
    "socket_timeout": 30,
    # baixa em pedaços de 10 MB: o YouTube limita a velocidade de conexões longas,
    # e pedidos menores escapam desse limite (1,8 MB/s → velocidade cheia)
    "http_chunk_size": 10 * 1024 * 1024,
    "concurrent_fragment_downloads": 4,
    # sem isso o YouTube devolve os títulos traduzidos automaticamente para o inglês
    "http_headers": {"Accept-Language": "pt-BR,pt;q=0.9"},
    "extractor_args": {"youtube": {"lang": ["pt"]}},
}


def _ydl(**extra) -> yt_dlp.YoutubeDL:
    return yt_dlp.YoutubeDL({**BASE_OPTS, **extra})


def search(query: str, n: int = 20) -> list[dict]:
    """Busca vídeos no YouTube. Retorna entradas leves (sem descrição)."""
    with _ydl(extract_flat="in_playlist") as y:
        info = y.extract_info(f"ytsearch{n}:{query}", download=False)
    return [e for e in (info or {}).get("entries") or [] if e]


def channel_videos(channel_url: str, n: int = 15, aba: str = "videos") -> dict:
    """Lista os últimos vídeos de um canal + dados do canal (descrição, inscritos).

    Os títulos vêm em português, mas as views vêm de uma segunda listagem em inglês: em português
    o YouTube escreve "10 mil visualizações" e o yt-dlp lê 10 (a média do canal ficava em ~50 views).
    """
    url = re.sub(r"/(videos|streams)$", "", channel_url.rstrip("/")) + "/" + aba
    with _ydl(extract_flat="in_playlist", playlistend=n) as y:
        info = y.extract_info(url, download=False) or {}
    info["entries"] = [e for e in info.get("entries") or [] if e]
    try:
        with yt_dlp.YoutubeDL({**BASE_OPTS, "http_headers": {"Accept-Language": "en-US,en;q=0.9"},
                               "extractor_args": {"youtube": {"lang": ["en"]}},
                               "extract_flat": "in_playlist", "playlistend": n}) as y:
            en = y.extract_info(url, download=False) or {}
        views = {e["id"]: e.get("view_count") for e in en.get("entries") or [] if e}
        for e in info["entries"]:
            e["view_count"] = views.get(e["id"], e.get("view_count"))
        if en.get("channel_follower_count"):
            info["channel_follower_count"] = en["channel_follower_count"]
    except Exception as ex:
        log.warning("Views do canal em inglês falharam (%s): %s", url, ex)
    return info


def video_id(url: str) -> str | None:
    """Extrai o ID de 11 caracteres de uma URL do YouTube (`watch?v=`, `youtu.be/`, `/live/`, `/shorts/`)."""
    u = (url or "").strip()
    if not u:
        return None
    p = urlparse(u)
    host = (p.netloc or "").lower()
    if "youtu.be" in host:
        seg = p.path.strip("/").split("/")[0]
        return seg if re.fullmatch(r"[\w-]{6,20}", seg) else None
    qs = parse_qs(p.query).get("v")
    if qs and re.fullmatch(r"[\w-]{6,20}", qs[0]):
        return qs[0]
    m = re.search(r"/(?:live|shorts|embed)/([\w-]{6,20})", p.path or "")
    return m.group(1) if m else None


def video_info(url: str) -> dict:
    with _ydl() as y:
        return y.extract_info(url, download=False)


def _gancho_progresso(progresso):
    """yt-dlp chama isto a cada pedaço baixado; repassa a fração (0–1) para a tela."""
    def gancho(d):
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            if total:
                progresso(d.get("downloaded_bytes", 0) / total)
        elif d.get("status") == "finished":
            progresso(1.0)
    return [gancho] if progresso else []


def download_audio(url: str, out_dir: Path, progresso=None) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    existing = list(out_dir.glob("audio.*"))
    if existing:
        return existing[0]
    opts = {
        "format": "bestaudio[ext=m4a]/bestaudio",
        "outtmpl": str(out_dir / "audio.%(ext)s"),
        "progress_hooks": _gancho_progresso(progresso),
    }
    with _ydl(**opts) as y:
        y.download([url])
    return next(out_dir.glob("audio.*"))


def download_video(url: str, out_dir: Path, max_height: int = 1080, progresso=None) -> Path:
    """Baixa o episódio inteiro (usado pelos vídeos longos: mais rápido que recortar trechos grandes)."""
    out = out_dir / "video.mp4"
    if out.exists():
        return out
    out_dir.mkdir(parents=True, exist_ok=True)
    opts = {
        "format": f"bv*[height<={max_height}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<={max_height}]+ba/b[height<={max_height}]/b",
        "outtmpl": str(out_dir / "video.%(ext)s"),
        "merge_output_format": "mp4",
        "progress_hooks": _gancho_progresso(progresso),
    }
    log.info("Baixando episódio completo de %s", url)
    with _ydl(**opts) as y:
        y.download([url])
    if not out.exists():
        cands = sorted(out_dir.glob("video.*"))
        if not cands:
            raise RuntimeError("Download do episódio falhou")
        cands[0].rename(out)
    return out


def download_section(url: str, start: float, end: float, out: Path, max_height: int = 1080) -> Path:
    """Baixa só o trecho [start, end] do vídeo, com corte preciso."""
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    opts = {
        "format": f"bv*[height<={max_height}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<={max_height}]+ba/b[height<={max_height}]/b",
        "outtmpl": str(out.with_suffix("")) + ".%(ext)s",
        "download_ranges": download_range_func(None, [(start, end)]),
        "force_keyframes_at_cuts": True,
        "merge_output_format": "mp4",
    }
    log.info("Baixando trecho %.0fs–%.0fs de %s", start, end, url)
    with _ydl(**opts) as y:
        y.download([url])
    if not out.exists():
        cands = sorted(out.parent.glob(out.stem + ".*"))
        if not cands:
            raise RuntimeError("Download do trecho falhou")
        cands[0].rename(out)
    return out
