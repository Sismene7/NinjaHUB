"""Cenas animadas desenhadas com Pillow, todas na mesma identidade visual.

Cada modelo de cena recebe os dados que a IA escreveu e o tempo, e desenha um quadro. `eventos` diz em
que instantes entram efeitos sonoros. A moldura (capítulo, progresso, selo) é igual em todas as cenas:
é ela que faz o canal ser reconhecido com o som desligado.
"""
import math
import random
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

L, A = 1920, 1080
FPS = 30


# ---------------------------------------------------------------- identidade
@dataclass
class Estilo:
    fundo: tuple = (17, 17, 19)
    fundo2: tuple = (28, 26, 30)
    texto: tuple = (238, 236, 232)
    apagado: tuple = (120, 118, 124)
    destaque: tuple = (245, 183, 0)      # amarelo
    alerta: tuple = (232, 84, 64)        # coral, para quedas e perigos
    canal: str = "@canaldark"
    fonte_titulo: list = field(default_factory=lambda: [
        "/usr/share/fonts/truetype/inter-zorin-os/Inter-ExtraBold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"])
    fonte_texto: list = field(default_factory=lambda: [
        "/usr/share/fonts/truetype/inter-zorin-os/Inter-SemiBold.ttf",
        "/usr/share/fonts/truetype/inter-zorin-os/Inter-Medium.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
    fonte_mono: list = field(default_factory=lambda: [
        "/usr/share/fonts/truetype/jetbrains-mono-zorin-os/JetBrainsMono-Bold.ttf",
        "/usr/share/fonts/truetype/jetbrains-mono-zorin-os/JetBrainsMono-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"])


def _primeira(lista: list) -> str:
    """Primeira fonte que existe. "arquivo.ttf#Bold" escolhe o peso de uma fonte variável."""
    for c in lista:
        if Path(str(c).split("#")[0]).exists():
            return str(c)
    raise FileNotFoundError(f"nenhuma fonte encontrada: {lista}")


@lru_cache(maxsize=256)
def _fonte(caminho: str, tamanho: int) -> ImageFont.FreeTypeFont:
    arquivo, _, peso = caminho.partition("#")
    f = ImageFont.truetype(arquivo, tamanho)
    if peso:
        f.set_variation_by_name(peso)
    return f


def F(est: Estilo, tipo: str, tam: int) -> ImageFont.FreeTypeFont:
    return _fonte(_primeira(getattr(est, f"fonte_{tipo}")), int(tam))


# ---------------------------------------------------------------- movimento
def lim(x: float) -> float:
    return max(0.0, min(1.0, x))


def suave(x: float) -> float:  # ease-out cúbico
    x = lim(x)
    return 1 - (1 - x) ** 3


def mola(x: float) -> float:  # passa um pouco do ponto e volta
    x = lim(x)
    return 1 - math.exp(-6 * x) * math.cos(9 * x)


def entrada(t: float, ini: float, dur: float = 0.45) -> float:
    return suave((t - ini) / dur)


def misturar(c1: tuple, c2: tuple, k: float) -> tuple:
    return tuple(int(a + (b - a) * k) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- texto
def quebrar(texto: str, fonte, largura: int) -> list[str]:
    linhas, atual = [], ""
    for p in texto.split():
        teste = f"{atual} {p}".strip()
        if fonte.getlength(teste) <= largura or not atual:
            atual = teste
        else:
            linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    return linhas


def caber(est: Estilo, tipo: str, texto: str, largura: int, tam_max: int, max_linhas: int, tam_min: int = 30):
    tam = tam_max
    while tam > tam_min:
        f = F(est, tipo, tam)
        linhas = quebrar(texto, f, largura)
        if len(linhas) <= max_linhas:
            return f, linhas
        tam -= 4
    f = F(est, tipo, tam_min)
    return f, quebrar(texto, f, largura)


def texto_alfa(img: Image.Image, xy, texto: str, fonte, cor: tuple, alfa: float, anchor="la"):
    """Texto com transparência (Pillow só faz alfa por camada)."""
    if alfa <= 0:
        return
    if alfa >= 1:
        ImageDraw.Draw(img).text(xy, texto, font=fonte, fill=cor, anchor=anchor)
        return
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(camada).text(xy, texto, font=fonte, fill=(*cor, int(255 * alfa)), anchor=anchor)
    img.alpha_composite(camada)


# ---------------------------------------------------------------- fundo e moldura
@lru_cache(maxsize=4)
def _fundo_base(cor1: tuple, cor2: tuple) -> Image.Image:
    """Degradê radial suave: centro um pouco mais claro."""
    pequeno = Image.new("RGB", (192, 108))
    px = pequeno.load()
    for y in range(108):
        for x in range(192):
            d = math.hypot((x - 96) / 96, (y - 54) / 54) / 1.4
            px[x, y] = misturar(cor2, cor1, lim(d))
    return pequeno.resize((L, A), Image.BICUBIC).convert("RGBA")


def fundo(est: Estilo, t_global: float) -> Image.Image:
    img = _fundo_base(est.fundo, est.fundo2).copy()
    d = ImageDraw.Draw(img)
    # grade fina que anda devagar: a tela nunca fica 100% parada
    passo = 120
    off = (t_global * 6) % passo
    cor = misturar(est.fundo, est.texto, 0.035)
    for x in range(-passo, L + passo, passo):
        d.line([(x + off, 0), (x + off, A)], fill=cor, width=1)
    for y in range(-passo, A + passo, passo):
        d.line([(0, y + off * 0.5), (L, y + off * 0.5)], fill=cor, width=1)
    return img


def moldura(img: Image.Image, est: Estilo, info: dict):
    """Capítulo no canto, barra de progresso do vídeo e o selo do canal."""
    d = ImageDraw.Draw(img)
    mono = F(est, "mono", 22)
    cap = info.get("capitulo_n", 0)
    rotulo = f"{cap:02d}  {info.get('capitulo', '').upper()}" if cap else info.get("capitulo", "").upper()
    d.text((64, 52), rotulo, font=mono, fill=est.apagado)
    # segmentos: um por capítulo, o atual em destaque
    n = max(1, info.get("capitulos", 1))
    larg = 26
    x0 = L - 64 - n * (larg + 6)
    for i in range(n):
        cor = est.destaque if i + 1 == cap else (est.apagado if i + 1 < cap else misturar(est.fundo, est.texto, 0.15))
        d.rectangle([x0 + i * (larg + 6), 60, x0 + i * (larg + 6) + larg, 66], fill=cor)
    # progresso total, fininho embaixo
    p = lim(info.get("progresso", 0))
    d.rectangle([0, A - 4, L, A], fill=misturar(est.fundo, est.texto, 0.08))
    d.rectangle([0, A - 4, int(L * p), A], fill=est.destaque)
    d.text((64, A - 58), est.canal, font=F(est, "mono", 20), fill=est.apagado)


# ---------------------------------------------------------------- modelos de cena
def _indices_destaque(palavras: list[str], destaque: str) -> set[int]:
    """Posições das palavras marcadas: a sequência do destaque inteira (\"o resto\" não marca todo \"o\")."""
    limpa = [re.sub(r"\W", "", w.lower()) for w in palavras]
    alvo = [re.sub(r"\W", "", w.lower()) for w in (destaque or "").split()]
    alvo = [a for a in alvo if a]
    if not alvo:
        return set()
    for i in range(len(limpa) - len(alvo) + 1):
        if limpa[i:i + len(alvo)] == alvo:
            return set(range(i, i + len(alvo)))
    return {i for i, w in enumerate(limpa) if w in alvo and len(w) > 2}  # sem a sequência: palavras soltas


def _destacar(img, est, linhas, fonte, x, y, alt, palavra_destaque: str, t, ini, por_palavra: float, alinhar="l"):
    """Escreve as linhas palavra por palavra; a palavra em destaque sai na cor do canal com marca-texto."""
    marcadas = _indices_destaque([w for ln in linhas for w in ln.split()], palavra_destaque)
    k = 0
    for i, linha in enumerate(linhas):
        palavras = linha.split()
        larg_linha = fonte.getlength(linha)
        cx = x - larg_linha / 2 if alinhar == "c" else x
        for w in palavras:
            a = entrada(t, ini + k * por_palavra, 0.3)
            dy = (1 - a) * 18
            larg = fonte.getlength(w + " ")
            if k in marcadas:
                m = entrada(t, ini + k * por_palavra + 0.25, 0.4)
                if m > 0:
                    ImageDraw.Draw(img).rectangle(
                        [cx - 6, y + i * alt + alt * 0.18, cx - 6 + (fonte.getlength(w) + 12) * m, y + i * alt + alt * 0.92],
                        fill=est.destaque)
                cor = misturar(est.destaque, est.fundo, m)
            else:
                cor = est.texto
            texto_alfa(img, (cx, y + i * alt + dy), w, fonte, cor, a)
            cx += larg
            k += 1


def abertura(img, est, d, t, dur):
    """Título grande que entra palavra por palavra, com um rótulo acima."""
    f, linhas = caber(est, "titulo", d.get("titulo", "").upper(), 1500, 150, 3)
    alt = int(f.size * 1.05)
    y0 = A / 2 - alt * len(linhas) / 2 + 30
    if _foto_fundo(img, est, d, t, dur, escurecer=0.45, degrade=0.9):
        _credito(img, est, d, t)
    rot = d.get("legenda") or "uma história real"
    texto_alfa(img, (L / 2, y0 - 70), rot.upper(), F(est, "mono", 30), est.destaque, entrada(t, 0.1), "ma")
    _destacar(img, est, linhas, f, L / 2, y0, alt, d.get("destaque", ""), t, 0.3, 0.12, "c")


def capitulo(img, est, d, t, dur):
    """Cartela de capítulo: número, linha que se desenha e o título."""
    dr = ImageDraw.Draw(img)
    n = d.get("numero", 1)
    texto_alfa(img, (160, 380), f"CAPÍTULO {n:02d}", F(est, "mono", 40), est.destaque, entrada(t, 0.05))
    larg = 1600 * suave((t - 0.15) / 0.8)
    dr.rectangle([160, 445, 160 + larg, 449], fill=est.destaque)
    f, linhas = caber(est, "titulo", d.get("titulo", "").upper(), 1600, 130, 2)
    for i, ln in enumerate(linhas):
        a = entrada(t, 0.35 + i * 0.12, 0.5)
        texto_alfa(img, (160 + (1 - a) * 60, 480 + i * f.size * 1.05), ln, f, est.texto, a)


def numero(img, est, d, t, dur):
    """Número enorme (conta subindo quando é número) com legenda."""
    valor = str(d.get("valor", ""))
    m = re.search(r"\d+(?:[.,]\d+)?", valor)
    a = entrada(t, 0.1, 0.6)
    if m:
        alvo = float(m.group().replace(".", "").replace(",", ".")) if "," in m.group() else float(m.group().replace(".", ""))
        k = suave((t - 0.1) / 1.2)
        atual = alvo * k
        casas = len(m.group().split(",")[1]) if "," in m.group() else 0
        txt_num = f"{atual:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
        valor = valor[: m.start()] + txt_num + valor[m.end():]
    f, _ = caber(est, "titulo", valor, 1600, 260, 1, 80)
    cor = est.alerta if d.get("tom") == "queda" else est.destaque
    texto_alfa(img, (L / 2, A / 2 - 40 + (1 - a) * 40), valor, f, cor, a, "ms")
    fl, linhas = caber(est, "texto", d.get("legenda", ""), 1300, 56, 2)
    for i, ln in enumerate(linhas):
        texto_alfa(img, (L / 2, A / 2 + 40 + i * fl.size * 1.2), ln, fl, est.texto, entrada(t, 0.6 + i * 0.1), "ma")


def frase(img, est, d, t, dur):
    """Frase de impacto escrita palavra por palavra, com uma palavra marcada."""
    f, linhas = caber(est, "titulo", (d.get("titulo") or d.get("fala", "")).upper(), 1500, 150, 3)
    alt = int(f.size * 1.15)
    y0 = A / 2 - alt * len(linhas) / 2
    n = sum(len(x.split()) for x in linhas) or 1
    _destacar(img, est, linhas, f, 210, y0, alt, d.get("destaque", ""), t, 0.15, min(0.18, dur * 0.5 / n))


def lista(img, est, d, t, dur):
    itens = d.get("itens") or []
    titulo = d.get("titulo", "")
    if titulo:
        texto_alfa(img, (160, 200), titulo.upper(), F(est, "titulo", 64), est.texto, entrada(t, 0.05))
    passo = _passo_itens(len(itens), dur)
    fonte = F(est, "texto", 56 if len(itens) <= 4 else 44)
    alt = 130 if len(itens) <= 4 else 100
    for i, it in enumerate(itens):
        a = entrada(t, 0.3 + i * passo, 0.4)
        y = 330 + i * alt
        x = 160 + (1 - a) * 80
        ImageDraw.Draw(img).rectangle([x, y + 8, x + 56, y + 64], fill=est.destaque if a > 0 else est.fundo)
        texto_alfa(img, (x + 28, y + 36), str(i + 1), F(est, "mono", 34), est.fundo, a, "mm")
        texto_alfa(img, (x + 90, y + 4), it, fonte, est.texto, a)


def _passo_itens(n: int, dur: float) -> float:
    return min(1.6, max(0.35, (dur * 0.75) / max(1, n)))


def linha_tempo(img, est, d, t, dur):
    pontos = d.get("pontos") or []
    n = max(1, len(pontos))
    y = 560
    dr = ImageDraw.Draw(img)
    larg = 1600 * suave(t / 1.0)
    dr.rectangle([160, y - 2, 160 + larg, y + 2], fill=est.apagado)
    passo = _passo_itens(n, dur)
    for i, p in enumerate(pontos):
        larg_util = 1600 if n > 2 else 1100
        x = L / 2 - larg_util / 2 + larg_util * (i + 0.5) / n
        a = entrada(t, 0.4 + i * passo, 0.4)
        if a <= 0:
            continue
        r = 14 * mola((t - 0.4 - i * passo) / 0.5)
        dr.ellipse([x - r, y - r, x + r, y + r], fill=est.destaque)
        cima = i % 2 == 0
        texto_alfa(img, (x, y - 60 if cima else y + 40), p.get("rotulo", ""), F(est, "mono", 40 if n > 2 else 56), est.destaque, a,
                   "ms" if cima else "ma")
        fl, linhas = caber(est, "texto", p.get("valor", ""), min(560, int(1500 / n) + 80), 38 if n > 2 else 50, 3, 24)
        for j, ln in enumerate(linhas):
            yy = (y - 120 - (len(linhas) - 1 - j) * fl.size * 1.2) if cima else (y + 100 + j * fl.size * 1.2)
            texto_alfa(img, (x, yy), ln, fl, est.texto, a, "ms" if cima else "ma")


_ESCALA = {"tri": 1e12, "bi": 1e9, "mi": 1e6, "mil": 1e3, "k": 1e3}


def _valor_num(txt) -> float:
    """'1,1 bi' → 1.1e9; '820 mi' → 8.2e8; '45%' → 45."""
    txt = str(txt).lower()
    m = re.search(r"-?\d+(?:\.\d{3})*(?:,\d+)?|-?\d+(?:\.\d+)?", txt)
    if not m:
        return 0.0
    s = m.group()
    s = s.replace(".", "").replace(",", ".") if "," in s or re.search(r"\.\d{3}\b", s) else s
    resto = txt[m.end():].strip()
    mult = next((v for k, v in _ESCALA.items() if resto.startswith(k)), 1.0)
    return float(s) * mult


def grafico(img, est, d, t, dur):
    """Barras que crescem. pontos = [{rotulo, valor}] com valor numérico em texto."""
    pontos = d.get("pontos") or []
    if d.get("titulo"):
        texto_alfa(img, (160, 170), d["titulo"].upper(), F(est, "titulo", 60), est.texto, entrada(t, 0.05))
    nums = [_valor_num(p.get("valor", "")) for p in pontos]
    topo = max([abs(x) for x in nums] + [1e-9])
    n = max(1, len(pontos))
    base, altura = 900, 560
    larg_barra = min(220, 1400 / n - 40)
    dr = ImageDraw.Draw(img)
    dr.rectangle([160, base, 1760, base + 3], fill=est.apagado)
    passo = _passo_itens(n, dur)
    queda = d.get("tom") == "queda"
    for i, (p, v) in enumerate(zip(pontos, nums)):
        k = suave((t - 0.3 - i * passo) / 0.8)
        cx = 160 + 1600 * (i + 0.5) / n
        h = altura * abs(v) / topo * k
        ultimo = i == n - 1
        cor = (est.alerta if queda else est.destaque) if ultimo else misturar(est.apagado, est.fundo, 0.2)
        dr.rectangle([cx - larg_barra / 2, base - h, cx + larg_barra / 2, base], fill=cor)
        texto_alfa(img, (cx, base - h - 18), str(p.get("valor", "")), F(est, "titulo", 48), est.texto, k, "ms")
        fr, lr = caber(est, "mono", str(p.get("rotulo", "")), int(1600 / n) - 30, 30, 2, 18)
        for j, ln in enumerate(lr):
            texto_alfa(img, (cx, base + 24 + j * fr.size * 1.25), ln, fr, est.apagado, k, "ma")


def comparacao(img, est, d, t, dur):
    """Dois lados: A × B."""
    pontos = (d.get("pontos") or [])[:2]
    while len(pontos) < 2:
        pontos.append({"rotulo": "", "valor": ""})
    if d.get("titulo"):
        texto_alfa(img, (L / 2, 190), d["titulo"].upper(), F(est, "titulo", 60), est.texto, entrada(t, 0.05), "ma")
    for i, p in enumerate(pontos):
        a = entrada(t, 0.3 + i * min(1.2, dur * 0.35), 0.5)
        cx = L / 2 + (-470 if i == 0 else 470)
        cor = est.destaque if i == 1 else est.texto
        texto_alfa(img, (cx, 430), str(p.get("rotulo", "")).upper(), F(est, "mono", 38), est.apagado, a, "ma")
        f, linhas = caber(est, "titulo", str(p.get("valor", "")), 680, 110, 3, 40)
        for j, ln in enumerate(linhas):
            texto_alfa(img, (cx, 520 + j * f.size * 1.1 + (1 - a) * 30), ln, f, cor, a, "ma")
    texto_alfa(img, (L / 2, 560), "×", F(est, "titulo", 120), est.apagado, entrada(t, 0.5), "mm")


def citacao(img, est, d, t, dur):
    texto_alfa(img, (160, 170), "“", F(est, "titulo", 300), est.destaque, entrada(t, 0.05))
    f, linhas = caber(est, "texto", d.get("titulo") or d.get("fala", ""), 1500, 70, 5)
    alt = int(f.size * 1.3)
    n = sum(len(x.split()) for x in linhas) or 1
    _destacar(img, est, linhas, f, 210, 420, alt, d.get("destaque", ""), t, 0.3, min(0.12, dur * 0.5 / n))
    if d.get("legenda"):
        texto_alfa(img, (210, 420 + alt * len(linhas) + 40), "— " + d["legenda"], F(est, "mono", 34), est.apagado,
                   entrada(t, 0.3 + n * 0.12))


# ---------------------------------------------------------------- fotos
@lru_cache(maxsize=4)
def _degrade(altura_frac: float, forca: int) -> Image.Image:
    """Escurecimento de baixo para cima (texto legível sobre a foto)."""
    g = Image.new("L", (1, A), 0)
    for y in range(A):
        k = lim((y - A * (1 - altura_frac)) / (A * altura_frac))
        g.putpixel((0, y), int(forca * k ** 1.4))
    return g.resize((L, A))


FORMATO_TELA = (1.55, 2.1)   # fotos nesta faixa ocupam a tela toda; as outras aparecem inteiras


@lru_cache(maxsize=12)
def _fundo_desfocado(caminho: str, cor_fundo: tuple) -> Image.Image:
    """A própria foto cobrindo a tela, bem desfocada e escura: o fundo das fotos que não são 16:9."""
    from . import imagens
    foto = imagens.carregar(caminho)
    peq = foto.copy()
    peq.thumbnail((480, 480))
    capa = ImageOps.fit(peq, (480, 270), Image.BILINEAR).filter(ImageFilter.GaussianBlur(14))
    capa = Image.blend(capa, Image.new("RGB", capa.size, cor_fundo), 0.55)
    return capa.resize((L, A), Image.BICUBIC).convert("RGBA")


def _enquadrar(foto: Image.Image, p: float, semente: int, posicao: str) -> tuple[Image.Image, tuple[int, int], bool]:
    """Devolve (imagem do tamanho certo, posição, cobre_a_tela). A foto nunca perde o assunto:
    larga → cobre a tela com zoom leve; em pé, quadrada ou panorâmica → inteira, com zoom bem leve."""
    fw, fh = foto.size
    formato = fw / fh
    entra = semente % 2 == 0
    if FORMATO_TELA[0] <= formato <= FORMATO_TELA[1]:
        z = 1.0 + 0.045 * (p if entra else 1 - p)
        escala = max(L / fw, A / fh) * z
        w, h = fw * escala, fh * escala
        lado = 1 if semente % 3 else -1
        x = (L - w) / 2 + lado * (w - L) / 2 * (p - 0.5)
        y = (A - h) / 2
        return foto.resize((int(w) + 1, int(h) + 1), Image.BILINEAR), (int(x), int(y)), True
    z = 1.0 + 0.03 * (p if entra else 1 - p)
    if formato > FORMATO_TELA[1]:                       # panorâmica: largura quase toda
        escala = 0.92 * L / fw * z
    else:                                               # em pé, quadrada, 4:3: altura quase toda
        escala = min(0.84 * A / fh, (0.50 if formato < 1 else 0.56) * L / fw) * z  # sobra a esquerda para o texto
    w, h = int(fw * escala), int(fh * escala)
    if posicao == "direita" and formato <= FORMATO_TELA[1]:
        x = L - w - 110
    else:
        x = (L - w) // 2
    y = int((A - h) / 2 - A * 0.03)
    return foto.resize((w, h), Image.BILINEAR), (x, y), False


def _foto_fundo(img: Image.Image, est: "Estilo", d: dict, t: float, dur: float, escurecer: float = 0.0,
                degrade: float = 0.55, posicao: str = "centro"):
    """Desenha a foto da cena com movimento lento. Devolve onde a foto ficou ({x, largura, cobre}) ou None."""
    from . import imagens
    im = (d.get("imagem") or {}).get("arquivo")
    foto = imagens.carregar(im) if im else None
    if foto is None:
        return None
    semente = sum(map(ord, im))
    p = suave(t / max(dur, 0.1)) * 0.85 + (t / max(dur, 0.1)) * 0.15
    pedaco, (x, y), cobre = _enquadrar(foto, p, semente, posicao)
    if cobre:
        quadro_foto = Image.new("RGBA", (L, A), (*est.fundo, 255))
        quadro_foto.paste(pedaco.convert("RGBA"), (x, y))
    else:
        quadro_foto = _fundo_desfocado(im, est.fundo).copy()
        sombra_f = Image.new("RGBA", (L, A), (0, 0, 0, 0))
        ImageDraw.Draw(sombra_f).rectangle([x + 10, y + 18, x + pedaco.width + 10, y + pedaco.height + 18],
                                           fill=(0, 0, 0, 150))
        quadro_foto.alpha_composite(sombra_f.filter(ImageFilter.GaussianBlur(22)))
        quadro_foto.paste(pedaco.convert("RGBA"), (x, y))
    if escurecer:
        quadro_foto = Image.blend(quadro_foto, Image.new("RGBA", (L, A), (*est.fundo, 255)), escurecer)
    sombra = Image.new("RGBA", (L, A), (*est.fundo, 255))
    sombra.putalpha(_degrade(degrade, 245 if cobre else 200))
    quadro_foto.alpha_composite(sombra)
    topo = Image.new("RGBA", (L, A), (*est.fundo, 255))     # o rótulo do capítulo lê em céu claro
    topo.putalpha(_degrade(0.16, 170).transpose(Image.FLIP_TOP_BOTTOM))
    quadro_foto.alpha_composite(topo)
    a = entrada(t, 0, 0.35)                       # entra com fade a partir do fundo
    if a < 1:
        quadro_foto = Image.blend(img, quadro_foto, a)
    img.paste(quadro_foto)
    return {"x": x, "largura": pedaco.width, "cobre": cobre}


def _credito(img, est, d, t):
    im = d.get("imagem") or {}
    if im.get("origem") in ("commons", "pexels") and im.get("autor"):
        txt = f"FOTO: {im['autor'][:40]} · {im.get('licenca', '')}".upper()
        texto_alfa(img, (L - 64, A - 58), txt, F(est, "mono", 17), est.apagado, entrada(t, 0.5), "ra")


def foto(img, est, d, t, dur):
    """Foto real com movimento; título e legenda embaixo à esquerda. Se a foto não cobre a tela, o texto
    fica na faixa livre ao lado dela (nunca por cima do assunto)."""
    lugar = _foto_fundo(img, est, d, t, dur, degrade=0.62, posicao="direita")
    if not lugar:
        return frase(img, est, d, t, dur)
    larg = 1500
    if not lugar["cobre"] and lugar["x"] > 500:
        larg = lugar["x"] - 110 - 70
    base = A - 130                                   # tudo sobe a partir daqui
    if d.get("legenda"):
        fl, linhas = caber(est, "texto", d["legenda"], min(1300, larg), 44, 3, 30)
        passo = int(fl.size * 1.3)
        for i, ln in enumerate(reversed(linhas)):
            texto_alfa(img, (110, base - i * passo), ln, fl, est.texto, entrada(t, 0.55 + i * 0.08), "ls")
        base -= passo * len(linhas) + 26
    titulo = (d.get("titulo") or "").upper()
    if titulo:
        ImageDraw.Draw(img).rectangle([110, base - 6, 110 + 160 * suave((t - 0.4) / 0.6), base], fill=est.destaque)
        base -= 22
        f, linhas = caber(est, "titulo", titulo, larg, 130, 3, 56)
        for i, ln in enumerate(reversed(linhas)):
            a = entrada(t, 0.25 + i * 0.1, 0.5)
            texto_alfa(img, (110 - (1 - a) * 40, base - i * f.size * 0.95), ln, f, est.texto, a, "ls")
    _credito(img, est, d, t)


def manchete(img, est, d, t, dur):
    """Uma notícia da época montada na identidade do canal (não é cópia de jornal): papel inclinado,
    rótulo com a fonte e a data, e marca-texto na frase que importa."""
    _foto_fundo(img, est, d, t, dur, escurecer=0.6, degrade=0.2)
    cw = 1300
    f, linhas = caber(est, "titulo", (d.get("titulo") or d.get("fala", "")).upper(), cw - 96, 92, 3, 50)
    alt = int(f.size * 1.02)
    ch = 110 + alt * len(linhas) + 30 + 4 * 30 + 20
    cartao = Image.new("RGBA", (cw, ch), (*est.texto, 255))
    dc = ImageDraw.Draw(cartao)
    dc.rectangle([0, 0, cw, 70], fill=(*misturar(est.texto, est.fundo, 0.12), 255))
    rot = ("RELATO DA ÉPOCA · " + (d.get("legenda") or "")).upper().strip(" ·")
    dc.text((48, 36), rot, font=F(est, "mono", 26), fill=est.fundo, anchor="lm")
    todas = [w for ln in linhas for w in ln.split()]
    marcadas = _indices_destaque(todas, d.get("destaque") or "")
    k = 0
    m = suave((t - 0.7) / 0.6)
    y = 110
    for ln in linhas:
        x = 48
        for w in ln.split():
            lw = f.getlength(w)
            k += 1
            if k - 1 in marcadas and m > 0:
                dc.rectangle([x - 6, y + alt * 0.12, x - 6 + (lw + 12) * m, y + alt * 0.95], fill=(*est.destaque, 255))
            dc.text((x, y), w, font=f, fill=est.fundo)
            x += f.getlength(w + " ")
        y += alt
    for k in range(4):  # linhas de "texto corrido" para parecer página
        yy = y + 30 + k * 30
        if yy < ch - 30:
            dc.rectangle([48, yy, 48 + (cw - 96) * (0.95 - 0.12 * (k % 3)), yy + 10],
                         fill=(*misturar(est.texto, est.fundo, 0.22), 255))
    a = entrada(t, 0.1, 0.5)
    z = 0.94 + 0.04 * suave(t / max(dur, 0.1)) + 0.02 * a
    cartao = cartao.resize((int(cw * z), int(ch * z)), Image.BILINEAR).rotate(-2.2, expand=True,
                                                                              resample=Image.BICUBIC)
    sombra = Image.new("RGBA", cartao.size, (0, 0, 0, 0))
    sombra.putalpha(cartao.getchannel("A").point(lambda v: int(v * 0.55)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(18))
    px, py = int(L / 2 - cartao.width / 2), int(A / 2 - cartao.height / 2 + (1 - a) * 60)
    camada = Image.new("RGBA", (L, A), (0, 0, 0, 0))
    camada.alpha_composite(sombra, (px + 14, py + 22))
    camada.alpha_composite(cartao, (px, py))
    if a < 1:
        camada.putalpha(camada.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(camada)
    _credito(img, est, d, t)


MODELOS = {
    "abertura": abertura, "capitulo": capitulo, "numero": numero, "frase": frase, "lista": lista,
    "linha_tempo": linha_tempo, "grafico": grafico, "comparacao": comparacao, "citacao": citacao,
    "foto": foto, "manchete": manchete,
}
TIPOS = [t for t in MODELOS if t != "capitulo"]


def eventos(cena: dict, dur: float) -> list[tuple[float, str]]:
    """Efeitos sonoros da cena (instantes relativos ao começo dela)."""
    tipo = cena["tipo"]
    if tipo == "capitulo":
        return [(0.0, "impacto")]
    if tipo == "abertura":
        return [(0.0, "impacto"), (0.3, "whoosh")]
    # efeito só quando tem função: whoosh marca troca de assunto, não toda cena
    ev = [(0.0, "whoosh")] if cena.get("_muda_assunto") else []
    if tipo == "numero":
        ev.append((1.3, "tique"))
    if tipo == "manchete":
        ev.append((0.05, "papel"))          # o papel entra na tela
    n = len(cena.get("itens") or cena.get("pontos") or [])
    if tipo in ("lista", "linha_tempo", "grafico") and n:
        passo = _passo_itens(n, dur)
        som_item = "maquina" if tipo == "linha_tempo" else "tique"   # datas "datilografadas"
        ev += [(0.4 + i * passo, som_item) for i in range(n)]
    return ev


def quadro(cena: dict, t: float, dur: float, info: dict, est: Estilo, t_global: float) -> Image.Image:
    """Um quadro: fundo + cena + moldura. Entrada e saída com um leve zoom e fade."""
    img = fundo(est, t_global)
    MODELOS.get(cena["tipo"], frase)(img, est, cena, t, dur)
    # saída: escurece nos últimos 0,25 s (o fade de entrada é do próprio modelo)
    s = lim((dur - t) / 0.25)
    if s < 1:
        img = Image.blend(fundo(est, t_global), img, s)
    if cena["tipo"] != "abertura":
        moldura(img, est, info)
    return img


def miniatura(texto: str, est: Estilo, destaque: str = "", foto: Image.Image | None = None) -> Image.Image:
    """Miniatura: até 5 palavras gigantes (uma na cor do canal). Com `foto`, a foto tratada ocupa a direita,
    some no fundo à esquerda e uma rachadura cor de ferrugem separa as duas (bíblia, seção 6)."""
    img = _fundo_base(est.fundo, est.fundo2).copy()
    dr = ImageDraw.Draw(img)
    if foto is not None:
        larg = int(L * 0.56)
        f = foto.convert("RGB")
        esc = max(larg / f.width, A / f.height)
        f = f.resize((int(f.width * esc), int(f.height * esc)), Image.LANCZOS)
        f = f.crop(((f.width - larg) // 2, (f.height - A) // 2, (f.width - larg) // 2 + larg, (f.height - A) // 2 + A))
        mascara = Image.linear_gradient("L").rotate(90, expand=True).resize((larg, A))  # 0 à esquerda → 255
        mascara = mascara.point(lambda v: min(255, int(v * 1.8)))
        img.paste(f, (L - larg, 0), mascara)
        x0 = L - larg + 60
        pts, y = [], -20
        rnd = random.Random(7)
        while y < A + 20:
            pts.append((x0 + rnd.randint(-28, 28), y))
            y += rnd.randint(60, 130)
        dr.line(pts, fill=est.alerta, width=12, joint="curve")
    else:
        for r, c in ((520, 0.10), (380, 0.16), (240, 0.24)):
            dr.ellipse([1500 - r, 540 - r, 1500 + r, 540 + r], outline=misturar(est.fundo, est.destaque, c), width=10)
    f, linhas = caber(est, "titulo", texto.upper(), 1150, 230, 3, 100)
    alt = int(f.size * 1.0)
    y0 = A / 2 - alt * len(linhas) / 2
    alvo = {w.lower() for w in destaque.split()}
    for i, ln in enumerate(linhas):
        x = 110
        for w in ln.split():
            cor = est.destaque if re.sub(r"\W", "", w.lower()) in alvo else est.texto
            sombra = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(sombra).text((x + 8, y0 + i * alt + 10), w, font=f, fill=(0, 0, 0, 200))
            img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(8)))
            ImageDraw.Draw(img).text((x, y0 + i * alt), w, font=f, fill=cor)
            x += f.getlength(w + " ")
    return img.convert("RGB")
