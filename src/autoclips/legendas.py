"""Motor de presets de legendas dinâmicas (inspirado no Real Pulse).

Centraliza estilos visuais para legendas palavra por palavra renderizadas em
`edit.Captions`, permitindo alternar entre estilos de alta retenção por canal
ou por corte sem quebrar compatibilidade com as opções de `edicao` no config.yaml.
"""
from __future__ import annotations


PRESETS_LEGENDA: dict[str, dict] = {
    "padrao": {
        "nome": "Clássico AutoClips",
        "descricao": "Palavra ativa em amarelo, palavras-chave em verde e contorno preto.",
        "palavras_por_legenda": 3,
        "palavra_ativa_escala": 1.08,
        "cor_texto": "#FFFFFF",
        "cor_destaque": "#FFD400",
        "cor_palavra_chave": "#3DDC84",
        "cor_borda": "#000000",
        "borda_mult": 1.0,
        "sombra": 0,
        "caixa_ativa": None,
        "cor_texto_ativa": None,
        "caixa_bloco": None,
        "maiusculas": True,
    },
    "papo_de_dono": {
        "nome": "Papo de Dono",
        "descricao": "Caixa escura atrás do bloco inteiro e palavra ativa em amarelo #FFD400.",
        "palavras_por_legenda": 3,
        "palavra_ativa_escala": 1.12,
        "cor_texto": "#FFFFFF",
        "cor_destaque": "#FFD400",
        "cor_palavra_chave": "#FFE566",
        "cor_borda": "#000000",
        "borda_mult": 0.9,
        "sombra": 3,
        "caixa_ativa": None,
        "cor_texto_ativa": None,
        "caixa_bloco": "#141416D9",
        "maiusculas": True,
    },
    "hormozi": {
        "nome": "Hormozi Impacto",
        "descricao": "2 palavras por vez, maiúsculas com contorno grosso, sombra e zoom na palavra.",
        "palavras_por_legenda": 2,
        "palavra_ativa_escala": 1.16,
        "cor_texto": "#FFFFFF",
        "cor_destaque": "#FFD400",
        "cor_palavra_chave": "#3DDC84",
        "cor_borda": "#000000",
        "borda_mult": 1.35,
        "sombra": 6,
        "caixa_ativa": None,
        "cor_texto_ativa": None,
        "caixa_bloco": None,
        "maiusculas": True,
    },
    "caixa_destaque": {
        "nome": "Tarja na Palavra",
        "descricao": "Pílula amarela #FFD400 com texto preto envolvendo a palavra falada.",
        "palavras_por_legenda": 3,
        "palavra_ativa_escala": 1.05,
        "cor_texto": "#FFFFFF",
        "cor_destaque": "#FFD400",
        "cor_palavra_chave": "#3DDC84",
        "cor_borda": "#000000",
        "borda_mult": 1.0,
        "sombra": 3,
        "caixa_ativa": "#FFD400",
        "cor_texto_ativa": "#141414",
        "caixa_bloco": None,
        "maiusculas": True,
    },
    "neon": {
        "nome": "Neon Ciano",
        "descricao": "Destaque em ciano elétrico com sombra profunda para cortes de tech/negócios.",
        "palavras_por_legenda": 3,
        "palavra_ativa_escala": 1.12,
        "cor_texto": "#F4F6FA",
        "cor_destaque": "#00E5FF",
        "cor_palavra_chave": "#FFD400",
        "cor_borda": "#050A14",
        "borda_mult": 1.2,
        "sombra": 6,
        "caixa_ativa": None,
        "cor_texto_ativa": None,
        "caixa_bloco": None,
        "maiusculas": True,
    },
    "minimalista": {
        "nome": "Minimalista Clean",
        "descricao": "Sem troca brusca de tamanho; caixa suave translúcida atrás da legenda.",
        "palavras_por_legenda": 4,
        "palavra_ativa_escala": 1.0,
        "cor_texto": "#F2F2F2",
        "cor_destaque": "#FFD400",
        "cor_palavra_chave": "#A7F3D0",
        "cor_borda": "#111111",
        "borda_mult": 0.75,
        "sombra": 2,
        "caixa_ativa": None,
        "cor_texto_ativa": None,
        "caixa_bloco": "#000000A6",
        "maiusculas": False,
    },
    "alto_contraste": {
        "nome": "Alto Contraste",
        "descricao": "Fundo preto sólido atrás de todo o bloco e destaque amarelo.",
        "palavras_por_legenda": 3,
        "palavra_ativa_escala": 1.1,
        "cor_texto": "#FFFFFF",
        "cor_destaque": "#FFD400",
        "cor_palavra_chave": "#3DDC84",
        "cor_borda": "#000000",
        "borda_mult": 0.85,
        "sombra": 0,
        "caixa_ativa": None,
        "cor_texto_ativa": None,
        "caixa_bloco": "#0B0B0DF0",
        "maiusculas": True,
    },
}


def hex_rgba(cor: str, alpha_padrao: int = 255) -> tuple[int, int, int, int]:
    """Converte `#RRGGBB` ou `#RRGGBBAA` em tupla `(r, g, b, a)`."""
    h = (cor or "#FFFFFF").strip().lstrip("#")
    if len(h) == 8:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16)
    if len(h) == 6:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha_padrao
    return 255, 255, 255, alpha_padrao


def listar_presets() -> list[dict]:
    """Lista os presets disponíveis com id, nome e descrição."""
    return [
        {"id": k, "nome": v["nome"], "descricao": v["descricao"]}
        for k, v in PRESETS_LEGENDA.items()
    ]


def resolver_estilo_legenda(cfg: dict) -> dict:
    """Resolve o estilo final de legenda combinando o preset escolhido e overrides de `cfg['edicao']`."""
    e = (cfg or {}).get("edicao") or {}
    chave = (e.get("legenda_preset") or "padrao").strip().lower()
    base = dict(PRESETS_LEGENDA.get(chave, PRESETS_LEGENDA["padrao"]))
    base["preset_id"] = chave if chave in PRESETS_LEGENDA else "padrao"

    # Overrides explícitos no config.yaml têm precedência sobre o preset
    for campo in ("cor_destaque", "cor_palavra_chave", "cor_texto", "cor_borda", "caixa_ativa", "cor_texto_ativa", "caixa_bloco"):
        if campo in e and e[campo]:
            base[campo] = e[campo]
    if "palavras_por_legenda" in e and e["palavras_por_legenda"] is not None:
        base["palavras_por_legenda"] = int(e["palavras_por_legenda"])
    if "palavra_ativa_escala" in e and e["palavra_ativa_escala"] is not None:
        base["palavra_ativa_escala"] = float(e["palavra_ativa_escala"])
    if "maiusculas" in e and e["maiusculas"] is not None:
        base["maiusculas"] = bool(e["maiusculas"])
    return base


def launchers_disponiveis(cfg: dict) -> list[dict]:
    """Retorna os Launchers (presets em 1 clique) configurados no config.yaml ou padrões por nicho."""
    nichos = list((cfg or {}).get("nichos") or {})
    padrao_nicho = nichos[0] if nichos else ""
    custom = (cfg or {}).get("launchers") or []
    out = []
    if isinstance(custom, list) and custom:
        for it in custom:
            if not isinstance(it, dict) or not it.get("nome"):
                continue
            out.append({
                "nome": str(it["nome"]),
                "nicho": it.get("nicho") or padrao_nicho,
                "legenda_preset": it.get("legenda_preset") or "",
                "layout": it.get("layout") or "",
                "plataformas": list(it.get("plataformas") or ["youtube", "tiktok"]),
            })
    if out:
        return out
    return [
        {"nome": "Clássico Canal", "nicho": padrao_nicho, "legenda_preset": "papo_de_dono",
         "layout": "auto", "plataformas": ["youtube", "tiktok"]},
        {"nome": "Viral Hormozi", "nicho": padrao_nicho, "legenda_preset": "hormozi",
         "layout": "rosto", "plataformas": ["youtube", "tiktok"]},
        {"nome": "Split + Fundo", "nicho": padrao_nicho, "legenda_preset": "caixa_destaque",
         "layout": "split_fundo", "plataformas": ["youtube", "tiktok"]},
    ]
