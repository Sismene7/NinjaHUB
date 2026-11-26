"""Carrossel de 5 slides (1080x1350, serve para Instagram e TikTok Photo Mode).

1 Gancho  ·  2 Dor  ·  3 Como resolve  ·  4 Prova (estrelas, compras, avaliação real)  ·  5 Preço + CTA
Usa as fotos reais exportadas e a análise da IA. Saída: <pasta do produto>/carrossel/01.jpg … 05.jpg + legenda.txt
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H = 1080, 1350
FONTES = Path("/usr/share/fonts/truetype/noto")
COR = {"fundo": (247, 244, 238), "tinta": (24, 24, 28), "mudo": (95, 98, 108), "acc": (232, 86, 42),
       "faixa": (24, 24, 28), "branco": (255, 255, 255), "estrela": (245, 166, 35)}


def _fonte(peso: str, tam: int) -> ImageFont.FreeTypeFont:
    for nome in (f"NotoSans-{peso}.ttf", "NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf"):
        for base in (FONTES, Path("/usr/share/fonts/truetype/dejavu")):
            if (base / nome).exists():
                return ImageFont.truetype(str(base / nome), tam)
    return ImageFont.load_default(tam)


def _quebrar(d: ImageDraw.ImageDraw, texto: str, f, larg: int) -> list[str]:
    linhas, atual = [], ""
    for p in texto.split():
        t = f"{atual} {p}".strip()
        if d.textlength(t, font=f) <= larg:
            atual = t
        else:
            if atual:
                linhas.append(atual)
            atual = p
    return linhas + ([atual] if atual else [])


def _texto(d, xy, texto, peso, tam, larg, cor, entre=1.18, max_linhas=None, centro=False) -> int:
    """Escreve com quebra de linha; diminui a fonte até caber em `max_linhas`. Retorna o y final."""
    while True:
        f = _fonte(peso, tam)
        linhas = _quebrar(d, texto, f, larg)
        if not max_linhas or len(linhas) <= max_linhas or tam <= 28:
            break
        tam -= 4
    x, y = xy
    for ln in linhas[:max_linhas] if max_linhas else linhas:
        lx = x + (larg - d.textlength(ln, font=f)) / 2 if centro else x
        d.text((lx, y), ln, font=f, fill=cor)
        y += int(tam * entre)
    return y


def _foto(caminho: Path | None, caixa: tuple[int, int]) -> Image.Image:
    """Foto do produto inteira (sem cortar) num quadro branco."""
    quadro = Image.new("RGB", caixa, COR["branco"])
    if caminho and caminho.exists():
        im = ImageOps.exif_transpose(Image.open(caminho)).convert("RGB")
        im.thumbnail((caixa[0] - 40, caixa[1] - 40))
        quadro.paste(im, ((caixa[0] - im.width) // 2, (caixa[1] - im.height) // 2))
    return quadro


def _base(numero: int, marca: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGB", (W, H), COR["fundo"])
    d = ImageDraw.Draw(im)
    f = _fonte("Bold", 26)
    d.text((60, H - 60), marca, font=f, fill=COR["mudo"])
    t = f"{numero}/5"
    d.text((W - 60 - d.textlength(t, font=f), H - 60), t, font=f, fill=COR["mudo"])
    return im, d


def _cartao_foto(im, foto, topo, altura):
    q = _foto(foto, (W - 120, altura))
    mascara = Image.new("L", q.size, 0)
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, q.width, q.height], 36, fill=255)
    im.paste(q, (60, topo), mascara)


def _lista(d, itens, y, tam=40, max_itens=3):
    for it in itens[:max_itens]:
        d.ellipse([70, y + tam * 0.35, 70 + tam * 0.45, y + tam * 0.8], fill=COR["acc"])
        y = _texto(d, (70 + tam, y), it, "Bold", tam, W - 200 - tam, COR["tinta"], max_linhas=2) + 18
    return y


def _estrelas(d, x, y, nota: float, tam: int = 80):
    """5 estrelas desenhadas (cheias até a nota arredondada)."""
    import math
    for i in range(5):
        cx, cy = x + i * (tam + 12) + tam / 2, y + tam / 2
        pts = []
        for k in range(10):
            r = tam / 2 if k % 2 == 0 else tam / 5
            ang = -math.pi / 2 + k * math.pi / 5
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        cheia = i < round(nota)
        d.polygon(pts, fill=COR["estrela"] if cheia else None, outline=COR["estrela"], width=4)
    return x + 5 * (tam + 12)


def _milhar(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def nome_vitrine(titulo: str, max_palavras: int = 6) -> str:
    """'Electrolux, Pote Hermetico, 12 unidades, A23122901, cinza | BPA' -> 'Electrolux Pote Hermetico 12 unidades'."""
    import re
    base = re.split(r"[|:(]", titulo, maxsplit=1)[0]
    palavras = [w.strip(",.;-") for w in base.split()]
    palavras = [w for w in palavras if w and not (re.search(r"\d", w) and re.search(r"[A-Za-z]", w) and len(w) >= 5)]
    palavras = palavras[:max_palavras]
    while palavras and palavras[-1].lower() in {"de", "da", "do", "com", "e", "para", "em", "a", "o", "-"}:
        palavras.pop()        # nunca terminar em "com Tampa de"
    return " ".join(palavras)


def gerar(f: dict, fotos: list[Path], destino: Path, gancho: int = 0, cta: str = "Link na bio",
          marca: str = "") -> list[Path]:
    a = (f.get("analises") or {}).get("resultado") or {}
    det = f.get("detalhes") or {}
    sn = f.get("snapshot") or {}
    ganchos = a.get("ganchos") or [f["titulo"]]
    g = ganchos[gancho % len(ganchos)]
    foto = lambda i: fotos[i % len(fotos)] if fotos else None
    nome = nome_vitrine(f["titulo"])
    destino.mkdir(parents=True, exist_ok=True)
    saidas = []

    # 1 — gancho: faixa escura com a frase, foto grande embaixo
    im, d = _base(1, marca)
    d.rectangle([0, 0, W, 470], fill=COR["faixa"])
    _texto(d, (70, 90), g, "Black", 84, W - 140, COR["branco"], entre=1.12, max_linhas=4)
    _cartao_foto(im, foto(0), 530, 700)
    saidas.append(im)

    # 2 — dor
    im, d = _base(2, marca)
    d.text((70, 80), "O PROBLEMA", font=_fonte("Black", 34), fill=COR["acc"])
    y = _lista(d, a.get("dores") or ["Bagunça e tempo perdido todo dia"], 150, 46)
    _cartao_foto(im, foto(1), max(y + 30, 560), H - max(y + 30, 560) - 110)
    saidas.append(im)

    # 3 — como resolve
    im, d = _base(3, marca)
    d.text((70, 80), "COMO RESOLVE", font=_fonte("Black", 34), fill=COR["acc"])
    _cartao_foto(im, foto(2), 150, 640)
    _lista(d, a.get("beneficios") or det.get("topicos") or [], 830, 40)
    saidas.append(im)

    # 4 — prova
    im, d = _base(4, marca)
    d.text((70, 80), "QUEM COMPROU APROVA", font=_fonte("Black", 34), fill=COR["acc"])
    estrelas = sn.get("nota")
    y = 170
    if estrelas:
        fim = _estrelas(d, 70, y + 10, estrelas, 80)
        d.text((fim + 20, y - 8), f"{estrelas:.1f}".replace(".", ","), font=_fonte("Black", 90), fill=COR["tinta"])
        y += 130
    if sn.get("n_avaliacoes"):
        d.text((70, y), f"{_milhar(sn['n_avaliacoes'])} avaliações", font=_fonte("Bold", 48), fill=COR["tinta"])
        y += 80
    if det.get("selo"):
        y = _texto(d, (70, y), det["selo"], "Black", 52, W - 140, COR["acc"], max_linhas=2) + 30
    rev = next((r for r in det.get("reviews") or [] if (r.get("estrelas") or 0) >= 4 and len(r["texto"]) > 40), None)
    if rev:
        d.rounded_rectangle([60, y + 10, W - 60, y + 430], 30, fill=COR["branco"])
        _texto(d, (100, y + 50), f"“{rev['texto'][:220]}{'…' if len(rev['texto']) > 220 else ''}”",
               "Regular", 40, W - 200, COR["tinta"], max_linhas=7)
    saidas.append(im)

    # 5 — preço + CTA
    im, d = _base(5, marca)
    _cartao_foto(im, foto(0), 80, 620)
    _texto(d, (70, 740), nome, "Bold", 44, W - 140, COR["tinta"], max_linhas=2, centro=True)
    if sn.get("preco"):
        preco = f"R$ {sn['preco']:.2f}".replace(".", ",")
        fp = _fonte("Black", 120)
        d.text(((W - d.textlength(preco, font=fp)) / 2, 870), preco, font=fp, fill=COR["tinta"])
    d.rounded_rectangle([90, 1060, W - 90, 1200], 70, fill=COR["acc"])
    _texto(d, (110, 1092), cta, "Black", 58, W - 220, COR["branco"], max_linhas=1, centro=True)
    saidas.append(im)

    caminhos = []
    for i, im in enumerate(saidas, 1):
        p = destino / f"{i:02d}.jpg"
        im.save(p, quality=92)
        caminhos.append(p)
    return caminhos


def legenda(f: dict, gancho: int, cta_texto: str, hashtags: str) -> str:
    a = (f.get("analises") or {}).get("resultado") or {}
    ganchos = a.get("ganchos") or [f["titulo"]]
    return f"{ganchos[gancho % len(ganchos)]}\n\n{a.get('resumo', '')}\n\n{cta_texto}\n\n{hashtags}".strip()
