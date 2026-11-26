"""Compilado de UMA pessoa ("Os conselhos de Fulano"), juntando falas de vários episódios liberados.

Estilo do canal Ímpeto: 18–28 min, capítulos numerados ("Segredo 1: ..."), só a pessoa falando.
O estilo de cada nicho (palavras dos capítulos, exemplos de título e de miniatura, cores) fica em
`nichos.<nicho>.compilado` no config.yaml; os limites do formato em `formatos.compilado`.

Fluxo: você digita a pessoa na tela → `buscar_fontes` acha os episódios dos podcasts liberados
do nicho com o nome no título → você marca quais usar → `criar` baixa, transcreve, pede à IA os
capítulos, edita e gera a miniatura. O resultado vai para a revisão como qualquer corte.
"""
from __future__ import annotations

import json
import threading
import traceback
import unicodedata

from . import analyze, db, estado, rules, transcribe, yt
from .config import EPISODES_DIR, load, log


class Busca:
    """Estado da busca de fontes, para a tela."""

    def __init__(self):
        self.estado = "parada"   # parada | buscando | pronta
        self.pessoa = ""
        self.nicho = ""
        self.fontes: list[dict] = []
        self.erro = None


BUSCA = Busca()


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode()
    return " ".join(t.lower().split())


def nichos_com_compilado(cfg: dict) -> list[str]:
    return [n for n, v in cfg["nichos"].items() if v.get("compilado")]


def _fonte(e: dict, p: dict, no_titulo: bool = True) -> dict:
    return {"id": e["id"], "titulo": e.get("title"), "views": e.get("view_count") or 0, "no_titulo": no_titulo,
            "duracao": e.get("duration") or 0, "podcast": p["nome"], "podcast_id": p["id"],
            "url": f"https://www.youtube.com/watch?v={e['id']}"}


def buscar_fontes(pessoa: str, nicho: str, cfg: dict | None = None, por_canal: int = 300):
    """Episódios dos podcasts acompanhados e liberados do nicho com o nome da pessoa no título."""
    cfg = cfg or load()
    BUSCA.estado, BUSCA.pessoa, BUSCA.nicho, BUSCA.fontes, BUSCA.erro = "buscando", pessoa, nicho, [], None
    try:
        partes_nome = _norm(pessoa).split()
        min_dur = cfg["limites"]["duracao_minima_episodio_min"] * 60
        achados = []
        for p in db.q("SELECT * FROM podcasts WHERE status = 'acompanhando' AND nicho = ?", nicho):
            if not rules.allowed(p):
                continue
            try:
                ch = yt.channel_videos(p["canal_url"], por_canal)
            except Exception as ex:
                log.warning("Compilado: falha ao listar %s: %s", p["nome"], ex)
                continue
            for e in ch["entries"]:
                titulo = _norm(e.get("title"))
                if all(n in titulo for n in partes_nome) and (e.get("duration") or 0) >= min_dur:
                    achados.append(_fonte(e, p))
            # muitos podcasts põem o nome do convidado só na descrição: busca no YouTube, fica só com
            # vídeos deste canal e confirma o nome no título ou na descrição
            canal_id = p["canal_url"].rstrip("/").split("/")[-1]
            vistos = {a["id"] for a in achados}
            try:
                resultados = yt.search(f"{pessoa} {p['nome']}", 20)
            except Exception as ex:
                log.warning("Compilado: busca no YouTube falhou para %s: %s", p["nome"], ex)
                resultados = []
            for e in resultados:
                if e["id"] in vistos or canal_id not in (e.get("channel_id") or "", e.get("channel_url") or "",
                                                         e.get("uploader_url") or ""):
                    continue
                if (e.get("duration") or 0) < min_dur:
                    continue
                try:
                    info = yt.video_info(f"https://www.youtube.com/watch?v={e['id']}")
                except Exception:
                    continue
                texto = _norm(f"{info.get('title')} {info.get('description')}")
                if all(n in texto for n in partes_nome):
                    no_titulo = all(n in _norm(info.get("title")) for n in partes_nome)
                    achados.append(_fonte({**e, "title": info.get("title"), "view_count": info.get("view_count")}, p,
                                          no_titulo))
                    vistos.add(e["id"])
        # primeiro os episódios com o nome no título (a pessoa é o convidado); só na descrição pode ser
        # o apresentador ou uma citação
        BUSCA.fontes = sorted(achados, key=lambda x: (not x["no_titulo"], -x["views"]))
        log.info("Compilado de %s: %d episódio(s) encontrados", pessoa, len(BUSCA.fontes))
        BUSCA.estado = "pronta"
    except Exception as ex:
        log.error("Falha na busca do compilado: %s\n%s", ex, traceback.format_exc())
        BUSCA.estado, BUSCA.erro = "parada", str(ex)[:300]


def _garantir_episodio(f: dict, nicho: str) -> dict:
    """A fonte vira uma linha em `episodios` (status 'fonte': não entra nas rodadas normais)."""
    ep = db.one("SELECT * FROM episodios WHERE id = ?", f["id"])
    if not ep:
        info = yt.video_info(f["url"])
        if (bloq := rules.episode_blocked(info.get("description") or "")):
            raise RuntimeError(f"A descrição de “{f['titulo']}” proíbe cortes: {bloq}")
        db.run("INSERT INTO episodios (id, podcast_id, nicho, titulo, url, publicado_em, duracao, views, status,"
               " criado_em) VALUES (?,?,?,?,?,?,?,?, 'fonte', ?)", f["id"], f["podcast_id"], nicho,
               info.get("title"), f["url"], info.get("upload_date"), info.get("duration"), info.get("view_count"),
               db.now())
        ep = db.one("SELECT * FROM episodios WHERE id = ?", f["id"])
    return ep


def criar(pessoa: str, nicho: str, ids: list[str], cfg: dict | None = None) -> bool:
    """Monta o compilado com as fontes escolhidas. Roda no lugar de uma rodada (mesma trava e controle)."""
    from . import pipeline
    cfg = cfg or load()
    fmt = cfg["formatos"]["compilado"]
    with estado.trava("rodada", espera=0) as ok:
        if not ok:
            log.info("Já existe uma rodada em andamento")
            return False
        ctl = pipeline.CONTROLE
        estado.iniciar_progresso("compilado")
        try:
            fontes = [f for f in BUSCA.fontes if f["id"] in ids] or [
                {"id": i, "url": f"https://www.youtube.com/watch?v={i}", "titulo": i, "podcast_id": None} for i in ids]
            fontes = fontes[: int(fmt.get("max_fontes", 4))]
            ctl.comecar([f"Compilado: {pessoa}"])
            ctl.comecar_episodio({"id": "compilado", "titulo": f"Compilado: {pessoa}"})
            eps, trs, n = [], [], len(fontes)
            for k, f in enumerate(fontes):
                ep = _garantir_episodio(f, nicho)
                pasta = EPISODES_DIR / ep["id"]
                # na barra, baixar e transcrever as fontes contam juntos como "Transcrever"
                ctl.entrar_fase("transcrever", f"fonte {k + 1}/{n}: baixando o áudio")
                audio = yt.download_audio(ep["url"], pasta, progresso=lambda x, k=k: ctl.medir((k + 0.1 * x) / n))
                ctl.ponto(f"fonte {k + 1}/{n}: transcrevendo")
                with estado.esperar_trava("gpu"):  # o canal dark (Chatterbox) também usa a placa
                    trs.append(transcribe.transcribe(audio, cfg,
                                                     progresso=lambda x, k=k: ctl.medir((k + 0.1 + 0.9 * x) / n)))
                eps.append(ep)
            ctl.formatos_total = 1
            ctl.entrar_fase("analisar", "IA montando os capítulos")
            res = analyze.analisar_compilado(pessoa, eps, trs, cfg["nichos"][nicho], cfg)
            if not res:
                raise RuntimeError("A IA não achou falas suficientes da pessoa para um compilado bom")
            cid = db.run(
                "INSERT INTO cortes (episodio_id, nicho, formato, partes, inicio, fim, nota, motivo, riscos, gancho,"
                " titulo_youtube, legenda_tiktok, descricao, hashtags, plataformas, status, criado_em, miniatura_texto,"
                " titulos_alt, alternativas, comentario, textos_ia, quem_fala)"
                " VALUES (?,?, 'compilado', ?,?,?,?,?,?,?,?,?,?,?,?, 'cortando', ?, ?, ?, ?, ?, ?, ?)",
                eps[0]["id"], nicho, json.dumps(res["partes"], ensure_ascii=False), 0, res["duracao"], res["nota"],
                res["motivo"], res["riscos"], res["gancho"], res["titulo_youtube"], res["legenda_tiktok"],
                res["descricao"], json.dumps(res["hashtags"], ensure_ascii=False),
                json.dumps(fmt.get("plataformas", ["youtube"])), db.now(),
                json.dumps(res["miniatura"], ensure_ascii=False),
                json.dumps(res.get("titulos_alternativos") or [], ensure_ascii=False),
                json.dumps({"titulos": res.get("titulos_alternativos") or [], "ganchos": []}, ensure_ascii=False),
                analyze.comentario_json(res),
                json.dumps({k: res[k] for k in ("gancho", "titulo_youtube", "legenda_tiktok", "descricao")},
                           ensure_ascii=False), pessoa.strip())
            ctl.formatos_feitos, ctl.cortes_total = 1, 1
            ctl.entrar_fase("editar", "editando o compilado")
            # a edição também gera as miniaturas (a do estilo do canal primeiro)
            pipeline.renderizar_corte(cid, eps[0], trs[0], cfg, "editando o compilado")
            ctl.corte_pronto()
            for ep in eps:  # os vídeos completos das fontes não são mais necessários (a transcrição fica)
                (EPISODES_DIR / ep["id"] / "video.mp4").unlink(missing_ok=True)
            log.info("Compilado de %s pronto para revisão (corte %s)", pessoa, cid)
            ctl.terminar_episodio("pronto", 1)
        except pipeline.Interrompido:
            log.info("⏹ Compilado de %s interrompido (crie de novo para continuar: o que foi baixado e "
                     "transcrito é reaproveitado)", pessoa)
            ctl.terminar_episodio("pausado", 0)
        except Exception as ex:
            log.error("Falha no compilado de %s: %s\n%s", pessoa, ex, traceback.format_exc())
            ctl.em(f"erro: {str(ex)[:200]}")
            ctl.terminar_episodio("erro", 0, str(ex)[:200])
        finally:
            ctl.terminar()
            estado.limpar_progresso()
    return True


def criar_em_segundo_plano(pessoa: str, nicho: str, ids: list[str]) -> bool:
    if estado.ocupada("rodada"):
        return False
    threading.Thread(target=criar, args=(pessoa, nicho, ids), daemon=True).start()
    return True
