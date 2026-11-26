"""O que o comando `verificar` confere, em forma de dados (também aparece em Ajustes → Sistema)."""
from __future__ import annotations

import importlib.util
import os
import shutil
from pathlib import Path

from . import sistema
from .config import FACE_MODEL, ROOT


def instalacao(cfg: dict) -> list[dict]:
    """Lista de {ok, aviso, item, dica}. `aviso` = funciona, mas vale saber (não conta como erro)."""
    from .analyze import motor_ia
    from .transcribe import dispositivo
    itens = []

    def item(cond, msg, dica="", aviso=False):
        itens.append({"ok": bool(cond), "aviso": aviso, "item": msg, "dica": "" if cond else dica})

    item(shutil.which("ffmpeg"), "ffmpeg instalado", "brew install ffmpeg" if sistema.MAC else "sudo apt install ffmpeg")
    item(shutil.which("node") or shutil.which("deno"), "Node ou Deno (necessário para o YouTube)",
         "brew install deno" if sistema.MAC else "curl -fsSL https://deno.land/install.sh | sh")
    item(FACE_MODEL.exists(), "modelo de detecção de rosto", f"baixe para {FACE_MODEL}")
    fonte = sistema.fonte(cfg.get("edicao", {}).get("fonte"))
    item(fonte, f"fonte da legenda ({os.path.basename(fonte) if fonte else 'nenhuma'})",
         "ajuste edicao.fonte no config.yaml" + ("" if sistema.MAC else " ou instale: sudo apt install fonts-dejavu"))
    if cfg.get("edicao", {}).get("emoji", True):
        item(sistema.fonte_emoji(cfg.get("edicao", {}).get("fonte_emoji")), "fonte de emoji (legendas)",
             "sem ela, a legenda sai sem emoji" + ("" if sistema.MAC else ": sudo apt install fonts-noto-color-emoji"),
             aviso=True)
    enc = sistema.codificador(cfg.get("edicao", {}).get("codificador", "auto"))
    nomes = {"h264_videotoolbox": "acelerador do Mac", "h264_nvenc": "placa NVIDIA", "libx264": "processador"}
    item(True, f"codificador de vídeo: {enc} ({nomes.get(enc, enc)})")
    if sistema.MAC:
        item(importlib.util.find_spec("mlx_whisper"), "transcrição: mlx-whisper", "rode: uv sync")
    else:
        tem = importlib.util.find_spec("faster_whisper")
        item(tem, "transcrição: faster-whisper", "rode: uv sync")
        placa = sistema.placa_nvidia()
        item(placa, f"placa NVIDIA: {placa}" if placa else "placa NVIDIA",
             "sem placa (ou sem driver): transcrição e vídeo no processador, bem mais lentos", aviso=True)
        if tem and placa:
            device, _ = dispositivo()
            item(device == "cuda", "Whisper usando a placa (CUDA)",
                 "rode: uv sync (traz o cuBLAS e o cuDNN) e confira o driver com nvidia-smi", aviso=True)
        if placa:
            item(enc == "h264_nvenc", "vídeo codificado na placa (NVENC)",
                 "o ffmpeg instalado não tem h264_nvenc; o vídeo sai pelo processador", aviso=True)
    logo = (cfg.get("edicao", {}).get("logo") or {}).get("arquivo")
    if logo:
        item((ROOT / logo).exists() or Path(logo).exists(), f"logo do canal ({logo})",
             "sem o arquivo, os cortes saem sem a marca d'água; ajuste edicao.logo.arquivo", aviso=True)
    if any(n.get("compilado") for n in cfg.get("nichos", {}).values()):
        from .miniatura import SFACE_MODEL
        item(SFACE_MODEL.exists(), "modelo de reconhecimento de rosto (miniatura dos compilados)",
             f"baixe face_recognition_sface_2021dec.onnx (opencv_zoo) para {SFACE_MODEL}", aviso=True)
        item(importlib.util.find_spec("rembg"), "recorte da pessoa na miniatura (rembg)", "rode: uv sync", aviso=True)
    m = motor_ia(cfg)
    ia_cfg = cfg.get("ia") or {}
    if m == "api":
        item(os.environ.get("ANTHROPIC_API_KEY"), "IA via API Anthropic (chave no .env)",
             f"coloque ANTHROPIC_API_KEY=... em {ROOT / '.env'} ou mude motor_ia em Ajustes → Sistema")
    elif m == "agy":
        from .analyze import _achar_agy
        item(bool(_achar_agy()), "IA via Antigravity CLI (agy)",
             "instale a CLI agy ou mude motor_ia em Ajustes → Sistema")
    elif m == "gemini":
        env_n = (ia_cfg.get("api_key_env") or "GEMINI_API_KEY").strip()
        ok = bool(ia_cfg.get("api_key") or os.environ.get(env_n) or os.environ.get("GOOGLE_API_KEY"))
        item(ok, f"IA via Google Gemini API ({env_n})", f"defina {env_n} no .env ou em config.yaml")
    elif m == "ollama":
        item(True, f"IA local via Ollama ({ia_cfg.get('base_url') or 'http://localhost:11434'})", "")
    elif m in ("openrouter", "openai", "groq", "deepseek", "openai-compat", "custom"):
        from .analyze import _OPENAI_COMPAT
        def_url, def_env = _OPENAI_COMPAT[m]
        env_n = (ia_cfg.get("api_key_env") or def_env).strip()
        ok_key = bool(ia_cfg.get("api_key") or (os.environ.get(env_n) if env_n else True))
        ok_url = bool(ia_cfg.get("base_url") or def_url)
        item(ok_key and ok_url, f"IA via {m} ({cfg.get('modelo_ia')})",
             f"configure {env_n or 'ia.api_key_env'} e ia.base_url em Ajustes → Sistema ou .env")
    else:
        item(shutil.which("claude"), "IA via Claude Code (usa o seu plano, sem chave de API)",
             "instale/renove o Claude Code ou mude para agy / openrouter / gemini em Ajustes → Sistema")
    item(cfg["nichos"], "nichos configurados no config.yaml", "adicione ao menos um nicho")
    return itens


def contas(cfg: dict) -> list[dict]:
    """Uma linha por nicho e plataforma."""
    from .publish import situacao_contas
    linhas = []
    for nome in cfg["nichos"]:
        for plat, s in situacao_contas(cfg, nome).items():
            if s["modo"] == "manual":
                texto = "modo manual (você posta o arquivo exportado)"
            elif s["conectado"]:
                texto = "conectada"
            else:
                texto = f"NÃO conectada → autoclips login-{plat} {s['conta']}"
            linhas.append({"nicho": nome, "plataforma": plat, **s, "texto": texto})
    return linhas
