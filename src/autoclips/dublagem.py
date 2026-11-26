"""Dublagem multilíngue completa para cortes prontos (Onda 2 + fechamento).

Traduz textos e fala do corte via LLM (`analyze._chamar`), sintetiza voz local
via `dark.voz`, gera legenda traduzida cronometrada (`corte_{id}_{idioma}.srt`),
queima a legenda no vídeo com caixa de alto contraste e salva metadados + registro
em `cortes.analise['dublagens']`.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import wave
from pathlib import Path

from . import analyze, db, edit
from .config import CLIPS_DIR, log
from .dark import voz

IDIOMAS_DUBLAGEM: dict[str, str] = {
    "en": "Inglês (EN)",
    "es": "Espanhol (ES)",
}

VOZ_PADRAO_IDIOMA: dict[str, str] = {
    "en": "af_heart",
    "es": "ef_dora",
}

_SCHEMA_TRAD = {
    "type": "object",
    "properties": {
        "titulo_youtube": {"type": "string"},
        "gancho": {"type": "string"},
        "legenda_tiktok": {"type": "string"},
        "descricao": {"type": "string"},
        "fala_traduzida": {"type": "string"},
    },
    "required": ["titulo_youtube", "gancho", "legenda_tiktok", "descricao", "fala_traduzida"],
    "additionalProperties": False,
}


def traduzir_corte(corte: dict, fala_original: str, idioma: str, cfg: dict) -> dict:
    """Traduz metadados e fala do corte para `idioma` ('en' ou 'es')."""
    nome_idioma = IDIOMAS_DUBLAGEM.get(idioma, idioma)
    pedido = (
        f"Traduza para {nome_idioma} de forma natural e falada (para narração em vídeo curto), "
        f"mantendo o mesmo impacto e ritmo da fala original.\n\n"
        f"Título YouTube: {corte.get('titulo_youtube') or ''}\n"
        f"Gancho na tela: {corte.get('gancho') or ''}\n"
        f"Legenda TikTok/Reels: {corte.get('legenda_tiktok') or ''}\n"
        f"Descrição: {corte.get('descricao') or ''}\n"
        f"Fala completa:\n{fala_original}\n"
    )
    return analyze._chamar("", pedido, cfg, schema=_SCHEMA_TRAD, esforco="medium")


def distribuir_palavras(texto: str, duracao_s: float) -> list[dict]:
    """Distribui palavras da tradução proporcionalmente em `0..duracao_s`."""
    tokens = [w for w in (texto or "").split() if w.strip()]
    if not tokens or duracao_s <= 0:
        return []
    pesos = [max(2, len(t)) for t in tokens]
    total = float(sum(pesos))
    out, acc = [], 0.0
    for tok, peso in zip(tokens, pesos):
        dt = duracao_s * (peso / total)
        out.append({"w": tok, "s": round(acc, 3), "e": round(acc + dt, 3)})
        acc += dt
    return out


def _fmt_srt(s: float) -> str:
    ms = max(0, int(round(s * 1000)))
    h, rem = divmod(ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    seg, mls = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{seg:02d},{mls:03d}"


def gerar_srt(words: list[dict], saida: Path, por_bloco: int = 4) -> Path:
    """Grava arquivo `.srt` simples a partir da lista de palavras temporizadas."""
    linhas = []
    for idx in range(0, len(words), por_bloco):
        blk = words[idx:idx + por_bloco]
        if not blk:
            continue
        n = idx // por_bloco + 1
        linhas.append(f"{n}\n{_fmt_srt(blk[0]['s'])} --> {_fmt_srt(blk[-1]['e'])}\n{' '.join(w['w'] for w in blk)}\n")
    saida.write_text("\n".join(linhas), encoding="utf-8")
    return saida


def _duracao_wav(caminho: Path) -> float:
    try:
        with wave.open(str(caminho), "rb") as w:
            fr = w.getframerate() or 24000
            return w.getnframes() / float(fr)
    except Exception:
        return 0.0


def dublar_corte(cid: int, idioma: str, cfg: dict) -> dict:
    """Gera versão dublada `corte_{cid}_{idioma}.mp4`, `.srt` traduzido e metadados."""
    idioma = (idioma or "").strip().lower()
    if idioma not in IDIOMAS_DUBLAGEM:
        return {"ok": False, "msg": f"Idioma não suportado: {idioma}"}
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    if not c or not c.get("arquivo"):
        return {"ok": False, "msg": "Corte sem arquivo de vídeo pronto."}
    video_in = Path(c["arquivo"])
    if not video_in.is_absolute():
        video_in = CLIPS_DIR / video_in
    if not video_in.exists():
        return {"ok": False, "msg": "Arquivo de vídeo não encontrado no computador."}

    meta_arq = CLIPS_DIR / f"corte_{cid}.json"
    fala = c.get("gancho") or c.get("titulo_youtube") or ""
    if meta_arq.exists():
        try:
            palavras = json.loads(meta_arq.read_text(encoding="utf-8")).get("palavras") or []
            if palavras:
                fala = " ".join(w.get("w", "") for w in palavras).strip()
        except (OSError, ValueError):
            pass

    trad = traduzir_corte(c, fala, idioma, cfg)
    vozes_cfg = (cfg.get("edicao") or {}).get("dublagem_vozes") or {}
    nome_voz = vozes_cfg.get(idioma) or VOZ_PADRAO_IDIOMA[idioma]
    motor = ((cfg.get("dark") or {}).get("voz") or {}).get("motor") or "kokoro"

    audio_wav = CLIPS_DIR / f"corte_{cid}_{idioma}.wav"
    video_out = CLIPS_DIR / f"corte_{cid}_{idioma}.mp4"
    meta_out = CLIPS_DIR / f"corte_{cid}_{idioma}.json"
    srt_out = CLIPS_DIR / f"corte_{cid}_{idioma}.srt"

    audio = voz.falar_lote([trad["fala_traduzida"]], motor, nome_voz)[0]
    voz.salvar(audio, audio_wav)
    dur_tts = _duracao_wav(audio_wav) or float((c.get("fim") or 30) - (c.get("inicio") or 0))
    words_trad = distribuir_palavras(trad["fala_traduzida"], dur_tts)
    gerar_srt(words_trad, srt_out)

    # Queima legenda traduzida com caixa de alto contraste por cima do vídeo
    orientacao = "vertical" if (c.get("formato") or "curto") == "curto" else "horizontal"
    est = edit.ESTILO[orientacao]
    cfg_dub = {**cfg, "edicao": {**cfg["edicao"], "legenda_preset": "alto_contraste", "emoji": False}}
    caps = edit.Captions(words_trad, cfg_dub, est)
    estados = caps.estados()

    tmp = CLIPS_DIR / f"corte_{cid}_{idioma}_tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        vazio_png = tmp / "vazio.png"
        from PIL import Image
        Image.new("RGBA", (est["W"], 40), (0, 0, 0, 0)).save(vazio_png)
        if estados:
            lista_lines, prev_t = [], 0.0
            for idx_e, (a, b, blk_i, act_i) in enumerate(estados):
                if a > prev_t + 0.02:
                    lista_lines.append(f"file '{vazio_png.resolve()}'\nduration {a - prev_t:.3f}\n")
                img_f = tmp / f"leg_{idx_e}.png"
                caps.imagem(caps.blocks[blk_i], act_i).save(img_f, compress_level=1)
                lista_lines.append(f"file '{img_f.resolve()}'\nduration {b - a:.3f}\n")
                prev_t = b
            (tmp / "legenda.txt").write_text("".join(lista_lines), encoding="utf-8")
            leg_y = int(est["H"] * 0.65) if orientacao == "vertical" else est["doc_y"]
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(video_in), "-i", str(audio_wav),
                    "-f", "concat", "-safe", "0", "-i", str(tmp / "legenda.txt"),
                    "-filter_complex", f"[0:v][2:v]overlay=0:{leg_y}:eof_action=pass[vout]",
                    "-map", "[vout]", "-map", "1:a:0", "-c:v", "libx264", "-preset", "veryfast",
                    "-c:a", "aac", "-shortest", str(video_out),
                ],
                capture_output=True, check=True,
            )
        else:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(video_in), "-i", str(audio_wav),
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-shortest", str(video_out),
                ],
                capture_output=True, check=True,
            )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        audio_wav.unlink(missing_ok=True)

    meta_out.write_text(json.dumps({"idioma": idioma, **trad}, ensure_ascii=False, indent=2), encoding="utf-8")
    analise_d = json.loads(c.get("analise") or "{}")
    dubs = analise_d.setdefault("dublagens", {})
    dubs[idioma] = {
        "arquivo": video_out.name,
        "srt": srt_out.name,
        "titulo": trad["titulo_youtube"],
        "legenda": trad["legenda_tiktok"],
        "gerado_em": db.now(),
    }
    db.update("cortes", cid, analise=analise_d)
    log.info("Corte %s dublado para %s: %s", cid, idioma, video_out.name)
    return {"ok": True, "msg": f"Versão em {IDIOMAS_DUBLAGEM[idioma]} salva em {video_out.name}.", "arquivo": str(video_out)}
