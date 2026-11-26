"""Monta o vídeo dark: roteiro → voz → cenas → efeitos e trilha → ducking → MP4 + miniatura + conferência.

Voz e vídeo ficam guardados POR CENA (`voz/<código>.wav`, `cenas/<código>.mp4`), com um código feito do
conteúdo. Mudar a fala ou a tela de uma cena refaz só ela; as outras são reaproveitadas.
"""
import hashlib
import json
import logging
import re
import subprocess
import time
import unicodedata
from pathlib import Path

import numpy as np

from .. import estado, sistema
from ..config import DATA
from . import cenas, som, voz

log = logging.getLogger("autoclips")

PASTA = DATA / "dark"
INICIO_FALA = 0.25      # a cena aparece um pouco antes da voz
PAUSA = 0.35            # respiro entre cenas
PAUSA_CAPITULO = 0.7    # respiro maior no fim de capítulo
CARTELA = 2.2           # cartela de capítulo (sem fala)
VERSAO_CENAS = "5"      # mude quando o desenho das cenas mudar (invalida o cache)
PESOS = {"voz": 0.45, "cenas": 0.40, "final": 0.15}


class Parado(Exception):
    """O usuário pediu para parar a produção."""


def _slug(txt: str) -> str:
    txt = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", txt.lower()).strip("-")[:50] or "video"


def _codigo(*partes) -> str:
    return hashlib.sha1(json.dumps(partes, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:12]


def plano(roteiro: dict) -> list[dict]:
    """Lista linear de cenas, com as cartelas de capítulo e as marcas de troca de assunto.
    `_pos` = (capítulo, cena) no roteiro, para a tela achar a cena de volta."""
    seq = []
    caps = roteiro["capitulos"]
    for i, cap in enumerate(caps, 1):
        if i > 1:
            seq.append({"tipo": "capitulo", "numero": i, "titulo": cap["titulo"], "fala": "",
                        "_cap": i, "_cap_titulo": cap["titulo"], "_pos": None})
        for j, c in enumerate(cap["cenas"]):
            c = dict(c)
            if i == 1 and j == 0 and c["tipo"] != "abertura":
                c["tipo"] = "abertura"
                c["titulo"] = c.get("titulo") or roteiro.get("titulo_video", "")
            c["_cap"], c["_cap_titulo"], c["_pos"] = i, cap["titulo"], (i - 1, j)
            c["_muda_assunto"] = j == 0 and c["tipo"] != "abertura"
            c["_fim_cap"] = j == len(cap["cenas"]) - 1
            seq.append(c)
    return seq


def estilo(canal: dict | None) -> cenas.Estilo:
    """Estilo das cenas a partir do bloco do canal no config.yaml (cores em #RRGGBB)."""
    canal = canal or {}

    def rgb(h, padrao):
        try:
            h = h.lstrip("#")
            return tuple(int(h[k:k + 2], 16) for k in (0, 2, 4))
        except (AttributeError, ValueError):
            return padrao
    base = cenas.Estilo()
    cores = canal.get("cores") or {}
    fundo = rgb(cores.get("fundo"), base.fundo)
    from ..config import ROOT
    fontes = canal.get("fontes") or {}

    def lista(tipo):  # caminho relativo ao projeto; "arquivo.ttf#Bold" escolhe o peso
        f = fontes.get(tipo)
        return [str(ROOT / f) if f and not Path(f.split("#")[0]).is_absolute() else f] + getattr(base, f"fonte_{tipo}") if f \
            else getattr(base, f"fonte_{tipo}")
    return cenas.Estilo(fundo=fundo, fundo2=rgb(cores.get("fundo2"), tuple(min(255, v + 12) for v in fundo)),
                        texto=rgb(cores.get("texto"), base.texto), apagado=rgb(cores.get("apagado"), base.apagado),
                        destaque=rgb(cores.get("destaque"), base.destaque), alerta=rgb(cores.get("alerta"), base.alerta),
                        canal=canal.get("canal", base.canal), fonte_titulo=lista("titulo"),
                        fonte_texto=lista("texto"), fonte_mono=lista("mono"))


# ---------------------------------------------------------------- voz
def _codigo_voz(c: dict, motor: str, nome_voz: str) -> str:
    return _codigo("voz", motor, nome_voz, c.get("fala", "").strip())


def narrar(seq: list[dict], pasta: Path, motor: str, nome_voz: str, avisar=None) -> tuple[np.ndarray, list[float]]:
    """Gera a fala que falta (cache por cena) e devolve a faixa de voz e a duração de cada cena."""
    (pasta / "voz").mkdir(parents=True, exist_ok=True)
    arquivos, faltam = [], []
    for k, c in enumerate(seq):
        if c["tipo"] == "capitulo" or not c.get("fala", "").strip():
            arquivos.append(None)
            continue
        arq = pasta / "voz" / f"{_codigo_voz(c, motor, nome_voz)}.wav"
        arquivos.append(arq)
        if not arq.exists():
            faltam.append(k)
    if faltam:
        log.info("Voz: %d de %d cenas para gerar", len(faltam), len(arquivos))

        def prog(feitas, total):
            avisar and avisar("voz", feitas / total, f"voz {feitas}/{total}")
        if motor == "chatterbox":
            with estado.esperar_trava("gpu", aviso=lambda: avisar and avisar("voz", 0, "aguardando a placa de vídeo")):
                audios = voz.falar_lote([seq[k]["fala"] for k in faltam], motor, nome_voz, progresso=prog)
        else:
            audios = voz.falar_lote([seq[k]["fala"] for k in faltam], motor, nome_voz, progresso=prog)
        for k, a in zip(faltam, audios):
            voz.salvar(a, arquivos[k])
    avisar and avisar("voz", 1, "voz pronta")

    partes, duracoes = [], []
    for c, arq in zip(seq, arquivos):
        if c["tipo"] == "capitulo":
            bloco = np.zeros(int(CARTELA * voz.TAXA), dtype=np.float32)
        else:
            fala = voz._ler(arq) if arq else np.zeros(int(1.5 * voz.TAXA), dtype=np.float32)
            pausa = PAUSA_CAPITULO if c.get("_fim_cap") else PAUSA
            bloco = np.concatenate([np.zeros(int(INICIO_FALA * voz.TAXA), dtype=np.float32), fala,
                                    np.zeros(int(pausa * voz.TAXA), dtype=np.float32)])
        # arredonda para quadros inteiros, para áudio e vídeo não escorregarem
        q = max(1, round(len(bloco) / voz.TAXA * cenas.FPS))
        alvo = int(q / cenas.FPS * voz.TAXA)
        partes.append(np.pad(bloco, (0, max(0, alvo - len(bloco))))[:alvo])
        duracoes.append(q / cenas.FPS)
    return np.concatenate(partes), duracoes


# ---------------------------------------------------------------- cenas
def _info(c: dict, n_caps: int) -> dict:
    return {"capitulo_n": c["_cap"], "capitulo": c["_cap_titulo"], "capitulos": n_caps, "progresso": 0}


def _visual(c: dict) -> dict:
    """O que aparece na tela (a fala entra porque `frase`/`citacao` sem título mostram a fala)."""
    return {k: v for k, v in c.items() if k not in ("checar", "conferido")}


def _render_cena(c: dict, dur: float, est: cenas.Estilo, info: dict, saida: Path):
    tmp = saida.with_suffix(".parcial.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{cenas.L}x{cenas.A}",
           "-r", str(cenas.FPS), "-i", "-", "-pix_fmt", "yuv420p", *sistema.args_codificador("14M"), str(tmp)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for q in range(round(dur * cenas.FPS)):
            t = q / cenas.FPS
            proc.stdin.write(cenas.quadro(c, t, dur, info, est, t).convert("RGB").tobytes())
    finally:
        proc.stdin.close()
    if proc.wait():
        raise RuntimeError("o ffmpeg falhou ao codificar uma cena")
    tmp.rename(saida)


def desenhar(seq: list[dict], duracoes: list[float], est: cenas.Estilo, pasta: Path, avisar=None,
             parar=None, i2v_cfg: dict | None = None) -> list[Path]:
    """Vídeo de cada cena (só as que mudaram). Devolve os arquivos na ordem."""
    from . import i2v, imagens

    (pasta / "cenas").mkdir(parents=True, exist_ok=True)
    n_caps = max(c["_cap"] for c in seq)
    arquivos = []
    i2v_ativo = bool(i2v_cfg and (i2v_cfg.get("provedor") or "off") != "off")
    so_gancho = True if not i2v_cfg else bool(i2v_cfg.get("apenas_gancho", True))
    for c, d in zip(seq, duracoes):
        info = _info(c, n_caps)
        partes = ["cena", VERSAO_CENAS, _visual(c), d, info, est.__dict__]
        if i2v_ativo and c.get("tipo") in ("abertura", "foto") and (c.get("imagem") or {}).get("arquivo") and (not so_gancho or c.get("_cap") == 1):
            partes.append(f"i2v_{i2v_cfg.get('provedor')}")
        arquivos.append(pasta / "cenas" / f"{_codigo(*partes)}.mp4")
    faltam = [k for k, a in enumerate(arquivos) if not a.exists()]
    log.info("Cenas: %d de %d para desenhar", len(faltam), len(arquivos))
    for n, k in enumerate(faltam):
        if parar and parar():
            raise Parado()
        avisar and avisar("cenas", n / max(1, len(faltam)), f"cena {n + 1}/{len(faltam)}")
        c = seq[k]
        arq_img = (c.get("imagem") or {}).get("arquivo")
        elegivel = i2v_ativo and c.get("tipo") in ("abertura", "foto") and arq_img and (not so_gancho or c.get("_cap") == 1)
        if elegivel:
            caminho_img = imagens.absoluto(arq_img)
            if caminho_img.exists():
                try:
                    i2v.animar_cena_imagem(caminho_img, arquivos[k], duracoes[k], prompt=c.get("busca_imagem") or c.get("fala") or "", i2v_cfg=i2v_cfg)
                    continue
                except Exception as ex:
                    log.warning("I2V na cena %d falhou (%s); usando render padrão.", k, ex)
        _render_cena(c, duracoes[k], est, _info(c, n_caps), arquivos[k])
    avisar and avisar("cenas", 1, "cenas prontas")
    return arquivos


def folha(seq: list[dict], duracoes: list[float], est: cenas.Estilo, caminho: Path, colunas: int = 5):
    """Um quadro de cada cena (a 70% dela), para revisar de relance."""
    from PIL import Image

    n_caps = max(c["_cap"] for c in seq)
    imgs = [cenas.quadro(c, d * 0.7, d, _info(c, n_caps), est, d * 0.7).convert("RGB").resize((480, 270))
            for c, d in zip(seq, duracoes)]
    linhas = (len(imgs) + colunas - 1) // colunas
    f = Image.new("RGB", (480 * colunas, 270 * linhas))
    for i, im in enumerate(imgs):
        f.paste(im, ((i % colunas) * 480, (i // colunas) * 270))
    f.save(caminho, quality=85)


def previa(c: dict, est: cenas.Estilo, n_caps: int = 4, dur: float = 6.0) -> "Image":
    """Quadro final de uma cena, para a tela do editor de roteiro."""
    c = {**c, "_cap": c.get("_cap", 1), "_cap_titulo": c.get("_cap_titulo", "")}
    return cenas.quadro(c, dur * 0.8, dur, _info(c, n_caps), est, dur * 0.8).convert("RGB")


# ---------------------------------------------------------------- som e montagem
def sonorizar(seq: list[dict], duracoes: list[float], pasta: Path, semente: int = 0) -> list[str]:
    """Efeitos + trilha (biblioteca de sons reais, ou sintetizados) + ducking. Devolve os créditos das faixas."""
    total = sum(duracoes)
    eventos, t0 = [], 0.0
    for c, d in zip(seq, duracoes):
        eventos += [(t0 + t, nome) for t, nome in cenas.eventos(c, d)]
        if c["tipo"] == "capitulo":
            eventos.append((t0, "riser"))      # cresce até a cartela
            eventos.append((t0, "rachadura"))  # assinatura do canal na troca de capítulo
        t0 += d
    som.salvar(som.faixa_efeitos(eventos, total, semente), pasta / "efeitos.wav")
    partes, atual, cap_atual = [], 0.0, 1
    for c, d in zip(seq, duracoes):
        if c["_cap"] != cap_atual:
            partes.append(atual)
            atual, cap_atual = 0.0, c["_cap"]
        atual += d
    partes.append(atual)
    musica, creditos = som.trilha_biblioteca(partes, semente)
    som.salvar(musica, pasta / "trilha.wav")
    # trilha nivelada em −20 dB RMS; −14 dB aqui a deixa ~15 dB abaixo da voz (e o ducking abaixa mais quando fala)
    som.ducking(pasta / "voz.wav", pasta / "audio.wav", pasta / "trilha.wav", pasta / "efeitos.wav",
                volume_musica_db=-14)
    return creditos


def juntar(arquivos: list[Path], total: float, est: cenas.Estilo, pasta: Path) -> Path:
    """Junta as cenas + áudio. Grão, vinheta e a barra de progresso do vídeo entram aqui (valem para o todo)."""
    lista = pasta / "cenas.txt"
    lista.write_text("".join(f"file '{a.resolve()}'\n" for a in arquivos), encoding="utf-8")
    cor = "0x%02X%02X%02X" % est.destaque
    filtro = (f"[0:v]noise=alls=7:allf=t,vignette=PI/5[v];color=c={cor}:s={cenas.L}x4:r={cenas.FPS}[b];"
              f"[v][b]overlay=x='-W+W*t/{total:.3f}':y=H-4:shortest=1,format=yuv420p[out]")
    final = pasta / "final.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lista),
                    "-i", str(pasta / "audio.wav"), "-filter_complex", filtro, "-map", "[out]", "-map", "1:a",
                    *sistema.args_codificador("10M"), "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", str(final)], check=True)
    return final


# ---------------------------------------------------------------- conferência
_NUMEROS = set("""um uma dois duas tres quatro cinco seis sete oito nove dez onze doze treze quatorze catorze
quinze dezesseis dezessete dezoito dezenove vinte trinta quarenta cinquenta sessenta setenta oitenta noventa
cem cento duzentos duzentas trezentos quatrocentos quinhentos seiscentos setecentos oitocentos novecentos
mil milhao milhoes bilhao bilhoes trilhao trilhoes por cento zero virgula meio""".split())


def _palavras(t: str) -> list[str]:
    t = unicodedata.normalize("NFKD", (t or "").lower()).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z]+", t)


def conferir(pasta: Path, seq: list[dict], cfg: dict) -> dict:
    """Transcreve a voz gerada e compara com o roteiro, cena por cena (palavra que o Whisper não ouviu =
    pronúncia a conferir). Também junta os fatos que a IA marcou para conferir."""
    res = {"taxa": None, "suspeitas": [], "fatos": [], "erro": ""}
    try:
        from .. import transcribe

        (pasta / "transcricao.json").unlink(missing_ok=True)  # a voz pode ter sido refeita
        with estado.esperar_trava("gpu"):
            tr = transcribe.transcribe(pasta / "voz.wav", cfg)
        ouvido = set(_palavras(" ".join(s["text"] for s in tr["segments"])))
        total = falta = 0
        for c in seq:
            esperado = [w for w in _palavras(c.get("fala", "")) if w not in _NUMEROS and len(w) > 3]
            fora = sorted({w for w in esperado if w not in ouvido})
            total += len(esperado)
            falta += sum(1 for w in esperado if w not in ouvido)
            if fora and c.get("_pos"):
                res["suspeitas"].append({"pos": list(c["_pos"]), "palavras": fora})
        res["taxa"] = round(1 - falta / max(1, total), 3)
    except Exception as ex:  # a conferência nunca impede o vídeo de sair
        res["erro"] = str(ex)
    res["fatos"] = [{"pos": list(c["_pos"]), "texto": c["checar"], "conferido": bool(c.get("conferido"))}
                    for c in seq if c.get("checar") and c.get("_pos")]
    return res


def texto_conferencia(conf: dict) -> str:
    linhas = []
    if conf.get("taxa") is not None:
        linhas.append(f"Voz × roteiro: {conf['taxa']:.0%} das palavras reconhecidas.")
    if conf.get("erro"):
        linhas.append(f"Conferência da voz não rodou: {conf['erro']}")
    sus = sorted({w for s in conf.get("suspeitas", []) for w in s["palavras"]})
    if sus:
        linhas.append("Palavras que o Whisper não ouviu (pronúncia a conferir): " + ", ".join(sus[:40]))
    if conf.get("fatos"):
        linhas.append("\nFatos para conferir antes de publicar:")
        linhas += [f"- [{'x' if f['conferido'] else ' '}] {f['texto']}" for f in conf["fatos"]]
    return "\n".join(linhas)


def capitulos(seq: list[dict], duracoes: list[float]) -> list[tuple[float, str]]:
    marcas, t0 = [], 0.0
    for c, d in zip(seq, duracoes):
        if c["tipo"] == "capitulo" or (c["_cap"] == 1 and c["tipo"] == "abertura"):
            marcas.append((t0, c["_cap_titulo"]))
        t0 += d
    return marcas


def descricao(roteiro: dict, marcas: list[tuple[float, str]], hashtags: list[str] | None = None,
              musicas: list[str] | None = None) -> str:
    from . import imagens
    linhas = [roteiro.get("descricao", ""), "", "Capítulos:"]
    linhas += [f"{int(t // 60)}:{int(t % 60):02d} {nome}" for t, nome in marcas]
    if roteiro.get("fontes"):
        linhas += ["", "Fontes:"] + [f"• {f}" for f in roteiro["fontes"]]
    cred = imagens.creditos(roteiro)
    if cred:
        linhas += ["", "Imagens:"] + [f"• {c}" for c in cred]
    if musicas:
        linhas += ["", "Música:"] + [f"• {m}" for m in musicas]
    if hashtags:
        linhas += ["", " ".join(hashtags)]
    return "\n".join(linhas)


def _foto_miniatura(roteiro: dict):
    """Foto da miniatura: `miniatura_imagem` do roteiro ou, sem ela, a primeira foto do vídeo."""
    from PIL import Image

    from . import imagens
    bloco = roteiro.get("miniatura_imagem") or next(
        (c["imagem"] for cap in roteiro["capitulos"] for c in cap["cenas"] if (c.get("imagem") or {}).get("arquivo")),
        None)
    try:
        return Image.open(imagens.absoluto(bloco["arquivo"])) if bloco else None
    except OSError:
        return None


# ---------------------------------------------------------------- tudo
def produzir_pasta(pasta: Path, roteiro: dict, cfg: dict, canal: dict | None = None, avisar=None,
                   parar=None) -> dict:
    """Produz o vídeo do roteiro na `pasta`, reaproveitando as cenas que não mudaram.

    `avisar(fase, frac, texto)` recebe o andamento; `parar()` True interrompe entre etapas."""
    canal = canal or {}
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "roteiro.json").write_text(json.dumps(roteiro, ensure_ascii=False, indent=2), encoding="utf-8")
    est = estilo(canal)
    seq = plano(roteiro)
    motor, nome_voz = canal.get("motor_voz", "chatterbox"), canal.get("voz", "")
    inicio = time.time()

    def etapa(fase):
        def f(_, frac, texto):
            base = sum(PESOS[k] for k in PESOS if list(PESOS).index(k) < list(PESOS).index(fase))
            avisar and avisar(base + PESOS[fase] * frac, texto)
        return f

    from . import imagens
    if imagens.resolver(roteiro, pasta):  # cenas que pedem foto e ainda não têm
        seq = plano(roteiro)
        (pasta / "roteiro.json").write_text(json.dumps(roteiro, ensure_ascii=False, indent=2), encoding="utf-8")
    faixa_voz, duracoes = narrar(seq, pasta, motor, nome_voz, etapa("voz"))
    voz.salvar(faixa_voz, pasta / "voz.wav")
    if parar and parar():
        raise Parado()
    total = sum(duracoes)
    i2v_cfg = dict(((cfg.get("dark") or {}).get("i2v")) or {})
    i2v_arq = pasta / "i2v.txt"
    if i2v_arq.exists():
        i2v_cfg["provedor"] = i2v_arq.read_text(encoding="utf-8").strip() or "ken_burns"
    arquivos = desenhar(seq, duracoes, est, pasta, etapa("cenas"), parar, i2v_cfg=i2v_cfg)
    etapa("final")(None, 0.1, "trilha, efeitos e mixagem")
    musicas = sonorizar(seq, duracoes, pasta, semente=len(roteiro.get("titulo_video", "")))
    etapa("final")(None, 0.4, "juntando as cenas")
    final = juntar(arquivos, total, est, pasta)
    folha(seq, duracoes, est, pasta / "folha.jpg")
    cenas.miniatura(roteiro.get("miniatura_texto", ""), est, roteiro.get("miniatura_destaque", ""),
                    _foto_miniatura(roteiro)).save(pasta / "miniatura.jpg", quality=92)
    etapa("final")(None, 0.7, "conferindo a voz")
    conf = conferir(pasta, seq, cfg)
    marcas = capitulos(seq, duracoes)
    textos = [f"TÍTULO: {roteiro.get('titulo_video', '')}", "Alternativos:",
              *[f"- {t}" for t in roteiro.get("titulos_alt", [])], "", "DESCRIÇÃO:",
              descricao(roteiro, marcas, canal.get("hashtags"), musicas), "",
              "Narração com voz sintética: marque \"conteúdo alterado ou sintético\" no upload.",
              "", "CONFERÊNCIA", texto_conferencia(conf)]
    (pasta / "publicar.txt").write_text("\n".join(textos), encoding="utf-8")
    _limpar_cache(pasta, seq, duracoes, arquivos, motor, nome_voz)
    avisar and avisar(1.0, "pronto")
    log.info("Vídeo dark pronto em %.0f s: %s", time.time() - inicio, final)
    return {"final": final, "duracao": total, "conferencia": conf, "capitulos": marcas, "musicas": musicas}


def _limpar_cache(pasta: Path, seq, duracoes, arquivos, motor, nome_voz):
    """Apaga vozes e cenas de versões antigas do roteiro (as atuais ficam para o próximo refazer)."""
    vivos = {a.name for a in arquivos}
    vivos |= {f"{_codigo_voz(c, motor, nome_voz)}.wav" for c in seq if c.get("fala")}
    for sub in ("cenas", "voz"):
        for f in (pasta / sub).glob("*"):
            if f.name not in vivos:
                f.unlink(missing_ok=True)


def produzir(tema: str, cfg: dict, minutos: float = 5, nome_voz: str = "", velocidade: float = 1.0,
             fontes: str = "", roteiro_json: Path | None = None, canal: str = "@canaldark",
             motor_voz: str = "chatterbox") -> Path:
    """Linha de comando (`autoclips dark`): escreve o roteiro (ou usa um pronto) e produz."""
    from . import roteiro as rot

    if roteiro_json:
        roteiro = json.loads(Path(roteiro_json).read_text(encoding="utf-8"))
        pasta = Path(roteiro_json).parent
    else:
        log.info("Escrevendo o roteiro: %s", tema)
        roteiro = rot.escrever(tema, cfg, minutos, fontes)
        pasta = PASTA / f"{time.strftime('%Y%m%d-%H%M')}-{_slug(roteiro['titulo_video'])}"
    bloco = {"canal": canal, "motor_voz": motor_voz, "voz": nome_voz}
    return produzir_pasta(pasta, roteiro, cfg, bloco,
                          avisar=lambda f, t: log.info("  %3.0f%% %s", f * 100, t))["final"]
