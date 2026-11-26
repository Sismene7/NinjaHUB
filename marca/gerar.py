"""Gera a identidade visual do Papo de Dono (avatar, banner e modelo de miniatura)."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
AMARELO, PRETO, BRANCO, CINZA = (255, 212, 0), (14, 14, 14), (255, 255, 255), (40, 40, 40)
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def fonte(tam):
    return ImageFont.truetype(BOLD, tam)


def balao(d, caixa, cor, raio, rabo="esq"):
    """Balão de fala (o 'papo'): retângulo arredondado com uma ponta embaixo."""
    x0, y0, x1, y1 = caixa
    d.rounded_rectangle(caixa, radius=raio, fill=cor)
    h = y1 - y0
    if rabo == "esq":
        bx = x0 + (x1 - x0) * 0.22
        d.polygon([(bx, y1 - 2), (bx + h * 0.32, y1 - 2), (bx - h * 0.02, y1 + h * 0.28)], fill=cor)


def texto_centro(d, xy, txt, f, cor, **kw):
    x, y = xy
    l, t, r, b = d.textbbox((0, 0), txt, font=f, **kw)
    d.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), txt, font=f, fill=cor, **kw)


# ---------------------------------------------------------------- avatar 800×800
S = 800
av = Image.new("RGB", (S, S), PRETO)
d = ImageDraw.Draw(av)
# o YouTube recorta em círculo: o balão fica centralizado dentro dele (com a ponta)
balao(d, (170, 210, 630, 540), AMARELO, 90)
texto_centro(d, (400, 375), "PD", fonte(230), PRETO)
av.save(OUT / "avatar.png")

# ---------------------------------------------------------------- marca d'água 300×300 (fundo transparente)
# o YouTube mostra no canto do vídeo bem pequena: só o balão, com contorno escuro para aparecer em fundo claro
MS = 300
md = Image.new("RGBA", (MS, MS), (0, 0, 0, 0))
d = ImageDraw.Draw(md)
balao(d, (14, 34, 286, 230), PRETO + (255,), 58)  # contorno (balão preto um pouco maior)
balao(d, (26, 46, 274, 218), AMARELO + (255,), 48)
texto_centro(d, (150, 132), "PD", fonte(120), PRETO + (255,))
md.save(OUT / "marca-dagua.png")

# ---------------------------------------------------------------- banner 2560×1440 (área segura 1546×423 no centro)
W, H = 2560, 1440
bn = Image.new("RGB", (W, H), PRETO)
d = ImageDraw.Draw(bn)
for i in range(-H, W, 120):  # faixas diagonais discretas no fundo todo
    d.line([(i, H), (i + H, 0)], fill=(22, 22, 22), width=36)
# tudo dentro da área que aparece em todos os aparelhos (1546×423 no centro), com margem
SW, SH = 1546, 423
sx0, sy0 = (W - SW) // 2, (H - SH) // 2
M = 40
lado = 250                                 # balão do logo
x_txt = sx0 + M + lado + 50
larg = sx0 + SW - M - x_txt                # largura que sobra para o texto
def caber(txt, tam):                       # maior fonte (até `tam`) que cabe em `larg`
    while d.textlength(txt, font=fonte(tam)) > larg:
        tam -= 2
    return fonte(tam)
f1 = caber("PAPO DE DONO", 140)
f2 = caber("Os melhores cortes de podcasts de negócios", 50)
f3 = caber("empreendedorismo • dinheiro • carreira", 38)
alt = [d.textbbox((0, 0), t, font=f)[3] for t, f in
       (("PAPO DE DONO", f1), ("Os melhores", f2), ("empreendedorismo", f3))]
bloco = alt[0] + 26 + alt[1] + 18 + alt[2]
y = sy0 + (SH - bloco) // 2
by = sy0 + (SH - lado) // 2 - 15
balao(d, (sx0 + M, by, sx0 + M + lado, by + lado * 0.8), AMARELO, 46)
texto_centro(d, (sx0 + M + lado / 2, by + lado * 0.4), "PD", fonte(118), PRETO)
d.text((x_txt, y), "PAPO DE DONO", font=f1, fill=AMARELO)
y += alt[0] + 26
d.text((x_txt + 4, y), "Os melhores cortes de podcasts de negócios", font=f2, fill=BRANCO)
y += alt[1] + 18
d.text((x_txt + 4, y), "empreendedorismo • dinheiro • carreira", font=f3, fill=(170, 170, 170))
bn.save(OUT / "banner.png")

# ---------------------------------------------------------------- modelo de miniatura 1280×720
TW, TH = 1280, 720
mn = Image.new("RGB", (TW, TH), CINZA)
d = ImageDraw.Draw(mn)
d.rectangle((0, 0, TW, TH), fill=(55, 55, 60))
texto_centro(d, (TW * 0.68, TH * 0.45), "FOTO DO CONVIDADO", fonte(40), (120, 120, 125))
d.rectangle((0, 0, 560, TH), fill=PRETO)
d.text((40, 150), "TÍTULO EM", font=fonte(78), fill=BRANCO)
d.text((40, 245), "ATÉ 4", font=fonte(78), fill=BRANCO)
l, t, r, b = d.textbbox((50, 352), "PALAVRAS", font=fonte(78))
d.rectangle((l - 14, t - 14, r + 14, b + 14), fill=AMARELO)
d.text((50, 352), "PALAVRAS", font=fonte(78), fill=PRETO)
balao(d, (40, 590, 150, 670), AMARELO, 22)
texto_centro(d, (95, 630), "PD", fonte(44), PRETO)
d.text((170, 605), "Papo de Dono", font=fonte(36), fill=BRANCO)
mn.save(OUT / "miniatura-modelo.png")
print("ok", *sorted(p.name for p in OUT.iterdir()))
