"""Miniatura automática dos compilados, no estilo do canal Ímpeto.

Fundo liso, a pessoa recortada à direita e 3 linhas de texto grosso à esquerda, com a linha do
meio numa faixa de destaque. As cores vêm de `nichos.<nicho>.compilado.miniatura` e o texto da IA.
O recorte usa o rembg (modelo local, baixado na primeira vez, ~170 MB).
"""
from __future__ import annotations

import json
import subprocess
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from . import db
from .config import CLIPS_DIR, EPISODES_DIR, FACE_MODEL, MODELS, log
from .edit import _hex_rgb

W, H = 1280, 720
SFACE_MODEL = MODELS / "face_recognition_sface_2021dec.onnx"  # compara rostos (opencv_zoo)
FONTES = ["/usr/share/fonts/truetype/noto/NotoSans-ExtraCondensedBlack.ttf",   # Linux
          "/System/Library/Fonts/Supplemental/Impact.ttf",                       # Mac
          "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def _fonte(tam: int) -> ImageFont.FreeTypeFont:
    for f in FONTES:
        if Path(f).exists():
            return ImageFont.truetype(f, tam)
    return ImageFont.load_default()


@lru_cache(maxsize=1)
def _sessao():
    from rembg import new_session
    return new_session("u2net_human_seg")


def _quadro(video: Path, t: float) -> np.ndarray | None:
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1",
                        "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    if r.returncode or not r.stdout:
        return None
    return cv2.imdecode(np.frombuffer(r.stdout, np.uint8), cv2.IMREAD_COLOR)


def _rostos(fr: np.ndarray, det_cache: dict, rec) -> list[dict]:
    """Rostos de um quadro, cada um com a assinatura (SFace) para comparar entre quadros."""
    h, w = fr.shape[:2]
    if (w, h) not in det_cache:
        det_cache[(w, h)] = cv2.FaceDetectorYN.create(str(FACE_MODEL), "", (w, h), 0.8, 0.3, 50)
    _, faces = det_cache[(w, h)].detect(fr)
    out = []
    for f in faces if faces is not None else []:
        x, y, fw, fh = f[:4]
        if fw * fh < w * h * 0.006:  # rosto pequeno demais (plano aberto, plateia)
            continue
        if y + fh / 2 > h * 0.65:  # terço de baixo: banners e anúncios com foto, não a câmera
            continue
        assinatura = rec.feature(rec.alignCrop(fr, f))
        roi = fr[int(max(y, 0)):int(y + fh), int(max(x, 0)):int(x + fw)]
        nitidez = cv2.Laplacian(cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var() if roi.size else 0
        out.append({"caixa": (x, y, fw, fh), "assinatura": assinatura, "nota": float(f[-1]),
                    "area": fw * fh, "nitidez": min(nitidez, 300), "sozinho": len(faces) == 1})
    return out


def _pessoa_principal(partes: list[dict], fracs=(0.1, 0.3, 0.5, 0.7, 0.9)):
    """Rostos amostrados em cada capítulo e o grupo da PESSOA do compilado: o rosto que mais se repete
    entre episódios e capítulos (os apresentadores mudam de um podcast para outro; o convidado não).

    Retorna (amostras, índices do grupo da pessoa, capítulos amostrados) ou None sem nenhum rosto.
    """
    rec = cv2.FaceRecognizerSF.create(str(SFACE_MODEL), "")
    det_cache, amostras, vistos = {}, [], set()  # amostras: (parte, episódio, quadro, rosto)
    for k, p in enumerate(partes):
        video = EPISODES_DIR / p["episodio"] / "video.mp4"
        if not video.exists():
            continue
        vistos.add(k)
        for frac in fracs:
            fr = _quadro(video, p["inicio"] + (p["fim"] - p["inicio"]) * frac)
            if fr is not None:
                amostras += [(k, p["episodio"], fr, r) for r in _rostos(fr, det_cache, rec)]
    if not amostras:
        return None
    # agrupa rostos parecidos (mesma pessoa); limite de semelhança recomendado para o SFace
    grupos: list[list[int]] = []
    for i, (_, _, _, r) in enumerate(amostras):
        for g in grupos:
            if rec.match(amostras[g[0]][3]["assinatura"], r["assinatura"], cv2.FaceRecognizerSF_FR_COSINE) >= 0.363:
                g.append(i)
                break
        else:
            grupos.append([i])
    # a pessoa: o grupo presente em mais episódios e capítulos
    pessoa = max(grupos, key=lambda g: (len({amostras[i][1] for i in g}), len({amostras[i][0] for i in g}), len(g)))
    log.info("Rosto principal em %d quadro(s), %d capítulo(s), %d episódio(s)", len(pessoa),
             len({amostras[i][0] for i in pessoa}), len({amostras[i][1] for i in pessoa}))
    return amostras, pessoa, vistos


def capitulos_sem_pessoa(partes: list[dict]) -> list[int] | None:
    """Capítulos em que o rosto da pessoa do compilado não aparece em nenhum quadro amostrado.

    A IA deduz quem fala só pelo texto; um capítulo sem o rosto da pessoa pode ser fala do
    apresentador. None quando não dá para conferir (vídeos apagados ou nenhum rosto).
    """
    r = _pessoa_principal(partes, fracs=(0.1, 0.25, 0.4, 0.55, 0.7, 0.85))
    if not r:
        return None
    amostras, pessoa, vistos = r
    if len({amostras[i][1] for i in pessoa}) < 2 and len({p["episodio"] for p in partes}) > 1:
        return None  # o rosto mais comum não se repete entre episódios: não dá para saber quem é a pessoa
    com = {amostras[i][0] for i in pessoa}
    return sorted(k for k in vistos if k not in com)


def _melhor_quadro(partes: list[dict]) -> tuple[np.ndarray, tuple] | None:
    """Quadro da PESSOA do compilado para a miniatura (rosto grande e nítido do grupo principal)."""
    r = _pessoa_principal(partes)
    if not r:
        return None
    amostras, pessoa, _ = r
    # rosto grande pesa mais que nitidez: fotos de anúncio na tela são nítidas, mas pequenas
    i = max(pessoa, key=lambda i: amostras[i][3]["area"] ** 1.5 * min(amostras[i][3]["nitidez"], 80)
            * amostras[i][3]["nota"] * (1.3 if amostras[i][3]["sozinho"] else 1.0))
    return amostras[i][2], amostras[i][3]["caixa"]


def _pessoa_recortada(fr: np.ndarray, rosto: tuple) -> Image.Image:
    """Recorta o busto em volta do rosto e tira o fundo."""
    from rembg import remove
    x, y, fw, fh = rosto
    h, w = fr.shape[:2]
    cx = x + fw / 2
    larg = fw * 4.2
    x0, x1 = int(max(0, cx - larg / 2)), int(min(w, cx + larg / 2))
    y0 = int(max(0, y - fh * 0.9))
    crop = Image.fromarray(cv2.cvtColor(fr[y0:, x0:x1], cv2.COLOR_BGR2RGB))
    img = remove(crop, session=_sessao())
    caixa = img.getbbox()
    return img.crop(caixa) if caixa else img


def _acabamento(pessoa: Image.Image) -> Image.Image:
    """Realce de estúdio no recorte: quadro de vídeo comprimido fica lavado sobre o fundo liso."""
    rgb, alfa = pessoa.convert("RGB"), pessoa.getchannel("A")
    rgb = ImageEnhance.Contrast(rgb).enhance(1.12)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.25)
    rgb = ImageEnhance.Color(rgb).enhance(1.08)
    rgb.putalpha(alfa)
    return rgb


def _sombra(img: Image.Image, pessoa: Image.Image, pos: tuple[int, int]):
    """Sombra suave atrás da pessoa, deslocada para o lado do texto: separa a pessoa do fundo."""
    m = 40
    alfa = Image.new("L", (pessoa.width + 2 * m, pessoa.height + 2 * m), 0)
    alfa.paste(pessoa.getchannel("A").point(lambda a: int(a * 0.25)), (m, m))
    alfa = alfa.filter(ImageFilter.GaussianBlur(18))
    preto = Image.new("RGB", alfa.size, (0, 0, 0))
    img.paste(preto, (pos[0] - m - 18, pos[1] - m + 6), alfa)


def espelhar(cid: int, cfg: dict) -> Path:
    """Espelha a pessoa da miniatura (para ela olhar para o texto) e gera a miniatura de novo."""
    recorte = CLIPS_DIR / f"corte_{cid}_pessoa.png"
    if recorte.exists():
        ImageOps.mirror(Image.open(recorte)).save(recorte)
    return gerar(cid, cfg)


def _texto(d: ImageDraw.ImageDraw, linhas: list[str], cores: dict, x0: int, larg: int):
    """3 linhas à esquerda, cada uma no maior tamanho que cabe; a do meio numa faixa de destaque."""
    blocos = []
    for i, t in enumerate(linhas):
        if not t:
            continue
        tam = 150
        while tam > 30 and d.textlength(t, font=_fonte(tam)) > larg - (40 if i == 1 else 0):
            tam -= 4
        f = _fonte(tam)
        l, t_, r, b = d.textbbox((0, 0), t, font=f)
        blocos.append((i, t, f, b - t_, t_))
    esp = 18
    total = sum(a for _, _, _, a, _ in blocos) + esp * (len(blocos) - 1) + 40
    y = (H - total) // 2
    for i, t, f, alt, topo in blocos:
        if i == 1:  # faixa de destaque
            wtxt = d.textlength(t, font=f)
            d.rectangle((x0 - 6, y - 10, x0 + wtxt + 26, y + alt + 22), fill=_hex_rgb(cores["destaque_fundo"]))
            d.text((x0 + 10, y + 6 - topo), t, font=f, fill=_hex_rgb(cores["destaque_texto"]))
            y += alt + 32 + esp
        else:
            d.text((x0, y - topo), t, font=f, fill=_hex_rgb(cores["texto"]))
            y += alt + esp


def gerar(cid: int, cfg: dict) -> Path:
    """Gera a miniatura do corte (compilado) e devolve o arquivo."""
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    est = (cfg["nichos"].get(c["nicho"], {}).get("compilado") or {})
    cores = {"fundo": "#FFFFFF", "texto": "#111111", "destaque_fundo": "#FFD400", "destaque_texto": "#111111",
             **(est.get("miniatura") or {})}
    linhas = json.loads(c.get("miniatura_texto") or "[]") or [c["gancho"].upper(), "", ""]
    partes = json.loads(c["partes"] or "[]") or [{"inicio": c["inicio"], "fim": c["fim"]}]
    for p in partes:  # cortes de um episódio só não guardam o episódio em cada parte
        p.setdefault("episodio", c["episodio_id"])
    img = Image.new("RGB", (W, H), _hex_rgb(cores["fundo"]))
    recorte = CLIPS_DIR / f"corte_{cid}_pessoa.png"  # guardado: os vídeos das fontes são apagados depois
    pessoa = Image.open(recorte) if recorte.exists() else None
    if pessoa is None and (q := _melhor_quadro(partes)):
        pessoa = _pessoa_recortada(*q)
        pessoa.save(recorte)
    if pessoa is not None:
        pessoa = _acabamento(pessoa.convert("RGBA"))
        escala = H * 0.96 / pessoa.height  # um pouco de folga acima da cabeça
        pessoa = pessoa.resize((int(pessoa.width * escala), int(pessoa.height * escala)), Image.LANCZOS)
        if pessoa.width > W * 0.55:  # muito larga: limita para sobrar espaço ao texto
            escala = W * 0.55 / pessoa.width
            pessoa = pessoa.resize((int(pessoa.width * escala), int(pessoa.height * escala)), Image.LANCZOS)
        pos = (W - pessoa.width + int(pessoa.width * 0.04), H - pessoa.height)
        _sombra(img, pessoa, pos)
        img.paste(pessoa, pos, pessoa)
    else:
        log.warning("Miniatura do corte %s sem rosto (nenhum rosto encontrado nos capítulos)", cid)
    _texto(ImageDraw.Draw(img), linhas, cores, 48, int(W * 0.5))
    out = CLIPS_DIR / f"corte_{cid}_miniatura.jpg"
    img.save(out, quality=92)
    return out
