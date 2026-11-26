"""Imagens ilustrativas do canal dark: busca com licença, download, tratamento visual padrão e créditos.

Fontes (grátis, liberadas para canal monetizado, sempre com crédito na descrição):
- Wikimedia Commons: fotos reais (lojas, fábricas, produtos, pessoas públicas). Só domínio público, CC0,
  CC BY e CC BY-SA (o Commons não aceita licenças "não comercial").
- Pexels (opcional): fotos de banco. Precisa da chave grátis em PEXELS_API_KEY no .env.

Tratamento (bíblia do canal): dessaturada, contraste alto, tom frio — o grão entra na montagem final.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import urllib.parse
import urllib.request
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

from ..config import ROOT

log = logging.getLogger("autoclips")

AGENTE = "AutoClips/1.0 (canal dark; contato ocanalruptura@gmail.com)"
COMMONS = "https://commons.wikimedia.org/w/api.php"
LICENCAS_OK = ("public domain", "pd", "cc0", "cc by", "cc-by", "no restrictions")
MAIOR_LADO = 2400          # a foto fica INTEIRA (sem recorte); a cena decide como enquadrar
VERSAO_TRATAMENTO = "2"    # mude quando o tratamento mudar (as fotos são refeitas)


def _get_json(url: str, cabecalhos: dict | None = None, tempo: int = 25) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": AGENTE, **(cabecalhos or {})})
    with urllib.request.urlopen(req, timeout=tempo) as r:
        return json.loads(r.read().decode())


def _limpa_html(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", t or "")).strip()


def _licenca_ok(lic: str) -> bool:
    lic = (lic or "").lower()
    return any(k in lic for k in LICENCAS_OK) and "nc" not in lic.replace("cc0", "").split() and "-nd" not in lic


# ---------------------------------------------------------------- busca
def buscar_commons(busca: str, n: int = 12) -> list[dict]:
    params = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
              "gsrsearch": f"{busca} filetype:bitmap", "gsrlimit": n * 2, "prop": "imageinfo",
              "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 2200,
              "iiextmetadatafilter": "LicenseShortName|Artist|LicenseUrl|ObjectName"}
    try:
        d = _get_json(COMMONS + "?" + urllib.parse.urlencode(params))
    except Exception as ex:
        log.warning("Commons não respondeu (%s): %s", busca, ex)
        return []
    saida = []
    for p in sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        m = ii.get("extmetadata") or {}
        lic = (m.get("LicenseShortName") or {}).get("value", "")
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/tiff", "image/webp") or not _licenca_ok(lic):
            continue
        if ii.get("width", 0) < 900:
            continue
        saida.append({
            "origem": "commons", "id": str(p.get("pageid")), "titulo": p["title"].removeprefix("File:"),
            "url": ii.get("thumburl") or ii.get("url"), "miniatura": (ii.get("thumburl") or "").replace("/2200px-", "/400px-"),
            "largura": ii.get("width"), "altura": ii.get("height"), "licenca": lic,
            "autor": _limpa_html((m.get("Artist") or {}).get("value", "")) or "autor desconhecido",
            "pagina": ii.get("descriptionurl", ""),
        })
    return saida[:n]


def buscar_pexels(busca: str, n: int = 8) -> list[dict]:
    chave = os.environ.get("PEXELS_API_KEY")
    if not chave:
        return []
    url = "https://api.pexels.com/v1/search?" + urllib.parse.urlencode({"query": busca, "per_page": n,
                                                                        "orientation": "landscape"})
    try:
        d = _get_json(url, {"Authorization": chave})
    except Exception as ex:
        log.warning("Pexels não respondeu (%s): %s", busca, ex)
        return []
    return [{"origem": "pexels", "id": str(f["id"]), "titulo": f.get("alt") or busca, "url": f["src"]["large2x"],
             "miniatura": f["src"]["medium"], "largura": f["width"], "altura": f["height"],
             "licenca": "Licença Pexels", "autor": f.get("photographer", ""), "pagina": f.get("url", "")}
            for f in d.get("photos", [])]


def _nota(c: dict, busca: str) -> float:
    """Ordena: paisagem, grande, licença mais livre e título parecido com a busca."""
    w, h = c.get("largura") or 1, c.get("altura") or 1
    nota = 2.0 if w >= h * 1.2 else (0.8 if w >= h else 0.0)
    nota += min(w, 4000) / 4000
    lic = c["licenca"].lower()
    nota += 0.6 if ("public" in lic or "cc0" in lic or "pexels" in lic) else (0.3 if "sa" not in lic else 0.0)
    palavras = {p for p in re.findall(r"\w{3,}", busca.lower())}
    nota += 0.5 * len(palavras & set(re.findall(r"\w{3,}", c["titulo"].lower())))
    return nota


def candidatos(busca: str, n: int = 12) -> list[dict]:
    if not busca.strip():
        return []
    todos = buscar_commons(busca, n) + buscar_pexels(busca, max(4, n // 2))
    return sorted(todos, key=lambda c: -_nota(c, busca))[:n]


# ---------------------------------------------------------------- download e tratamento
def _caminho_rel(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        return str(p.resolve())


def absoluto(caminho: str) -> Path:
    p = Path(caminho)
    return p if p.is_absolute() else ROOT / p


def tratar(img: Image.Image, cor_fria=(18, 22, 28)) -> Image.Image:
    """Padrão do canal: dessatura, contraste alto, tom frio. Não recorta: a foto guarda o formato original."""
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((MAIOR_LADO, MAIOR_LADO), Image.LANCZOS)
    img = ImageEnhance.Color(img).enhance(0.12)
    img = ImageEnhance.Contrast(img).enhance(1.28)
    img = ImageEnhance.Brightness(img).enhance(0.86)
    frio = Image.new("RGB", img.size, cor_fria)
    return Image.blend(img, frio, 0.10)


def baixar(c: dict, pasta: Path) -> dict:
    """Baixa a imagem escolhida, guarda a tratada e devolve o bloco `imagem` da cena."""
    destino = pasta / "imagens"
    destino.mkdir(parents=True, exist_ok=True)
    nome = hashlib.sha1(f"{c['origem']}:{c['id']}:{VERSAO_TRATAMENTO}".encode()).hexdigest()[:12]
    tratada = destino / f"{nome}.jpg"
    if not tratada.exists():
        req = urllib.request.Request(c["url"], headers={"User-Agent": AGENTE})
        with urllib.request.urlopen(req, timeout=60) as r:
            original = destino / f"{nome}-original"
            original.write_bytes(r.read())
        with Image.open(original) as im:
            tratar(im).save(tratada, quality=90)
        original.unlink(missing_ok=True)
    return {"arquivo": _caminho_rel(tratada), "origem": c["origem"], "id": c.get("id", ""), "url": c.get("url", ""),
            "titulo": c.get("titulo", ""), "autor": c.get("autor", ""), "licenca": c.get("licenca", ""),
            "pagina": c.get("pagina", "")}


def reprocessar(roteiro: dict, pasta: Path) -> int:
    """Refaz as fotos de um roteiro com o tratamento atual (ex.: depois de mudar o enquadramento).
    Fotos antigas sem `url` são achadas de novo pelo título no Commons."""
    feitas = 0
    for c in cenas_com_imagem(roteiro):
        im = c.get("imagem") or {}
        if not im.get("arquivo") or im.get("origem") == "envio":
            continue
        cand = {**im}
        if not cand.get("url") and im.get("origem") == "commons":
            d = _get_json(COMMONS + "?" + urllib.parse.urlencode({
                "action": "query", "format": "json", "titles": "File:" + im.get("titulo", ""),
                "prop": "imageinfo", "iiprop": "url", "iiurlwidth": 2400}))
            ii = (list(d["query"]["pages"].values())[0].get("imageinfo") or [{}])[0]
            cand["url"] = ii.get("thumburl") or ii.get("url")
            cand["id"] = cand.get("id") or im.get("titulo")
        if not cand.get("url"):
            continue
        cand.setdefault("id", cand["url"])
        novo = baixar(cand, pasta)
        if novo["arquivo"] != im["arquivo"]:
            c["imagem"] = novo
            feitas += 1
    return feitas


def enviada(arquivo_bytes: bytes, pasta: Path, nome_original: str = "") -> dict:
    """Imagem enviada pelo usuário (dele, ou com licença que ele conferiu)."""
    destino = pasta / "imagens"
    destino.mkdir(parents=True, exist_ok=True)
    nome = hashlib.sha1(arquivo_bytes).hexdigest()[:12]
    tratada = destino / f"envio-{nome}-{VERSAO_TRATAMENTO}.jpg"
    tmp = destino / f"envio-{nome}-original"
    tmp.write_bytes(arquivo_bytes)
    try:
        with Image.open(tmp) as im:
            tratar(im).save(tratada, quality=90)
    finally:
        tmp.unlink(missing_ok=True)
    return {"arquivo": _caminho_rel(tratada), "origem": "envio", "titulo": nome_original, "autor": "",
            "licenca": "enviada por você", "pagina": ""}


@lru_cache(maxsize=24)
def carregar(caminho: str) -> Image.Image | None:
    p = absoluto(caminho)
    if not p.exists():
        return None
    with Image.open(p) as im:
        return im.convert("RGB").copy()


# ---------------------------------------------------------------- roteiro inteiro
def cenas_com_imagem(roteiro: dict):
    for cap in roteiro.get("capitulos", []):
        for c in cap.get("cenas", []):
            if c.get("busca_imagem") or c.get("imagem"):
                yield c


def _palavras(t: str) -> set[str]:
    return {p for p in re.findall(r"\w{4,}", (t or "").lower())}


def _pertinentes(busca: str) -> list[dict]:
    """Só fotos com alguma palavra da busca no título. Sem nenhuma, tenta com as 2 primeiras palavras.
    Melhor ficar sem foto (você escolhe no editor) do que mostrar uma foto errada."""
    for termo in (busca, " ".join(busca.split()[:2])):
        chave = _palavras(termo)
        boas = [c for c in candidatos(termo, 10) if chave & _palavras(c["titulo"])]
        if boas:  # mais palavras da busca no título = mais provável ser a coisa certa
            return sorted(boas, key=lambda c: -len(chave & _palavras(c["titulo"])))
    return []


def resolver(roteiro: dict, pasta: Path, avisar=None) -> int:
    """Escolhe e baixa uma imagem para cada cena que pede (`busca_imagem`) e ainda não tem. Devolve quantas."""
    pendentes = [c for c in cenas_com_imagem(roteiro)
                 if c.get("busca_imagem") and not (c.get("imagem") or {}).get("arquivo")]
    usadas = {(c.get("imagem") or {}).get("pagina") for c in cenas_com_imagem(roteiro)}
    feitas = 0
    for k, c in enumerate(pendentes):
        avisar and avisar(k / max(1, len(pendentes)), f"imagem {k + 1}/{len(pendentes)}: {c['busca_imagem']}")
        for cand in _pertinentes(c["busca_imagem"]):
            if cand.get("pagina") in usadas:  # nunca a mesma foto duas vezes no vídeo
                continue
            try:
                c["imagem"] = baixar(cand, pasta)
                usadas.add(cand.get("pagina"))
                feitas += 1
                break
            except Exception as ex:
                log.warning("Não baixei %s: %s", cand.get("url"), ex)
    return feitas


def creditos(roteiro: dict) -> list[str]:
    linhas, vistos = [], set()
    for c in cenas_com_imagem(roteiro):
        im = c.get("imagem") or {}
        if not im.get("arquivo") or im.get("origem") == "envio" or im.get("pagina") in vistos:
            continue
        vistos.add(im.get("pagina"))
        fonte = {"commons": "Wikimedia Commons", "pexels": "Pexels"}.get(im.get("origem"), im.get("origem", ""))
        linhas.append(f"{im.get('titulo') or 'imagem'} — {im.get('autor') or 'autor desconhecido'}, "
                      f"{im.get('licenca')}, via {fonte}: {im.get('pagina')}")
    return linhas
