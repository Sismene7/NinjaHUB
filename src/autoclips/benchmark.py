"""Benchmark: mede cada etapa com um episódio e cortes fixos, para comparar máquinas.

A IA não é chamada (ela não escolhe sempre os mesmos cortes). Os resultados vão para
benchmark/resultados/ e entram no GitHub; `autoclips benchmark-relatorio` junta tudo.
Plano completo em benchmark.md.
"""
from __future__ import annotations

import json
import platform
import resource
import shutil
import statistics
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

from . import edit, transcribe, yt
from .config import DATA, ROOT, SISTEMA, load, log, por_sistema

URL = "https://www.youtube.com/watch?v=ozhjqFK8uD0"
TITULO = "O Mounjaro ameaça a Smart Fit? com Diogo Corona | EXTREMOS"
GANCHO = "O MOUNJARO AMEAÇA A SMART FIT?"
# os mesmos trechos que a IA escolheu na rodada de 28/10 (corte 12 tratado como trecho único)
CORTES = [
    {"id": 6, "formato": "curto", "inicio": 289, "fim": 377},
    {"id": 7, "formato": "curto", "inicio": 1831, "fim": 1901},
    {"id": 8, "formato": "curto", "inicio": 3936, "fim": 4020},
    {"id": 9, "formato": "curto", "inicio": 1919, "fim": 1979},
    {"id": 10, "formato": "curto", "inicio": 430, "fim": 514},
    {"id": 11, "formato": "longo", "inicio": 289, "fim": 752},
    {"id": 12, "formato": "longo", "inicio": 1589, "fim": 3227},
]
PAD = 2.0  # igual ao pipeline
RESULTADOS = ROOT / "benchmark" / "resultados"
# medido no Mac pelo data/rodada.log de 28/10 (só referência, até o benchmark rodar no Mac)
REFERENCIA_MAC_LOG = {"transcribe": 1372, "render_curtos": 5 * 30, "render_longos": 385, "total_episodio": 2505}


# ---------------------------------------------------------------- medição
def _cron(fn, *a, **k):
    t = time.perf_counter()
    r = fn(*a, **k)
    return r, time.perf_counter() - t


def _stats(xs: list[float]) -> dict:
    return {"mediana": round(statistics.median(xs), 2), "min": round(min(xs), 2), "max": round(max(xs), 2),
            "valores": [round(x, 2) for x in xs]}


class MonitorGPU:
    """Pico de memória da GPU, lendo o nvidia-smi a cada 1 s em segundo plano."""

    def __init__(self):
        self.pico_mb = 0
        self.ativo = SISTEMA == "linux" and shutil.which("nvidia-smi")
        self._p = None

    def __enter__(self):
        if self.ativo:
            self._p = subprocess.Popen(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits",
                                        "-l", "1"], stdout=subprocess.PIPE, text=True)
            threading.Thread(target=self._ler, daemon=True).start()
        return self

    def _ler(self):
        for linha in self._p.stdout:
            try:
                self.pico_mb = max(self.pico_mb, int(linha.strip().split()[0]))
            except (ValueError, IndexError):
                pass

    def __exit__(self, *_):
        if self._p:
            self._p.terminate()


def _pico_ram_mb() -> dict:
    div = 1024 * 1024 if SISTEMA == "mac" else 1024  # ru_maxrss: bytes no Mac, KB no Linux
    return {"processo": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / div),
            "maior_filho": round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / div)}


def _swap_mac() -> str | None:
    if SISTEMA != "mac":
        return None
    return subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True).stdout.strip()


def _sh(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def info_maquina(cfg: dict) -> dict:
    import psutil

    if SISTEMA == "mac":
        cpu = _sh(["sysctl", "-n", "machdep.cpu.brand_string"])
        gpu = cpu + " (GPU integrada)"
    else:
        cpu = next((ln.split(":", 1)[1].strip() for ln in _sh(["lscpu"]).splitlines()
                    if ln.startswith("Model name")), platform.processor())
        gpu = _sh(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"]) or "nenhuma"
    return {"sistema": f"{platform.system()} {platform.release()}", "cpu": cpu,
            "ram_gb": round(psutil.virtual_memory().total / 1024 ** 3), "gpu": gpu,
            "ffmpeg": _sh(["ffmpeg", "-version"]).splitlines()[0] if shutil.which("ffmpeg") else "",
            "encoder": " ".join(edit.encoder()), "whisper": cfg["whisper_modelo"],
            "motor_whisper": "mlx-whisper" if SISTEMA == "mac" else "faster-whisper (CUDA float16)",
            "python": platform.python_version()}


def _video_info(p: Path) -> dict:
    d = edit.probe(p)
    tam = p.stat().st_size
    return {"bytes": tam, "duracao": round(d["dur"], 2), "kbps": round(tam * 8 / d["dur"] / 1000) if d["dur"] else 0}


# ---------------------------------------------------------------- benchmark
def rodar_benchmark(repeticoes: int = 3, com_ia: bool = False, maquina: str | None = None,
                    simultaneos: int | None = None):
    cfg = load()
    maquina = maquina or ("mac" if SISTEMA == "mac" else "pc-linux")
    simultaneos = max(1, simultaneos or int(por_sistema(cfg["edicao"].get("renders_simultaneos", 1))))
    pasta = DATA / "benchmark" / maquina
    shutil.rmtree(pasta, ignore_errors=True)  # nada pode vir do cache
    pasta.mkdir(parents=True)
    swap_antes = _swap_mac()
    res = {"maquina": maquina, "data": datetime.now().isoformat(timespec="seconds"), "url": URL,
           "repeticoes": repeticoes, "info": info_maquina(cfg), "cortes": CORTES}
    log.info("Benchmark em %s (%d repetições)", maquina, repeticoes)

    with MonitorGPU() as gpu:
        # rede: áudio
        audio, t = _cron(yt.download_audio, URL, pasta)
        rede = {"download_audio": round(t, 2)}
        dur_audio = _duracao_audio(audio)
        log.info("Áudio baixado em %.1fs (%.1f min de áudio)", t, dur_audio / 60)

        # baixa e carrega o modelo antes de medir (o download não é tempo de máquina)
        if SISTEMA == "linux":
            _, t = _cron(transcribe.modelo_faster_whisper, cfg["whisper_modelo"])
            log.info("Modelo do Whisper pronto em %.1fs (fora da medição)", t)

        # máquina: transcrição (apaga o cache a cada repetição)
        tempos_tr = []
        for r in range(repeticoes):
            (pasta / "transcricao.json").unlink(missing_ok=True)
            tr, t = _cron(transcribe.transcribe, audio, cfg)
            tempos_tr.append(t)
            log.info("Transcrição %d/%d: %.1fs (%.1f× tempo real)", r + 1, repeticoes, t, dur_audio / t)
        ram_transcricao = _pico_ram_mb()

        # rede: trechos dos curtos e episódio completo dos longos
        # (igual ao pipeline: com baixar_episodio_completo, os curtos também saem do episódio inteiro)
        fontes = {}
        completo_para_todos = cfg["edicao"].get("baixar_episodio_completo", True)
        for c in CORTES:
            if c["formato"] == "curto" and not completo_para_todos:
                ini = max(0.0, c["inicio"] - PAD)
                p, t = _cron(yt.download_section, URL, ini, c["fim"] + PAD, pasta / f"trecho_{c['id']}.mp4")
                fontes[c["id"]] = (p, c["inicio"] - ini)
                rede[f"download_corte_{c['id']}"] = round(t, 2)
        completo, t = _cron(yt.download_video, URL, pasta)
        rede["download_video"] = round(t, 2)
        for c in CORTES:
            fontes.setdefault(c["id"], (completo, float(c["inicio"])))

        # máquina: edição dos cortes, vários ao mesmo tempo como no pipeline
        por_corte = {c["id"]: {"tirar_pausas": [], "render": [], "fps": []} for c in CORTES}
        videos = {}
        tempos_edicao = []

        def editar(c, saida, r):
            src, off = fontes[c["id"]]
            dur = c["fim"] - c["inicio"]
            words = [{"w": w["w"], "s": w["s"] - c["inicio"], "e": w["e"] - c["inicio"]}
                     for w in transcribe.words_between(tr, c["inicio"], c["fim"])]
            segs = None
            if cfg["edicao"].get("remover_pausas", True):
                rp, t = _cron(edit.pausas, dur, words, float(cfg["edicao"].get("pausa_maxima_s", 0.35)))
                por_corte[c["id"]]["tirar_pausas"].append(t)
                if rp:
                    segs, words, _ = rp
            orient = cfg["formatos"][c["formato"]]["orientacao"]
            out = saida / f"corte_{c['id']}.mp4"
            info, t = _cron(edit.render, src, out, off, dur, words, GANCHO, cfg, orientacao=orient, segs=segs)
            fps = edit.probe(out)["fps"]
            por_corte[c["id"]]["render"].append(t)
            por_corte[c["id"]]["fps"].append(info["duracao"] * fps / t)
            if r == 0:
                videos[c["id"]] = {**_video_info(out), "layout": info["layout"]}
            log.info("Rep %d, corte %d: render %.1fs", r + 1, c["id"], t)

        # os longos primeiro: são os mais demorados e definem o tempo total
        ordem = sorted(CORTES, key=lambda c: c["fim"] - c["inicio"], reverse=True)
        for r in range(repeticoes):
            saida = pasta / f"rep{r + 1}"
            saida.mkdir()
            t0 = time.perf_counter()
            with ThreadPoolExecutor(max_workers=simultaneos) as pool:
                for f in [pool.submit(editar, c, saida, r) for c in ordem]:
                    f.result()
            tempos_edicao.append(time.perf_counter() - t0)
            log.info("Rep %d: edição dos %d cortes em %.1fs (%d simultâneos)", r + 1, len(CORTES),
                     tempos_edicao[-1], simultaneos)
            if r < repeticoes - 1:  # guarda só a última repetição para assistir
                shutil.rmtree(saida)

        ia = None
        if com_ia:
            ia = _medir_ia(tr, cfg, dur_audio)

    def soma(chave, formato=None):
        return [sum(por_corte[c["id"]][chave][i] for c in CORTES if formato in (None, c["formato"]))
                for i in range(repeticoes)]

    tempo_maquina = [tempos_tr[i] + tempos_edicao[i] for i in range(repeticoes)]
    res["audio_s"] = round(dur_audio, 1)
    res["simultaneos"] = simultaneos
    res["maquina_s"] = {
        "transcribe": _stats(tempos_tr),
        "edicao": _stats(tempos_edicao),
        "tirar_pausas": _stats(soma("tirar_pausas")),
        "render_curtos": _stats(soma("render", "curto")),
        "render_longos": _stats(soma("render", "longo")),
        "total": _stats(tempo_maquina),
    }
    res["por_corte"] = {cid: {"tirar_pausas": _stats(v["tirar_pausas"]) if v["tirar_pausas"] else None,
                              "render": _stats(v["render"]), "fps_render": round(statistics.median(v["fps"]), 1),
                              "video": videos.get(cid)} for cid, v in por_corte.items()}
    res["rede_s"] = {**rede, "total": round(sum(rede.values()), 2)}
    res["ia_s"] = ia
    res["memoria"] = {"ram_pico_mb": _pico_ram_mb(), "ram_pico_transcricao_mb": ram_transcricao,
                      "gpu_pico_mb": gpu.pico_mb or None, "swap_mac_antes": swap_antes, "swap_mac_depois": _swap_mac()}

    RESULTADOS.mkdir(parents=True, exist_ok=True)
    nome = f"{maquina}-{datetime.now():%Y-%m-%d}"
    (RESULTADOS / f"{nome}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    # transcrição compacta para comparar a qualidade entre máquinas
    (RESULTADOS / f"{nome}-transcricao.json").write_text(
        json.dumps([[w["w"], w["s"], w["e"]] for w in transcribe.all_words(tr)], ensure_ascii=False),
        encoding="utf-8")
    m = res["maquina_s"]
    print(f"\nBenchmark salvo em {RESULTADOS / (nome + '.json')}\n"
          f"  Transcrição:      {_fmt(m['transcribe']['mediana'])} ({dur_audio / m['transcribe']['mediana']:.1f}× tempo real)\n"
          f"  Edição (7 cortes, {simultaneos} simultâneos): {_fmt(m['edicao']['mediana'])}\n"
          f"  Render curtos:    {_fmt(m['render_curtos']['mediana'])}\n"
          f"  Render longos:    {_fmt(m['render_longos']['mediana'])}\n"
          f"  Tirar pausas:     {_fmt(m['tirar_pausas']['mediana'])}\n"
          f"  Tempo de máquina: {_fmt(m['total']['mediana'])}\n"
          f"  Rede (downloads): {_fmt(res['rede_s']['total'])}\n"
          f"Cortes da última repetição para assistir: {pasta / f'rep{repeticoes}'}")


def _duracao_audio(audio: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def _medir_ia(tr: dict, cfg: dict, dur_audio: float) -> dict:
    from . import analyze

    nicho = cfg["nichos"]["negocios"]
    ep = {"titulo": TITULO, "podcast": "G4 Podcasts", "duracao": dur_audio}
    r = {}
    for formato in ("curto", "longo"):
        try:
            _, t = _cron(analyze.analisar, ep, tr, nicho, cfg, formato)
            r[formato] = round(t, 2)
        except Exception as ex:
            log.warning("IA (%s) falhou no benchmark: %s", formato, ex)
            r[formato] = None
    return r


# ---------------------------------------------------------------- relatório
def _fmt(s: float | None) -> str:
    if s is None:
        return "—"
    s = round(s)
    return f"{s // 60} min {s % 60:02d} s" if s >= 60 else f"{s} s"


def _ganho(a: float | None, b: float | None) -> str:
    if not a:
        return "—"
    if b is None or b < 1:
        return "eliminado"
    if abs(a - b) / max(a, b) < 0.03:
        return "igual"
    return f"{a / b:.1f}× mais rápido" if a >= b else f"{b / a:.1f}× mais lento"


def _qualidade_transcricao(arq_a: Path, arq_b: Path) -> dict | None:
    if not (arq_a.exists() and arq_b.exists()):
        return None
    a, b = json.loads(arq_a.read_text()), json.loads(arq_b.read_text())
    norm = lambda w: w.lower().strip(".,!?;:\"'…-")  # noqa: E731
    wa, wb = [norm(x[0]) for x in a], [norm(x[0]) for x in b]
    sm = SequenceMatcher(None, wa, wb, autojunk=False)
    iguais, difs = 0, []
    for blk in sm.get_matching_blocks():
        iguais += blk.size
        difs += [abs(a[blk.a + k][1] - b[blk.b + k][1]) for k in range(blk.size)]
    return {"palavras_a": len(wa), "palavras_b": len(wb), "pct_iguais": round(100 * 2 * iguais / (len(wa) + len(wb)), 1),
            "dif_media_tempo_s": round(statistics.mean(difs), 3) if difs else None,
            "dif_p95_tempo_s": round(sorted(difs)[int(len(difs) * 0.95)], 3) if difs else None}


def gerar_relatorio():
    arqs = sorted(p for p in RESULTADOS.glob("*.json") if not p.name.endswith("-transcricao.json"))
    if not arqs:
        print(f"Nenhum resultado em {RESULTADOS}. Rode antes: uv run autoclips benchmark")
        return
    ultimos = {}
    for p in arqs:  # o mais recente de cada máquina
        d = json.loads(p.read_text(encoding="utf-8"))
        d["_arq"] = p
        ultimos[d["maquina"]] = d
    ms = sorted(ultimos.values(), key=lambda d: (d["maquina"] != "mac", d["data"]))  # Mac primeiro, depois por data
    L = ["# Relatório do benchmark", "",
         f"Episódio: [{TITULO}]({URL}). Cortes fixos, sem IA. Mediana de cada etapa.", ""]

    def med(d, k):
        m = d["maquina_s"]
        if k == "edicao" and k not in m:  # resultados antigos: cortes um depois do outro
            return sum(m[x]["mediana"] for x in ("tirar_pausas", "render_curtos", "render_longos"))
        return m[k]["mediana"]
    if len(ms) >= 2:
        a, b = ms[0], ms[-1]  # a primeira contra a última
        L += [f"**Resumo:** o {b['maquina']} processou o episódio {_ganho(med(a, 'total'), med(b, 'total'))} "
              f"que o {a['maquina']} (tempo de máquina: {_fmt(med(b, 'total'))} contra {_fmt(med(a, 'total'))}).", ""]
    else:
        a = ms[0]
        L += [f"**Resumo:** só há resultado do {a['maquina']} ({_fmt(med(a, 'total'))} de tempo de máquina). "
              "Rode o benchmark na outra máquina e gere o relatório de novo.", ""]

    L += ["## Máquinas", "", "| | " + " | ".join(d["maquina"] for d in ms) + " |", "|---" * (len(ms) + 1) + "|"]
    for k, nome in [("cpu", "CPU"), ("ram_gb", "RAM (GB)"), ("gpu", "GPU"), ("sistema", "Sistema"),
                    ("encoder", "Encoder"), ("motor_whisper", "Whisper"), ("whisper", "Modelo"), ("ffmpeg", "ffmpeg")]:
        L.append(f"| {nome} | " + " | ".join(str(d["info"].get(k, "")) for d in ms) + " |")
    L.append("")

    etapas = [("transcribe", f"Transcrição ({ms[0]['audio_s'] / 60:.0f} min de áudio)"),
              ("edicao", "Edição dos 7 cortes (tempo real)"),
              ("render_curtos", "↳ render dos 5 curtos (soma)"), ("render_longos", "↳ render dos 2 longos (soma)"),
              ("tirar_pausas", "↳ tirar pausas (soma)"), ("total", "**Tempo de máquina total**")]
    cab = " | ".join(d["maquina"] for d in ms)
    L += ["## Tempo por etapa", "", f"| Etapa | {cab} |" + (" Ganho |" if len(ms) >= 2 else ""),
          "|---" * (len(ms) + 1 + (len(ms) >= 2)) + "|"]
    for k, nome in etapas:
        vals = [med(d, k) for d in ms]
        L.append(f"| {nome} | " + " | ".join(_fmt(v) for v in vals) + " |"
                 + (f" {_ganho(vals[0], vals[-1])} |" if len(ms) >= 2 else ""))
    rede = [d["rede_s"]["total"] for d in ms]
    L.append("| Downloads (rede, só referência) | " + " | ".join(_fmt(v) for v in rede) + " |" + (" — |" if len(ms) >= 2 else ""))
    ia = [sum(v for v in (d.get("ia_s") or {}).values() if v) or None for d in ms]
    L.append("| Análise da IA (só referência) | " + " | ".join(_fmt(v) for v in ia) + " |" + (" — |" if len(ms) >= 2 else ""))
    L += ["", "Cortes editados ao mesmo tempo: " + "; ".join(f"{d['maquina']} {d.get('simultaneos', 1)}" for d in ms)
          + ". Com mais de 1, as somas por corte passam do tempo real (os cortes se sobrepõem).", ""]
    L += ["Variação entre repetições (mín–máx do tempo de máquina): "
          + "; ".join(f"{d['maquina']} {_fmt(d['maquina_s']['total']['min'])}–{_fmt(d['maquina_s']['total']['max'])}"
                      for d in ms), ""]

    L += ["## Por corte (render)", "", "| Corte | Formato | " + " | ".join(f"{d['maquina']} (fps)" for d in ms) + " |",
          "|---" * (len(ms) + 2) + "|"]
    for c in CORTES:
        cid = str(c["id"])
        L.append(f"| {cid} | {c['formato']} | " + " | ".join(
            f"{_fmt(d['por_corte'][cid]['render']['mediana'])} ({d['por_corte'][cid]['fps_render']:.0f})" for d in ms) + " |")
    L.append("")

    L += ["## Velocidade da transcrição", ""]
    for d in ms:
        L.append(f"- {d['maquina']}: {d['audio_s'] / med(d, 'transcribe'):.1f}× tempo real "
                 f"({d['audio_s'] / 60:.0f} min de áudio em {_fmt(med(d, 'transcribe'))})")
    L += ["", "## Memória", ""]
    for d in ms:
        m = d["memoria"]
        extra = f", pico da GPU {m['gpu_pico_mb']} MB" if m.get("gpu_pico_mb") else ""
        if m.get("swap_mac_depois"):
            extra += f", swap antes: `{m['swap_mac_antes']}`, depois: `{m['swap_mac_depois']}`"
        L.append(f"- {d['maquina']}: pico de RAM do processo {m['ram_pico_mb']['processo']} MB "
                 f"(maior ffmpeg {m['ram_pico_mb']['maior_filho']} MB){extra}")
    L += ["", "## Qualidade", ""]
    if len(ms) >= 2:
        q = _qualidade_transcricao(a["_arq"].with_name(a["_arq"].stem + "-transcricao.json"),
                                   b["_arq"].with_name(b["_arq"].stem + "-transcricao.json"))
        if q:
            L.append(f"- Transcrição: {q['pct_iguais']}% das palavras iguais ({q['palavras_a']} × {q['palavras_b']} "
                     f"palavras). Diferença no tempo das palavras: média {q['dif_media_tempo_s']} s, "
                     f"95% abaixo de {q['dif_p95_tempo_s']} s.")
    L += ["", "| Corte | " + " | ".join(f"{d['maquina']} (MB / kbps)" for d in ms) + " |", "|---" * (len(ms) + 1) + "|"]
    for c in CORTES:
        cid = str(c["id"])
        vs = [d["por_corte"][cid]["video"] for d in ms]
        L.append(f"| {cid} | " + " | ".join(f"{v['bytes'] / 1e6:.1f} / {v['kbps']}" if v else "—" for v in vs) + " |")
    L += ["", "Assista 1 corte curto e 1 longo de cada máquina (legenda, enquadramento e áudio) antes de decidir.", ""]

    L += ["## Projeção: 10 episódios de ~2 h", "",
          "Transcrição escalada pela duração do áudio; edição igual à deste episódio (7 cortes). Sem rede e sem IA.", ""]
    for d in ms:
        ep = med(d, "transcribe") * (7200 / d["audio_s"]) + med(d, "total") - med(d, "transcribe")
        L.append(f"- {d['maquina']}: ~{_fmt(ep)} por episódio, **~{ep * 10 / 3600:.1f} h** para 10 episódios")
    if "mac" not in ultimos:
        r = REFERENCIA_MAC_LOG
        L += ["", f"Referência do Mac pelo `rodada.log` de 28/10 (medida de outro jeito, inclui rede e IA): "
              f"transcrição {_fmt(r['transcribe'])}, episódio inteiro {_fmt(r['total_episodio'])}."]

    L += ["", "## Conclusão", ""]
    if len(ms) >= 2:
        rapida = min(ms, key=lambda d: med(d, "total"))
        L.append(f"- Rodar no **{rapida['maquina']}**, que tem o menor tempo de máquina.")
    L += ["- Versões do PC: **v1** = primeira adaptação ao Linux; **v2-python** = render em Python otimizado "
          "(pausas na mesma passada, leitura/escrita em paralelo, episódio baixado inteiro); **pc-linux** = edição "
          "feita inteira dentro do ffmpeg (`edicao.render: ffmpeg`), com o mesmo visual do Pillow.",
          "- Já testado: vários cortes ao mesmo tempo no render em Python (4 simultâneos: 9 min 40 s; 1 por vez: "
          "9 min 08 s). Resultados em `benchmark/testes/`.",
          "- Já testado: transcrição em lote (`BatchedInferencePipeline`, lote 8): 2 min 03 s → 1 min 10 s, mas o tempo "
          "de 5% das palavras muda mais de 0,28 s. Desligado para não arriscar a sincronia da legenda.", ""]

    out = ROOT / "benchmark" / "relatorio.md"
    out.write_text("\n".join(L), encoding="utf-8")
    print(f"Relatório salvo em {out}")
