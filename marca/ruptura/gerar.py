"""Identidade visual do canal dark "Ruptura" (@ruptura).

Gera logo, avatar, banner e um quadro de identidade (cores, fontes, cenas e miniatura de exemplo).
Rodar: uv run python marca/ruptura/gerar.py  → arquivos em marca/ruptura/
Fontes (OFL, em fontes/): Bebas Neue (títulos), Inter (texto), JetBrains Mono (rótulos).
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "src"))

from autoclips.dark import cenas  # noqa: E402

FONTES = AQUI / "fontes"
TITULO = str(FONTES / "BebasNeue-Regular.ttf")
TEXTO = str(FONTES / "Inter.ttf")
MONO = str(FONTES / "JetBrainsMono.ttf")

# paleta: concreto escuro, papel, ferrugem (a marca, a rachadura) e âmbar (sinal de alerta, dados)
CORES = {
    "concreto": (17, 18, 20),
    "concreto2": (29, 30, 33),
    "papel": (236, 232, 225),
    "poeira": (125, 122, 118),
    "ferrugem": (217, 72, 43),
    "ambar": (242, 178, 58),
}
HEX = {k: "#%02X%02X%02X" % v for k, v in CORES.items()}


def estilo() -> cenas.Estilo:
    """Estilo das cenas do canal (o mesmo que vai no config.yaml)."""
    return cenas.Estilo(fundo=CORES["concreto"], fundo2=CORES["concreto2"], texto=CORES["papel"],
                        apagado=CORES["poeira"], destaque=CORES["ambar"], alerta=CORES["ferrugem"],
                        canal="@OCanalARuptura", fonte_titulo=[TITULO], fonte_texto=[TEXTO + "#SemiBold"],
                        fonte_mono=[MONO + "#Bold"])


def fonte(caminho: str, tam: int, peso: str = ""):
    f = ImageFont.truetype(caminho, tam)
    if peso:
        f.set_variation_by_name(peso)
    return f


def rachadura(largura: int, altura: int, semente: int = 7, desvio: float = 0.18) -> list[tuple[float, float]]:
    """Linha quebrada de cima a baixo (a assinatura visual do canal)."""
    rnd = random.Random(semente)
    pts, y, x = [], 0.0, largura * 0.52
    while y < altura:
        pts.append((x, y))
        y += rnd.uniform(altura * 0.06, altura * 0.14)
        x += rnd.uniform(-1, 1) * largura * desvio * 0.35
        x = min(max(x, largura * 0.35), largura * 0.68)
    pts.append((x, altura))
    return pts


def logo(altura: int = 400, cor_texto=None, fundo=None) -> Image.Image:
    """RUPTURA partido por uma rachadura: a metade da direita "cede" alguns pixels."""
    cor_texto = cor_texto or CORES["papel"]
    f = fonte(TITULO, altura)
    margem = altura // 6
    x0, y0, x1, y1 = f.getbbox("RUPTURA")
    w, h = x1 - x0 + 2 * margem, y1 - y0 + 2 * margem
    texto = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(texto).text((margem - x0, margem - y0), "RUPTURA", font=f, fill=(*cor_texto, 255))
    # rachadura só na altura das letras
    rnd = random.Random(11)
    # passa no vão entre RUPT e URA (sem cortar letra ao meio)
    vao = margem - x0 + (f.getlength("RUPT") + f.getlength("RUPTU") - f.getlength("U")) / 2
    pts, y, x = [], margem * 0.6, vao
    while y < h - margem * 0.6:
        pts.append((x, y))
        y += rnd.uniform(h * 0.10, h * 0.18)
        x = vao + rnd.uniform(-1, 1) * altura * 0.035
    pts.append((x, h - margem * 0.6))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon([(0, 0), (pts[0][0], 0), *pts, (pts[-1][0], h), (0, h)], fill=255)
    vazio = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    esq = Image.composite(texto, vazio, mask)
    dir_ = Image.composite(vazio, texto, mask)
    queda = int(altura * 0.06)
    saida = Image.new("RGBA", (w + queda // 3, h + queda), (*fundo, 255) if fundo else (0, 0, 0, 0))
    saida.alpha_composite(esq, (0, 0))
    saida.alpha_composite(dir_, (queda // 3, queda))
    ImageDraw.Draw(saida).line(pts, fill=CORES["ferrugem"], width=max(3, altura // 55), joint="curve")
    return saida


def avatar(lado: int = 800) -> Image.Image:
    img = Image.new("RGB", (lado, lado), CORES["concreto"])
    d = ImageDraw.Draw(img)
    f = fonte(TITULO, int(lado * 0.78))
    d.text((lado / 2, lado / 2 + lado * 0.04), "R", font=f, fill=CORES["papel"], anchor="mm")
    pts = rachadura(lado, lado, semente=3, desvio=0.25)
    d.line(pts, fill=CORES["ferrugem"], width=lado // 40, joint="curve")
    return img


def banner() -> Image.Image:
    """2560×1440; o que importa fica na área segura do centro (1546×423)."""
    img = Image.new("RGB", (2560, 1440), CORES["concreto"])
    d = ImageDraw.Draw(img)
    for x in range(0, 2560, 120):
        d.line([(x, 0), (x, 1440)], fill=CORES["concreto2"], width=1)
    lg = logo(300)
    img.paste(lg, ((2560 - lg.width) // 2, 720 - lg.height // 2 - 50), lg)
    sub = fonte(MONO, 34, "Bold")
    d.text((1280, 720 + 160), "POR QUE EMPRESAS E PROJETOS GIGANTES DÃO ERRADO  ·  TODA SEMANA", font=sub,
           fill=CORES["poeira"], anchor="mm")
    return img


def miniatura(texto: str, destaque: str, numero: str = "") -> Image.Image:
    """Modelo de miniatura: rachadura atravessando, até 4 palavras, número em ferrugem."""
    img = Image.new("RGB", (1280, 720), CORES["concreto"])
    d = ImageDraw.Draw(img)
    for i in range(6):  # "concreto" com textura leve
        y = random.Random(i).randint(0, 720)
        d.line([(0, y), (1280, y + 40)], fill=CORES["concreto2"], width=2)
    pts = rachadura(1280, 720, semente=5, desvio=0.3)
    pts = [(x + 230, y) for x, y in pts]
    d.line(pts, fill=CORES["ferrugem"], width=10, joint="curve")
    f = fonte(TITULO, 190)
    y = 90
    for linha in texto.upper().split("\n"):
        x = 70
        for w in linha.split():
            cor = CORES["ambar"] if w.strip(".,!?") == destaque.upper() else CORES["papel"]
            sombra = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(sombra).text((x + 6, y + 8), w, font=f, fill=(0, 0, 0, 210))
            img.paste(sombra.filter(ImageFilter.GaussianBlur(7)), (0, 0), sombra.filter(ImageFilter.GaussianBlur(7)))
            d.text((x, y), w, font=f, fill=cor)
            x += f.getlength(w + " ")
        y += 175
    if numero:
        fn = fonte(TITULO, 120)
        d.rounded_rectangle([1280 - 70 - fn.getlength(numero) - 40, 560, 1280 - 70, 680], 12, fill=CORES["ferrugem"])
        d.text((1280 - 90, 620), numero, font=fn, fill=CORES["papel"], anchor="rm")
    return img


def quadro_identidade() -> Image.Image:
    """Uma página com tudo: logo, paleta, fontes, cenas de exemplo e miniatura."""
    W = 2400
    img = Image.new("RGB", (W, 2960), CORES["concreto"])
    d = ImageDraw.Draw(img)
    lg = logo(170)
    img.paste(lg, (90, 70), lg)
    d.text((90, 330), "Identidade visual · @OCanalARuptura", font=fonte(MONO, 34, "Bold"), fill=CORES["poeira"])
    # paleta
    x = 90
    nomes = {"concreto": "fundo", "concreto2": "fundo 2", "papel": "texto", "poeira": "apagado",
             "ferrugem": "marca · queda", "ambar": "dados · marca-texto"}
    for k, v in CORES.items():
        d.rounded_rectangle([x, 410, x + 340, 560], 14, fill=v, outline=CORES["concreto2"], width=3)
        d.text((x, 575), f"{k}  {HEX[k]}", font=fonte(MONO, 26, "Bold"), fill=CORES["papel"])
        d.text((x, 610), nomes[k], font=fonte(TEXTO, 26, "Medium"), fill=CORES["poeira"])
        x += 375
    # fontes
    d.text((90, 690), "BEBAS NEUE — TÍTULOS E MINIATURAS", font=fonte(TITULO, 80), fill=CORES["papel"])
    d.text((90, 790), "Inter — texto na tela, legendas e listas", font=fonte(TEXTO, 44, "SemiBold"), fill=CORES["papel"])
    d.text((90, 860), "JETBRAINS MONO — RÓTULOS, DATAS, FONTES", font=fonte(MONO, 36, "Bold"), fill=CORES["ambar"])
    # cenas
    est = estilo()
    info = {"capitulo_n": 3, "capitulo": "Os sinais", "capitulos": 5, "progresso": 0.0}
    exemplos = [
        {"tipo": "abertura", "titulo": "Ela valia 4 bilhões e quebrou", "destaque": "quebrou",
         "legenda": "caso real · 2012"},
        {"tipo": "capitulo", "numero": 3, "titulo": "Os sinais que ninguém quis ver"},
        {"tipo": "numero", "valor": "−92%", "legenda": "valor de mercado em 18 meses", "tom": "queda"},
        {"tipo": "linha_tempo", "pontos": [{"rotulo": "1975", "valor": "Inventa a câmera digital"},
                                           {"rotulo": "1996", "valor": "Auge: US$ 16 bi"},
                                           {"rotulo": "2012", "valor": "Pede recuperação"}]},
    ]
    for i, c in enumerate(exemplos):
        q = cenas.quadro({**c, "_cap": 3, "_cap_titulo": "Os sinais"}, 5.0, 6.0, info, est, 5.0)
        q = q.convert("RGB").resize((1080, 608))
        img.paste(q, (90 + (i % 2) * 1140, 960 + (i // 2) * 650))
        d.rectangle([90 + (i % 2) * 1140, 960 + (i // 2) * 650, 90 + (i % 2) * 1140 + 1080, 960 + (i // 2) * 650 + 608],
                    outline=CORES["concreto2"], width=3)
    mini = miniatura("A KODAK\nVIU E\nIGNOROU", "IGNOROU", "1975").resize((1080, 608))
    img.paste(mini, (90, 2270 - 0))
    d.text((1230, 2290), "Miniatura", font=fonte(TITULO, 70), fill=CORES["papel"])
    regras = ["rachadura ferrugem atravessando", "até 4 palavras em Bebas Neue", "1 palavra em âmbar",
              "número em selo ferrugem", "sem logo de terceiros"]
    for k, r in enumerate(regras):
        d.text((1230, 2390 + k * 50), "· " + r, font=fonte(TEXTO, 34, "Medium"), fill=CORES["poeira"])
    return img


if __name__ == "__main__":
    logo(400).save(AQUI / "logo.png")
    logo(400, fundo=CORES["concreto"]).convert("RGB").save(AQUI / "logo-fundo.png")
    avatar().save(AQUI / "avatar.png")
    banner().save(AQUI / "banner.png")
    miniatura("A KODAK\nVIU E\nIGNOROU", "IGNOROU", "1975").save(AQUI / "miniatura-modelo.png")
    quadro_identidade().save(AQUI / "quadro-identidade.png")
    print("ok:", ", ".join(p.name for p in sorted(AQUI.glob("*.png"))))
