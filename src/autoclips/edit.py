"""Edição automática.

- vertical (1080x1920): segue o rosto de quem fala. Com duas pessoas lado a lado, divide a tela
  (quem está à esquerda em cima, quem está à direita embaixo). Sem rosto, usa fundo desfocado.
- horizontal (1920x1080): mantém o quadro original; vídeo vertical ganha fundo desfocado.
Ambos com legenda palavra por palavra (palavras-chave coloridas e emoji), zoom leve nos
momentos fortes e nos pulos da remoção de pausas, gancho/título no início, logo do canal,
vinheta no fim e, nos compilados, cartela entre os capítulos. Vídeos longos ganham opções
de miniatura.

Dois jeitos de montar o vídeo, com o mesmo visual (`edicao.render`):
- python: os quadros passam pelo Python (OpenCV + Pillow) e voltam para o ffmpeg;
- ffmpeg: tudo dentro do ffmpeg, com as mesmas imagens de legenda e gancho (mais rápido;
  usado no Linux). A tela dividida sempre usa o render em Python.
O codificador é o acelerador disponível (VideoToolbox no Mac, NVENC com placa NVIDIA,
libx264 sem placa). As pausas são cortadas na mesma passada (`pausas` → `segs`).
"""
from __future__ import annotations

import bisect
import fcntl
import itertools
import json
import math
import queue
import re
import shutil
import subprocess
import threading
import unicodedata
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import legendas, sistema
from .config import FACE_MODEL, ROOT, SISTEMA, log, por_sistema

FONTE_RESERVA = ("/System/Library/Fonts/Supplemental/Arial Bold.ttf" if SISTEMA == "mac"
                 else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")


def encoder(preferido: str = "auto") -> list[str]:
    """Codificador de vídeo: Mac → VideoToolbox; NVIDIA → NVENC; sem placa → libx264 (sem o bitrate)."""
    return sistema.args_codificador(None, preferido)


# tamanho do quadro e do texto em cada orientação
ESTILO = {
    "vertical": {"W": 1080, "H": 1920, "leg_fonte": 82, "leg_larg": 960, "leg_linha": 104, "leg_borda": 9,
                 "gancho_fonte": 60, "gancho_larg": 880, "gancho_y": 250, "thumb": (540, 960), "emoji_px": 120},
    "horizontal": {"W": 1920, "H": 1080, "leg_fonte": 58, "leg_larg": 1500, "leg_linha": 74, "leg_borda": 6,
                   "gancho_fonte": 52, "gancho_larg": 1400, "gancho_y": 60, "thumb": (960, 540), "emoji_px": 90,
                   # legenda de documentário (longos e compilados): frase inteira, menor, sem piscar
                   "doc_fonte": 46, "doc_linha": 60, "doc_borda": 4, "doc_larg": 1400},
}
AMOSTRAS_POR_S = 4.0
# palavras curtas e comuns nunca viram palavra-chave
PALAVRAS_FRACAS = {
    "de", "da", "do", "das", "dos", "que", "pra", "para", "com", "uma", "um", "nao", "e", "o", "a", "os", "as",
    "no", "na", "nos", "nas", "em", "se", "mas", "por", "isso", "esse", "essa", "este", "esta", "ele", "ela",
    "eu", "voce", "tem", "ter", "foi", "era", "ser", "mais", "muito", "como", "quando", "entao", "ai", "ne",
    "ta", "tipo", "assim", "cara", "gente", "porque", "aqui", "la", "tudo", "nada",
}


# ---------------------------------------------------------------- ffmpeg I/O
def probe(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    s = d["streams"][0]
    num, den = (int(x) for x in s["r_frame_rate"].split("/"))
    return {"w": s["width"], "h": s["height"], "fps": num / den if den else 30.0,
            "dur": float(d["format"]["duration"])}


def _pipe_grande(f):
    """Aumenta o pipe para 1 MB (Linux): um quadro tem ~6 MB e o padrão de 64 KB trava a troca."""
    try:
        fcntl.fcntl(f, getattr(fcntl, "F_SETPIPE_SZ", 1031), 1 << 20)
    except OSError:
        pass


def _expr_segs(segs) -> str:
    return "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in segs)


def _vf_tempo(fps: float, segs=None) -> list[str]:
    """Filtros de tempo: fixa o fps e, com `segs`, mantém só os trechos sem pausa."""
    if not segs:
        return [f"fps={fps}"]
    return [f"fps={fps}", f"select='{_expr_segs(segs)}'", f"setpts=N/({fps})/TB"]


def _frames(path: Path, w: int, h: int, start: float, dur: float, fps: float, scale: bool = False,
            segs=None, base_fps: float | None = None):
    vf = _vf_tempo(base_fps or fps, segs)
    if base_fps and base_fps != fps:
        vf.append(f"fps={fps}")
    vf += [f"scale={w}:{h}"] if scale else []
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", str(path),
           "-an", "-vf", ",".join(vf), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=0)
    _pipe_grande(p.stdout)
    size = w * h * 3
    fila: queue.Queue = queue.Queue(maxsize=6)
    parar = threading.Event()

    def ler():  # lê em outra thread enquanto o Python edita o quadro anterior
        try:
            while not parar.is_set():
                buf = bytearray(size)
                lidos = p.stdout.readinto(buf)
                while lidos and lidos < size:
                    n = p.stdout.readinto(memoryview(buf)[lidos:])
                    if not n:
                        break
                    lidos += n
                if lidos < size:
                    break
                fila.put(np.frombuffer(buf, np.uint8).reshape(h, w, 3))
        finally:
            fila.put(None)

    t = threading.Thread(target=ler, daemon=True)
    t.start()
    try:
        while (fr := fila.get()) is not None:
            yield fr
    finally:
        parar.set()
        while t.is_alive():  # esvazia a fila para a thread não ficar presa
            try:
                fila.get(timeout=0.1)
            except queue.Empty:
                pass
        p.stdout.close()
        if p.poll() is None:
            p.kill()
        p.wait()


class _Escritor:
    """Manda quadros ao ffmpeg em outra thread, para o Python não esperar a codificação."""

    def __init__(self, proc: subprocess.Popen):
        self.proc = proc
        _pipe_grande(proc.stdin)
        self.fila: queue.Queue = queue.Queue(maxsize=6)
        self.erro = None
        self.t = threading.Thread(target=self._escrever, daemon=True)
        self.t.start()

    def _escrever(self):
        while (fr := self.fila.get()) is not None:
            if self.erro:
                continue
            try:
                self.proc.stdin.write(memoryview(fr).cast("B"))
            except (BrokenPipeError, OSError) as ex:
                self.erro = ex

    def write(self, frame: np.ndarray):
        self.fila.put(np.ascontiguousarray(frame))

    def close(self):
        self.fila.put(None)
        self.t.join()
        self.proc.stdin.close()


# ---------------------------------------------------------------- rosto
def _detector(w: int, h: int):
    return cv2.FaceDetectorYN.create(str(FACE_MODEL), "", (w, h), 0.75, 0.3, 50)


# Progresso da edição de um trecho (0 a 1), por thread: quem chama `render` liga com `acompanhar`.
_PROGRESSO = threading.local()


def acompanhar(fn):
    """Liga (ou desliga, com None) o aviso de progresso do `render` nesta thread."""
    _PROGRESSO.fn = fn


def _avisar(frac: float, etapa: str = "editando"):
    fn = getattr(_PROGRESSO, "fn", None)
    if fn:
        try:
            fn(max(0.0, min(1.0, frac)), etapa)
        except Exception as ex:  # aviso de progresso nunca pode derrubar a edição
            log.debug("Aviso de progresso falhou: %s", ex)


def track_faces(path: Path, info: dict, start: float, dur: float, sample_fps: float = AMOSTRAS_POR_S, segs=None,
                fps: float | None = None):
    """Retorna [(t, [(cx, área, cy, altura), ...], corte), ...], 4 amostras por segundo.

    cx, cy e altura vão de 0 a 1 (fração do quadro); a área é só para comparar rostos.
    `corte` = a imagem mudou de repente (corte de câmera) desde a amostra anterior.
    Com `segs`, o tempo já é o do vídeo sem as pausas.
    """
    sw = 480
    sh = int(round(info["h"] * sw / info["w"] / 2)) * 2
    det = _detector(sw, sh)
    samples, anterior = [], None
    for i, fr in enumerate(_frames(path, sw, sh, start, dur, sample_fps, scale=True, segs=segs,
                                   base_fps=fps if segs else None)):
        fr = np.ascontiguousarray(fr)
        _, faces = det.detect(fr)
        lst = []
        if faces is not None:
            for f in faces:
                x, y, fw, fh = (float(v) for v in f[:4])
                if fw * fh > (sw * sh) * 0.004:  # ignora rostos minúsculos (plateia, quadros)
                    lst.append(((x + fw / 2) / sw, fw * fh, (y + fh / 2) / sh, fh / sh))
        # corte de câmera: as cores mudam (histograma) ou a imagem muda de lugar (diferença em miniatura)
        hist = cv2.calcHist([cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)], [0, 1], None, [30, 32], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        mini = cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (64, 36), interpolation=cv2.INTER_AREA).astype(np.int16)
        corte = anterior is not None and (cv2.compareHist(anterior[0], hist, cv2.HISTCMP_CORREL) < 0.65
                                          or float(np.abs(mini - anterior[1]).mean()) > 14)
        anterior = (hist, mini)
        samples.append((i / sample_fps, lst, corte))
    return samples


def _nota_quadro(fr, det) -> float:
    """Nota de um quadro para miniatura: rosto grande, inteiro, perto do centro e nítido."""
    h, w = fr.shape[:2]
    det.setInputSize((w, h))
    _, faces = det.detect(np.ascontiguousarray(fr))
    if faces is None:
        return 0.0
    melhor = 0.0
    for f in faces:
        x, y, fw, fh = (float(v) for v in f[:4])
        if x < 2 or y < 2 or x + fw > w - 2 or y + fh > h - 2:
            continue  # rosto cortado pela borda
        area = fw * fh / (w * h)
        centro = 1 - min(abs((x + fw / 2) / w - 0.5) * 2, 1)
        roi = cv2.cvtColor(fr[int(y):int(y + fh), int(x):int(x + fw)], cv2.COLOR_BGR2GRAY)
        nitidez = min(cv2.Laplacian(roi, cv2.CV_64F).var() / 150, 1.0) if roi.size else 0
        melhor = max(melhor, area * (0.4 + 0.6 * centro) * (0.3 + 0.7 * nitidez) * float(f[-1]))
    return melhor


def escolher_miniatura(video: Path, thumb: Path, tam: tuple, janela: float, dur: float | None = None):
    """Salva como capa o melhor quadro do vídeo pronto. Procura primeiro enquanto o gancho
    aparece na tela; se não achar rosto, olha os primeiros 15 s; sem rosto nenhum, usa 1,2 s."""
    dur = dur or probe(video)["dur"]
    melhor_t, melhor = min(1.2, max(dur - 0.1, 0)), 0.0
    if FACE_MODEL.exists():
        sw = 360
        info = probe(video)
        sh = int(round(info["h"] * sw / info["w"] / 2)) * 2
        det = cv2.FaceDetectorYN.create(str(FACE_MODEL), "", (sw, sh), 0.7, 0.3, 50)
        passo = 0.25
        for ini, fim in ((0.4, min(janela, dur)), (min(janela, dur), min(15.0, dur))):
            if fim <= ini:
                continue
            for i, fr in enumerate(_frames(video, sw, sh, ini, fim - ini, 1 / passo, scale=True)):
                nota = _nota_quadro(fr, det)
                if nota > melhor:
                    melhor, melhor_t = nota, ini + i * passo
            if melhor > 0:
                break
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{melhor_t:.2f}", "-i", str(video),
                    "-frames:v", "1", "-vf", f"scale={tam[0]}:{tam[1]}", "-q:v", "2", str(thumb)], check=False)
    log.info("Capa: quadro de %.2f s (nota %.4f)", melhor_t, melhor)


def camera_path(samples, crop_frac: float):
    """Câmera virtual: segue o rosto com suavidade e pula quando há corte de câmera."""
    cur, ts, xs = None, [], []
    half = crop_frac / 2
    for t, faces, *_ in samples:
        if faces:
            big = max(f[1] for f in faces)
            cands = [f for f in faces if f[1] >= 0.6 * big]
            target = (max(faces, key=lambda f: f[1]) if cur is None
                      else min(cands, key=lambda f: abs(f[0] - cur)))[0]
        else:
            target = cur if cur is not None else 0.5
        if cur is None or abs(target - cur) > 0.22:
            cur = target
        elif abs(target - cur) > 0.03:
            cur += (target - cur) * 0.35
        cur = min(max(cur, half), 1 - half)
        ts.append(t)
        xs.append(cur)
    return np.array(ts or [0.0]), np.array(xs or [0.5])


# ---------------------------------------------------------------- tela dividida (duas pessoas)
def _suavizar(valores: list[bool], minimo: int) -> list[bool]:
    """Trechos mais curtos que `minimo` amostras se juntam aos vizinhos (evita a tela piscar).

    Resolve primeiro o trecho mais curto e mais cercado por trechos longos: é o que mais
    parece ruído do detector.
    """
    v = list(valores)
    while True:
        trechos = [(k, len(list(g))) for k, g in itertools.groupby(v)]
        curtos = [i for i, (_, n) in enumerate(trechos) if n < minimo]
        if len(trechos) <= 1 or not curtos:
            return v

        def maior_vizinho(i):
            return max(trechos[j][1] for j in (i - 1, i + 1) if 0 <= j < len(trechos))
        i = min(curtos, key=lambda i: (trechos[i][1], -maior_vizinho(i)))
        pos, n = sum(t[1] for t in trechos[:i]), trechos[i][1]
        v[pos:pos + n] = [not trechos[i][0]] * n  # os vizinhos sempre têm o valor oposto


def plano_dividido(samples, sep_min: float = 0.22, proporcao_min: float = 0.35, minimo_s: float = 1.0,
                   fps: float = AMOSTRAS_POR_S, presenca: float = 0.3) -> list[bool]:
    """Para cada amostra: True quando há duas pessoas lado a lado (tela dividida).

    A decisão vale para cada plano de câmera inteiro (entre dois cortes de câmera): o detector
    às vezes perde um rosto por instantes (pessoa virou a cabeça), mas se as duas pessoas aparecem
    em boa parte do plano, ele todo fica dividido. Assim a troca acompanha o corte da câmera.
    """
    bruto = []
    for a in samples:
        dois = sorted(a[1], key=lambda f: -f[1])[:2]
        bruto.append(len(dois) == 2 and dois[1][1] >= proporcao_min * dois[0][1]
                     and abs(dois[0][0] - dois[1][0]) >= sep_min)
    inicios = [0] + [i for i, a in enumerate(samples) if i > 0 and len(a) > 2 and a[2]]
    marcado = [False] * len(bruto)
    for k, ini in enumerate(inicios):
        fim = inicios[k + 1] if k + 1 < len(inicios) else len(bruto)
        if fim > ini and sum(bruto[ini:fim]) / (fim - ini) >= presenca:
            marcado[ini:fim] = [True] * (fim - ini)
    return _suavizar(marcado, max(1, round(minimo_s * fps)))


def _seguir(atual, alvo):
    if atual is None or abs(alvo[0] - atual[0]) > 0.2:  # corte de câmera: pula
        return alvo
    x = atual[0] + (alvo[0] - atual[0]) * 0.35 if abs(alvo[0] - atual[0]) > 0.02 else atual[0]
    y = atual[1] + (alvo[1] - atual[1]) * 0.35 if abs(alvo[1] - atual[1]) > 0.02 else atual[1]
    return (x, y)


def trilhas_dupla(samples, plano):
    """Posição (x, y) suavizada de quem está à esquerda e à direita, e a altura típica dos rostos."""
    esq = dir_ = None
    for (_, faces, *_), dupla in zip(samples, plano):  # começa na primeira amostra com as duas pessoas
        if dupla and len(faces) >= 2:
            a, b = sorted(sorted(faces, key=lambda f: -f[1])[:2], key=lambda f: f[0])
            esq, dir_ = (a[0], a[2]), (b[0], b[2])
            break
    ts, E, D, alturas = [], [], [], []
    for (t, faces, *_), dupla in zip(samples, plano):
        if dupla and len(faces) >= 2:
            a, b = sorted(sorted(faces, key=lambda f: -f[1])[:2], key=lambda f: f[0])
            esq = _seguir(esq, (a[0], a[2]))
            dir_ = _seguir(dir_, (b[0], b[2]))
            alturas += [a[3], b[3]]
        elif dupla and len(faces) == 1 and esq and dir_:  # só um apareceu: segue quem estiver mais perto
            f = faces[0]
            if abs(f[0] - esq[0]) <= abs(f[0] - dir_[0]):
                esq = _seguir(esq, (f[0], f[2]))
            else:
                dir_ = _seguir(dir_, (f[0], f[2]))
        ts.append(t)
        E.append(esq or (0.3, 0.4))
        D.append(dir_ or (0.7, 0.4))
    altura = float(np.median(alturas)) if alturas else 0.15
    return np.array(ts or [0.0]), np.array(E or [(0.3, 0.4)]), np.array(D or [(0.7, 0.4)]), altura


def _metade(fr, cx: float, cy: float, altura_rosto: float, W: int, Hm: int, foco_y: float = 0.40):
    """Recorte em volta de um rosto para meia tela (W × Hm). `foco_y`: altura do rosto na metade."""
    h, w = fr.shape[:2]
    ch = int(np.clip(altura_rosto * 3.4, 0.38, 0.9) * h)
    cw = int(ch * W / Hm)
    if cw > w:
        cw, ch = w, int(w * Hm / W)
    x0 = int(np.clip(cx * w - cw / 2, 0, w - cw))
    y0 = int(np.clip(cy * h - ch * foco_y, 0, h - ch))
    return cv2.resize(fr[y0:y0 + ch, x0:x0 + cw], (W, Hm), interpolation=cv2.INTER_LINEAR)


# ---------------------------------------------------------------- texto
def _hex_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def caminho_fonte(preferida=None) -> str:
    caminho = sistema.fonte(preferida)
    if not caminho:
        raise RuntimeError("Nenhuma fonte encontrada para a legenda; ajuste edicao.fonte no config.yaml")
    return caminho


@lru_cache(maxsize=32)
def _font(path: str, size: int):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.truetype(sistema.fonte(None) or FONTE_RESERVA, size)


def _wrap(draw, words, font, max_w):
    lines, cur = [], []
    for i, wd in enumerate(words):
        test = " ".join(x for _, x in cur + [(i, wd)])
        if cur and draw.textlength(test, font=font) > max_w:
            lines.append(cur)
            cur = []
        cur.append((i, wd))
    if cur:
        lines.append(cur)
    return lines


class Sobreposicao:
    """Imagem pronta para misturar no quadro, recortada só na área que tem desenho.

    Guarda a cor já multiplicada pela transparência (inteiros), então misturar é
    uma conta de inteiros na área do desenho, não no quadro inteiro.
    """

    def __init__(self, img: Image.Image):
        arr = np.array(img.convert("RGBA"))
        self.h = arr.shape[0]  # altura total (usada para posicionar)
        ys, xs = np.nonzero(arr[..., 3])
        if len(ys) == 0:
            self.dy = self.x0 = 0
            self.pre = self.inv = None
            return
        self.dy, self.x0 = int(ys.min()), int(xs.min())
        rec = arr[self.dy:ys.max() + 1, self.x0:xs.max() + 1]
        a = rec[..., 3:4].astype(np.uint16)
        a = a + (a > 127)  # 0..256, para dividir por 256 com shift
        self.pre = rec[..., [2, 1, 0]].astype(np.uint16) * a
        self.inv = 256 - a


def _to_bgra(img: Image.Image) -> Sobreposicao:
    return Sobreposicao(img)


def norm(palavra: str) -> str:
    """Forma simples para comparar palavras: minúscula, sem acento e sem pontuação."""
    p = unicodedata.normalize("NFKD", palavra.lower())
    p = "".join(c for c in p if not unicodedata.combining(c))
    return re.sub(r"[^\w]", "", p)


def mapa_destaques(destaques: list[dict] | None) -> tuple[set[str], dict[str, str]]:
    """Palavras-chave (para colorir) e o emoji de cada uma, a partir do que a IA marcou."""
    chaves, emojis = set(), {}
    for d in destaques or []:
        primeira = True
        for w in str(d.get("palavra", "")).split():
            n = norm(w)
            if not n or n in PALAVRAS_FRACAS or (len(n) < 3 and not n.isdigit()):
                continue
            chaves.add(n)
            emoji = str(d.get("emoji") or "").strip()[:8]
            if primeira and emoji and n not in emojis:
                emojis[n] = emoji
            primeira = False
    return chaves, emojis


@lru_cache(maxsize=64)
def _emoji_img(emoji: str, alvo_px: int, preferida: str | None = None) -> Image.Image | None:
    """Emoji colorido como imagem (fonte de emoji do sistema). None se não der para desenhar."""
    caminho = sistema.fonte_emoji(preferida)
    if not caminho:
        return None
    for tamanho in (160, 137, 109, 96, 64):  # as fontes coloridas só aceitam alguns tamanhos
        try:
            font = ImageFont.truetype(caminho, tamanho)
            break
        except OSError:
            continue
    else:
        return None
    img = Image.new("RGBA", (tamanho * 4, tamanho * 2), (0, 0, 0, 0))
    try:
        ImageDraw.Draw(img).text((tamanho // 2, tamanho // 4), emoji, font=font, embedded_color=True)
    except Exception as ex:  # fonte sem cor, emoji desconhecido
        log.debug("Emoji %r não desenhado: %s", emoji, ex)
        return None
    caixa = img.getbbox()
    if not caixa:
        return None
    img = img.crop(caixa)
    escala = alvo_px / max(img.size)
    return img.resize((max(1, round(img.width * escala)), max(1, round(img.height * escala))), Image.LANCZOS)


class Captions:
    """Legenda palavra por palavra: a palavra falada em amarelo, as palavras-chave em verde e,
    quando a IA marcou, um emoji acima do bloco."""

    def __init__(self, words: list[dict], cfg: dict, est: dict, destaques: list[dict] | None = None):
        e = cfg["edicao"]
        self.est = est
        self.estilo_leg = legendas.resolver_estilo_legenda(cfg)
        self.font_path = caminho_fonte(e.get("fonte"))
        self.escala_ativa = max(1.0, float(self.estilo_leg.get("palavra_ativa_escala", 1.0) or 1.0))  # curtos: palavra dita maior
        self.hl = _hex_rgb(self.estilo_leg.get("cor_destaque", "#FFD400"))
        self.kw = _hex_rgb(self.estilo_leg.get("cor_palavra_chave", "#3DDC84"))
        self.cor_texto = _hex_rgb(self.estilo_leg.get("cor_texto", "#FFFFFF"))
        self.cor_borda = legendas.hex_rgba(self.estilo_leg.get("cor_borda", "#000000"))
        self.borda_mult = float(self.estilo_leg.get("borda_mult", 1.0) or 1.0)
        self.sombra = int(self.estilo_leg.get("sombra", 0) or 0)
        self.caixa_ativa = legendas.hex_rgba(self.estilo_leg["caixa_ativa"]) if self.estilo_leg.get("caixa_ativa") else None
        self.cor_texto_ativa = _hex_rgb(self.estilo_leg["cor_texto_ativa"]) if self.estilo_leg.get("cor_texto_ativa") else None
        self.caixa_bloco = legendas.hex_rgba(self.estilo_leg["caixa_bloco"]) if self.estilo_leg.get("caixa_bloco") else None
        self.maiusculas = bool(self.estilo_leg.get("maiusculas", True))
        self.fonte_emoji = e.get("fonte_emoji")
        self.chaves, self.emojis = mapa_destaques(destaques)
        # longos e compilados (16:9): legenda de documentário — a frase inteira, sem destacar palavra por palavra
        doc = e.get("legenda_horizontal") or {}
        self.doc = est["W"] > est["H"] and doc.get("estilo", "documentario") == "documentario"
        if not e.get("emoji", True) or not sistema.fonte_emoji(self.fonte_emoji) or self.doc:
            self.emojis = {}
        # espaço fixo acima do texto para o emoji: o texto não pula quando um emoji aparece
        self.faixa = est.get("emoji_px", 0) + 6 if self.emojis else 0
        if not self.doc and self.escala_ativa > 1.0:
            # folga em cima para a palavra maior não ser cortada; entra na "faixa", então o texto continua
            # no mesmo lugar da tela (quem posiciona a legenda desconta a faixa)
            self.faixa += round(est["leg_fonte"] * (self.escala_ativa - 1)) + est["leg_borda"]
        n = int(doc.get("palavras", 7)) if self.doc else int(self.estilo_leg.get("palavras_por_legenda", 3))
        self.blocks, cur = [], []
        for i, w in enumerate(words):
            gap = w["s"] - words[i - 1]["e"] if i else 0
            if cur and (len(cur) >= n or gap > 0.6 or cur[-1]["w"].endswith((".", "!", "?", ","))):
                # documentário: a frase não termina pendurada num "e", "que", "de"… (vai para a próxima)
                sobra = []
                if self.doc and len(cur) >= n and gap <= 0.6 and len(cur) > 3 and norm(cur[-1]["w"]) in PALAVRAS_FRACAS:
                    sobra = [cur.pop()]
                self.blocks.append(cur)
                cur = sobra
            cur.append(w)
        if cur:
            self.blocks.append(cur)
        self.spans = []
        for j, b in enumerate(self.blocks):
            end = b[-1]["e"]
            if j + 1 < len(self.blocks) and self.blocks[j + 1][0]["s"] - end < 0.4:
                end = self.blocks[j + 1][0]["s"]
            self.spans.append((b[0]["s"], end))
        self._cache = {}
        self._j = 0

    def at(self, t: float) -> Sobreposicao | None:
        """A legenda no tempo t (com a faixa do emoji no alto), ou None se não há legenda."""
        # o tempo só avança, então a busca começa do último bloco usado
        while self._j < len(self.spans) and self.spans[self._j][1] <= t:
            self._j += 1
        if self._j >= len(self.spans) or self.spans[self._j][0] > t:
            return None
        blk = self.blocks[self._j]
        active = -1 if self.doc else max((k for k, w in enumerate(blk) if w["s"] <= t), default=0)
        key = (self._j, active)
        if key not in self._cache:
            self._cache = {key: self._render(blk, active)}
        return self._cache[key]

    def estados(self):
        """[(início, fim, bloco, palavra ativa)] com a mesma regra de `at`, para montar a legenda de uma vez."""
        out = []
        for j, (s0, e0) in enumerate(self.spans):
            if self.doc:  # a frase fica parada enquanto é dita: um estado por bloco
                out.append((s0, e0, j, -1))
                continue
            blk = self.blocks[j]
            marcos = [s0] + [max(s0, w["s"]) for w in blk[1:]] + [e0]
            for k in range(len(blk)):
                a, b = marcos[k], min(marcos[k + 1], e0)
                if b > a:
                    out.append((a, b, j, k))
        return out

    def _render(self, blk, active):
        return _to_bgra(self.imagem(blk, active))

    def imagem(self, blk, active) -> Image.Image:
        es = self.est
        if self.doc:  # caixa normal, fonte menor, borda fina
            font = _font(self.font_path, es["doc_fonte"])
            words = [w["w"].strip() for w in blk]
            largura, lh, borda = es["doc_larg"], es["doc_linha"], es["doc_borda"]
        else:
            font = _font(self.font_path, es["leg_fonte"])
            words = [(w["w"].upper() if self.maiusculas else w["w"]).strip(",.") or w["w"] for w in blk]
            largura, lh, borda = es["leg_larg"], es["leg_linha"], max(1, round(es["leg_borda"] * self.borda_mult))
        chave = [norm(w["w"]) in self.chaves for w in blk]
        tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        lines = _wrap(tmp, words, font, largura)
        img = Image.new("RGBA", (es["W"], self.faixa + lh * len(lines) + 30), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # a palavra dita fica um pouco maior (as linhas foram quebradas com o tamanho normal, então o bloco
        # não muda de linha de um quadro para o outro); todas apoiadas na mesma linha de base
        grande = None
        if not self.doc and self.escala_ativa > 1.0:
            grande = _font(self.font_path, round(es["leg_fonte"] * self.escala_ativa))
        base = font.getmetrics()[0]
        espaco = d.textlength(" ", font=font)
        if not self.doc and self.caixa_bloco and lines:
            largs = [
                sum(d.textlength(wd, font=(grande if (grande is not None and i == active) else font)) for i, wd in ln)
                + espaco * max(0, len(ln) - 1)
                for ln in lines
            ]
            max_larg = max(largs) if largs else 0
            pad_x, pad_y = 26, 12
            bx0 = (es["W"] - max_larg) / 2 - pad_x
            bx1 = (es["W"] + max_larg) / 2 + pad_x
            by0 = self.faixa + 10 - pad_y
            by1 = self.faixa + 10 + lh * len(lines) + pad_y - (lh - base) // 2
            d.rounded_rectangle((bx0, by0, bx1, by1), radius=18, fill=self.caixa_bloco)
        for li, line in enumerate(lines):
            fontes = [grande if (grande is not None and i == active) else font for i, _ in line]
            larg = sum(d.textlength(wd, font=f) for (_, wd), f in zip(line, fontes)) + espaco * (len(line) - 1)
            x = (es["W"] - larg) / 2
            y = self.faixa + 10 + li * lh + base
            for (i, wd), f in zip(line, fontes):
                w_larg = d.textlength(wd, font=f)
                em_caixa = not self.doc and self.caixa_ativa is not None and i == active
                if em_caixa:
                    asc, desc = f.getmetrics()
                    d.rounded_rectangle(
                        (x - 10, y - asc - 4, x + w_larg + 10, y + desc + 4),
                        radius=14,
                        fill=self.caixa_ativa,
                    )
                    color = self.cor_texto_ativa or (20, 20, 20)
                else:
                    color = self.hl if i == active else (self.kw if chave[i] else self.cor_texto)
                if not self.doc and self.sombra > 0 and not em_caixa:
                    d.text((x + self.sombra, y + self.sombra), wd, font=f, fill=(0, 0, 0, 180), anchor="ls")
                stroke = 0 if em_caixa else (borda if f is font else round(borda * self.escala_ativa))
                d.text((x, y), wd, font=f, fill=color + (255,), stroke_width=stroke,
                       stroke_fill=self.cor_borda, anchor="ls")
                x += w_larg + espaco
        if self.faixa:
            simbolo = next((self.emojis[norm(w["w"])] for w in blk if norm(w["w"]) in self.emojis), None)
            emoji = _emoji_img(simbolo, es["emoji_px"], self.fonte_emoji) if simbolo else None
            if emoji is not None:
                img.alpha_composite(emoji, ((es["W"] - emoji.width) // 2, max(0, self.faixa - emoji.height + 4)))
        return img


def render_hook(text: str, cfg: dict, est: dict):
    return _to_bgra(imagem_gancho(text, cfg, est))


def imagem_gancho(text: str, cfg: dict, est: dict) -> Image.Image:
    font = _font(caminho_fonte(cfg["edicao"].get("fonte")), est["gancho_fonte"])
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    lines = _wrap(tmp, text.upper().split(), font, est["gancho_larg"])
    lh = int(est["gancho_fonte"] * 1.27)
    box_h = lh * len(lines) + 44
    img = Image.new("RGBA", (est["W"], box_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    widths = [d.textlength(" ".join(x for _, x in ln), font=font) for ln in lines]
    bw = max(widths) + 70
    W = est["W"]
    d.rounded_rectangle(((W - bw) / 2, 0, (W + bw) / 2, box_h), radius=26, fill=(255, 255, 255, 245))
    for li, ln in enumerate(lines):
        t = " ".join(x for _, x in ln)
        d.text(((W - widths[li]) / 2, 20 + li * lh), t, font=font, fill=(10, 10, 10, 255))
    return img


def imagem_logo(cfg: dict, orientacao: str) -> tuple[Image.Image, int, int] | None:
    """Logo do canal já no tamanho e na transparência certos, com a posição (x, y) no quadro."""
    lg = cfg["edicao"].get("logo") or {}
    arq = lg.get("arquivo")
    if not arq:
        return None
    caminho = Path(arq) if Path(arq).is_absolute() else ROOT / arq
    if not caminho.exists():
        log.warning("Logo não encontrado: %s (cortes sem logo)", caminho)
        return None
    pos = lg.get(orientacao, {})
    est = ESTILO[orientacao]
    img = Image.open(caminho).convert("RGBA")
    larg = int(pos.get("largura", 110))
    img = img.resize((larg, round(img.height * larg / img.width)), Image.LANCZOS)
    a = np.array(img)
    a[..., 3] = (a[..., 3] * float(lg.get("opacidade", 0.7))).astype(np.uint8)
    img = Image.fromarray(a)
    x, y = int(pos.get("x", 40)), int(pos.get("y", 40))
    if x < 0:
        x = est["W"] + x - img.width
    return img, x, y


def imagem_vinheta(cfg: dict, orientacao: str) -> Image.Image | None:
    """Quadro da vinheta de encerramento: balão do logo, nome do canal, chamada e @."""
    v = cfg["edicao"].get("vinheta") or {}
    if float(v.get("segundos", 0)) <= 0:
        return None
    est = ESTILO[orientacao]
    W, H = est["W"], est["H"]
    amarelo, preto = _hex_rgb(cfg["edicao"].get("cor_destaque", "#FFD400")), (14, 14, 14)
    fonte = caminho_fonte(cfg["edicao"].get("fonte"))
    img = Image.new("RGB", (W, H), preto)
    d = ImageDraw.Draw(img)
    for i in range(-H, W, 120):  # as mesmas faixas diagonais do banner
        d.line([(i, H), (i + H, 0)], fill=(24, 24, 24), width=36)
    u = W / 1080 if orientacao == "vertical" else H / 1080  # escala dos tamanhos
    lado = int(300 * u)
    chamada = v.get("chamada", "")
    if isinstance(chamada, dict):  # Shorts/TikTok pedem "siga"; YouTube longo pede "inscreva-se"
        chamada = chamada.get(orientacao, "")
    textos = [(v.get("titulo", ""), int(104 * u), amarelo), (chamada, int(58 * u), (255, 255, 255)),
              (v.get("usuario", ""), int(52 * u), (190, 190, 190)), (v.get("credito", ""), int(38 * u), (130, 130, 130))]
    textos = [(t, _font(fonte, tam), cor) for t, tam, cor in textos if t]
    for k, (t, f, cor) in enumerate(textos):  # diminui a fonte se o texto não couber
        tam = f.size
        while d.textlength(t, font=f) > W * 0.88 and tam > 10:
            tam -= 2
            f = _font(fonte, tam)
        textos[k] = (t, f, cor)
    alturas = [d.textbbox((0, 0), t, font=f)[3] for t, f, _ in textos]
    esp = int(34 * u)
    vao = int(lado * 0.8 * 0.28 + 50 * u)  # espaço da ponta do balão até o título
    total = int(lado * 0.8) + vao + sum(alturas) + esp * (len(textos) - 1)
    y = (H - total) // 2
    # balão "PD" (o mesmo símbolo do avatar)
    x0 = (W - lado) // 2
    caixa = (x0, y, x0 + lado, y + int(lado * 0.8))
    d.rounded_rectangle(caixa, radius=int(lado * 0.17), fill=amarelo)
    bx, bh = x0 + lado * 0.22, caixa[3] - caixa[1]
    d.polygon([(bx, caixa[3] - 2), (bx + bh * 0.32, caixa[3] - 2), (bx - bh * 0.02, caixa[3] + bh * 0.28)], fill=amarelo)
    fpd = _font(fonte, int(lado * 0.42))
    l, t_, r, b = d.textbbox((0, 0), "PD", font=fpd)
    d.text((W / 2 - (r - l) / 2 - l, caixa[1] + bh / 2 - (b - t_) / 2 - t_), "PD", font=fpd, fill=preto)
    y = caixa[3] + vao
    for (t, f, cor), alt in zip(textos, alturas):
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=cor)
        y += alt + esp
    return img


def imagem_selo(cfg: dict, orientacao: str) -> Image.Image:
    """Selo "Siga @canal" mostrado nos últimos segundos do Short, no lugar da vinheta (sem quebrar o loop)."""
    est = ESTILO[orientacao]
    v = cfg["edicao"].get("vinheta") or {}
    texto = (v.get("selo") or f"Siga {v.get('usuario', '')}").upper()
    font = _font(caminho_fonte(cfg["edicao"].get("fonte")), int(est["gancho_fonte"] * 0.8))
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = d.textbbox((0, 0), texto, font=font)
    bw, bh = r - l + 60, b - t + 36
    img = Image.new("RGBA", (est["W"], bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0 = (est["W"] - bw) // 2
    d.rounded_rectangle((x0, 0, x0 + bw, bh), radius=bh // 2,
                        fill=(*_hex_rgb(cfg["edicao"].get("cor_destaque", "#FFD400")), 240))
    d.text((x0 + 30 - l, 18 - t), texto, font=font, fill=(14, 14, 14, 255))
    return img


def imagem_cartela(cfg: dict, orientacao: str, titulo: str, rodape: str = "") -> Image.Image:
    """Cartela entre capítulos do compilado: "SEGREDO 02" em amarelo, a ideia do capítulo e a fonte."""
    est = ESTILO[orientacao]
    W, H = est["W"], est["H"]
    amarelo, preto = _hex_rgb(cfg["edicao"].get("cor_destaque", "#FFD400")), (14, 14, 14)
    fonte = caminho_fonte(cfg["edicao"].get("fonte"))
    palavra, _, resto = titulo.partition(" ")
    num, sep, ideia = resto.partition(":")
    if sep and num.strip().isdigit():  # "Segredo 2: Foque..." → "SEGREDO 02" + "Foque..."
        rotulo, ideia = f"{palavra.upper()} {int(num):02d}", ideia.strip()
    else:
        rotulo, ideia = "", titulo
    img = Image.new("RGB", (W, H), preto)
    d = ImageDraw.Draw(img)
    for i in range(-H, W, 120):  # as mesmas faixas diagonais da vinheta
        d.line([(i, H), (i + H, 0)], fill=(24, 24, 24), width=36)
    u = W / 1080 if orientacao == "vertical" else H / 1080
    larg = W * 0.84

    def caber(texto, tam):
        f = _font(fonte, tam)
        while d.textlength(texto, font=f) > larg and tam > 10:
            tam -= 2
            f = _font(fonte, tam)
        return f

    linhas = []
    if rotulo:
        linhas.append((rotulo, caber(rotulo, int(130 * u)), amarelo))
    # a ideia quebra em até 2 linhas
    f_ideia = _font(fonte, int(78 * u))
    partes = _wrap(d, ideia.upper().split(), f_ideia, larg)
    if len(partes) > 2:
        f_ideia = _font(fonte, int(60 * u))
        partes = _wrap(d, ideia.upper().split(), f_ideia, larg)[:3]
    textos = [" ".join(x for _, x in l) for l in partes]
    if len(textos) == 2:  # equilibra as duas linhas (sem uma palavra sozinha embaixo)
        pal = ideia.upper().split()
        textos = min(([" ".join(pal[:i]), " ".join(pal[i:])] for i in range(1, len(pal))),
                     key=lambda ls: max(d.textlength(s, font=f_ideia) for s in ls))
    linhas += [(s, f_ideia, (255, 255, 255)) for s in textos]
    if rodape:
        linhas.append((rodape, caber(rodape, int(40 * u)), (150, 150, 150)))
    alturas = [d.textbbox((0, 0), s, font=f)[3] for s, f, _ in linhas]
    esp = int(28 * u)
    y = (H - sum(alturas) - esp * (len(linhas) - 1) - (int(40 * u) if rodape else 0)) // 2
    for k, ((s, f, cor), alt) in enumerate(zip(linhas, alturas)):
        if rodape and k == len(linhas) - 1:
            y += int(40 * u)
        d.text(((W - d.textlength(s, font=f)) / 2, y), s, font=f, fill=cor)
        y += alt + esp
        if rotulo and k == 0:  # traço amarelo embaixo do número
            d.rectangle(((W - 160 * u) / 2, y + 14 * u, (W + 160 * u) / 2, y + 22 * u), fill=amarelo)
            y += int(22 * u) + esp
    return img


def efeito_no_gancho(video: Path, cfg: dict) -> bool:
    """Curtos: um "whoosh" curto no segundo zero, quando a caixa do gancho entra (`edicao.efeito_gancho` = volume;
    0 desliga). Usa o som da biblioteca do canal dark (`data/sons/efeitos/whoosh/`) ou o sintetizado.
    Só o áudio é refeito; o vídeo é copiado. Devolve True se misturou."""
    volume = float(cfg["edicao"].get("efeito_gancho", 0) or 0)
    if volume <= 0:
        return False
    tem_audio = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                                "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip()
    if not tem_audio:
        return False
    from .dark import som
    wav, tmp = video.with_name(video.stem + "_whoosh.wav"), video.with_name(video.stem + "_sfx.mp4")
    try:
        som.salvar(som.efeito("whoosh")[0] * volume, wav)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(wav), "-filter_complex",
                        "[1:a]aformat=sample_rates=48000:channel_layouts=stereo[w];"
                        "[0:a][w]amix=inputs=2:normalize=0:duration=first[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                        "-movflags", "+faststart", str(tmp)], check=True)
        tmp.replace(video)
        return True
    finally:
        wav.unlink(missing_ok=True)
        tmp.unlink(missing_ok=True)


def _efeito_sem_quebrar(video: Path, cfg: dict):
    """O efeito é um enfeite: se falhar, o corte sai sem ele."""
    try:
        efeito_no_gancho(video, cfg)
    except Exception as ex:
        log.warning("Efeito do gancho não entrou em %s: %s", video.name, ex)


def imagem_cartao(cfg: dict, orientacao: str, texto: str) -> tuple[Image.Image, int, int]:
    """Cartão de número dos curtos: caixa amarela com o texto em preto, no lugar do gancho (terço de cima).
    Devolve a imagem e a posição (x, y)."""
    est = ESTILO[orientacao]
    W = est["W"]
    amarelo = _hex_rgb(cfg["edicao"].get("cor_destaque", "#FFD400"))
    font = _font(caminho_fonte(cfg["edicao"].get("fonte")), int(est["gancho_fonte"] * 1.15))
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    linhas = _wrap(tmp, texto.upper().split(), font, est["gancho_larg"])
    lh = int(font.size * 1.22)
    larguras = [tmp.textlength(" ".join(x for _, x in ln), font=font) for ln in linhas]
    bw, bh = int(max(larguras) + 80), lh * len(linhas) + 48
    img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=26, fill=(*amarelo, 250))
    for i, ln in enumerate(linhas):
        d.text(((bw - larguras[i]) / 2, 22 + i * lh), " ".join(x for _, x in ln), font=font, fill=(14, 14, 14, 255))
    return img, (W - bw) // 2, est["gancho_y"]


def janelas_cartoes(cartoes: list[tuple[str, float]], dur: float, gancho_ate: float, selo_de: float | None,
                    duracao: float = 2.5) -> list[tuple[str, float, float]]:
    """Quando cada cartão aparece: não em cima do gancho (adia até 1,5 s, senão pula), não em cima do selo do fim,
    não depois do fim, e nunca dois ao mesmo tempo."""
    out = []
    for texto, t in sorted(cartoes, key=lambda c: c[1]):
        ini = max(float(t), 0.0)
        if ini < gancho_ate + 0.2:
            if gancho_ate + 0.2 - ini > 1.5:
                continue
            ini = gancho_ate + 0.2
        fim = ini + duracao
        if fim > dur - 0.3 or (selo_de is not None and fim > selo_de) or (out and ini < out[-1][2] + 0.5):
            continue
        out.append((texto, ini, fim))
    return out


TARJA_S = 4.0  # quanto tempo a tarja de quem fala fica na tela


def imagem_tarja(cfg: dict, orientacao: str, nome: str, rodape: str = "") -> tuple[Image.Image, int, int]:
    """Tarja de quem fala ("OLIVIA CARNEIRO" / "no Flow"), embaixo à esquerda, acima da legenda.
    Devolve a imagem (só do tamanho da tarja) e a posição (x, y) no quadro."""
    est = ESTILO[orientacao]
    W, H = est["W"], est["H"]
    u = H / 1080 if orientacao == "horizontal" else W / 1080
    fonte = caminho_fonte(cfg["edicao"].get("fonte"))
    amarelo = _hex_rgb(cfg["edicao"].get("cor_destaque", "#FFD400"))
    f_nome, f_rod = _font(fonte, int(44 * u)), _font(fonte, int(30 * u))
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    nome = nome.upper()
    larg = max(d.textlength(nome, font=f_nome), d.textlength(rodape, font=f_rod) if rodape else 0)
    a_nome = d.textbbox((0, 0), nome, font=f_nome)[3]
    a_rod = d.textbbox((0, 0), rodape, font=f_rod)[3] if rodape else 0
    pad, barra = int(22 * u), int(8 * u)
    bw = int(larg + 2 * pad + barra)
    bh = int(a_nome + (a_rod + 10 * u if rodape else 0) + 2 * pad)
    img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=int(10 * u), fill=(14, 14, 14, 200))
    d.rectangle((0, 0, barra, bh - 1), fill=(*amarelo, 255))
    d.text((barra + pad, pad), nome, font=f_nome, fill=(*amarelo, 255))
    if rodape:
        d.text((barra + pad, pad + a_nome + 10 * u), rodape, font=f_rod, fill=(225, 225, 225, 255))
    # acima da legenda (que fica na base do quadro horizontal)
    return img, int(60 * u), H - bh - int(250 * u)


def pausa_maxima(cfg: dict, formato: str) -> float:
    """Tamanho máximo das pausas: o do formato (longo respira mais) ou o geral de `edicao`."""
    return float(cfg["formatos"].get(formato, {}).get("pausa_maxima_s", cfg["edicao"].get("pausa_maxima_s", 0.35)))


def _logo_sobreposicao(cfg: dict, orientacao: str):
    """Para o render em Python: logo numa faixa da largura do quadro, pronta para `_blend`."""
    r = imagem_logo(cfg, orientacao)
    if not r:
        return None
    img, x, y = r
    faixa = Image.new("RGBA", (ESTILO[orientacao]["W"], img.height), (0, 0, 0, 0))
    faixa.paste(img, (x, 0))
    return _to_bgra(faixa), y


def _blend(frame, ov: Sobreposicao, y: int, x: int = 0):
    """Mistura a imagem no quadro na posição (x, y), cortando o que passar da borda."""
    if ov.pre is None:
        return
    y, x = y + ov.dy, x + ov.x0
    oh, ow = ov.pre.shape[:2]
    H, W = frame.shape[:2]
    y0, x0 = max(y, 0), max(x, 0)
    y1, x1 = min(y + oh, H), min(x + ow, W)
    if y1 <= y0 or x1 <= x0:
        return
    pre = ov.pre[y0 - y:y1 - y, x0 - x:x1 - x]
    inv = ov.inv[y0 - y:y1 - y, x0 - x:x1 - x]
    reg = frame[y0:y1, x0:x1]
    reg[:] = ((pre + reg.astype(np.uint16) * inv) >> 8).astype(np.uint8)


def _fundo_desfocado(fr, W, H):
    """Preenche o quadro W×H com a imagem borrada e escurecida (barato: borra em miniatura)."""
    h, w = fr.shape[:2]
    alvo = W / H
    if w / h > alvo:
        cw = int(h * alvo)
        x0 = (w - cw) // 2
        src = fr[:, x0:x0 + cw]
    else:
        ch = int(w / alvo)
        y0 = (h - ch) // 2
        src = fr[y0:y0 + ch]
    small = cv2.resize(src, (max(8, W // 20), max(8, H // 20)), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 3)
    return (cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR) * 0.55).astype(np.uint8)


def _encaixar(fr, W, H):
    """Vídeo inteiro centralizado sobre fundo desfocado. Retorna (quadro, retângulo do vídeo)."""
    h, w = fr.shape[:2]
    s = min(W / w, H / h)
    nw, nh = int(w * s) // 2 * 2, int(h * s) // 2 * 2
    frame = _fundo_desfocado(fr, W, H)
    x0, y0 = (W - nw) // 2, (H - nh) // 2
    frame[y0:y0 + nh, x0:x0 + nw] = cv2.resize(fr, (nw, nh), interpolation=cv2.INTER_AREA)
    return frame, (x0, y0, nw, nh)


# ---------------------------------------------------------------- zoom
def tempos_destaque(words: list[dict], chaves: set[str], intervalo: float = 4.0) -> list[float]:
    """Quando cada palavra-chave é dita (no máximo uma a cada `intervalo` segundos)."""
    out: list[float] = []
    for w in words:
        if norm(w["w"]) in chaves and (not out or w["s"] - out[-1] >= intervalo):
            out.append(w["s"])
    return out


def _suave(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def zoom_em(t: float, destaques_t: list[float], pulos: list[float], z_max: float = 1.12,
            z_pulo: float = 1.07, subida: float = 0.2, descida: float = 0.35, suave: bool = False) -> float:
    """Fator de zoom no tempo t: alterna nos pulos (disfarça o corte) e aproxima nas palavras-chave.

    Com `suave=True`, adiciona respiração Ken Burns contínua (1.00–1.05x) em trechos estáticos."""
    z = 1.0 + (0.025 * (1.0 - math.cos(2.0 * math.pi * t / 12.0)) if suave else 0.0)
    if pulos and bisect.bisect_right(pulos, t) % 2 == 1:
        z = max(z, z_pulo)
    for td in destaques_t:
        d = t - (td - 0.08)
        if d < 0 or d > 1.3 + descida:
            continue
        f = _suave(d / subida) if d < subida else (1.0 if d < 1.3 else 1.0 - _suave((d - 1.3) / descida))
        z = max(z, 1.0 + (z_max - 1.0) * f)
    return z


def _par(v: float) -> int:
    return int(round(v / 2)) * 2


def _retangulo_zoom(W: int, H: int, z: float, cy: float) -> tuple[int, int, int, int]:
    """Área (largura, altura, x, y) do quadro que vira a tela inteira com zoom `z`.

    Tudo em número par (o ffmpeg arredonda posição ímpar, e a imagem tremia 1 pixel) e a altura sai da
    largura, para a proporção não variar de um quadro para o outro durante a aproximação."""
    cw = min(W, max(2, _par(W / z)))
    ch = min(H, max(2, _par(cw * H / W)))
    x0 = _par((W - cw) / 2)
    y0 = _par(min(max(cy * H - ch * cy, 0), H - ch))
    return cw, ch, min(x0, W - cw), min(y0, H - ch)


def _escala_zoom(W: int, H: int, z: float, cy: float) -> tuple[int, int, int, int]:
    """Zoom pelo ffmpeg: amplia o quadro para (largura, altura) e recorta W×H a partir de (x, y).

    O tamanho do recorte nunca muda (mudar o tamanho do `crop` no meio do vídeo trava ou falha no
    ffmpeg 6, e a imagem pulava); quem muda é a escala, sempre com a mesma proporção."""
    sw = max(W, int(round(W * z / 4)) * 4)
    sh = max(H, _par(sw * H / W))
    return sw, sh, (sw - W) // 2, min(_par((sh - H) * cy), sh - H)


def espacar_pulos(pulos: list[float], minimo: float) -> list[float]:
    """Só as emendas com pelo menos `minimo` segundos desde a última troca de zoom.

    Trocar o zoom em toda emenda de pausa fazia a imagem ficar pulando (nos longos há uma emenda a cada
    poucos segundos); as emendas puladas continuam cortadas, só sem a troca de enquadramento."""
    out, ultimo = [], 0.0
    for t in sorted(pulos):
        if t - ultimo >= minimo:
            out.append(t)
            ultimo = t
    return out


def _aplicar_zoom(frame, z: float, cy: float = 0.42):
    if z <= 1.001:
        return frame
    H, W = frame.shape[:2]
    cw, ch, x0, y0 = _retangulo_zoom(W, H, z, cy)
    return cv2.resize(frame[y0:y0 + ch, x0:x0 + cw], (W, H), interpolation=cv2.INTER_LINEAR)


def pulos_de(segs) -> list[float]:
    """Onde ficam os pulos (emendas) no vídeo sem as pausas."""
    return list(itertools.accumulate(b - a for a, b in segs))[:-1] if segs else []


def _escolher_fundo_loop(cfg: dict, seed: str = "") -> Path | None:
    """Escolhe um vídeo de fundo em loop (`edicao.fundo_video` ou pasta `edicao.fundo_pasta`)."""
    e = (cfg or {}).get("edicao") or {}
    arq = e.get("fundo_video")
    if arq:
        p = Path(arq) if Path(arq).is_absolute() else ROOT / arq
        if p.is_file():
            return p
    pasta = e.get("fundo_pasta")
    if pasta:
        d = Path(pasta) if Path(pasta).is_absolute() else ROOT / pasta
        if d.is_dir():
            exts = {".mp4", ".mov", ".webm", ".mkv"}
            opcoes = sorted(f for f in d.iterdir() if f.is_file() and f.suffix.lower() in exts)
            if opcoes:
                idx = sum(ord(c) for c in (seed or "")) % len(opcoes)
                return opcoes[idx]
    return None


# ---------------------------------------------------------------- render
def render(src: Path, out: Path, offset: float, dur: float, words: list[dict], hook: str, cfg: dict,
           orientacao: str = "vertical", mostrar_gancho: bool = True, segs=None, vinheta: bool = True,
           fps: float | None = None, cartela: tuple[str, str] | None = None,
           destaques: list[dict] | None = None, pulos: list[float] | None = None,
           tarja: tuple[str, str, float] | None = None, cartoes: list[tuple[str, float]] | None = None) -> dict:
    """Gera um trecho editado. `words` com tempos relativos ao início do trecho.

    Com `segs` (de `pausas`), as pausas são cortadas na mesma passada e `words` já vem
    com os tempos novos; `dur` continua sendo a duração original do trecho.
    Com `vinheta`, termina com a vinheta do canal (nos compilados, só na última parte).
    Com `cartela` (título, rodapé), começa com a cartela do capítulo (compilados, do 2º em diante).
    `destaques`: palavras-chave da IA (cor, emoji e zoom). `pulos`: emendas (padrão: as dos `segs`).
    `tarja` (nome, rodapé, início em s no vídeo já sem pausas): quem fala, por `TARJA_S` segundos.
    `cartoes` [(texto, s no vídeo sem pausas)]: cartões de número (curtos), no lugar do gancho por 2,5 s.
    """
    e = cfg["edicao"]
    est = ESTILO[orientacao]
    W, H = est["W"], est["H"]
    info = probe(src)
    w, h = info["w"], info["h"]
    dur = min(dur, info["dur"] - offset)
    fps = fps or (30.0 if info["fps"] > 31 else round(info["fps"], 3))
    paisagem = w > h
    if pulos is None:
        pulos = pulos_de(segs)

    # escolhe o layout
    com_rosto = None
    ts = xs = None
    plano = trilhas = None  # tela dividida: True/False por amostra e a posição das duas pessoas
    crop_w = min(w, int(round(h * 9 / 16 / 2)) * 2)
    layout_cfg = e.get("layout", "auto")
    fundo_loop = _escolher_fundo_loop(cfg, out.stem) if (orientacao == "vertical" and layout_cfg == "split_fundo") else None
    if orientacao == "horizontal":
        layout = "original" if paisagem else "desfocado"
    elif not paisagem:
        layout = "split_fundo" if fundo_loop else "vertical"
    else:
        _avisar(0.0, "procurando os rostos")
        samples = track_faces(src, info, offset, dur, segs=segs, fps=fps)
        com_rosto = sum(1 for a in samples if a[1]) / max(len(samples), 1)
        layout = "rosto" if com_rosto >= 0.6 else "desfocado"
        if fundo_loop:
            layout = "split_fundo"
        elif layout_cfg in ("rosto", "desfocado"):
            layout = layout_cfg
        elif layout_cfg == "dividida" or e.get("tela_dividida", True):
            p = plano_dividido(samples)
            minimo = 1 if layout_cfg == "dividida" else max(1, 0.15 * len(p))  # no automático, 15% do corte
            if sum(p) >= minimo:
                plano, layout = p, "dividida"
                trilhas = trilhas_dupla(samples, plano)
        ts, xs = camera_path(samples, crop_w / w)

    caps = Captions(words, cfg, est, destaques)
    hook_secs = float(e.get("mostrar_gancho_segundos", 3.5)) + (1.5 if orientacao == "horizontal" else 0)
    zoom_ligado = e.get("zoom", True)
    zoom = {"destaques": tempos_destaque(words, caps.chaves) if zoom_ligado else [],
            # nos longos, a troca de zoom nas emendas é mais rara e mais leve (senão a imagem fica pulando)
            "pulos": espacar_pulos(pulos or [], 6.0 if orientacao == "horizontal" else 1.5) if zoom_ligado else [],
            "z_pulo": 1.04 if orientacao == "horizontal" else 1.07,
            "subida": 0.5 if orientacao == "horizontal" else 0.2,
            "descida": 0.6 if orientacao == "horizontal" else 0.35,
            "z_max": 1.08 if orientacao == "horizontal" else 1.12,
            "cy": 0.42 if orientacao == "vertical" else 0.45,
            "suave": bool(e.get("zoom_suave", False))}
    leg_y_fixo = None
    if orientacao == "vertical":
        leg_y_fixo = int(H * 0.66)
        if layout == "split_fundo":
            leg_y_fixo = (H // 2) - 90
        elif layout == "desfocado":
            fg_h = int(round(W * h / w / 2)) * 2
            leg_y_fixo = (H - fg_h) // 2 + fg_h + 40

    # Shorts: vinheta no fim ou selo "Siga @canal" por cima dos últimos segundos (mantém o loop)
    usar_selo = vinheta and orientacao == "vertical" and (e.get("vinheta") or {}).get("curto", "vinheta") == "selo"
    vin = imagem_vinheta(cfg, orientacao) if vinheta and not usar_selo else None
    vin_s = float((e.get("vinheta") or {}).get("segundos", 0)) if vin else 0.0
    cart = imagem_cartela(cfg, orientacao, *cartela) if cartela else None
    cart_s = float(cfg["formatos"].get("compilado", {}).get("cartela_s", 1.5)) if cart else 0.0
    dur_saida = sum(b - a for a, b in segs) if segs else dur
    selo = (imagem_selo(cfg, orientacao), max(0.0, dur_saida - 2.5)) if usar_selo else (None, 0.0)
    audio = _filtro_audio(segs, dur_saida, vin_s, cart_s, e.get("limpar_voz", True))
    extras = []  # imagens que entram e saem no tempo certo: (imagem, x, y, início, fim)
    if tarja and tarja[0].strip():
        ini = max(0.0, min(float(tarja[2]), dur_saida - TARJA_S))
        if dur_saida >= TARJA_S + 1:
            img_t, tx, ty = imagem_tarja(cfg, orientacao, tarja[0].strip(), tarja[1])
            extras.append((img_t, tx, ty, ini, ini + TARJA_S))
    if cartoes and orientacao == "vertical":
        gancho_ate = hook_secs if (hook and mostrar_gancho) else 0.0
        for texto, ini, fim in janelas_cartoes(cartoes, dur_saida, gancho_ate, selo[1] if selo[0] is not None else None):
            img_c, cx, cy = imagem_cartao(cfg, orientacao, texto)
            extras.append((img_c, cx, cy, ini, fim))

    if por_sistema(e.get("render", "python")) == "ffmpeg":
        if layout == "dividida":
            log.info("%s: tela dividida, render em Python", out.name)
        else:
            try:
                info = _render_ffmpeg(src, out, offset, dur, fps, (w, h), est, layout, (ts, xs, crop_w), caps,
                                      hook if mostrar_gancho else None, hook_secs, leg_y_fixo, cfg, segs, com_rosto,
                                      (vin, vin_s), (cart, cart_s), audio, selo, zoom, extras, fundo_loop=fundo_loop)
                if orientacao == "vertical" and hook and mostrar_gancho:
                    _efeito_sem_quebrar(out, cfg)
                return info
            except Exception as ex:  # o render em Python faz o mesmo vídeo, só mais devagar
                log.warning("Render pelo ffmpeg falhou em %s (%s). Refazendo no render em Python.", out.name, ex)

    hook_img = render_hook(hook, cfg, est) if (hook and mostrar_gancho) else None
    logo = _logo_sobreposicao(cfg, orientacao)
    selo_ov = _to_bgra(selo[0]) if selo[0] is not None else None
    extras_py = []  # (sobreposição na largura do quadro, y, início, fim)
    for img_x, ex_x, ex_y, t0, t1 in extras:
        faixa_x = Image.new("RGBA", (W, img_x.height), (0, 0, 0, 0))
        faixa_x.paste(img_x, (ex_x, 0))
        extras_py.append((_to_bgra(faixa_x), ex_y, t0, t1))
    enc = _Escritor(subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
         "-ss", f"{offset:.3f}", "-t", f"{dur:.3f}", "-i", str(src),
         "-map", "0:v", "-map", "1:a?",
         *sistema.args_codificador(e.get("bitrate_video", "8M"), e.get("codificador", "auto")),
         "-pix_fmt", "yuv420p",
         "-af", audio, "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
         "-shortest", "-movflags", "+faststart", str(out)],
        stdin=subprocess.PIPE, bufsize=0))
    thumb = out.with_suffix(".jpg")
    n = n_dupla = n_video = 0
    cap_bg = cv2.VideoCapture(str(fundo_loop)) if (layout == "split_fundo" and fundo_loop is not None) else None
    try:
        if cart is not None:  # cartela do capítulo: entra e sai com fade do preto
            base = np.array(cart)[..., ::-1].astype(np.float32)
            m, borda = int(round(cart_s * fps)), max(1, int(0.25 * fps))
            for i in range(m):
                enc.write((base * min(1.0, (i + 1) / borda, (m - i) / borda)).astype(np.uint8))
                n += 1
        for i, fr in enumerate(_frames(src, w, h, offset, dur, fps, segs=segs)):
            t = i / fps
            dupla = plano is not None and plano[min(int(t * AMOSTRAS_POR_S), len(plano) - 1)]
            if dupla:
                tsd, esq, dir_, altura = trilhas
                Hm = H // 2
                ex, ey = np.interp(t, tsd, esq[:, 0]), np.interp(t, tsd, esq[:, 1])
                dx, dy = np.interp(t, tsd, dir_[:, 0]), np.interp(t, tsd, dir_[:, 1])
                # rosto de cima mais baixo (o gancho fica no topo); o de baixo mais alto (legenda no meio)
                frame = np.vstack([_metade(fr, ex, ey, altura, W, Hm, 0.56),
                                   _metade(fr, dx, dy, altura, W, H - Hm, 0.40)])
                frame[Hm - 3:Hm + 3] = 0  # linha fina separando as duas pessoas
                n_dupla += 1
            elif layout == "split_fundo" and cap_bg is not None:
                Hm = H // 2
                src_top = fr
                if paisagem and ts is not None and xs is not None:
                    cx = float(np.interp(t, ts, xs)) * w
                    x0 = int(min(max(cx - crop_w / 2, 0), w - crop_w))
                    src_top = fr[:, x0:x0 + crop_w]
                sc_t = max(W / src_top.shape[1], Hm / src_top.shape[0])
                bt = cv2.resize(src_top, (int(src_top.shape[1] * sc_t) + 1, int(src_top.shape[0] * sc_t) + 1))
                ty0, tx0 = (bt.shape[0] - Hm) // 2, (bt.shape[1] - W) // 2
                top = np.ascontiguousarray(bt[ty0:ty0 + Hm, tx0:tx0 + W])
                ok_bg, bg = cap_bg.read()
                if not ok_bg:
                    cap_bg.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ok_bg, bg = cap_bg.read()
                if ok_bg and bg is not None:
                    sc_b = max(W / bg.shape[1], (H - Hm) / bg.shape[0])
                    bb = cv2.resize(bg, (int(bg.shape[1] * sc_b) + 1, int(bg.shape[0] * sc_b) + 1))
                    by0, bx0 = (bb.shape[0] - (H - Hm)) // 2, (bb.shape[1] - W) // 2
                    bot = np.ascontiguousarray(bb[by0:by0 + (H - Hm), bx0:bx0 + W])
                else:
                    bot = np.zeros((H - Hm, W, 3), dtype=np.uint8)
                frame = np.vstack([top, bot])
            elif layout in ("rosto", "dividida"):
                cx = float(np.interp(t, ts, xs)) * w
                x0 = int(min(max(cx - crop_w / 2, 0), w - crop_w))
                frame = cv2.resize(fr[:, x0:x0 + crop_w], (W, H), interpolation=cv2.INTER_LINEAR)
            elif layout == "original":
                frame = fr.copy() if (w, h) == (W, H) else cv2.resize(fr, (W, H), interpolation=cv2.INTER_AREA)
            elif layout == "vertical":
                scale = max(W / w, H / h)
                big = cv2.resize(fr, (int(w * scale) + 1, int(h * scale) + 1))
                y0, x0 = (big.shape[0] - H) // 2, (big.shape[1] - W) // 2
                frame = np.ascontiguousarray(big[y0:y0 + H, x0:x0 + W])
            else:  # desfocado: vídeo inteiro no meio, fundo borrado
                frame, _ = _encaixar(fr, W, H)
            if not dupla and (zoom["destaques"] or zoom["pulos"] or zoom.get("suave")):
                frame = _aplicar_zoom(frame, zoom_em(t, zoom["destaques"], zoom["pulos"], z_max=zoom["z_max"],
                                                     z_pulo=zoom.get("z_pulo", 1.07), subida=zoom.get("subida", 0.2),
                                                     descida=zoom.get("descida", 0.35), suave=zoom.get("suave", False)),
                                      zoom["cy"])
            if logo is not None:
                _blend(frame, *logo)
            if hook_img is not None and t < hook_secs:
                _blend(frame, hook_img, est["gancho_y"])
            for ov_x, y_x, t0, t1 in extras_py:
                if t0 <= t < t1:
                    _blend(frame, ov_x, y_x)
            cap = caps.at(t)
            if cap is not None:
                if dupla:  # legenda na linha do meio
                    y = H // 2 - caps.faixa - (cap.h - caps.faixa) // 2
                elif leg_y_fixo is not None:
                    y = leg_y_fixo - caps.faixa
                else:
                    y = H - cap.h - 50
                _blend(frame, cap, y)
            if selo_ov is not None and t >= selo[1]:
                _blend(frame, selo_ov, est["gancho_y"])
            enc.write(frame)
            n += 1
            n_video += 1
            if n_video % 15 == 0:
                _avisar(n_video / max(dur_saida * fps, 1))
        if vin is not None and n:  # vinheta: entra com fade a partir do preto
            base = np.array(vin)[..., ::-1].astype(np.float32)
            for i in range(int(round(vin_s * fps))):
                enc.write((base * min(1.0, (i + 1) / (0.4 * fps))).astype(np.uint8))
                n += 1
    finally:
        if cap_bg is not None:
            cap_bg.release()
        enc.close()
        enc.proc.wait()
    if enc.proc.returncode != 0 or enc.erro or n == 0:
        raise RuntimeError(f"ffmpeg falhou ao gerar {out.name}")
    escolher_miniatura(out, thumb, est["thumb"], hook_secs if hook_img is not None else 3.5)
    if orientacao == "vertical" and hook_img is not None:
        _efeito_sem_quebrar(out, cfg)
    log.info("Trecho renderizado: %s (%s, %s, %d quadros)", out.name, orientacao, layout, n)
    return {"layout": layout, "rosto_visivel": None if com_rosto is None else round(com_rosto, 2),
            "duracao": round(n / fps, 1), "thumb": str(thumb) if thumb.exists() else None,
            "dividida": round(n_dupla / n_video, 2) if plano is not None and n_video else 0.0}


def _filtro_audio(segs, dur_saida: float, silencio_final: float = 0.0, atraso: float = 0.0,
                  limpar_voz: bool = True) -> str:
    """Áudio sem as pausas, com a voz tratada e normalizada.

    - limpar_voz: tira o grave de mesa e ar-condicionado (highpass) e nivela fala baixa e alta
      (compressor), o que iguala podcasts de estúdios diferentes num compilado;
    - fade curto no começo e no fim de cada trecho, para não estalar na emenda entre partes;
    - atraso: silêncio no começo (durante a cartela do capítulo);
    - com vinheta, completa com silêncio até o fim do vídeo.
    """
    af = [f"aselect='{_expr_segs(segs)}'", "asetpts=N/SR/TB"] if segs else []
    if limpar_voz:
        af += ["highpass=f=80", "acompressor=threshold=-18dB:ratio=3:attack=15:release=150"]
    af += ["loudnorm=I=-14:TP=-1.5:LRA=11", "afade=t=in:st=0:d=0.15",
           f"afade=t=out:st={max(dur_saida - 0.2, 0):.3f}:d=0.2"]
    if atraso > 0:
        # o asetpts refaz os tempos: sem ele o adelay às vezes vira um buraco no tempo do áudio,
        # e na hora de juntar as partes o áudio do capítulo anda 1,5 s para trás
        af += [f"adelay=delays={round(atraso * 1000)}:all=1", "asetpts=N/SR/TB"]
    if silencio_final > 0:
        af.append("apad")
    return ",".join(af)


def _comandos_zoom(dur_saida: float, fps: float, zoom: dict, W: int, H: int) -> list[str]:
    """Comandos para o ffmpeg mudar o recorte do zoom ao longo do vídeo (só quando o zoom muda)."""
    if not (zoom["destaques"] or zoom["pulos"] or zoom.get("suave")):
        return []
    linhas, ultimo = [], None
    for i in range(int(dur_saida * fps) + 2):
        t = i / fps
        z = zoom_em(t, zoom["destaques"], zoom["pulos"], z_max=zoom["z_max"], z_pulo=zoom.get("z_pulo", 1.07),
                    subida=zoom.get("subida", 0.2), descida=zoom.get("descida", 0.35), suave=zoom.get("suave", False))
        ret = _escala_zoom(W, H, max(z, 1.0), zoom["cy"])
        if ret != ultimo:  # um comando só quando o enquadramento muda de verdade
            sw, sh, x0, y0 = ret
            linhas.append(f"{t:.4f} scale@zoom w {sw}, scale@zoom h {sh}, crop@zoom x {x0}, crop@zoom y {y0};")
            ultimo = ret
    return linhas if len(linhas) > 1 else []


def _render_ffmpeg(src: Path, out: Path, offset: float, dur: float, fps: float, tam: tuple, est: dict, layout: str,
                   camera: tuple, caps: Captions, hook: str | None, hook_secs: float, leg_y_fixo: int | None,
                   cfg: dict, segs, com_rosto, vinheta=(None, 0.0), cartela=(None, 0.0), audio: str = "",
                   selo=(None, 0.0), zoom: dict | None = None, extras=(), fundo_loop: Path | None = None) -> dict:
    """Mesma edição do render em Python, mas feita inteira pelo ffmpeg (Linux).

    Os quadros não passam pelo Python: o ffmpeg recorta, redimensiona, aproxima (zoom), sobrepõe
    gancho e legenda e manda para o codificador. Gancho e legenda são as mesmas imagens do Pillow,
    então o visual é idêntico; a legenda vira uma sequência de imagens com tempo (concat).
    """
    e = cfg["edicao"]
    w, h = tam
    W, H = est["W"], est["H"]
    ts, xs, crop_w = camera
    dur_saida = sum(b - a for a, b in segs) if segs else dur
    vin, vin_s = vinheta
    cart, cart_s = cartela
    tmp = out.with_name(out.stem + "_tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        # vídeo: tempo (fps + pausas) e layout
        vf = _vf_tempo(fps, segs)
        if layout == "rosto":
            linhas, ultimo = [], None
            for i in range(int(dur_saida * fps) + 2):
                t = i / fps
                cx = float(np.interp(t, ts, xs)) * w
                x0 = int(min(max(cx - crop_w / 2, 0), w - crop_w))
                if x0 != ultimo:
                    linhas.append(f"{t:.4f} crop@cam x {x0};")
                    ultimo = x0
            (tmp / "camera.cmd").write_text("\n".join(linhas), encoding="utf-8")
            vf += [f"sendcmd=f='{tmp / 'camera.cmd'}'",
                   f"crop@cam={crop_w}:{h}:{linhas[0].split()[-1].rstrip(';')}:0",
                   f"scale={W}:{H}:flags=bilinear"]
        elif layout == "original":
            vf += [] if (w, h) == (W, H) else [f"scale={W}:{H}:flags=area"]
        elif layout == "vertical":
            vf += [f"scale={W}:{H}:force_original_aspect_ratio=increase", f"crop={W}:{H}"]
        elif layout == "split_fundo" and fundo_loop is not None:
            if w > h and ts is not None and xs is not None:
                linhas, ultimo = [], None
                for i in range(int(dur_saida * fps) + 2):
                    t = i / fps
                    cx = float(np.interp(t, ts, xs)) * w
                    x0 = int(min(max(cx - crop_w / 2, 0), w - crop_w))
                    if x0 != ultimo:
                        linhas.append(f"{t:.4f} crop@cam x {x0};")
                        ultimo = x0
                (tmp / "camera.cmd").write_text("\n".join(linhas), encoding="utf-8")
                vf += [f"sendcmd=f='{tmp / 'camera.cmd'}'",
                       f"crop@cam={crop_w}:{h}:{linhas[0].split()[-1].rstrip(';')}:0"]
            vf += [f"scale={W}:{H // 2}:force_original_aspect_ratio=increase", f"crop={W}:{H // 2}"]
        else:  # desfocado: vídeo inteiro no meio, fundo borrado e escurecido
            if w / h > W / H:
                cw, ch = int(h * W / H) // 2 * 2, h
            else:
                cw, ch = w, int(w * H / W) // 2 * 2
            s = min(W / w, H / h)
            nw, nh = int(w * s) // 2 * 2, int(h * s) // 2 * 2
            vf += [f"split[a][b];[a]crop={cw}:{ch},scale={max(8, W // 20)}:{max(8, H // 20)}:flags=area,"
                   f"gblur=sigma=3,scale={W}:{H}:flags=bilinear,colorchannelmixer=rr=.55:gg=.55:bb=.55[fundo];"
                   f"[b]scale={nw}:{nh}:flags=area[frente];[fundo][frente]overlay={(W - nw) // 2}:{(H - nh) // 2}"]
        # zoom: o recorte do quadro pronto muda de tamanho (palavras-chave e emendas das pausas)
        cmds = _comandos_zoom(dur_saida, fps, zoom, W, H) if zoom else []
        if cmds:
            (tmp / "zoom.cmd").write_text("\n".join(cmds), encoding="utf-8")
            vf += [f"sendcmd=f='{tmp / 'zoom.cmd'}'", f"scale@zoom={W}:{H}:eval=frame:flags=bilinear",
                   f"crop@zoom={W}:{H}:0:0"]
        vf.append("format=yuv420p")
        entradas = ["-ss", f"{offset:.3f}", "-t", f"{dur:.3f}", "-i", str(src)]
        if layout == "split_fundo" and fundo_loop is not None:
            entradas += ["-stream_loop", "-1", "-t", f"{dur_saida:.3f}", "-i", str(fundo_loop)]
            grafo = (f"[0:v]{','.join(vf)}[top];"
                     f"[1:v]fps={fps},scale={W}:{H // 2}:force_original_aspect_ratio=increase,"
                     f"crop={W}:{H // 2},format=yuv420p[bot];"
                     f"[top][bot]vstack=inputs=2[v0]")
            atual, n_ent = "v0", 2
        else:
            grafo = f"[0:v]{','.join(vf)}[v0]"
            atual, n_ent = "v0", 1

        # logo do canal: o vídeo inteiro, por baixo do gancho e da legenda
        logo = imagem_logo(cfg, "vertical" if H > W else "horizontal")
        if logo:
            img, lx, ly = logo
            img.save(tmp / "logo.png")
            entradas += ["-loop", "1", "-framerate", str(fps), "-i", str(tmp / "logo.png")]
            grafo += f";[{atual}][{n_ent}:v]overlay={lx}:{ly}:shortest=1[v{n_ent}]"
            atual, n_ent = f"v{n_ent}", n_ent + 1

        # gancho: uma imagem só, mostrada nos primeiros segundos
        if hook:
            imagem_gancho(hook, cfg, est).save(tmp / "gancho.png", compress_level=1)
            entradas += ["-loop", "1", "-t", f"{hook_secs:.3f}", "-framerate", str(fps), "-i", str(tmp / "gancho.png")]
            grafo += f";[{atual}][{n_ent}:v]overlay=0:{est['gancho_y']}:eof_action=pass[v{n_ent}]"
            atual, n_ent = f"v{n_ent}", n_ent + 1

        # tarja de quem fala e cartões de número: entram e saem com fade (transparência), por baixo da legenda
        for k, (img_x, ex_x, ex_y, t0, t1) in enumerate(extras):
            img_x.save(tmp / f"extra_{k}.png", compress_level=1)
            entradas += ["-loop", "1", "-t", f"{t1:.3f}", "-framerate", str(fps), "-i", str(tmp / f"extra_{k}.png")]
            grafo += (f";[{n_ent}:v]format=rgba,fade=t=in:st={t0:.3f}:d=0.25:alpha=1,"
                      f"fade=t=out:st={max(t1 - 0.25, t0):.3f}:d=0.25:alpha=1[ex{k}];"
                      f"[{atual}][ex{k}]overlay={ex_x}:{ex_y}:eof_action=pass[v{n_ent}]")
            atual, n_ent = f"v{n_ent}", n_ent + 1

        # legenda: cada estado (bloco + palavra destacada) vira uma imagem, com a duração certa
        estados = caps.estados()
        if estados:
            imgs = {}
            for _, _, j, k in estados:
                if (j, k) not in imgs:
                    imgs[(j, k)] = caps.imagem(caps.blocks[j], k)
            alt = max(i.height for i in imgs.values())
            vazio = tmp / "vazio.png"
            Image.new("RGBA", (W, alt), (0, 0, 0, 0)).save(vazio, compress_level=1)
            arqs = {}
            for (j, k), img in imgs.items():
                tela = Image.new("RGBA", (W, alt), (0, 0, 0, 0))
                # vertical: topo fixo; horizontal: base fixa (50 px acima do fim do quadro)
                tela.paste(img, (0, 0 if leg_y_fixo is not None else alt - img.height))
                arqs[(j, k)] = tmp / f"leg_{j}_{k}.png"
                tela.save(arqs[(j, k)], compress_level=1)
            lista, t = ["ffconcat version 1.0"], 0.0
            for a, b, j, k in estados:
                if a > t + 1e-3:
                    lista += [f"file '{vazio}'", f"duration {a - t:.4f}"]
                lista += [f"file '{arqs[(j, k)]}'", f"duration {b - max(a, t):.4f}"]
                t = max(t, b)
            lista += [f"file '{vazio}'", f"duration {max(dur_saida - t, 0) + 1:.4f}", f"file '{vazio}'"]
            (tmp / "legenda.txt").write_text("\n".join(lista), encoding="utf-8")
            y = leg_y_fixo - caps.faixa if leg_y_fixo is not None else H - alt - 50
            entradas += ["-f", "concat", "-safe", "0", "-i", str(tmp / "legenda.txt")]
            grafo += f";[{n_ent}:v]setpts=PTS-STARTPTS[leg];[{atual}][leg]overlay=0:{y}:eof_action=pass[v{n_ent}]"
            atual, n_ent = f"v{n_ent}", n_ent + 1

        # selo "Siga @canal" por cima dos últimos segundos (Shorts sem vinheta)
        if selo[0] is not None:
            selo[0].save(tmp / "selo.png", compress_level=1)
            entradas += ["-loop", "1", "-t", f"{dur_saida:.3f}", "-framerate", str(fps), "-i", str(tmp / "selo.png")]
            grafo += (f";[{atual}][{n_ent}:v]overlay=0:{est['gancho_y']}:enable='gte(t,{selo[1]:.3f})'"
                      f":eof_action=pass[v{n_ent}]")
            atual, n_ent = f"v{n_ent}", n_ent + 1

        # vinheta: emendada no fim, com fade a partir do preto; o áudio ganha silêncio (apad)
        if vin is not None:
            vin.save(tmp / "vinheta.png", compress_level=1)
            entradas += ["-loop", "1", "-t", f"{vin_s:.3f}", "-framerate", str(fps), "-i", str(tmp / "vinheta.png")]
            grafo += (f";[{n_ent}:v]format=yuv420p,setsar=1,fade=t=in:st=0:d=0.4[vin];[{atual}]setsar=1[base];"
                      f"[base][vin]concat=n=2:v=1:a=0[v{n_ent}]")
            atual, n_ent = f"v{n_ent}", n_ent + 1

        # cartela do capítulo: emendada no começo (as sobreposições acima já estão no tempo do trecho)
        if cart is not None:
            cart.save(tmp / "cartela.png", compress_level=1)
            entradas += ["-loop", "1", "-t", f"{cart_s:.3f}", "-framerate", str(fps), "-i", str(tmp / "cartela.png")]
            grafo += (f";[{n_ent}:v]format=yuv420p,setsar=1,fade=t=in:st=0:d=0.25,"
                      f"fade=t=out:st={max(cart_s - 0.25, 0):.3f}:d=0.25[cart];[{atual}]setsar=1[base2];"
                      f"[cart][base2]concat=n=2:v=1:a=0[v{n_ent}]")
            atual, n_ent = f"v{n_ent}", n_ent + 1

        (tmp / "grafo.txt").write_text(grafo, encoding="utf-8")
        cmd = ["ffmpeg", "-y", "-v", "error", *entradas, *sistema.args_filtro_arquivo(tmp / "grafo.txt"),
               "-map", f"[{atual}]", "-map", "0:a?", "-t", f"{dur_saida + vin_s + cart_s:.3f}",
               *sistema.args_codificador(e.get("bitrate_video", "8M"), e.get("codificador", "auto")),
               "-pix_fmt", "yuv420p", "-r", str(fps),
               "-af", audio, "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
               "-movflags", "+faststart", "-progress", "pipe:1", "-nostats", str(out)]
        total_s = max(dur_saida + vin_s + cart_s, 0.1)
        with open(tmp / "erros.txt", "w+", encoding="utf-8", errors="replace") as erros:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=erros, text=True)
            _avisar(0.0)
            for linha in proc.stdout:  # "out_time_us=12345678" a cada ~0,5 s
                if linha.startswith("out_time_us="):
                    try:
                        _avisar(int(linha.split("=", 1)[1]) / 1e6 / total_s)
                    except ValueError:
                        pass
            proc.wait()
            erros.seek(0)
            stderr = erros.read()
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg falhou ao gerar {out.name}: {stderr[-500:]}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    thumb = out.with_suffix(".jpg")
    duracao = probe(out)["dur"]
    escolher_miniatura(out, thumb, est["thumb"], hook_secs if hook else 3.5, duracao)
    log.info("Trecho renderizado (ffmpeg): %s (%s, %d quadros)", out.name, layout, round(duracao * fps))
    return {"layout": layout, "rosto_visivel": None if com_rosto is None else round(com_rosto, 2),
            "duracao": round(duracao, 1), "thumb": str(thumb) if thumb.exists() else None, "dividida": 0.0}


def juntar(partes: list[Path], out: Path):
    """Junta trechos já editados (mesmo formato e codec) sem recodificar."""
    lista = out.with_suffix(".txt")
    lista.write_text("".join(f"file '{p}'\n" for p in partes), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lista),
                    "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
    lista.unlink(missing_ok=True)


# ---------------------------------------------------------------- miniaturas (vídeos longos)
def _quadro(video: Path, t: float, W: int = 1280, H: int = 720):
    vf = f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2"
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", str(video), "-frames:v", "1",
                            "-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if len(r.stdout) < W * H * 3:
        return None
    return np.frombuffer(r.stdout[:W * H * 3], np.uint8).reshape(H, W, 3).copy()


def _compor_miniatura(fr, texto: str, rosto, cfg: dict, variante: int) -> Image.Image:
    """Quadro + texto grande do lado oposto ao rosto, com fundo escurecido para ler bem."""
    W, H = 1280, 720
    img = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
    lado = ("esquerda" if rosto[0] >= 0.5 else "direita") if rosto else ("esquerda" if variante % 2 else "direita")
    if rosto:  # aproxima e empurra o rosto para o lado oposto ao texto: rosto grande chama mais atenção
        z = 1.35
        cw, ch = W / z, H / z
        alvo = 0.70 if lado == "esquerda" else 0.30
        x0 = min(max(rosto[0] * W - alvo * cw, 0), W - cw)
        y0 = min(max(rosto[1] * H - 0.42 * ch, 0), H - ch)
        img = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.LANCZOS)
    alcance = W * 0.62
    xs = np.arange(W, dtype=np.float32)
    dist = xs if lado == "esquerda" else (W - 1 - xs)
    alfa = np.clip(1 - dist / alcance, 0, 1) * 215
    mascara = Image.fromarray(np.repeat(alfa[None, :], H, axis=0).astype(np.uint8), "L")
    img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, mascara)
    palavras = (texto or "").upper().split()
    if not palavras:
        return img
    caminho = caminho_fonte(cfg["edicao"].get("fonte"))
    larg = int(W * 0.5)
    rascunho = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for tam in range(132, 56, -6):
        font = _font(caminho, tam)
        linhas = _wrap(rascunho, palavras, font, larg)
        maior = max(rascunho.textlength(" ".join(x for _, x in ln), font=font) for ln in linhas)
        if len(linhas) <= 3 and maior <= larg * 1.06:
            break
    d = ImageDraw.Draw(img)
    lh = int(tam * 1.1)
    y = (H - lh * len(linhas)) // 2
    x0 = 52 if lado == "esquerda" else W - 52 - larg
    destaque = 0 if variante != 2 else len(linhas) - 1  # uma linha em amarelo, que muda entre as opções
    for li, ln in enumerate(linhas):
        cor = (255, 212, 0) if li == destaque else (255, 255, 255)
        d.text((x0, y + li * lh), " ".join(x for _, x in ln), font=font, fill=cor,
               stroke_width=max(4, tam // 14), stroke_fill=(0, 0, 0))
    return img


def miniaturas(trechos: list[tuple[Path, float, float]], texto: str, cfg: dict, base: Path, n: int = 3) -> list[str]:
    """Até `n` opções de miniatura 1280×720 para um vídeo longo.

    `trechos`: (arquivo, início, duração) de onde tirar os quadros — o vídeo original, sem
    legenda. Escolhe quadros nítidos com rosto grande, em momentos diferentes.
    """
    total = sum(d for _, _, d in trechos)
    if total <= 0 or n <= 0:
        return []
    pontos = []
    for k in range(18):
        alvo, acc = total * (0.05 + 0.9 * k / 17), 0.0
        for arq, off, d in trechos:
            if alvo <= acc + d:
                pontos.append((arq, off + alvo - acc, alvo))
                break
            acc += d
    det = _detector(640, 360) if FACE_MODEL.exists() else None
    cands = []
    for arq, t_arq, t_corte in pontos:
        fr = _quadro(arq, t_arq)
        if fr is None:
            continue
        cinza = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        rosto = None
        if det is not None:
            _, faces = det.detect(cv2.resize(fr, (640, 360)))
            if faces is not None and len(faces):
                f = max(faces, key=lambda f: f[2] * f[3])
                rosto = ((f[0] + f[2] / 2) / 640, (f[1] + f[3] / 2) / 360, f[2] / 640, f[3] / 360)
        cands.append({"t": t_corte, "fr": fr, "rosto": rosto, "brilho": float(cinza.mean()),
                      "nitidez": float(cv2.Laplacian(cinza, cv2.CV_64F).var())})
    if not cands:
        return []
    max_nit = max(c["nitidez"] for c in cands) or 1.0
    for c in cands:
        area = c["rosto"][2] * c["rosto"][3] if c["rosto"] else 0.0
        c["nota"] = 2 * min(area / 0.06, 1.5) + c["nitidez"] / max_nit - (0.7 if c["brilho"] < 45 else 0)
    escolhidos: list[dict] = []
    for c in sorted(cands, key=lambda c: -c["nota"]):
        if all(abs(c["t"] - x["t"]) >= total * 0.12 for x in escolhidos):
            escolhidos.append(c)
        if len(escolhidos) == n:
            break
    out = []
    for k, c in enumerate(escolhidos, 1):
        caminho = base.parent / f"{base.name}_mini{k}.jpg"
        _compor_miniatura(c["fr"], texto, c["rosto"], cfg, k).save(caminho, "JPEG", quality=90, optimize=True)
        out.append(str(caminho))
    return out


# ---------------------------------------------------------------- pausas
def pausas(dur: float, words: list[dict], pausa_max: float = 0.35) -> tuple[list, list[dict], float] | None:
    """Calcula os trechos sem silêncios longos (jump cuts), que o `render` corta na mesma passada.

    `words` tem tempos relativos ao início do trecho. Pausas maiores que `pausa_max`
    viram pausas de `pausa_max`. Retorna (trechos mantidos, palavras com novos tempos, duração)
    ou None quando quase não há o que cortar.
    """
    if len(words) < 2:
        return None
    meia = pausa_max / 2
    segs = [[max(0.0, words[0]["s"] - meia), words[0]["e"]]]
    for w in words[1:]:
        if w["s"] - segs[-1][1] > pausa_max:
            segs[-1][1] += meia
            segs.append([w["s"] - meia, w["e"]])
        else:
            segs[-1][1] = max(segs[-1][1], w["e"])
    segs[-1][1] = min(dur, segs[-1][1] + 0.4)
    novo_total = sum(b - a for a, b in segs)
    if dur - novo_total < 1.0:
        return None  # menos de 1 s de pausa: não vale cortar

    novas, acumulado, k = [], 0.0, 0
    inicios = []
    for a, b in segs:
        inicios.append(acumulado)
        acumulado += b - a
    for w in words:
        while k + 1 < len(segs) and w["s"] >= segs[k + 1][0]:
            k += 1
        a = segs[k][0]
        novas.append({**w, "s": max(0.0, w["s"] - a + inicios[k]), "e": max(0.0, w["e"] - a + inicios[k])})

    log.info("Pausas: %.1fs → %.1fs (%d cortes)", dur, novo_total, len(segs) - 1)
    return segs, novas, novo_total


def segmentos_sem_pausa(words: list[dict], dur: float, pausa_max: float = 0.35):
    """Igual a `pausas`, com os argumentos na ordem antiga."""
    return pausas(dur, words, pausa_max)


def aplicar_exclusoes(dur: float, words: list[dict], segs: list | None,
                      exclusoes: list[tuple[float, float]], offset_ep: float = 0.0) -> tuple[list, list[dict], float] | None:
    """Remove trechos internos (`exclusoes`, relativos a `0..dur`) de `segs` e remapeia `words`.

    Preserva compatibilidade com `segs` já gerados por `pausas` (ambos usam o espaço `0..dur` do trecho).
    """
    exc = sorted((max(0.0, float(a)), min(dur, float(b))) for a, b in exclusoes if b > a)
    if not exc:
        return None
    base = [list(s) for s in segs] if segs else [[0.0, dur]]
    for ea, eb in exc:
        prox = []
        for sa, sb in base:
            if eb <= sa or ea >= sb:
                prox.append([sa, sb])
            else:
                if sa < ea - 0.05:
                    prox.append([sa, ea])
                if eb + 0.05 < sb:
                    prox.append([eb, sb])
        base = prox
    if not base:
        return None
    novo_total = sum(b - a for a, b in base)
    inicios, acc = [], 0.0
    for a, b in base:
        inicios.append(acc)
        acc += b - a
    novas = []
    for w in words:
        t_orig = (w["o"] - offset_ep) if "o" in w else w["s"]
        d_w = max(0.05, w["e"] - w["s"])
        for k, (sa, sb) in enumerate(base):
            if sa - 0.05 <= t_orig <= sb + 0.05:
                s_novo = max(0.0, t_orig - sa + inicios[k])
                novas.append({**w, "s": s_novo, "e": s_novo + d_w})
                break
    return base, novas, novo_total
