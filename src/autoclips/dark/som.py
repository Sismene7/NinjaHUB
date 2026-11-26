"""Efeitos sonoros e trilha sintetizados por código (são seus: nada de banco de sons) e a mixagem com ducking.

`ducking` e os efeitos servem também para os cortes de podcast.
"""
import json
import logging
import subprocess
from pathlib import Path

import numpy as np

log = logging.getLogger("autoclips")
TAXA = 48000
_rng = np.random.default_rng(7)


def _t(seg: float) -> np.ndarray:
    return np.arange(int(seg * TAXA)) / TAXA


def _passa_baixa(x: np.ndarray, corte: np.ndarray | float) -> np.ndarray:
    """Filtro de um polo; `corte` (Hz) pode variar amostra a amostra."""
    corte = np.broadcast_to(np.asarray(corte, dtype=np.float64), x.shape)
    a = 1 - np.exp(-2 * np.pi * corte / TAXA)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):  # curto (efeitos de < 3 s); para a trilha usamos FFT
        acc += a[i] * (x[i] - acc)
        y[i] = acc
    return y


def _norm(x: np.ndarray, pico: float = 0.9) -> np.ndarray:
    m = np.max(np.abs(x)) or 1.0
    return (x / m * pico).astype(np.float32)


# ---------------------------------------------------------------- efeitos
def whoosh(seg: float = 0.7) -> np.ndarray:
    t = _t(seg)
    env = np.sin(np.pi * t / seg) ** 2
    corte = 300 + 5000 * env
    ruido = _rng.standard_normal(len(t))
    x = _passa_baixa(ruido, corte) - _passa_baixa(ruido, 150)
    return _norm(x * env, 0.7)


def impacto(seg: float = 1.4) -> np.ndarray:
    t = _t(seg)
    freq = 38 + 50 * np.exp(-t * 9)
    corpo = np.sin(2 * np.pi * np.cumsum(freq) / TAXA) * np.exp(-t * 3.2)
    estalo = _passa_baixa(_rng.standard_normal(len(t)), 1800) * np.exp(-t * 40)
    return _norm(np.tanh(1.6 * corpo) + 0.6 * estalo, 0.95)


def pop(seg: float = 0.12) -> np.ndarray:
    t = _t(seg)
    freq = 300 + 700 * np.exp(-t * 35)
    return _norm(np.sin(2 * np.pi * np.cumsum(freq) / TAXA) * np.exp(-t * 30), 0.6)


def tique(seg: float = 0.05) -> np.ndarray:
    t = _t(seg)
    return _norm(np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 120), 0.5)


def maquina(seg: float = 0.45) -> np.ndarray:
    """Teclas de máquina de escrever: 4 batidas irregulares (estalo metálico + baque grave). Sem voz nenhuma."""
    t = _t(seg)
    x = np.zeros(len(t))
    for i, ini in enumerate((0.0, 0.09, 0.2, 0.27)):
        n = len(t) - int(ini * TAXA)
        tt = t[:n]
        ruido = _rng.standard_normal(n)
        estalo = (ruido - _passa_baixa(ruido, 2500)) * np.exp(-tt * 260)
        baque = np.sin(2 * np.pi * (150 + 25 * i) * tt) * np.exp(-tt * 70)
        x[int(ini * TAXA):] += (0.9 - 0.12 * (i % 2)) * estalo + 0.5 * baque
    return _norm(x, 0.8)


def riser(seg: float = 2.0) -> np.ndarray:
    t = _t(seg)
    env = (t / seg) ** 2
    tom = np.sin(2 * np.pi * np.cumsum(180 + 900 * (t / seg) ** 2) / TAXA)
    ruido = _passa_baixa(_rng.standard_normal(len(t)), 600 + 6000 * env)
    return _norm((0.5 * tom + ruido) * env, 0.6)


EFEITOS = {"whoosh": whoosh, "impacto": impacto, "pop": pop, "tique": tique, "riser": riser, "maquina": maquina}
VOLUME = {"whoosh": 0.35, "impacto": 0.6, "pop": 0.3, "tique": 0.22, "riser": 0.3,
          "rachadura": 0.6, "papel": 0.5, "maquina": 0.28}
# efeitos que só existem na biblioteca: sem arquivo, usam o sintetizado parecido
SUBSTITUTO = {"rachadura": "impacto", "papel": "whoosh"}


# ---------------------------------------------------------------- biblioteca de sons reais
# data/sons/efeitos/<nome>/*.wav|mp3|ogg|flac   (whoosh, impacto, rachadura, papel, maquina, tique, pop, riser)
# data/sons/trilhas/<clima>/*.mp3|...           (auge, investigacao, tensao, queda, resolucao)
# Em cada pasta, um creditos.json opcional {"arquivo.mp3": "Autor — Título (licença, link)"}: vai na descrição.
def pasta_sons() -> Path:
    from ..config import DATA
    return DATA / "sons"


AUDIO = (".wav", ".mp3", ".ogg", ".flac", ".m4a")
CLIMAS = ("auge", "investigacao", "tensao", "queda", "resolucao")


def arquivos(tipo: str, nome: str) -> list[Path]:
    pasta = pasta_sons() / tipo / nome
    return sorted(p for p in pasta.glob("*") if p.suffix.lower() in AUDIO) if pasta.is_dir() else []


def credito(arq: Path) -> str | None:
    import json
    f = arq.parent / "creditos.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")).get(arq.name) if f.exists() else None
    except ValueError:
        return None


def ler_audio(arq: Path, seg_max: float | None = None) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-i", str(arq), "-f", "f32le", "-ac", "1", "-ar", str(TAXA)]
    if seg_max:
        cmd[3:3] = ["-t", str(seg_max)]
    return np.frombuffer(subprocess.run([*cmd, "-"], capture_output=True, check=True).stdout, dtype=np.float32).copy()


def aparar(x: np.ndarray, limiar: float = 0.02) -> np.ndarray:
    """Tira o silêncio do começo (deixa 5 ms antes do primeiro som)."""
    ativo = np.flatnonzero(np.abs(x) > limiar * (np.max(np.abs(x)) or 1))
    return x[max(0, ativo[0] - int(0.005 * TAXA)):] if len(ativo) else x


def nivelar(x: np.ndarray, alvo_db: float = -20.0, teto: float = 0.95) -> np.ndarray:
    """Iguala pelo volume médio (RMS), não pelo pico: faixas de volumes diferentes soam parecidas."""
    rms = float(np.sqrt(np.mean(x ** 2))) or 1e-9
    y = x * (10 ** (alvo_db / 20) / rms)
    return np.clip(y, -teto, teto).astype(np.float32)


_FALA: dict[Path, bool] = {}


def tem_fala(x: np.ndarray) -> bool:
    """Detector de voz (Silero, o mesmo do Whisper). Efeito tirado de gravação com locutor por baixo vira uma
    "segunda voz" no vídeo: aconteceu com as máquinas de escrever do "Paper Radio"."""
    try:
        from faster_whisper.vad import VadOptions, get_speech_timestamps
    except ImportError:
        return False
    from scipy.signal import resample_poly
    y = resample_poly(x.astype(np.float32), 1, TAXA // 16000).astype(np.float32)
    y = np.concatenate([np.zeros(8000, np.float32), y / (np.max(np.abs(y)) or 1.0) * 0.9, np.zeros(8000, np.float32)])
    return bool(get_speech_timestamps(y, VadOptions(threshold=0.5, min_speech_duration_ms=100)))


def _sem_fala(arq: Path) -> bool:
    if arq not in _FALA:
        _FALA[arq] = tem_fala(ler_audio(arq, 6.0))
        if _FALA[arq]:
            log.warning("Efeito %s tem voz por baixo: ignorado (tire da biblioteca)", arq)
    return not _FALA[arq]


def efeito(nome: str, semente: int = 0) -> tuple[np.ndarray, Path | None]:
    """Som real da biblioteca (escolha fixa por vídeo) ou o sintetizado. Arquivo com voz por baixo é ignorado."""
    lista = [a for a in arquivos("efeitos", nome) if _sem_fala(a)]
    if lista:
        arq = lista[semente % len(lista)]
        return _norm(aparar(ler_audio(arq, 6.0)), 0.9), arq
    return EFEITOS[SUBSTITUTO.get(nome, nome)](), None


def faixa_efeitos(eventos: list[tuple[float, str]], duracao: float, semente: int = 0) -> np.ndarray:
    """Uma faixa com cada efeito no seu instante. O riser termina no instante pedido (cresce até ele)."""
    faixa = np.zeros(int((duracao + 3) * TAXA), dtype=np.float32)
    cache = {}
    for inst, nome in eventos:
        if nome not in cache:
            cache[nome] = efeito(nome, semente)[0]
        som = cache[nome] * VOLUME.get(nome, 0.4)
        i = int(inst * TAXA) - (len(som) if nome == "riser" else 0)
        i = max(i, 0)
        faixa[i:i + len(som)] += som[: len(faixa) - i]
    return faixa[: int(duracao * TAXA)]


# ---------------------------------------------------------------- trilha
# acordes menores/suspensos (em Hz da fundamental de cada nota), um clima por capítulo
_ACORDES = [
    (110.0, 130.81, 164.81),   # Lá menor
    (98.0, 116.54, 146.83),    # Sol menor
    (87.31, 103.83, 130.81),   # Fá menor
    (82.41, 98.0, 123.47),     # Mi menor
    (73.42, 87.31, 110.0),     # Ré menor
    (103.83, 123.47, 155.56),  # Sol# menor
]


def _pad(acorde: tuple, seg: float, tenso: bool) -> np.ndarray:
    t = _t(seg)
    x = np.zeros_like(t)
    for k, f in enumerate(acorde):
        for desafino in (-0.6, 0.0, 0.7):
            x += np.sin(2 * np.pi * (f + desafino) * t + k) * (1.0 if k == 0 else 0.6)
        x += 0.25 * np.sin(2 * np.pi * f * 2 * t)  # oitava, dá brilho
    lfo = 0.75 + 0.25 * np.sin(2 * np.pi * t / 7.0)
    x *= lfo
    if tenso:  # pulso grave como um coração, 64 bpm
        batida = 60 / 64
        fase = np.mod(t, batida)
        x += 2.2 * np.sin(2 * np.pi * 50 * fase) * np.exp(-fase * 14)
    # passa-baixa por FFT (rápido para minutos de áudio)
    esp = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1 / TAXA)
    esp *= 1 / (1 + (freqs / 900) ** 4)
    return np.fft.irfft(esp, len(x))


def trilha(partes: list[float], seed: int = 0) -> np.ndarray:
    """Uma parte por capítulo, cada uma do tamanho exato dele, com fusão de 1,5 s entre elas.

    A primeira e a última são calmas; as do meio têm pulso (tensão)."""
    fusao = int(1.5 * TAXA)
    saida = np.zeros(int(sum(partes) * TAXA) + fusao, dtype=np.float64)
    pos = 0
    for i, seg in enumerate(partes):
        acorde = _ACORDES[(i + seed) % len(_ACORDES)]
        tenso = 0 < i < len(partes) - 1
        x = _pad(acorde, seg + 1.5, tenso)
        n = len(x)
        env = np.ones(n)
        env[:fusao] = np.linspace(0, 1, fusao)
        env[-fusao:] = np.linspace(1, 0, fusao)
        saida[pos:pos + n] += x[: len(saida) - pos] * env[: len(saida) - pos]
        pos += int(seg * TAXA)
    return _norm(saida[: int(sum(partes) * TAXA)], 0.8)


def climas_por_capitulo(n: int) -> list[str]:
    """Formato da bíblia: auge → (decisão) investigação → (sinais) tensão → (ruptura) queda → resolução."""
    if n <= 1:
        return ["investigacao"]
    if n == 2:
        return ["auge", "resolucao"]
    meio = ["investigacao", "tensao"]
    return ["auge"] + [meio[i % 2] for i in range(n - 3)] + ["queda", "resolucao"]


def trilha_biblioteca(partes: list[float], semente: int = 0) -> tuple[np.ndarray, list[str]]:
    """Trilha com faixas reais, uma por capítulo, pelo clima; capítulo sem faixa no clima usa a sintetizada.
    Devolve o áudio e os créditos das faixas usadas."""
    climas = climas_por_capitulo(len(partes))
    fusao = int(1.5 * TAXA)
    total = int(sum(partes) * TAXA)
    saida = np.zeros(total + fusao, dtype=np.float32)
    sintetica = None
    creditos, pos = [], 0
    for i, (seg, clima) in enumerate(zip(partes, climas)):
        n = int((seg + 1.5) * TAXA)
        lista = arquivos("trilhas", clima)
        x = None
        for k in range(len(lista)):  # a faixa do vídeo; se o trecho for quieto demais, a próxima do clima
            arq = lista[(semente + i + k) % len(lista)]
            y = aparar(ler_audio(arq))
            if len(y) < n:  # faixa curta: repete
                y = np.concatenate([y] * (n // max(1, len(y)) + 1))
            y = y[:n]
            if 20 * np.log10(float(np.sqrt(np.mean(y ** 2))) + 1e-9) > -38:
                x = nivelar(y)
                c = credito(arq)
                if c and c not in creditos:
                    creditos.append(c)
                break
        if x is None:
            if sintetica is None:
                sintetica = trilha(partes, semente)
            x = np.zeros(n, dtype=np.float32)
            ini = int(sum(partes[:i]) * TAXA)
            pedaco = sintetica[ini: ini + n]
            x[:len(pedaco)] = pedaco
        env = np.ones(n, dtype=np.float32)
        env[:fusao] = np.linspace(0, 1, fusao)
        env[-fusao:] = np.linspace(1, 0, fusao)
        fim = min(len(saida), pos + n)
        saida[pos:fim] += (x * env)[: fim - pos]
        pos += int(seg * TAXA)
    return saida[:total], creditos


# ---------------------------------------------------------------- mixagem
def salvar(audio: np.ndarray, caminho: Path, taxa: int = TAXA) -> None:
    import soundfile as sf

    sf.write(str(caminho), audio, taxa)


def ducking(voz: Path, saida: Path, musica: Path | None = None, efeitos: Path | None = None,
            volume_musica_db: float = -20, lufs: float = -14) -> Path:
    """Junta voz + música + efeitos. A música abaixa sozinha quando a voz entra (ducking) e o
    resultado sai no volume padrão das plataformas (-14 LUFS)."""
    entradas = ["-i", str(voz)]
    filtros = ["[0:a]aresample=48000,asplit=2[v1][vsc]"]
    misturar = ["[v1]"]
    n = 1
    if musica:
        entradas += ["-i", str(musica)]
        filtros.append(f"[{n}:a]aresample=48000,volume={volume_musica_db}dB[m]")
        # ratio e release moderados: a música recua sob a voz sem "bombear" (subir e descer audivelmente)
        filtros.append("[m][vsc]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=700[md]")
        misturar.append("[md]")
        n += 1
    else:
        filtros[0] = "[0:a]aresample=48000[v1]"
    if efeitos:
        entradas += ["-i", str(efeitos)]
        filtros.append(f"[{n}:a]aresample=48000[e]")
        misturar.append("[e]")
    mix = f"{''.join(misturar)}amix=inputs={len(misturar)}:normalize=0:duration=first,"
    alvo = f"loudnorm=I={lufs}:TP=-1.5:LRA=11"
    # 1ª passada: mede. Em uma passada só o loudnorm fica no modo dinâmico e o resultado sai abaixo do alvo
    # (o vídeo da Kodak saiu em -16,7 LUFS).
    medir = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *entradas, "-filter_complex",
                            ";".join(filtros + [mix + alvo + ":print_format=json[out]"]), "-map", "[out]",
                            "-f", "null", "-"], capture_output=True, text=True)
    try:
        txt = medir.stderr[medir.stderr.rindex("{"):medir.stderr.rindex("}") + 1]
        m = json.loads(txt)
        alvo += (f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                 f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    except (ValueError, KeyError):
        log.warning("Medição de volume falhou; mixando em uma passada")
    cmd = ["ffmpeg", "-y", "-v", "error", *entradas, "-filter_complex", ";".join(filtros + [mix + alvo + "[out]"]),
           "-map", "[out]", "-ar", "48000", "-c:a", "pcm_s16le", str(saida)]
    subprocess.run(cmd, check=True)
    return saida
