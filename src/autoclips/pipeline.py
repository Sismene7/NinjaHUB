"""Orquestra a rodada: procurar episódios, baixar, transcrever, analisar e editar.

Nada é publicado aqui. Os cortes terminam com status "revisar" e só vão ao ar
depois que você aprova na tela de revisão.

- Buscar (`buscar`) só procura podcasts e episódios. Na tela Rodada você confirma quais
  episódios cortar (`processar_lista`); com `agenda.cortar_sozinho`, o agendamento corta
  sozinho os melhores.
- Só uma rodada roda por vez, mesmo entre a tela e o terminal (trava em arquivo). O estado
  (fase, progresso, pausar, continuar e parar) fica no banco: qualquer processo vê e controla.
- Pausar e parar valem no próximo ponto seguro. "Parar" deixa o episódio "pausado" e ele
  continua de onde estava; `autoclips parar` termina o episódio atual e para.
- Episódios pedidos por você (`processar`, link na tela) entram na frente da fila.
"""
from __future__ import annotations

import json
import statistics
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

from . import analyze, cartoes, db, discover, edit, estado, rules, transcribe, ui, vagas, yt
from .config import CLIPS_DIR, EPISODES_DIR, EXPORTS_DIR, load, log, por_sistema

BAIXANDO = threading.Lock()
PAD = 2.0  # segundos extras baixados antes e depois de cada trecho (quando não baixa o episódio inteiro)
RAZAO_PADRAO = 0.45  # segundos de trabalho por segundo de episódio (medido no Mac em 28/10)
LIMITE_SHORTS_S = 180  # o YouTube Shorts aceita até 3 min

CORTE_SQL = ("SELECT e.*, p.nome AS podcast FROM episodios e JOIN podcasts p ON p.id = e.podcast_id "
             "WHERE e.id = ?")


# ---------------------------------------------------------------- controle da rodada (tela e terminal)
class Interrompido(Exception):
    """Pedido de parar: o episódio fica 'pausado' e é retomado de onde estava."""


class Controle:
    """O que a rodada está fazendo (para a tela) e os pedidos de pausar, continuar e parar.

    Os pedidos ficam no banco (tabela estado), então valem entre processos: a tela controla
    uma rodada começada pelo terminal e vice-versa. A pausa vale no próximo ponto seguro
    (entre etapas e entre cortes): a etapa em andamento termina antes.
    """

    # fases de um episódio, na ordem, com o peso de cada uma na barra (tempo típico no PC Linux)
    FASES = (("baixar", "Baixar áudio", 0.05), ("transcrever", "Transcrever", 0.35),
             ("analisar", "IA escolhe os trechos", 0.20), ("editar", "Editar os cortes", 0.40))

    def __init__(self):
        self._trava = threading.Lock()
        self.etapa = ""          # texto para a tela
        self.episodio = None     # título do episódio atual
        self.ep_info: dict = {}  # id, podcast e duração do episódio atual
        self.fila: list[str] = []
        self.feitos = 0
        self.busca = "parada"    # parada | buscando | pronta
        self.busca_erro = None
        self._zerar_episodio()
        self.inicio_rodada = None
        self.resultados: list[dict] = []   # um por episódio terminado (para a lista da tela)
        self.previsao_fim = None
        self._salvo = 0.0

    def _zerar_episodio(self):
        self.fase = None            # chave de FASES
        self.progresso = None       # 0–1 dentro da fase (None = sem como medir)
        self.formatos_total = 0
        self.formatos_feitos = 0
        self.cortes_total = 0
        self.cortes_feitos = 0
        self.inicio_episodio = None

    # ---- estado que a tela lê
    def em(self, etapa: str):
        """Muda o texto da etapa (sem esperar pausa)."""
        self.etapa = etapa
        self.salvar()

    def entrar_fase(self, fase: str, etapa: str | None = None):
        self.fase, self.progresso = fase, None
        self.ponto(etapa)

    def medir(self, frac: float | None):
        """Progresso dentro da fase atual (download, transcrição)."""
        self.progresso = None if frac is None else max(0.0, min(1.0, frac))
        self.salvar()

    def corte_pronto(self):
        with self._trava:
            self.cortes_feitos += 1
        self.salvar(forcar=True)

    def _indice_fase(self) -> int:
        chaves = [f[0] for f in self.FASES]
        return chaves.index(self.fase) if self.fase in chaves else -1

    def _frac_analise(self) -> float:
        if self.formatos_total:
            return self.formatos_feitos / self.formatos_total
        return 1.0 if self._indice_fase() >= 3 else 0.0

    def _frac_episodio(self) -> float:
        """Quanto do episódio atual já foi feito (0–1), pelos pesos de FASES."""
        i = self._indice_fase()
        if i < 0:
            return 0.0
        pesos = [p for _, _, p in self.FASES]
        if i < 2:  # download e transcrição: uma depois da outra
            return sum(pesos[:i]) + pesos[i] * (self.progresso or 0.0)
        # a IA de um formato roda enquanto os cortes do anterior são editados
        a = self._frac_analise()
        e = self.cortes_feitos / self.cortes_total if self.cortes_total else (1.0 if i >= 3 else 0.0)
        return pesos[0] + pesos[1] + pesos[2] * a + pesos[3] * e * a

    def _fases(self) -> list[dict]:
        i = self._indice_fase()
        a = self._frac_analise()
        out = []
        for k, (chave, nome, _) in enumerate(self.FASES):
            det, frac = "", None
            if k < 2:
                st = "feito" if i > k else ("atual" if i == k else "pendente")
                frac = 1.0 if st == "feito" else (self.progresso if st == "atual" else None)
            elif k == 2:
                st = "pendente" if i < 2 else ("feito" if a >= 1 else "atual")
                frac = 1.0 if st == "feito" else None  # a IA não diz quanto falta: barra animada
                if self.formatos_total:
                    det = f"{self.formatos_feitos} de {self.formatos_total} formatos"
            else:
                if i < 2 or (not self.cortes_total and i < 3):
                    st = "pendente"
                elif self.cortes_total and self.cortes_feitos >= self.cortes_total and a >= 1:
                    st = "feito"
                else:
                    st = "atual"
                if self.cortes_total:
                    det = f"{self.cortes_feitos} de {self.cortes_total} cortes"
                    frac = self.cortes_feitos / self.cortes_total
            out.append({"chave": chave, "nome": nome, "estado": st, "frac": frac, "detalhe": det})
        return out

    def estado(self) -> dict:
        """Tudo o que a tela da Rodada mostra (é o que fica salvo no banco)."""
        agora = time.time()
        n = len(self.fila)
        frac_ep = self._frac_episodio() if self.episodio else 0.0
        geral = (min(self.feitos, n) + (frac_ep if self.feitos < n else 0)) / n if n else 0.0
        passado = agora - self.inicio_rodada if self.inicio_rodada else 0
        return {
            "rodando": bool(self.fila), "episodio": self.episodio, "etapa": self.etapa,
            "indice": min(self.feitos + 1, n), "total": n,
            "geral": round(geral, 4), "episodio_frac": round(frac_ep, 4), "fases": self._fases(),
            "decorrido_s": int(passado),
            "restante_s": int(passado / geral * (1 - geral)) if geral > 0.03 and passado > 30 else None,
            "episodio_s": int(agora - self.inicio_episodio) if self.inicio_episodio else 0,
            "fila": [{"titulo": t, **(self.resultados[i] if i < len(self.resultados) else
                                       {"estado": "atual" if i == self.feitos else "espera"})}
                     for i, t in enumerate(self.fila)],
            # para a faixa de status e o comando `status`
            "ep_n": min(self.feitos + 1, n), "ep_total": n, "ep": self.ep_info,
            "ep_inicio": (datetime.fromtimestamp(self.inicio_episodio).isoformat(timespec="seconds")
                          if self.inicio_episodio else None),
            "previsao_fim": self.previsao_fim, "salvo_em": agora,
        }

    def salvar(self, forcar: bool = False):
        """Grava o estado no banco (no máximo uma vez por segundo, salvo nos momentos importantes)."""
        if not self.fila:
            return
        agora = time.monotonic()
        if not forcar and agora - self._salvo < 1.0:
            return
        self._salvo = agora
        try:
            estado.progresso(**self.estado())
        except Exception as ex:  # o banco ocupado não pode derrubar a edição
            log.debug("Progresso não salvo: %s", ex)

    # ---- pedidos (valem entre processos)
    @property
    def pausado(self) -> bool:
        return bool(estado.get("pausar"))

    @property
    def parando(self) -> bool:
        return bool(estado.get("interromper"))

    def pausar(self):
        estado.put("pausar", True)
        log.info("⏸ Pausa pedida (vale no próximo ponto seguro)")

    def continuar(self):
        estado.apagar("pausar")
        log.info("▶ Rodada continuando")

    def parar(self):
        estado.put("interromper", True)
        estado.apagar("pausar")  # sai da pausa para conseguir parar
        log.info("⏹ Parada pedida: o episódio atual fica pausado para retomar depois")

    def ponto(self, etapa: str | None = None):
        """Chamado entre etapas: espera se estiver pausado e interrompe se pediram para parar."""
        if etapa:
            self.etapa = etapa
        self.salvar()
        if self.pausado and not self.parando:
            antes = self.etapa
            self.etapa = f"pausado (antes de: {antes})"
            self.salvar(forcar=True)
            while self.pausado and not self.parando:
                time.sleep(1)
            self.etapa = antes
            self.salvar(forcar=True)
        if self.parando:
            raise Interrompido()

    # ---- ciclo da rodada
    def comecar(self, titulos: list[str]):
        estado.apagar("pausar")
        estado.apagar("interromper")
        self.fila, self.feitos, self.episodio, self.etapa = list(titulos), 0, None, ""
        self.resultados, self.inicio_rodada = [], time.time()
        self._zerar_episodio()
        self.salvar(forcar=True)

    def comecar_episodio(self, ep: dict):
        self._zerar_episodio()
        self.episodio, self.inicio_episodio = ep["titulo"], time.time()
        self.ep_info = {"id": ep["id"], "titulo": ep["titulo"], "podcast": ep.get("podcast"),
                        "duracao": ep.get("duracao")}
        self.salvar(forcar=True)

    def terminar_episodio(self, estado_ep: str, cortes: int, erro: str | None = None):
        """estado_ep: pronto | erro | pausado."""
        self.resultados.append({"estado": estado_ep, "cortes": cortes, "erro": erro,
                                "segundos": int(time.time() - (self.inicio_episodio or time.time()))})
        self.salvar(forcar=True)

    def terminar(self):
        if self.fila:  # resumo para a tela depois que a rodada acaba
            ultima = {"fim": datetime.now().strftime("%d/%m %H:%M"),
                      "segundos": int(time.time() - (self.inicio_rodada or time.time())),
                      "fila": [{"titulo": t, **(self.resultados[i] if i < len(self.resultados)
                                                else {"estado": "espera"})} for i, t in enumerate(self.fila)]}
            estado.put("ultima_rodada", ultima)
        self.episodio, self.etapa, self.fila, self.ep_info = None, "", [], {}
        self._zerar_episodio()
        self.inicio_rodada = self.previsao_fim = None
        estado.apagar("pausar")
        estado.apagar("interromper")


CONTROLE = Controle()


def painel_rodada() -> dict:
    """Estado da rodada para a tela, venha ela deste processo ou de outro (terminal, agendamento)."""
    p = estado.ler_progresso()
    if not p or "fases" not in p:  # nada rodando (ou só refazendo cortes)
        return {"rodando": False, "refazendo": bool(p), "etapa": (p or {}).get("etapa", ""),
                "busca": CONTROLE.busca, "busca_erro": CONTROLE.busca_erro}
    passou = max(0.0, time.time() - (p.get("salvo_em") or time.time()))
    p = dict(p)
    p["decorrido_s"] = int((p.get("decorrido_s") or 0) + passou)
    if p.get("episodio_s"):
        p["episodio_s"] = int(p["episodio_s"] + passou)
    if p.get("restante_s") is not None:
        p["restante_s"] = max(0, int(p["restante_s"] - passou))
    p.update(rodando=True, pausado=CONTROLE.pausado, parando=CONTROLE.parando,
             busca=CONTROLE.busca, busca_erro=CONTROLE.busca_erro)
    return p


# ---------------------------------------------------------------- episódio
class _Download(threading.Thread):
    """Baixa o episódio inteiro enquanto o Whisper transcreve. Todos os cortes usam esse arquivo."""

    def __init__(self, url: str, pasta: Path):
        super().__init__(daemon=True)
        self.url, self.pasta = url, pasta
        self.arquivo: Path | None = None
        self.erro: Exception | None = None

    def run(self):
        try:
            self.arquivo = yt.download_video(self.url, self.pasta)
        except Exception as ex:  # repassado para quem pedir o arquivo
            self.erro = ex

    def resultado(self) -> Path:
        self.join()
        if self.erro:
            raise RuntimeError(f"Download do episódio falhou: {self.erro}") from self.erro
        return self.arquivo


def _resposta_ia(ep: dict, tr: dict, nicho: dict, cfg: dict, formato: str, pasta: Path) -> dict:
    """Resposta da IA guardada por formato: retomar o episódio não pede (nem cobra) de novo."""
    arq = pasta / f"analise_{formato}.json"
    if arq.exists():
        try:
            return json.loads(arq.read_text(encoding="utf-8"))
        except ValueError:
            pass
    data = analyze.consultar_ia(ep, tr, nicho, cfg, formato)
    arq.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def _linhas_miniatura(c: dict) -> str | None:
    """As 3 linhas da miniatura que a IA escreveu (só vídeos horizontais), em JSON."""
    linhas = [m.strip().upper() for m in c.get("miniatura") or [] if m.strip()][:3]
    return json.dumps((linhas + ["", "", ""])[:3], ensure_ascii=False) if linhas else None


def _cartoes_conferidos(c: dict, tr: dict | None) -> list[dict]:
    """Cartões de número que a IA sugeriu, só os que a conferência aceitou (número dito ali)."""
    if not tr or not c.get("cartoes"):
        return []
    words = transcribe.words_between(tr, c["inicio"], c["fim"])
    aceitos = cartoes.conferir(c["cartoes"], words)
    if len(aceitos) < len(c["cartoes"]):
        log.info("Cartões de número: %d de %d passaram na conferência (%s)", len(aceitos), len(c["cartoes"]),
                 c.get("titulo_youtube", "")[:50])
    return aceitos


def _registrar_corte(ep: dict, formato: str, c: dict, plats: list[str], tr: dict | None = None) -> int | None:
    """Cria o corte no banco. Se ele já existe (episódio retomado), devolve None para pular,
    ou o id para editar de novo quando a edição anterior falhou."""
    chave = f"{formato}:{c['inicio']:.1f}:{c['fim']:.1f}"
    existente = db.one("SELECT id, status FROM cortes WHERE episodio_id = ? AND chave = ?", ep["id"], chave)
    if existente is None:  # cortes de antes desta versão não têm chave: compara os tempos
        existente = db.one("SELECT id, status FROM cortes WHERE episodio_id = ? AND chave IS NULL"
                           " AND COALESCE(formato, 'curto') = ? AND ABS(inicio - ?) < 1 AND ABS(fim - ?) < 1",
                           ep["id"], formato, c["inicio"], c["fim"])
    if existente:
        if existente["status"] in ("erro", "cortando"):
            db.update("cortes", existente["id"], status="cortando", erro=None, chave=chave)
            return existente["id"]
        return None
    titulos = [t for t in c.get("titulos_alternativos") or [] if t and t != c["titulo_youtube"]][:3]
    alternativas = {"titulos": titulos,
                    "ganchos": [g for g in c.get("ganchos_alternativos") or [] if g and g != c["gancho"]][:2]}
    textos_ia = {k: c[k] for k in ("gancho", "titulo_youtube", "legenda_tiktok", "descricao")}
    return db.run(
        "INSERT INTO cortes (episodio_id, nicho, formato, partes, inicio, fim, nota, motivo, riscos, gancho,"
        " titulo_youtube, legenda_tiktok, descricao, hashtags, plataformas, status, chave, alternativas,"
        " destaques, textos_ia, titulos_alt, notas, miniatura_texto, comentario, quem_fala, quem_fala_s, cartoes,"
        " criado_em)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?, 'cortando', ?,?,?,?,?,?,?,?,?,?,?,?)",
        ep["id"], ep["nicho"], formato, json.dumps(c["partes"], ensure_ascii=False), c["inicio"], c["fim"],
        c["nota"], c["motivo"], c["riscos"], c["gancho"], c["titulo_youtube"], c["legenda_tiktok"],
        c["descricao"], json.dumps(c["hashtags"], ensure_ascii=False), json.dumps(plats), chave,
        json.dumps(alternativas, ensure_ascii=False), json.dumps(c.get("destaques") or [], ensure_ascii=False),
        json.dumps(textos_ia, ensure_ascii=False), json.dumps(titulos, ensure_ascii=False),
        json.dumps(c.get("notas") or {}), _linhas_miniatura(c), analyze.comentario_json(c),
        (c.get("quem_fala") or "").strip(), float(c.get("quem_fala_s") or 0),
        json.dumps(_cartoes_conferidos(c, tr) if formato == "curto" else [], ensure_ascii=False), db.now())


def _cortes_do_formato(ep: dict, tr: dict, nicho: dict, cfg: dict, formato: str, fmt: dict, pasta: Path) -> list[int]:
    """Ids dos cortes deste formato que ainda precisam ser editados (pede à IA se preciso)."""
    ja = db.q("SELECT id, status FROM cortes WHERE episodio_id = ? AND COALESCE(formato, 'curto') = ?",
              ep["id"], formato)
    if ja and not (pasta / f"analise_{formato}.json").exists():
        # análise feita numa versão que não guardava a resposta: só termina os que faltam (sem chamar a IA)
        faltam = [c["id"] for c in ja if c["status"] in ("cortando", "erro")]
        for cid in faltam:
            db.update("cortes", cid, status="cortando", erro=None)
        log.info("%s: análise já feita, %d de %d cortes faltando", formato, len(faltam), len(ja))
        return faltam
    res = analyze.selecionar(_resposta_ia(ep, tr, nicho, cfg, formato, pasta), tr, cfg, formato)
    ep.setdefault("_filtro", []).append({"formato": formato, "sugeridos": res.get("sugeridos", 0),
                                         "melhor_fora": res.get("melhor_fora")})
    if res.get("resumo") and not ep.get("resumo"):
        ep["resumo"] = res["resumo"]
        db.update("episodios", ep["id"], resumo=res["resumo"])
    plats = fmt.get("plataformas", ["youtube", "tiktok"])
    ep_ed_arq = EPISODES_DIR / ep["id"] / "edicao.json"
    if ep_ed_arq.exists():
        try:
            ep_ed = json.loads(ep_ed_arq.read_text(encoding="utf-8"))
            if isinstance(ep_ed.get("plataformas"), list) and ep_ed["plataformas"]:
                plats = ep_ed["plataformas"]
        except (OSError, ValueError):
            pass
    return [cid for c in res["cortes"] if (cid := _registrar_corte(ep, formato, c, plats, tr)) is not None]


def processar_episodio(ep: dict, cfg: dict):
    """Baixa, transcreve, analisa e edita. Pode ser retomado: o que já foi feito não se repete."""
    nicho = cfg["nichos"].get(ep["nicho"], {})
    pasta = EPISODES_DIR / ep["id"]
    t0 = time.monotonic()
    ja_transcrito = (pasta / "transcricao.json").exists()
    retomando = ep.get("status") == "pausado"
    db.update("episodios", ep["id"], status="processando", erro=None, iniciado_em=db.now())
    CONTROLE.comecar_episodio(ep)
    formatos = []
    for formato in nicho.get("formatos", ["curto"]):
        fmt = cfg["formatos"].get(formato)
        if not fmt:
            log.warning("Formato '%s' não existe em config.yaml", formato)
        elif (ep.get("duracao") or 0) >= fmt["duracao_min_s"] * 1.5:  # senão o episódio é curto demais
            formatos.append((formato, fmt))
    download = None
    interrompido = False
    try:
        log.info("%s %s", "↻ Retomando" if retomando else "▶", ep["titulo"])
        CONTROLE.entrar_fase("baixar", "baixando o áudio")
        audio = yt.download_audio(ep["url"], pasta, progresso=CONTROLE.medir)
        if formatos and cfg["edicao"].get("baixar_episodio_completo", True):
            download = _Download(ep["url"], pasta)  # baixa o vídeo enquanto o Whisper transcreve
            download.start()
        CONTROLE.entrar_fase("transcrever", "lendo a transcrição" if ja_transcrito
                             else "transcrevendo (a parte mais demorada)")
        with estado.esperar_trava("gpu"):  # o canal dark (Chatterbox) também usa a placa
            tr = transcribe.transcribe(audio, cfg, progresso=CONTROLE.medir)
        CONTROLE.formatos_total = len(formatos)
        CONTROLE.entrar_fase("analisar")
        n = int(por_sistema(cfg["edicao"].get("renders_simultaneos", 1)))
        # os cortes editam enquanto a IA escolhe os do próximo formato; o `with` espera todos terminarem
        with ThreadPoolExecutor(max_workers=max(1, n)) as pool:
            for formato, fmt in formatos:
                CONTROLE.ponto(f"IA escolhendo os trechos ({formato})")
                CONTROLE.fase = "analisar"
                faltam = _cortes_do_formato(ep, tr, nicho, cfg, formato, fmt, pasta)
                with CONTROLE._trava:
                    CONTROLE.cortes_total += len(faltam)
                    CONTROLE.formatos_feitos += 1
                if not faltam:
                    continue
                completo = None
                if download is not None:
                    if download.is_alive():
                        CONTROLE.em("esperando o download do vídeo do episódio")
                    completo = download.resultado()
                for i, cid in enumerate(faltam, 1):
                    pool.submit(_renderizar_com_controle, cid, ep, tr, cfg,
                                f"editando o corte {formato} {i} de {len(faltam)}", completo)
            CONTROLE.fase = "editar"  # a IA acabou; o `with` espera os cortes que ainda estão editando
        if CONTROLE.parando:
            raise Interrompido()
        campos = {"status": "pronto"}
        if not ja_transcrito and not retomando:
            campos["processado_s"] = round(time.monotonic() - t0)
        aviso = None
        if not db.one("SELECT id FROM cortes WHERE episodio_id = ? LIMIT 1", ep["id"]):
            aviso = campos["erro"] = aviso_sem_cortes(ep.get("_filtro") or [], cfg, bool(formatos))
            log.warning("%s: %s", ep["titulo"], aviso)
        db.update("episodios", ep["id"], **campos)
        CONTROLE.terminar_episodio("pronto", db.one(
            "SELECT COUNT(*) AS n FROM cortes WHERE episodio_id = ? AND status = 'revisar'", ep["id"])["n"], aviso)
        audio.unlink(missing_ok=True)  # a transcrição fica salva
    except Interrompido:
        interrompido = True
        log.info("⏹ Episódio pausado: %s (retome pela tela Rodada)", ep["titulo"])
        db.update("episodios", ep["id"], status="pausado", erro=None)
        CONTROLE.terminar_episodio("pausado", 0)
    except Exception as ex:
        log.error("Falha no episódio %s: %s\n%s", ep["id"], ex, traceback.format_exc())
        db.update("episodios", ep["id"], status="erro", erro=str(ex)[:500])
        CONTROLE.terminar_episodio("erro", 0, str(ex)[:200])
    finally:
        if download is not None:
            download.join()
        if not interrompido:  # pausado guarda o vídeo para retomar
            (pasta / "video.mp4").unlink(missing_ok=True)  # episódio completo: grande e não é mais necessário
        CONTROLE.feitos += 0 if interrompido else 1


NOMES_FORMATO = {"curto": ("curto", "curtos"), "longo": ("longo", "longos"), "compilado": ("compilado", "compilados")}


def aviso_sem_cortes(filtro: list[dict], cfg: dict, tinha_formato: bool = True) -> str:
    """Por que um episódio terminou sem nenhum corte (vai para a tela, no lugar do erro)."""
    if not tinha_formato:
        return "Nenhum corte: o episódio é curto demais para os formatos do nicho."
    partes, melhor = [], None
    for f in filtro:
        um, varios = NOMES_FORMATO.get(f["formato"], (f["formato"], f["formato"] + "s"))
        n = f["sugeridos"]
        partes.append(f"nenhum {um}" if not n else f"{n} {um if n == 1 else varios}")
        if f.get("melhor_fora") is not None:
            melhor = max(melhor or 0, f["melhor_fora"])
    sugeriu = " e ".join(partes) if partes else "nada"
    minimo = cfg["limites"]["nota_minima"]
    if melhor is not None:
        nota = f"{melhor:.1f}".replace(".", ",")
        return (f"Nenhum corte passou na nota: a IA sugeriu {sugeriu}, a melhor nota foi {nota} e o mínimo é "
                f"{minimo}. Dá para cortar de novo ou baixar a nota mínima em Ajustes.")
    return f"Nenhum corte: a IA sugeriu {sugeriu} e nenhum trecho serviu. Dá para cortar de novo."


def _renderizar_com_controle(cid, ep, tr, cfg, etapa, completo=None):
    try:
        CONTROLE.ponto(etapa)
    except Interrompido:
        return  # o corte continua 'cortando' e é feito quando o episódio for retomado
    try:
        renderizar_corte(cid, ep, tr, cfg, etapa, completo=completo)
    finally:
        CONTROLE.corte_pronto()


# ---------------------------------------------------------------- arquivos de um corte
def _arquivos_corte(cid: int) -> list[Path]:
    return (list(CLIPS_DIR.glob(f"corte_{cid}.*")) + list(CLIPS_DIR.glob(f"corte_{cid}_*"))
            + list(EXPORTS_DIR.glob(f"*/*/corte_{cid}.*")) + list(EXPORTS_DIR.glob(f"*/*/corte_{cid}_*"))
            + [a for p in EXPORTS_DIR.glob(f"*/corte_{cid}") for a in p.rglob("*")])


def tamanho_arquivos_corte(cid: int) -> int:
    """Bytes que `apagar_arquivos_corte` liberaria."""
    return sum(a.stat().st_size for a in _arquivos_corte(cid) if a.is_file())


def apagar_arquivos_corte(cid: int) -> tuple[int, int]:
    """Apaga do disco o vídeo, a capa, as miniaturas e as sobras de um corte (partes, recorte da
    pessoa) e as cópias na pasta de exportados. Volta (arquivos, bytes). O registro no banco fica,
    para a IA não repetir o corte."""
    import shutil
    n = tamanho = 0
    for arq in _arquivos_corte(cid):
        try:
            if arq.is_file():
                tamanho += arq.stat().st_size
                arq.unlink()
                n += 1
        except FileNotFoundError:
            pass
    for pasta in EXPORTS_DIR.glob(f"*/corte_{cid}"):  # pacote do YouTube manual (vídeo, miniatura, textos)
        shutil.rmtree(pasta, ignore_errors=True)
    db.update("cortes", cid, arquivo=None, thumb=None, miniatura=None, miniaturas=None)
    return n, tamanho


# ---------------------------------------------------------------- edição de um corte
def partes_do_corte(c: dict) -> list[dict]:
    if c.get("partes"):
        return json.loads(c["partes"])
    return [{"inicio": c["inicio"], "fim": c["fim"], "titulo": c.get("titulo_youtube") or ""}]


def _tarja_da_parte(c: dict, quem: str, compilado: bool, p: dict, words: list[dict], pod: dict | None,
                    ja_mostrada: bool) -> tuple[str, str, float] | None:
    """Tarja de quem fala nesta parte: (nome, "no Podcast", início no vídeo sem pausas) ou None.

    Compilado: a pessoa é a do compilado e todo capítulo é fala dela → tarja no começo de cada capítulo.
    Longo: só uma vez, na primeira frase da pessoa segundo a IA (`quem_fala_s`, tempo no episódio).
    Sem nome, ou sem o tempo dentro do corte, não tem tarja (melhor nada do que o nome na pessoa errada)."""
    if not quem:
        return None
    rodape = f"no {pod['nome']}" if pod else ""
    if compilado:
        return quem, rodape, 0.3
    try:
        t = float(c.get("quem_fala_s") or 0)
    except (TypeError, ValueError):
        return None
    if ja_mostrada or not (p["inicio"] <= t < p["fim"]):
        return None
    w = next((w for w in words if w.get("o", -1) >= t - 0.05), None)
    return (quem, rodape, w["s"]) if w else None


def _cartoes_da_parte(c: dict, formato: str, p: dict, words: list[dict], cfg: dict) -> list[tuple[str, float]]:
    """Cartões de número (curtos) desta parte: (texto, instante no vídeo sem pausas), achado pela palavra
    em que o número é dito (`o` = tempo no episódio)."""
    if formato != "curto" or not cfg["edicao"].get("cartoes", True):
        return []
    out = []
    for cart in json.loads(c.get("cartoes") or "[]"):
        texto, o = (cart.get("texto") or "").strip(), cart.get("o")
        if not texto or o is None or not (p["inicio"] <= float(o) < p["fim"]):
            continue
        w = next((w for w in words if w.get("o", -1) >= float(o) - 0.05), None)
        if w:
            out.append((texto, w["s"]))
    return out


def renderizar_corte(cid: int, ep: dict, tr: dict, cfg: dict, etapa: str | None = None,
                     completo: Path | None = None, avulso: bool = False, aviso=None):
    """Edita o corte. `completo`: o episódio inteiro já baixado (rodada). Sem ele, baixa o que
    precisar; com `avulso` (refazer fora da rodada), apaga no fim o que baixou.
    `aviso(etapa, frac_da_etapa, frac_geral)`: andamento para a tela (refazer)."""
    aviso = aviso or (lambda *a: None)
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    formato = c.get("formato") or "curto"
    orient = cfg["formatos"].get(formato, {}).get("orientacao", "vertical")
    partes = partes_do_corte(c)
    destaques = json.loads(c.get("destaques") or "[]")
    compilado = formato == "compilado"
    # cartela entre as partes: compilado ("SEGREDO 02") e longo ("PARTE 02" + a frase-ponte da IA)
    cartela_s = float(cfg["formatos"].get(formato, {}).get("cartela_s", 0)) if formato in ("longo", "compilado") else 0.0
    quem = (c.get("quem_fala") or "").strip() if (formato in ("longo", "compilado")
                                                   and cfg["edicao"].get("tarja", True)) else ""
    tarja_mostrada = False
    temporarios, baixados, completos = [], [], {}
    try:
        renders, infos, todas_palavras, total, fontes_mini = [], [], [], 0.0, []
        total_s = sum(p["fim"] - p["inicio"] for p in partes)
        # baixar o episódio inteiro uma vez é bem mais rápido que baixar trecho por trecho
        inteiro = (completo is not None or cfg["edicao"].get("baixar_episodio_completo", True)
                   or formato in ("longo", "compilado") or total_s > 240)
        completos = {ep["id"]: completo} if completo else {}
        fontes = {ep["id"]: (ep, tr)}

        def fonte(p):
            """Episódio e transcrição de uma parte (num compilado, cada parte pode vir de um episódio)."""
            eid = p.get("episodio") or ep["id"]
            if eid not in fontes:
                e2 = db.one("SELECT * FROM episodios WHERE id = ?", eid)
                fontes[eid] = (e2, json.loads((EPISODES_DIR / eid / "transcricao.json").read_text(encoding="utf-8")))
            return fontes[eid]

        for k, p in enumerate(partes):
            ep_p, tr_p = fonte(p)
            if inteiro:
                if ep_p["id"] not in completos:
                    destino = EPISODES_DIR / ep_p["id"] / "video.mp4"
                    with BAIXANDO:  # dois cortes em paralelo não baixam o mesmo arquivo duas vezes
                        if not destino.exists():
                            CONTROLE.em("baixando o vídeo do episódio (para editar os cortes)")
                            baixados.append(destino)
                            aviso("baixando o vídeo do episódio", 0.0, 0.0)

                        def _baixando(f):
                            CONTROLE.em(f"baixando o vídeo do episódio ({f:.0%})")
                            aviso("baixando o vídeo do episódio", f, 0.3 * f)
                        completos[ep_p["id"]] = yt.download_video(ep_p["url"], EPISODES_DIR / ep_p["id"],
                                                                  progresso=_baixando)
                trecho, ini = completos[ep_p["id"]], 0.0
            else:
                ini = max(0.0, p["inicio"] - PAD)
                aviso("baixando o trecho do episódio", None, 0.02)
                trecho = yt.download_section(ep_p["url"], ini, p["fim"] + PAD,
                                             EPISODES_DIR / ep_p["id"] / f"trecho_{cid}_{k}.mp4")
                temporarios.append(trecho)
            if etapa:
                CONTROLE.em(f"{etapa} (parte {k + 1}/{len(partes)})" if len(partes) > 1 else etapa)
            # "o" guarda o tempo no episódio: a tela usa para achar a frase no vídeo pronto
            words = [{"w": w["w"], "s": w["s"] - p["inicio"], "e": w["e"] - p["inicio"], "o": w["s"]}
                     for w in transcribe.words_between(tr_p, p["inicio"], p["fim"])]
            out = CLIPS_DIR / (f"corte_{cid}.mp4" if len(partes) == 1 else f"corte_{cid}_parte{k}.mp4")
            cfg_p = cfg
            ep_ed_arq = EPISODES_DIR / ep_p["id"] / "edicao.json"
            if ep_ed_arq.exists():
                try:
                    ep_ed = json.loads(ep_ed_arq.read_text(encoding="utf-8"))
                    if isinstance(ep_ed, dict) and ep_ed:
                        cfg_p = {**cfg, "edicao": {**cfg["edicao"], **ep_ed}}
                except (OSError, ValueError):
                    pass
            analise_c = json.loads(c.get("analise") or "{}")
            corte_ed = analise_c.get("edicao")
            if isinstance(corte_ed, dict) and corte_ed:
                cfg_p = {**cfg_p, "edicao": {**cfg_p["edicao"], **corte_ed}}
            off, dur_p, segs = p["inicio"] - ini, p["fim"] - p["inicio"], None
            if cfg_p["edicao"].get("remover_pausas", True):
                r = edit.pausas(dur_p, words, edit.pausa_maxima(cfg_p, formato))
                if r:
                    segs, words, _ = r
            internos = json.loads(c.get("analise") or "{}").get("cortes_internos") or []
            if internos:
                exc_rel = [(a - p["inicio"], b - p["inicio"]) for a, b in internos
                           if b > p["inicio"] and a < p["fim"]]
                r_exc = edit.aplicar_exclusoes(dur_p, words, segs, exc_rel, offset_ep=p["inicio"])
                if r_exc:
                    segs, words, _ = r_exc
            # compilado: cada capítulo abre com o próprio título ("Segredo 1: ...") e todas as partes
            # saem em 30 fps, para juntar sem recodificar mesmo vindo de vídeos diferentes. Do 2º
            # capítulo em diante, uma cartela marca a troca (e é um ponto limpo para o anúncio do meio).
            cartela = None
            pod = db.one("SELECT nome FROM podcasts WHERE id = ?", ep_p.get("podcast_id"))
            if compilado and k > 0 and cartela_s > 0:
                cartela = (p["titulo"], f"no {pod['nome']}" if pod else "")
            elif formato == "longo" and k > 0 and cartela_s > 0:
                texto = (p.get("ponte") or p.get("titulo") or "").strip()
                cartela = (f"Parte {k + 1}: {texto}", "")
            tarja = _tarja_da_parte(c, quem, compilado, p, words, pod, tarja_mostrada)
            tarja_mostrada = tarja_mostrada or tarja is not None
            cartoes_parte = _cartoes_da_parte(c, formato, p, words, cfg)
            base = 0.3 if baixados else 0.05
            rotulo = f"editando o vídeo (parte {k + 1}/{len(partes)})" if len(partes) > 1 else "editando o vídeo"
            edit.acompanhar(lambda f, et, k=k, base=base, rotulo=rotulo: aviso(
                rotulo if et == "editando" else et, f if et == "editando" else None,
                base + (0.95 - base) * (k + f) / len(partes)))
            try:
                info = edit.render(trecho, out, off, dur_p, words, p["titulo"] if compilado else c["gancho"], cfg_p,
                                   orientacao=orient, mostrar_gancho=compilado or k == 0, segs=segs,
                                   vinheta=(k == len(partes) - 1), fps=30.0 if compilado else None, cartela=cartela,
                                   destaques=destaques, tarja=tarja, cartoes=cartoes_parte)
            finally:
                edit.acompanhar(None)
            fontes_mini.append((trecho, off, p["fim"] - p["inicio"]))
            renders.append(out)
            infos.append(info)
            desloc = total + (cartela_s if cartela else 0.0)
            todas_palavras += [{**w, "s": w["s"] + desloc, "e": w["e"] + desloc} for w in words]
            total += info["duracao"]
        final = CLIPS_DIR / f"corte_{cid}.mp4"
        aviso("finalizando (capa e miniatura)", None, 0.96)
        if len(renders) > 1:
            edit.juntar(renders, final)
            temporarios += [r for r in renders]
            for i in infos[1:]:
                if i.get("thumb"):
                    temporarios.append(Path(i["thumb"]))
            thumb = None
            if infos[0].get("thumb"):
                thumb = final.with_suffix(".jpg")
                Path(infos[0]["thumb"]).replace(thumb)
        else:
            thumb = Path(infos[0]["thumb"]) if infos[0].get("thumb") else None
        rostos = [i["rosto_visivel"] for i in infos if i["rosto_visivel"] is not None]
        fala = max(total - float((cfg["edicao"].get("vinheta") or {}).get("segundos", 0)), 1.0)  # sem a vinheta
        analise = {
            "formato": formato, "orientacao": orient, "layout": infos[0]["layout"],
            "rosto_visivel": min(rostos) if rostos else None, "duracao": round(total, 1), "partes": len(partes),
            "duracoes_partes": [i["duracao"] for i in infos],
            "primeira_fala_s": round(todas_palavras[0]["s"], 2) if todas_palavras else None,
            "palavras_por_segundo": round(len(todas_palavras) / fala, 2),
            "gancho_renderizado": c["gancho"] or "", "renderizado_em": db.now(),
            "dividida": max((i.get("dividida", 0) for i in infos), default=0),
        }
        analise["alertas"] = _alertas(analise, todas_palavras, fala)
        if compilado:  # a IA deduz quem fala pelo texto: confere o rosto da pessoa em cada capítulo
            CONTROLE.em("conferindo o rosto da pessoa em cada capítulo")
            try:
                from . import miniatura
                sem = miniatura.capitulos_sem_pessoa(partes)
                if sem:
                    analise["alertas"].append(
                        "o rosto da pessoa principal não aparece em: " + "; ".join(partes[k]["titulo"] for k in sem)
                        + ". Pode ser fala do apresentador: assista esses capítulos antes de aprovar")
                analise["capitulos_sem_pessoa"] = sem
            except Exception as ex:
                log.warning("Conferência de rosto do compilado %s falhou: %s", cid, ex)
        miniaturas, escolhida = _miniaturas(c, cid, cfg, formato, fontes_mini)
        palavras = [{"w": w["w"], "s": round(w["s"], 2), "e": round(w["e"], 2), "o": round(w.get("o", 0), 2)}
                    for w in todas_palavras]
        final.with_suffix(".json").write_text(json.dumps({"palavras": palavras}, ensure_ascii=False),
                                              encoding="utf-8")
        db.update("cortes", cid, arquivo=str(final), thumb=str(thumb) if thumb else None, analise=analise,
                  miniaturas=miniaturas, miniatura=escolhida, status="revisar", erro=None)
    except Exception as ex:
        log.error("Falha ao editar corte %s: %s\n%s", cid, ex, traceback.format_exc())
        db.update("cortes", cid, status="erro", erro=str(ex)[:500])
    finally:
        for t in temporarios:
            if t != CLIPS_DIR / f"corte_{cid}.mp4":
                Path(t).unlink(missing_ok=True)
        if avulso:
            # o vídeo do episódio que um corte anterior da fila deixou baixado também sai no último
            usados = [Path(v) for v in completos.values() if v and Path(v).parent.parent == EPISODES_DIR]
            for b in dict.fromkeys(baixados + usados):
                # outro corte do mesmo episódio na fila de refazer usa o mesmo vídeo: só apaga no último
                if not db.one("SELECT id FROM cortes WHERE status = 'refazer' AND episodio_id = ? LIMIT 1",
                              b.parent.name):
                    b.unlink(missing_ok=True)


def _miniaturas(c: dict, cid: int, cfg: dict, formato: str, fontes: list) -> tuple[list[str], str | None]:
    """Opções de miniatura dos vídeos longos e compilados, e a escolhida.

    A primeira, quando a IA escreveu as 3 linhas, é a do estilo do canal (pessoa recortada e texto
    grosso, `miniatura.py`); as outras usam quadros do vídeo com o gancho (`edit.miniaturas`).
    """
    if formato not in ("longo", "compilado"):
        return [], None
    opcoes: list[str] = []
    if c.get("miniatura_texto"):
        CONTROLE.em("gerando a miniatura")
        try:
            from . import miniatura
            opcoes.append(str(miniatura.gerar(cid, cfg)))
        except Exception as ex:
            log.warning("Miniatura do corte %s (estilo do canal) falhou: %s", cid, ex)
    if cfg["edicao"].get("miniaturas", True):
        try:  # quadros do vídeo original (sem legenda)
            opcoes += edit.miniaturas(fontes, c["gancho"] or c["titulo_youtube"], cfg, CLIPS_DIR / f"corte_{cid}",
                                      n=3 - len(opcoes))
        except Exception as ex:
            log.warning("Miniaturas do corte %s não foram geradas: %s", cid, ex)
    escolhida = c.get("miniatura")
    if escolhida is None or (escolhida and escolhida not in opcoes):
        escolhida = opcoes[0] if opcoes else None
    return opcoes, escolhida


def capitulos(c: dict) -> str | None:
    """Capítulos do YouTube para compilados (precisa de 3+ partes de pelo menos 10 s)."""
    partes = partes_do_corte(c)
    if len(partes) < 3:
        return None
    analise = c.get("analise")
    analise = json.loads(analise) if isinstance(analise, str) else (analise or {})
    duracoes = analise.get("duracoes_partes") or [p["fim"] - p["inicio"] for p in partes]
    linhas, t = [], 0.0
    for p, d in zip(partes, duracoes):
        linhas.append(f"{int(t // 60)}:{int(t % 60):02d} {p['titulo']}")
        t += d
    return "\n".join(linhas)


def _alertas(info: dict, words: list, dur: float) -> list[str]:
    a = []
    if info["layout"] == "rosto" and (info.get("rosto_visivel") or 0) < 0.8:
        a.append("rosto some em parte do corte; confira o enquadramento")
    if info["layout"] == "desfocado":
        a.append("usado layout com fundo desfocado (sem rosto claro ou vídeo em outra proporção)")
    if words and words[0]["s"] > 1.0:
        a.append("silêncio no começo do corte")
    if dur and len(words) / dur < 1.4:
        a.append("pouca fala para o tempo (pode ter música ou pausa longa)")
    return a


# ---------------------------------------------------------------- refazer
def transcricao(ep_id: str) -> dict:
    return json.loads((EPISODES_DIR / ep_id / "transcricao.json").read_text(encoding="utf-8"))


def pedir_refazer(cid: int) -> bool:
    """Põe o corte na fila de refazer (a tela e a rodada usam a mesma fila)."""
    return db.update_se("cortes", cid, ("revisar", "erro", "rejeitado"), status="refazer", erro=None,
                        decidido_em=db.now())


def definir_trecho(cid: int, inicio: float, fim: float, cfg: dict,
                   excluir: list[tuple[float, float]] | None = None) -> tuple[bool, str]:
    """Novo início, fim e exclusões internas escolhidos na transcrição. O vídeo é refeito sem chamar a IA."""
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    if not c or c["status"] not in ("revisar", "erro"):
        return False, "Este corte não está mais em revisão."
    if len(partes_do_corte(c)) > 1:
        return False, "Ajuste de trecho só funciona em cortes de uma parte."
    formato = c.get("formato") or "curto"
    fmt = cfg["formatos"].get(formato, {})
    limite = fmt.get("duracao_max_s", 90) if formato == "longo" else max(fmt.get("duracao_max_s", 90),
                                                                          LIMITE_SHORTS_S)
    try:
        tr = transcricao(c["episodio_id"])
    except FileNotFoundError:
        return False, "A transcrição deste episódio não está mais no computador."
    exc_limpos = [[round(float(a), 2), round(float(b), 2)] for a, b in (excluir or [])
                  if float(b) > float(a)]
    dur_exc = sum(max(0.0, min(b, fim) - max(a, inicio)) for a, b in exc_limpos)
    if (fim - inicio - dur_exc) > limite + 1:
        return False, f"O trecho tem {ui.duracao(fim - inicio - dur_exc)}; o máximo para {formato} é {ui.duracao(limite)}."
    novo = analyze.ajustar_trecho(inicio, fim, tr, limite + dur_exc)
    if not novo or (novo[1] - novo[0] - dur_exc) < 10:
        return False, "Escolha um trecho com pelo menos 10 segundos de fala."
    titulo = partes_do_corte(c)[0].get("titulo") or c.get("titulo_youtube") or ""
    analise_d = json.loads(c.get("analise") or "{}")
    if exc_limpos:
        analise_d["cortes_internos"] = exc_limpos
    else:
        analise_d.pop("cortes_internos", None)
    db.update("cortes", cid, inicio=novo[0], fim=novo[1],
              partes=[{"inicio": novo[0], "fim": novo[1], "titulo": titulo}],
              analise=analise_d)
    pedir_refazer(cid)
    log.info("Corte %s: novo trecho %.1f–%.1f (exclusões=%d), na fila para refazer", cid, *novo, len(exc_limpos))
    return True, f"Novo trecho de {ui.duracao(novo[1] - novo[0] - dur_exc)}. O vídeo vai ser refeito."


def aviso_refazer(cid: int):
    """Função que grava o andamento do corte sendo refeito (a tela mostra no cartão dele)."""
    inicio, ultimo = db.now(), [0.0, ""]

    def aviso(etapa: str, frac: float | None, geral: float | None):
        agora = time.monotonic()
        if etapa == ultimo[1] and agora - ultimo[0] < 1.0:
            return  # no máximo uma gravação por segundo
        ultimo[:] = [agora, etapa]
        try:
            estado.put("refazendo", {"id": cid, "etapa": etapa, "frac": frac, "geral": geral, "inicio": inicio,
                                     "atualizado_em": db.now()})
            estado.progresso(etapa=f"corte {cid}: {etapa}" + (f" ({frac:.0%})" if frac is not None else ""))
        except Exception as ex:  # banco ocupado não pode derrubar a edição
            log.debug("Andamento do refazer não salvo: %s", ex)
    return aviso


def andamento_refazer(c: dict) -> dict | None:
    """Para o cartão de um corte em `refazer` ou `cortando`: posição na fila, ou etapa e porcentagem."""
    if c.get("status") == "refazer":
        antes = db.one("SELECT COUNT(*) AS n FROM cortes WHERE status = 'refazer' AND"
                       " (COALESCE(decidido_em, '') < ? OR (COALESCE(decidido_em, '') = ? AND id < ?))",
                       c.get("decidido_em") or "", c.get("decidido_em") or "", c["id"])["n"]
        return {"fila": antes + 1}
    r = estado.get("refazendo")
    if c.get("status") != "cortando" or not r or r.get("id") != c["id"]:
        return None
    try:
        r["decorrido_s"] = (datetime.now() - datetime.fromisoformat(r["inicio"])).total_seconds()
    except (KeyError, ValueError):
        r["decorrido_s"] = None
    return r


def refazer_pendentes(cfg: dict) -> int:
    """Refaz os cortes pedidos na tela. Chamado com a trava da rodada já pega."""
    n = 0
    while True:
        c = db.one("SELECT * FROM cortes WHERE status = 'refazer' ORDER BY decidido_em, episodio_id, id LIMIT 1")
        if not c:
            return n
        if not db.update_se("cortes", c["id"], ("refazer",), status="cortando"):
            continue
        ep = db.one(CORTE_SQL, c["episodio_id"])
        estado.progresso(etapa=f"refazendo o corte {c['id']}")
        aviso = aviso_refazer(c["id"])
        aviso("preparando", None, 0.0)
        try:
            try:
                tr = transcricao(c["episodio_id"])
            except FileNotFoundError:
                db.update("cortes", c["id"], status="erro", erro="a transcrição do episódio não está mais no computador")
                continue
            renderizar_corte(c["id"], ep, tr, cfg, avulso=True, aviso=aviso)
            n += 1
        finally:
            estado.apagar("refazendo")


def refazer_avulso(cfg: dict | None = None) -> bool:
    """Refaz os cortes pendentes quando não há rodada. Se houver, ela refaz entre um episódio e outro."""
    with estado.trava("rodada", espera=0) as ok:
        if not ok:
            return False
        estado.iniciar_progresso("refazer")
        try:
            refazer_pendentes(cfg or load())
        except Exception as ex:
            log.error("Refazer cortes: %s\n%s", ex, traceback.format_exc())
        finally:
            estado.limpar_progresso()
    return True


# ---------------------------------------------------------------- rodada
def _recuperar_interrompidos():
    """Trabalho que ficou pela metade (programa fechado no meio). Só roda com a trava pega.

    O episódio vira "pausado" e continua de onde estava; um corte que estava sendo refeito
    volta para a fila de refazer."""
    m = db.execute("UPDATE episodios SET status = 'pausado' WHERE status = 'processando'")
    n = db.execute("UPDATE cortes SET status = 'refazer' WHERE status = 'cortando' AND episodio_id NOT IN"
                   " (SELECT id FROM episodios WHERE status = 'pausado')")
    if n or m:
        log.info("Retomando trabalho interrompido: %d episódio(s) pausados para continuar, %d corte(s) para refazer",
                 m, n)


def recuperar_interrompidos() -> bool:
    """Para a tela ao abrir: só mexe se nenhuma rodada estiver rodando (em nenhum processo)."""
    with estado.trava("rodada", espera=0) as ok:
        if ok:
            _recuperar_interrompidos()
            estado.limpar_progresso()
        return ok


def razao_processamento() -> float:
    rows = db.q("SELECT processado_s, duracao FROM episodios WHERE processado_s > 0 AND duracao > 0"
                " ORDER BY iniciado_em DESC LIMIT 10")
    return statistics.median([r["processado_s"] / r["duracao"] for r in rows]) if rows else RAZAO_PADRAO


def estimativa_s(ep: dict, razao: float | None = None) -> float:
    return (razao or razao_processamento()) * float(ep.get("duracao") or 3600)


def buscar(cfg: dict | None = None, descobrir_podcasts: bool = True) -> bool:
    """Só procura podcasts e episódios novos; nada é cortado. False se outra busca já está rodando."""
    with estado.trava("busca", espera=0) as ok:
        if not ok:
            return False
        CONTROLE.busca, CONTROLE.busca_erro = "buscando", None
        try:
            cfg = cfg or load()
            discover.liberar_aguardando(cfg)
            discover.sync_config_podcasts(cfg)
            if descobrir_podcasts:
                discover.descobrir_podcasts(cfg)
            discover.descobrir_episodios(cfg)
            discover.expirar_antigos(cfg)
            estado.put("ultima_busca", db.now())
            CONTROLE.busca = "pronta"
        except Exception as ex:
            log.error("Falha na busca: %s\n%s", ex, traceback.format_exc())
            CONTROLE.busca, CONTROLE.busca_erro = "parada", str(ex)[:300]
    return True


def candidatos(cfg: dict) -> list[dict]:
    """Episódios que podem ser cortados, na ordem da fila: os pausados (para retomar), os pedidos
    por você e depois os novos pela nota ajustada pela idade (`discover.prioridade`)."""
    return discover.fila(cfg, 10 ** 6)


def processar_lista(ids: list[str], cfg: dict | None = None) -> bool:
    """Corta exatamente os episódios escolhidos, na ordem dada. False se já havia uma rodada.

    Episódios pedidos por você no meio do caminho entram na frente dos que faltam."""
    with estado.trava("rodada") as ok:
        if not ok:
            log.info("Já existe uma rodada em andamento")
            return False
        cfg = cfg or load()
        estado.iniciar_progresso()
        estado.pedir_parada(False)
        try:
            _recuperar_interrompidos()
            refazer_pendentes(cfg)
            restantes = [e for e in (db.one(CORTE_SQL, i) for i in dict.fromkeys(ids)) if e]
            CONTROLE.comecar([e["titulo"] for e in restantes])
            log.info("%d episódio(s) para cortar", len(restantes))
            razao, vistos, erros = razao_processamento(), set(), 0
            while restantes:
                if CONTROLE.parando or estado.parada_pedida():
                    break  # os que não começaram continuam na fila
                novos = [e for e in discover.fila(cfg, 0) if e["prioridade"] and e["id"] not in vistos
                         and all(e["id"] != r["id"] for r in restantes)]
                if novos:  # pedidos por você (link) entram na frente
                    restantes = novos + restantes
                    CONTROLE.fila[CONTROLE.feitos:CONTROLE.feitos] = [e["titulo"] for e in novos]
                ep = restantes.pop(0)
                vistos.add(ep["id"])
                CONTROLE.previsao_fim = (datetime.now() + timedelta(seconds=estimativa_s(ep, razao) + sum(
                    estimativa_s(e, razao) for e in restantes))).isoformat(timespec="seconds")
                processar_episodio(ep, cfg)
                erros += (db.one("SELECT status FROM episodios WHERE id = ?", ep["id"]) or {}).get("status") == "erro"
                if CONTROLE.parando:
                    break
                refazer_pendentes(cfg)
            if estado.parada_pedida() or CONTROLE.parando:
                log.info("Rodada parada a seu pedido depois de %d episódio(s).", len(vistos))
            elif erros:
                log.warning("Rodada concluída: %d episódio(s), %d com erro (veja em Cortar → Todos os episódios).", len(vistos), erros)
            else:
                log.info("Rodada concluída: %d episódio(s). Abra a tela de revisão para aprovar os cortes.", len(vistos))
        except Exception as ex:
            log.error("Rodada interrompida por erro: %s\n%s", ex, traceback.format_exc())
        finally:
            CONTROLE.terminar()
            estado.limpar_progresso()
            estado.pedir_parada(False)
    return True


def rodar(cfg: dict | None = None, descobrir_podcasts: bool = True, so_prioritarios: bool = False,
          cortar: bool | None = None) -> bool:
    """Uma rodada: busca episódios e corta. Devolve False se já havia outra rodada em andamento.

    `cortar=None` segue `agenda.cortar_sozinho` (agendamento): sem ele, só busca e você confirma
    na tela Rodada; os episódios pedidos por você são cortados de qualquer jeito.
    `so_prioritarios`: não busca; corta só os pedidos por você e os pausados.
    """
    cfg = cfg or load()
    if estado.ocupada("rodada"):
        log.info("Já existe uma rodada em andamento")
        return False
    if so_prioritarios:
        ids = [e["id"] for e in discover.fila(cfg, 0)]
    else:
        buscar(cfg, descobrir_podcasts)
        if cortar is None:
            cortar = cfg["agenda"].get("cortar_sozinho", False)
        if cortar:
            ids = [e["id"] for e in discover.fila(cfg, cfg["limites"]["episodios_por_execucao"])]
        else:
            ids = [e["id"] for e in discover.fila(cfg, 0) if e["prioridade"]]
            log.info("Busca concluída. Confirme os episódios na tela (Rodada) para cortar.")
    if not ids:
        with estado.trava("rodada", espera=0) as ok:  # sem episódios: ainda refaz o que foi pedido
            if ok:
                refazer_pendentes(cfg)
        return True
    return processar_lista(ids, cfg)


def rodar_em_segundo_plano(**kw) -> bool:
    """Para a tela: começa a rodada numa thread. False se já havia uma rodando."""
    if estado.ocupada("rodada"):
        return False
    threading.Thread(target=rodar, kwargs=kw, daemon=True).start()
    return True


def cortar_em_segundo_plano(ids: list[str]) -> bool:
    """Para a tela Rodada: corta os episódios marcados numa thread. False se já havia uma rodando."""
    if estado.ocupada("rodada") or not ids:
        return False
    threading.Thread(target=processar_lista, args=(ids,), daemon=True).start()
    return True


def buscar_em_segundo_plano() -> bool:
    if estado.ocupada("busca"):
        return False
    threading.Thread(target=buscar, daemon=True).start()
    return True


# ---------------------------------------------------------------- episódio por link
def enfileirar_url(url: str, nicho: str, cfg: dict | None = None, confirmo: bool = False) -> dict:
    """Põe um episódio específico na frente da fila, respeitando a carência e as regras do podcast.

    `confirmo=True` é você dizendo que o podcast libera cortes (o comando `processar`
    e a caixinha da tela). Isso fica registrado como prova no podcast.
    """
    cfg = cfg or load()
    if nicho not in cfg["nichos"]:
        return {"ok": False, "msg": f"O nicho '{nicho}' não existe no config.yaml."}
    try:
        info = yt.video_info(url) or {}
    except Exception as ex:
        return {"ok": False, "msg": f"Não consegui abrir esse link no YouTube: {str(ex)[:200]}"}
    canal = (info.get("uploader_url") or info.get("channel_url") or "").rstrip("/")
    if not info.get("id") or not canal:
        return {"ok": False, "msg": "Esse link não parece ser de um vídeo do YouTube."}
    nome = info.get("channel") or info.get("uploader") or canal
    p = db.one("SELECT * FROM podcasts WHERE canal_url = ?", canal)
    if p and rules.effective(p) == "proibido":
        return {"ok": False, "msg": f"O podcast {p['nome']} está marcado como “proibido” para cortes."}
    if p and p["status"] == "pausado":
        return {"ok": False, "msg": f"O podcast {p['nome']} está pausado: {p.get('pausa_motivo') or 'a regra mudou'}. "
                                    "Confira a regra e volte a acompanhar em Ajustes → Podcasts."}
    if not p or not rules.allowed(p):
        if not confirmo:
            return {"ok": False, "precisa_confirmar": True,
                    "msg": f"Não sei se {nome} libera cortes. Marque a confirmação se você tem a liberação."}
        prova = f"Você confirmou a liberação ao pedir o corte de {info.get('webpage_url') or url}"
        if p:
            db.update("podcasts", p["id"], permissao_config="liberado", prova=p.get("prova") or prova,
                      prova_em=p.get("prova_em") or db.now()[:10])
        else:
            db.run("INSERT INTO podcasts (nicho, nome, canal_url, permissao_config, prova, prova_em, status,"
                   " atualizado_em) VALUES (?,?,?, 'liberado', ?, ?, 'ignorado', ?)",
                   nicho, nome, canal, prova, db.now()[:10], db.now())
        p = db.one("SELECT * FROM podcasts WHERE canal_url = ?", canal)
    if info.get("live_status") in ("is_live", "is_upcoming"):
        return {"ok": False, "msg": "Esse vídeo ainda está ao vivo ou agendado."}
    if (bloq := rules.episode_blocked(info.get("description") or "")):
        return {"ok": False, "msg": f"A descrição desse episódio proíbe cortes: “{bloq}”"}
    publicado = discover.data_publicacao(info)
    carencia_h = cfg["limites"].get("carencia_horas", 48)
    libera = publicado + timedelta(hours=carencia_h)
    status = "novo" if datetime.now() >= libera else "aguardando"
    existente = db.one("SELECT * FROM episodios WHERE id = ?", info["id"])
    if existente and existente["status"] == "processando":
        return {"ok": True, "pronto": False, "msg": "Esse episódio já está sendo cortado agora."}
    if existente and existente["status"] == "pronto":
        return {"ok": False, "msg": "Esse episódio já foi cortado. Para pedir novos cortes à IA, "
                                    "use “Cortar de novo” em Cortar → Todos os episódios."}
    if existente and existente["status"] == "pausado":
        status = "pausado"  # continua de onde parou
    if existente:
        db.update("episodios", info["id"], status=status, erro=None, prioridade=1, nicho=nicho,
                  libera_em=libera.isoformat(timespec="seconds"))
    else:
        db.run("INSERT INTO episodios (id, podcast_id, nicho, titulo, url, publicado_em, duracao, views, nota,"
               " status, prioridade, libera_em, comentarios, criado_em) VALUES (?,?,?,?,?,?,?,?,?,?,1,?,?,?)",
               info["id"], p["id"], nicho, info.get("title"), info.get("webpage_url") or url,
               publicado.isoformat(timespec="seconds"), info.get("duration"), info.get("view_count"), None,
               status, libera.isoformat(timespec="seconds"), info.get("comment_count"), db.now())
    log.info("Episódio pedido por você: %s (%s)", info.get("title"), status)
    if status == "aguardando":
        return {"ok": True, "pronto": False,
                "msg": f"Na fila. Pela regra de carência ({carencia_h} h depois da publicação), "
                       f"ele será cortado a partir de {ui.quando(libera)}."}
    return {"ok": True, "pronto": True, "msg": "Episódio na fila, na frente dos outros."}


def processar_url(url: str, nicho: str, cfg: dict | None = None) -> dict:
    """Comando `processar`: enfileira e, se não houver rodada, corta agora."""
    cfg = cfg or load()
    r = enfileirar_url(url, nicho, cfg, confirmo=True)
    if r["ok"] and r.get("pronto"):
        if not rodar(cfg, descobrir_podcasts=False, so_prioritarios=True):
            r["msg"] += " Há uma rodada em andamento: ela corta este episódio em seguida."
    return r


# ---------------------------------------------------------------- agenda de postagem
OCUPA_VAGA = vagas.OCUPA_VAGA


def proxima_vaga(nicho: str, cfg: dict, formato: str = "curto", corte_id: int | None = None) -> str:
    """Próximo horário de postagem do canal (ver vagas.py: evita o mesmo episódio em seguida)."""
    return vagas.proxima_vaga(nicho, cfg, formato, corte_id)
