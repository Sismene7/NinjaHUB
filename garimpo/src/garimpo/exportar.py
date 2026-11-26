"""Exporta um produto para uma pasta pronta para produzir o vídeo.

<pasta>/<nicho>/<id>-<nome>/
  fotos/01.jpg …        fotos reais do anúncio (alta resolução)
  video_anuncio.mp4     vídeo do vendedor (material real, regra 70/30)
  roteiro.md            roteiro de 30 s (gancho, demonstração, objeção, CTA) + legendas e links
  avaliacoes.txt        avaliações em destaque
  ficha.json            tudo o que o Garimpo sabe do produto (para outros programas)
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

import requests

from . import config
from .modelos import RAIZ, Nicho


def _slug(t: str, n: int = 40) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:n].rstrip("-")


def roteiro(f: dict, link: str, cfg: dict, palavra: str) -> str:
    a = (f.get("analises") or {}).get("resultado") or {}
    d = f.get("detalhes") or {}
    sn = f.get("snapshot") or {}
    preco = f"R$ {sn.get('preco') or 0:.2f}".replace(".", ",")
    obj = (a.get("objecoes") or [{"duvida": "-", "resposta": "-"}])[0]
    cta = {k: v.format(palavra=palavra) for k, v in cfg["cta"].items()}
    ganchos = "\n".join(f"{i}. \"{g}\"" for i, g in enumerate(a.get("ganchos") or [], 1)) or "- (rode Aprofundar para gerar)"
    dores = "\n".join(f"- {x}" for x in a.get("dores") or []) or "-"
    objs = "\n".join(f"- **{o['duvida']}** {o['resposta']}" for o in a.get("objecoes") or []) or "-"
    riscos = "\n".join(f"- {x}" for x in a.get("riscos") or []) or "- nenhum apontado"
    return f"""# {f['titulo']}

{a.get('resumo', '')}

- Preço: **{preco}** · {d.get('selo') or 'sem selo de compras'}
- Nota Garimpo: {(f.get('nota') or {}).get('nota', '-')} · {((f.get('nota') or {}).get('detalhe') or {}).get('motivo', '')}
- Link: {link}

## Ganchos (0–2 s), escolha um

{ganchos}

## Roteiro de 30 s

| Tempo | Bloco | Na tela | Fala |
|---|---|---|---|
| 0–2 s | Gancho | cena mais forte do vídeo do anúncio | gancho escolhido |
| 2–10 s | Demonstração | {a.get('demonstracao', 'produto em uso')} | como resolve: {(a.get('beneficios') or ['-'])[0]} |
| 10–22 s | Objeção | prova visual da resposta | "{obj['duvida']}" {obj['resposta']} |
| 22–28 s | Preço + CTA | preço em destaque ({preco}) | ver CTAs abaixo (sem despedida) |

## CTAs

- TikTok: {cta['tiktok']}
- Instagram: {cta['instagram']}
- Shorts: {cta['shorts']}

## Dores

{dores}

## Objeções e respostas

{objs}

## Cuidados

{riscos}
- Mostre o produto real (fotos e vídeo desta pasta). Não gere com IA uma versão diferente do produto.
- Se usar voz ou imagem gerada por IA, ative o selo de conteúdo gerado por IA da plataforma.

## Legendas prontas

**TikTok / Reels:** {(a.get('ganchos') or [f['titulo']])[0]} {cta['instagram']} #achadinhos #casa #organização

**Comentário fixado (Shorts):** Link do produto: {link}
"""


def exportar(con, oferta_id: int, cfg: dict | None = None, baixar=True) -> Path:
    from . import ficha
    cfg = cfg or config.carregar()
    f = ficha(con, oferta_id)
    if not f:
        raise ValueError(f"produto {oferta_id} não existe")
    nicho = Nicho.carregar(f["nicho"])
    link = config.link_afiliado(f["fonte"], f["url"], cfg)
    pasta = RAIZ / cfg["exportar"]["pasta"] / nicho.nome / f"{oferta_id}-{_slug(f['titulo'])}"
    pasta.mkdir(parents=True, exist_ok=True)
    d = f.get("detalhes") or {}

    if baixar:
        (pasta / "fotos").mkdir(exist_ok=True)
        for i, u in enumerate((d.get("fotos") or [f.get("imagem")])[: cfg["exportar"]["max_fotos"]], 1):
            destino = pasta / "fotos" / f"{i:02d}.jpg"
            if u and not destino.exists():
                r = requests.get(u, timeout=60)
                if r.ok:
                    destino.write_bytes(r.content)
        video = pasta / "video_anuncio.mp4"
        if cfg["exportar"]["baixar_video"] and d.get("videos") and not video.exists() and shutil.which("ffmpeg"):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", d["videos"][0], "-c", "copy", str(video)],
                           timeout=600, check=False)

    (pasta / "roteiro.md").write_text(roteiro(f, link, cfg, nicho.cta_palavra), encoding="utf-8")
    (pasta / "avaliacoes.txt").write_text(
        "\n\n".join(f"{r['estrelas']}★ {r['titulo']}\n{r['texto']}" for r in d.get("reviews") or []) or "-",
        encoding="utf-8")
    (pasta / "ficha.json").write_text(json.dumps({**f, "link_afiliado": link}, ensure_ascii=False, indent=2),
                                      encoding="utf-8")
    return pasta
