"""Monitoramento e captura incremental de lives (YouTube, Twitch e Kick).

Permite detectar quando um canal está ao vivo, capturar blocos de duração
configurável em loop contínuo via `yt-dlp` + `ffmpeg` e enfileirar cada bloco
como episódio prioritário para transcrição, análise e corte imediato.
"""
from __future__ import annotations

import re
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

from . import db, yt
from .config import EPISODES_DIR, log

_LOCK = threading.Lock()
MONITORES: dict[str, dict] = {}


def detectar_plataforma(url: str) -> str:
    """Identifica se a URL pertence a `twitch`, `kick` ou `youtube`."""
    host = (urlparse((url or "").strip()).netloc or "").lower()
    if "twitch.tv" in host:
        return "twitch"
    if "kick.com" in host:
        return "kick"
    return "youtube"


def identificador_live(url: str) -> str:
    """Gera identificador estável para uma URL de live (YouTube, Twitch ou Kick)."""
    plat = detectar_plataforma(url)
    if plat == "youtube":
        return yt.video_id(url) or f"yt_{int(time.time())}"
    seg = (urlparse((url or "").strip()).path or "").strip("/").split("/")[0]
    slug = re.sub(r"[^a-zA-Z0-9_-]", "", seg) or str(int(time.time()))
    return f"{plat}_{slug.lower()}"


def url_live_canal(canal_url: str) -> str:
    """Normaliza uma URL de canal/live para YouTube (`/live`), Twitch ou Kick."""
    u = (canal_url or "").strip().rstrip("/")
    if not u:
        return ""
    plat = detectar_plataforma(u)
    if plat == "twitch":
        seg = urlparse(u).path.strip("/").split("/")[0]
        return f"https://www.twitch.tv/{seg}" if seg and "/" not in urlparse(u).path.strip("/") else u
    if plat == "kick":
        seg = urlparse(u).path.strip("/").split("/")[0]
        return f"https://kick.com/{seg}" if seg and "/" not in urlparse(u).path.strip("/") else u
    if u.endswith("/live") or "watch?v=" in u or "youtu.be/" in u or "/live/" in u:
        return u
    return u + "/live"


def checar_live(url_ou_canal: str, proxy: str | None = None) -> dict | None:
    """Retorna metadados da live (YouTube, Twitch ou Kick) se estiver ao vivo; senão None."""
    alvo = url_live_canal(url_ou_canal)
    if not alvo:
        return None
    plat = detectar_plataforma(alvo)
    try:
        if proxy:
            with yt._ydl(proxy=proxy) as y:
                info = y.extract_info(alvo, download=False)
        else:
            info = yt.video_info(alvo)
    except Exception as ex:
        log.debug("Checagem de live (%s) falhou para %s: %s", plat, alvo, ex)
        return None
    if not info:
        return None
    ao_vivo = bool(info.get("is_live")) or info.get("live_status") == "is_live"
    if not ao_vivo:
        return None
    vid = info.get("id") or identificador_live(alvo)
    return {
        "id": str(vid),
        "plataforma": plat,
        "titulo": info.get("title") or info.get("fulltitle") or f"Live {plat}",
        "canal": info.get("channel") or info.get("uploader") or info.get("uploader_id") or "",
        "url": info.get("webpage_url") or alvo,
        "is_live": True,
    }


def lives_ativas_podcasts(podcasts: list[dict], proxy: str | None = None) -> list[dict]:
    """Verifica quais canais acompanhados (YouTube, Twitch ou Kick) estão ao vivo agora."""
    ativas = []
    for p in podcasts:
        u = p.get("url") or p.get("canal_url") or ""
        if not u:
            continue
        info = checar_live(u, proxy=proxy) if proxy else checar_live(u)
        if info:
            ativas.append({
                **info,
                "podcast_id": p.get("id"),
                "podcast_nome": p.get("nome", ""),
                "nicho": p.get("nicho", ""),
            })
    return ativas


def capturar_bloco_live(url: str, saida: Path, duracao_s: int = 300, proxy: str | None = None) -> Path:
    """Captura um bloco de `duracao_s` segundos de uma live (YouTube, Twitch ou Kick) para `.mp4`."""
    saida.parent.mkdir(parents=True, exist_ok=True)
    cmd_ydl = ["yt-dlp", "-g", "-f", "best[height<=1080]/best"]
    if proxy:
        cmd_ydl += ["--proxy", proxy]
    cmd_ydl.append(url)
    res = subprocess.run(cmd_ydl, capture_output=True, text=True, check=True, timeout=30)
    streams = [ln.strip() for ln in res.stdout.splitlines() if ln.strip()]
    if not streams:
        raise RuntimeError("Não foi possível obter a URL do stream ao vivo.")
    cmd = ["ffmpeg", "-y", "-i", streams[0]]
    if len(streams) > 1:
        cmd += ["-i", streams[1], "-map", "0:v:0", "-map", "1:a:0"]
    cmd += ["-t", str(max(10, int(duracao_s))), "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", str(saida)]
    subprocess.run(cmd, capture_output=True, check=True, timeout=max(60, int(duracao_s) + 60))
    return saida


def extrair_audio(video_mp4: Path, audio_m4a: Path) -> Path:
    """Extrai a faixa de áudio AAC do bloco capturado para `transcribe` rodar sem baixar de novo."""
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(video_mp4), "-vn", "-c:a", "aac", str(audio_m4a)],
        capture_output=True, check=True, timeout=60,
    )
    return audio_m4a


def _resolver_podcast_id(podcast_id: int | None, nicho: str, titulo: str, canal_url: str = "") -> tuple[int, str]:
    if podcast_id:
        p = db.one("SELECT id, nicho FROM podcasts WHERE id = ?", podcast_id)
        if p:
            return p["id"], p["nicho"]
    if canal_url:
        p = db.one("SELECT id, nicho FROM podcasts WHERE canal_url = ?", canal_url)
        if p:
            return p["id"], p["nicho"]
    if nicho:
        p = db.one("SELECT id, nicho FROM podcasts WHERE nicho = ? ORDER BY id LIMIT 1", nicho)
        if p:
            return p["id"], p["nicho"]
    p = db.one("SELECT id, nicho FROM podcasts ORDER BY id LIMIT 1")
    if p:
        return p["id"], nicho or p["nicho"]
    pid = db.run(
        "INSERT INTO podcasts (nicho, nome, canal_url, permissao_config, status, atualizado_em)"
        " VALUES (?, ?, ?, 'liberado', 'acompanhando', ?)",
        nicho or "negocios", titulo[:40] or "Live avulsa", canal_url or f"https://youtube.com/live/{int(time.time())}", db.now(),
    )
    return pid, nicho or "negocios"


def enfileirar_bloco_live(url: str, podcast_id: int | None, nicho: str, titulo: str,
                          bloco_idx: int = 1, duracao_s: int = 300, proxy: str | None = None) -> str:
    """Captura um bloco da live, prepara `video.mp4` + `audio.m4a` e registra episódio prioritário."""
    vid = identificador_live(url)
    eid = f"{vid}_b{bloco_idx}_{int(time.time())}"
    pasta = EPISODES_DIR / eid
    video_arq = pasta / "video.mp4"
    audio_arq = pasta / "audio.m4a"
    if proxy:
        capturar_bloco_live(url, video_arq, duracao_s=duracao_s, proxy=proxy)
    else:
        capturar_bloco_live(url, video_arq, duracao_s=duracao_s)
    extrair_audio(video_arq, audio_arq)
    pid, nicho_final = _resolver_podcast_id(podcast_id, nicho, titulo, url_live_canal(url))
    db.run(
        "INSERT OR REPLACE INTO episodios"
        " (id, podcast_id, nicho, titulo, url, publicado_em, duracao, status, prioridade, criado_em)"
        " VALUES (?,?,?,?,?,?,?,?,1,?)",
        eid, pid, nicho_final, f"{titulo} (ao vivo · bloco {bloco_idx})", url,
        db.now(), float(duracao_s), "novo", db.now(),
    )
    log.info("Bloco %d da live enfileirado como episódio %s", bloco_idx, eid)
    return eid


def monitores_ativos() -> list[dict]:
    """Lista os monitores de live em execução no momento."""
    with _LOCK:
        return [
            {k: v for k, v in info.items() if k != "stop"}
            for info in MONITORES.values()
            if info.get("ativo")
        ]


def parar_monitor_live(chave: str) -> bool:
    """Sinaliza parada do monitor contínuo de uma live."""
    with _LOCK:
        m = MONITORES.get(chave)
        if not m:
            return False
        m["stop"].set()
        m["ativo"] = False
        return True


def iniciar_monitor_live(url: str, podcast_id: int | None, nicho: str, titulo: str,
                         duracao_bloco_s: int = 300, max_blocos: int = 12,
                         proxy: str | None = None) -> str:
    """Inicia captura em blocos de uma live (YouTube, Twitch ou Kick) e desperta o pipeline a cada bloco."""
    from . import pipeline

    alvo = url_live_canal(url)
    plat = detectar_plataforma(alvo)
    chave = identificador_live(alvo)
    stop = threading.Event()
    with _LOCK:
        if chave in MONITORES and MONITORES[chave].get("ativo"):
            return chave
        MONITORES[chave] = {
            "chave": chave,
            "plataforma": plat,
            "url": alvo,
            "titulo": titulo or alvo,
            "blocos": 0,
            "max_blocos": max_blocos,
            "ativo": True,
            "stop": stop,
        }

    def _loop():
        try:
            for i in range(1, max_blocos + 1):
                if stop.is_set():
                    break
                if i > 1 and checar_live(alvo, proxy=proxy) is None:
                    log.info("Live %s encerrou após %d bloco(s).", chave, i - 1)
                    break
                enfileirar_bloco_live(alvo, podcast_id, nicho, titulo or alvo, bloco_idx=i,
                                      duracao_s=duracao_bloco_s, proxy=proxy)
                with _LOCK:
                    if chave in MONITORES:
                        MONITORES[chave]["blocos"] = i
                pipeline.rodar_em_segundo_plano(descobrir_podcasts=False, so_prioritarios=True)
        except Exception as ex:
            log.warning("Monitor da live %s (%s) interrompido: %s", chave, plat, ex)
        finally:
            with _LOCK:
                if chave in MONITORES:
                    MONITORES[chave]["ativo"] = False

    threading.Thread(target=_loop, daemon=True, name=f"live-{chave}").start()
    return chave
