"""Vídeo de venda 9:16 (1080x1920, ~20 s) montado localmente com o material REAL do produto.

Voz (edge-tts, sem silêncio nas pontas) + cenas do vídeo do anúncio e fotos + legenda palavra a
palavra com cores + tarjas de prova social (dados reais) + preço com valor por unidade + efeitos
sonoros gerados no ffmpeg. Nada de imagem gerada por IA: o produto aparece como ele é.

Três formatos, um por gancho (para os 3 vídeos serem diferentes de verdade):
  frenetico  cortes rápidos em tela cheia (gancho de dor/erro)
  split      tela dividida: vídeo do anúncio em cima, fotos embaixo (gancho de preço)
  vitrine    abre com as estrelas/avaliações e começa em outro ponto do anúncio (gancho de prova social)

Áreas seguras (os botões das redes cobrem o resto): tarjas e preço em y 210–520; legenda e chamada
em y 1180–1490, com margem maior à direita. Saída: <pasta do produto>/video-gancho<N>.mp4
"""
from __future__ import annotations

import asyncio
import json
import re
import subprocess
import unicodedata
from pathlib import Path

W, H, FPS = 1080, 1920, 30
MODOS = ("frenetico", "split", "vitrine")
NOMES_MODO = {"frenetico": "cortes rápidos", "split": "tela dividida", "vitrine": "prova social"}
INICIO_ACAO = 2.4      # os primeiros segundos do anúncio costumam ser cartão de título: entra direto na ação

# cores no formato do ASS (&HBBGGRR&)
VERDE, VERMELHO, AMARELO, AMBAR = "&H0076E600&", "&H00303BFF&", "&H0000D6FF&", "&H0023A6F5&"


def _ffmpeg(*args: str) -> None:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"ffmpeg falhou: {r.stderr[-600:]}")


def _duracao(arq: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(arq)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


# ---------------------------------------------------------------- voz
async def _falar(texto: str, voz: str, velocidade: str, saida: Path) -> list[tuple[float, float, str]]:
    import edge_tts
    com = edge_tts.Communicate(texto, voz, rate=velocidade, boundary="WordBoundary")
    palavras = []
    with open(saida, "wb") as fh:
        async for ch in com.stream():
            if ch["type"] == "audio":
                fh.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                palavras.append((ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]))
    return palavras


def recorte_fala(palavras: list[tuple], dur: float) -> tuple[float, float]:
    """Onde a fala começa e termina de verdade (o TTS deixa silêncio nas duas pontas)."""
    if not palavras:
        return 0.0, dur
    return max(0.0, palavras[0][0] - 0.04), min(dur, palavras[-1][1] + 0.12)


def sintetizar(falas: list[str], voz: str, velocidade: str, pasta: Path, pausa: float = 0.07):
    """Uma locução por fala, sem silêncio nas pontas. Retorna (trechos, audio): trechos = [{inicio, fim, palavras}].
    Os horários das palavras são corrigidos pelo recorte, para a legenda continuar em sincronia."""
    pasta.mkdir(parents=True, exist_ok=True)
    trechos, t, partes = [], 0.0, []
    for i, fala in enumerate(falas):
        mp3 = pasta / f"voz{i}.mp3"
        pal = asyncio.run(_falar(fala, voz, velocidade, mp3))
        ini, fim = recorte_fala(pal, _duracao(mp3))
        wav = pasta / f"voz{i}.wav"
        _ffmpeg("-i", str(mp3), "-af",
                f"atrim={ini:.3f}:{fim:.3f},asetpts=PTS-STARTPTS,afade=t=out:st={max(0.0, fim - ini - 0.03):.3f}:d=0.03,"
                f"apad=pad_dur={pausa}", "-ar", "48000", "-ac", "2", str(wav))
        total = _duracao(wav)
        trechos.append({"inicio": t, "fim": t + total,
                        "palavras": [(t + max(0.0, a - ini), t + max(0.0, b - ini), w) for a, b, w in pal]})
        partes.append(wav)
        t += total
    lista = pasta / "vozes.txt"
    lista.write_text("\n".join(f"file '{p.resolve()}'" for p in partes))
    audio = pasta / "voz.wav"
    _ffmpeg("-f", "concat", "-safe", "0", "-i", str(lista), str(audio))
    return trechos, audio


SFX = {   # sons curtos gerados no próprio ffmpeg (sem arquivo externo)
    "pop": ("0.6*sin(2*PI*(700+2500*t)*t)*exp(-28*t)", 0.14),
    "duplo": ("0.5*sin(2*PI*1500*t)*exp(-45*mod(t,0.09))", 0.18),
    "chime": ("0.45*(sin(2*PI*1200*t)+0.6*sin(2*PI*1800*t))*exp(-9*t)", 0.45),
}


def gerar_sfx(pasta: Path) -> dict[str, Path]:
    out = {}
    for nome, (expr, d) in SFX.items():
        arq = pasta / f"sfx_{nome}.wav"
        _ffmpeg("-f", "lavfi", "-i", f"aevalsrc='{expr}':d={d}:s=48000", "-ac", "2", str(arq))
        out[nome] = arq
    return out


# ---------------------------------------------------------------- legenda e tarjas (ASS)
CABECALHO = r"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Fala,Noto Sans Black,84,&H00FFFFFF&,&H00FFFFFF&,&H00000000&,&H96000000&,-1,0,0,0,100,100,0,0,1,8,3,2,70,150,580,1
Style: FalaMeio,Noto Sans Black,78,&H00FFFFFF&,&H00FFFFFF&,&H00000000&,&H96000000&,-1,0,0,0,100,100,0,0,1,8,3,5,60,60,0,1
Style: Tarja,Noto Sans Black,60,&H00FFFFFF&,&H00FFFFFF&,&H00303BFF&,&H78000000&,-1,0,0,0,100,100,0,0,3,22,5,8,50,50,240,1
Style: Card,Noto Sans Black,58,&H001C1818&,&H001C1818&,&H00FFFFFF&,&H78000000&,-1,0,0,0,100,100,0,0,3,22,5,8,50,50,240,1
Style: Preco,Noto Sans Black,150,&H00FFFFFF&,&H00FFFFFF&,&H00006BFF&,&H78000000&,-1,0,0,0,100,100,0,0,3,22,5,8,60,60,232,1
Style: Sub,Noto Sans Black,68,&H001C1818&,&H001C1818&,&H0076E600&,&H78000000&,-1,0,0,0,100,100,0,0,3,20,5,8,60,60,474,1
Style: Cta,Noto Sans Black,56,&H00FFFFFF&,&H00FFFFFF&,&H00221A18&,&H78000000&,-1,0,0,0,100,100,0,0,3,20,4,2,60,140,446,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""

NUMERAIS = {"um", "uma", "dois", "duas", "tres", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze",
            "doze", "treze", "catorze", "quatorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove",
            "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa", "cem", "cento",
            "duzentos", "trezentos", "meia"}
RAIZES_VERMELHO = ("baguncad", "bagunca", "umidade", "erro", "estrag", "mofo", "sujeira", "vaza", "quebr", "perd",
                   "dificil", "ruim", "problema", "chega", "nunca", "aberta", "agora")
RAIZES_AMARELO = ("olha", "segredo", "mil", "avaliac", "estrela", "verdade", "incrivel", "link", "comenta", "nota",
                  "vendid", "compr", "pessoas")
RAIZES_VERDE = ("reais", "real", "barat", "kit", "unidade", "cada", "facil", "organizad", "compensa", "econom",
                "preco", "desconto", "menos")


def _t(s: float) -> str:
    h, m = int(s // 3600), int(s % 3600 // 60)
    return f"{h}:{m:02d}:{s % 60:05.2f}"


def _norm(t: str) -> str:
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^\w]", "", t)


def cor_palavra(palavra: str) -> str:
    """Cor da palavra falada pelo sentido: vermelho = dor, verde = preço/benefício, amarelo = atenção e prova."""
    n = _norm(palavra)
    if n.startswith(RAIZES_VERMELHO):
        return VERMELHO
    if n.startswith(RAIZES_AMARELO):
        return AMARELO
    if any(c.isdigit() for c in n) or n in NUMERAIS or n.startswith(RAIZES_VERDE):
        return VERDE
    return AMARELO


def blocos(palavras: list[tuple], n: int = 3) -> list[list[tuple]]:
    bl = [palavras[i:i + n] for i in range(0, len(palavras), n)]
    if len(bl) > 1 and len(bl[-1]) == 1:          # não deixar uma palavra sozinha no fim
        bl[-1] = [bl[-2].pop(), *bl[-1]]
    return bl


def linhas_fala(trechos: list[dict], estilo: str = "Fala") -> list[str]:
    """Uma linha por palavra falada: a palavra ativa cresce (pop) e ganha cor; as outras ficam brancas."""
    out = []
    for tr in trechos:
        bl = blocos(tr["palavras"])
        for bi, bloco in enumerate(bl):
            fim_bloco = (bl[bi + 1][0][0] if bi + 1 < len(bl) else tr["fim"]) - 0.02
            for i, (ini, _, _) in enumerate(bloco):
                fim = bloco[i + 1][0] if i + 1 < len(bloco) else fim_bloco
                if fim - ini < 0.03:
                    continue
                partes = []
                for j, (_, _, w) in enumerate(bloco):
                    txt = re.sub(r"[{}\\]", "", w).upper()
                    if j == i:
                        partes.append(r"{\c%s\fscx100\fscy100\t(0,70,\fscx116\fscy116)}%s{\r}" % (cor_palavra(w), txt))
                    else:
                        partes.append(txt)
                out.append(f"Dialogue: 0,{_t(ini)},{_t(fim)},{estilo},,0,0,0,,{' '.join(partes)}")
    return out


def _milhar(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def _reais(v: float) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def texto_compras(n: int) -> str:
    if n >= 1000:
        v = n / 1000
        return f"+{v:.0f} MIL COMPRAS NO MÊS PASSADO" if v == int(v) else f"+{v:.1f} MIL COMPRAS NO MÊS PASSADO".replace(".", ",")
    return f"+{n} COMPRAS NO MÊS PASSADO"


def texto_estrelas(nota: float, n: int | None) -> str:
    cheias = max(0, min(5, round(nota)))
    t = r"{\fnInter\c%s}%s{\r} %s" % (AMBAR, "★" * cheias + "☆" * (5 - cheias), f"{nota:.1f}".replace(".", ","))
    return t + (f" · {_milhar(n)} AVALIAÇÕES" if n else "")


def frase_de_review(reviews: list[dict], max_car: int = 62) -> str | None:
    """Uma frase curta de uma avaliação boa, para o balão do formato 'vitrine'."""
    for r in reviews or []:
        if (r.get("estrelas") or 0) < 4:
            continue
        for frase in re.split(r"(?<=[.!?])\s+", r.get("texto") or ""):
            frase = frase.strip().rstrip(".")
            if 18 <= len(frase) <= max_car:
                return frase
    return None


def _quebrar(txt: str, largura: int = 26) -> str:
    linhas, atual = [], ""
    for p in txt.split():
        if len(atual) + len(p) + 1 > largura and atual:
            linhas.append(atual)
            atual = p
        else:
            atual = f"{atual} {p}".strip()
    return r"\N".join(linhas + [atual])


def linhas_tarjas(trechos: list[dict], duracao: float, fatos: dict, modo: str, preco: str, cta: str):
    """Tarjas de prova social (só dados reais), preço, valor por unidade e chamada.
    Retorna (linhas ASS, horários dos efeitos sonoros)."""
    entra = r"{\fad(110,110)\fscx82\fscy82\t(0,140,\fscx100\fscy100)}"
    out, sons = [], {"pop": 0.0}
    nota, n_av = fatos.get("nota"), fatos.get("n_avaliacoes")
    estrelas = texto_estrelas(nota, n_av) if nota else None
    rank = fatos.get("posicao_rank")
    selo = (texto_compras(fatos["compras_mes"]) if fatos.get("compras_mes")
            else (f"#{rank} MAIS VENDIDO NA CATEGORIA" if rank and rank <= 10 else None))

    # 1) gancho (0 a ~3,6 s, no topo): prova social curta para quem assiste sem som
    fim_gancho = min(3.6, trechos[0]["fim"] + 0.4)
    if modo == "vitrine" and estrelas:
        extra = rf"\N#{rank} MAIS VENDIDO NA CATEGORIA" if rank and rank <= 10 else ""
        out.append(f"Dialogue: 1,{_t(0)},{_t(fim_gancho)},Card,,0,0,0,,{entra}{estrelas}{extra}")
    elif selo:
        out.append(f"Dialogue: 1,{_t(0)},{_t(fim_gancho)},Tarja,,0,0,0,,{entra}{selo}")

    # 2) prova (fala 3): estrelas e avaliações; no 'vitrine', uma frase real de avaliação
    if len(trechos) >= 3:
        tr = trechos[-2]
        frase = frase_de_review(fatos.get("reviews")) if modo == "vitrine" else None
        if frase:
            txt = "“" + _quebrar(frase) + "”" + r"\N{\fs38}avaliação de cliente na Amazon"
            out.append(f"Dialogue: 1,{_t(tr['inicio'])},{_t(tr['fim'])},Card,,0,0,0,,{entra}{txt}")
            sons["duplo"] = tr["inicio"]
        elif estrelas:
            out.append(f"Dialogue: 1,{_t(tr['inicio'])},{_t(tr['fim'])},Card,,0,0,0,,{entra}{estrelas}")
            sons["duplo"] = tr["inicio"]

    # 3) preço (fala 4) + valor por unidade quando é kit + chamada
    if preco:
        ini_preco = trechos[-1]["inicio"] + 0.15
        pulo = r"{\fad(120,0)\fscx60\fscy60\t(0,180,\fscx108\fscy108)\t(180,320,\fscx100\fscy100)}"
        out.append(f"Dialogue: 1,{_t(ini_preco)},{_t(duracao)},Preco,,0,0,0,,{pulo}{preco}")
        sons["chime"] = ini_preco
        if fatos.get("preco_unitario") and fatos.get("qtd"):
            out.append(f"Dialogue: 2,{_t(ini_preco + 0.35)},{_t(duracao)},Sub,,0,0,0,,{entra}SAI {_reais(fatos['preco_unitario'])} CADA")
    if cta:
        ini_cta = max(trechos[-1]["inicio"] + 0.15, duracao - 3.5)
        out.append(f"Dialogue: 2,{_t(ini_cta)},{_t(duracao)},Cta,,0,0,0,,{{\\fad(150,0)}}{cta.upper()}")
    return out, sons


def legenda_ass(trechos: list[dict], preco: str, duracao: float, saida: Path, cta: str = "", fatos: dict | None = None,
                modo: str = "frenetico") -> dict:
    """Grava o .ass e devolve os horários dos efeitos sonoros."""
    tarjas, sons = linhas_tarjas(trechos, duracao, fatos or {}, modo, preco, cta)
    falas = linhas_fala(trechos, "FalaMeio" if modo == "split" else "Fala")
    saida.write_text(CABECALHO + "\n".join(falas + tarjas) + "\n", encoding="utf-8")
    return sons


# ---------------------------------------------------------------- escolha de fotos
def escolher_fotos(fotos: list[Path]) -> list[Path]:
    """Mantém a 1ª (foto principal) e tira fotos de medidas/diagramas: fundo quase todo branco com
    traços finos. Fotos de uso (cozinha, mãos, ambiente) têm fundo colorido e ficam."""
    from PIL import Image
    boas = []
    for i, f in enumerate(fotos):
        try:
            im = Image.open(f).convert("RGB").resize((64, 64))
        except Exception:
            continue
        px = list(im.getdata())
        branco = sum(1 for r, g, b in px if min(r, g, b) > 240) / len(px)
        colorido = sum(1 for r, g, b in px if max(r, g, b) - min(r, g, b) > 40) / len(px)
        diagrama = branco >= 0.45 and colorido < 0.15          # muito branco e sem cor = desenho de medidas
        if i == 0 or not diagrama:
            boas.append(f)
    return boas if len(boas) >= 2 else fotos


# ---------------------------------------------------------------- cenas
def _zoom(mov: str, dur: float) -> str:
    return {"in": f"1+0.07*t/{dur:.2f}", "out": f"1.07-0.07*t/{dur:.2f}",
            "punch": "1+0.13*max(0,1-t/0.3)", "pan": "1.05"}[mov]


def _cena_video(anuncio: Path, inicio: float, dur: float, saida: Path, mov: str = "in") -> None:
    """Corte do anúncio com um zoom leve (energia) sem mexer no enquadramento do produto."""
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
          f"scale=w='iw*({_zoom(mov, dur)})':h=-2:eval=frame,crop={W}:{H},fps={FPS},format=yuv420p")
    _ffmpeg("-ss", f"{inicio:.2f}", "-t", f"{dur:.2f}", "-i", str(anuncio), "-an", "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(saida))


def _cena_foto(foto: Path, dur: float, saida: Path, mov: str = "in", w: int = W, h: int = H) -> None:
    """Fundo desfocado + foto inteira com movimento (zoom para dentro, para fora, 'punch' ou deslize lateral)."""
    x = f"(W-w)/2+46*(2*t/{dur:.2f}-1)" if mov == "pan" else "(W-w)/2"
    graf = (f"[0:v]split[a][b];[a]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=40:6[bg];"
            f"[b]scale={int(w * 0.89)}:{int(h * 0.86)}:force_original_aspect_ratio=decrease,"
            f"scale=w='iw*({_zoom(mov, dur)})':h=-2:eval=frame[fg];"
            f"[bg][fg]overlay=x='{x}':y='(H-h)/2',fps={FPS},format=yuv420p")
    _ffmpeg("-loop", "1", "-t", f"{dur:.2f}", "-i", str(foto), "-filter_complex", graf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(saida))


def planejar(trechos: list[dict], alvo_gancho: float = 1.25) -> list[tuple[bool, float, int]]:
    """(usar_video, duração, nº da fala) de cada corte. Os cortes acompanham a fala: um corte novo em cada
    frase, gancho mais picotado, frase da prova alternando vídeo e foto, e o trecho do preço só com fotos."""
    plano = []
    for k, tr in enumerate(trechos):
        d = tr["fim"] - tr["inicio"]
        alvo = alvo_gancho if k == 0 else (1.9 if k == len(trechos) - 1 else 1.6)
        n = max(1, round(d / alvo))
        for j in range(n):
            video = False if k == len(trechos) - 1 else (True if k < 2 else j % 2 == 0)
            plano.append((video, d / n, k))
    return plano


def montar_cenas(trechos: list[dict], anuncio: Path | None, fotos: list[Path], pasta: Path,
                 inicio: float = INICIO_ACAO, alvo_gancho: float = 1.25, punch: bool = False) -> list[Path]:
    dur_anuncio = _duracao(anuncio) if anuncio and anuncio.exists() else 0
    tem_video = dur_anuncio > INICIO_ACAO + 3
    inicio = inicio if inicio < dur_anuncio - 3 else INICIO_ACAO
    saidas, pos, ifoto, ivideo = [], inicio, 0, 0
    movs_foto = ("in", "pan", "out")
    for n, (video, dur, k) in enumerate(planejar(trechos, alvo_gancho)):
        arq = pasta / f"cena{n:02d}.mp4"
        if video and tem_video:
            if pos + dur > dur_anuncio:
                pos = INICIO_ACAO
            _cena_video(anuncio, pos, dur, arq, "punch" if punch and k == 0 else ("in" if ivideo % 2 == 0 else "out"))
            pos += dur + 0.25
            ivideo += 1
        else:
            if not fotos:
                raise RuntimeError("sem fotos nem vídeo do anúncio para montar o vídeo")
            mov = "punch" if (not tem_video and k == 0) else movs_foto[ifoto % 3]
            _cena_foto(fotos[ifoto % len(fotos)], dur, arq, mov)
            ifoto += 1
        saidas.append(arq)
    return saidas


def _concat(cenas: list[Path], saida: Path) -> Path:
    lista = saida.with_suffix(".txt")
    lista.write_text("\n".join(f"file '{c.resolve()}'" for c in cenas))
    _ffmpeg("-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(saida))
    return saida


def montar_split(trechos: list[dict], anuncio: Path, fotos: list[Path], pasta: Path) -> Path:
    """Tela dividida: vídeo do anúncio contínuo em cima, fotos trocando a cada ~1,5 s embaixo."""
    total, hh = trechos[-1]["fim"], 957                       # 957 + 6 (divisória) + 957 = 1920
    topo = pasta / "topo.mp4"
    _ffmpeg("-stream_loop", "-1", "-ss", f"{INICIO_ACAO}", "-i", str(anuncio), "-t", f"{total:.2f}", "-an",
            "-vf", f"scale={W}:{hh}:force_original_aspect_ratio=increase,crop={W}:{hh},fps={FPS},format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(topo))
    n = max(2, round(total / 1.5))
    cenas = []
    for i in range(n):
        arq = pasta / f"baixo{i:02d}.mp4"
        _cena_foto(fotos[i % len(fotos)], total / n, arq, ("in", "pan", "out")[i % 3], W, hh)
        cenas.append(arq)
    baixo = _concat(cenas, pasta / "baixo.mp4")
    mudo = pasta / "mudo.mp4"
    _ffmpeg("-i", str(topo), "-i", str(baixo), "-filter_complex",
            f"[0:v]pad={W}:{hh + 6}:0:0:white[t];[t][1:v]vstack=inputs=2,format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-t", f"{total:.2f}", str(mudo))
    return mudo


# ---------------------------------------------------------------- vídeo final
def gerar(f: dict, falas: list[str], pasta_produto: Path, gancho: int, voz: str, velocidade: str,
          musica: str = "", cta: str = "", fatos: dict | None = None, modo: str | None = None,
          sfx: bool = True) -> Path:
    fatos = fatos or {}
    trab = pasta_produto / f"video-gancho{gancho + 1}-tmp"
    trab.mkdir(exist_ok=True)
    anuncio = pasta_produto / "video_anuncio.mp4"
    fotos = escolher_fotos(sorted((pasta_produto / "fotos").glob("*.jpg")))
    tem_anuncio = anuncio.exists() and _duracao(anuncio) > INICIO_ACAO + 3
    modo = modo or MODOS[gancho % len(MODOS)]
    if modo == "split" and not (tem_anuncio and fotos):
        modo = "frenetico"

    trechos, audio = sintetizar(falas, voz, velocidade, trab)
    duracao = trechos[-1]["fim"]
    preco = _reais(f["snapshot"]["preco"]) if f["snapshot"].get("preco") else ""
    ass = trab / "legenda.ass"
    sons = legenda_ass(trechos, preco, duracao, ass, cta=cta, fatos=fatos, modo=modo)

    if modo == "split":
        mudo = montar_split(trechos, anuncio, fotos, trab)
    else:
        inicio = _duracao(anuncio) * 0.4 if (modo == "vitrine" and tem_anuncio) else INICIO_ACAO
        cenas = montar_cenas(trechos, anuncio if tem_anuncio else None, fotos, trab, inicio=inicio,
                             alvo_gancho=1.0 if modo == "frenetico" else 1.25, punch=(modo == "frenetico"))
        mudo = _concat(cenas, trab / "mudo.mp4")

    saida = pasta_produto / f"video-gancho{gancho + 1}.mp4"
    entradas = ["-i", str(mudo), "-i", str(audio)]
    ass_esc = str(ass).replace("\\", "/").replace(":", r"\:")
    filtros = [f"[0:v]subtitles='{ass_esc}'[v]",
               "[1:a]highpass=f=80,acompressor=threshold=-16dB:ratio=2.5:attack=10:release=120,"
               "loudnorm=I=-14:TP=-1.5:LRA=9[voz]"]
    mix, idx = ["[voz]"], 2
    if musica and Path(musica).exists():
        entradas += ["-stream_loop", "-1", "-i", musica]
        filtros.append(f"[{idx}:a]volume=0.10[mus]")
        mix.append("[mus]")
        idx += 1
    if sfx:
        arquivos = gerar_sfx(trab)
        for nome, quando in sons.items():
            ms = int(quando * 1000)
            entradas += ["-i", str(arquivos[nome])]
            filtros.append(f"[{idx}:a]adelay={ms}|{ms},volume=0.42[s{idx}]")
            mix.append(f"[s{idx}]")
            idx += 1
    filtros.append("".join(mix) + (f"amix=inputs={len(mix)}:duration=first:normalize=0,alimiter=limit=0.9[a]"
                                   if len(mix) > 1 else "anull[a]"))
    _ffmpeg(*entradas, "-filter_complex", ";".join(filtros), "-map", "[v]", "-map", "[a]",
            "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
            "-t", f"{duracao:.2f}", "-movflags", "+faststart", str(saida))
    (pasta_produto / f"video-gancho{gancho + 1}.json").write_text(
        json.dumps({"falas": falas, "duracao": round(duracao, 1), "voz": voz, "modo": modo,
                    "formato": NOMES_MODO[modo]}, ensure_ascii=False, indent=2), encoding="utf-8")
    return saida
