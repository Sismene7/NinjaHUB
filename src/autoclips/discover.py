"""Descoberta: quais podcasts acompanhar e quais episódios valem cortes.

1. Podcasts: busca por nicho no YouTube, agrupa por canal, mede audiência
   e lê as regras de cortes na descrição. Vira sugestão (ou é acompanhado
   sozinho, se a config permitir e o canal liberar cortes).
2. Episódios: para os podcasts acompanhados e liberados, olha os vídeos
   recentes e dá nota pela velocidade de views comparada à média do canal.
   Episódios mais novos que a carência ficam "aguardando" e entram na fila depois.
"""
from __future__ import annotations

import math
import re
import statistics
from collections import defaultdict
from datetime import datetime, timedelta

from . import db, rules, yt
from .config import log


def _canal_de_cortes(nome: str) -> bool:
    return bool(re.search(r"\b(cortes?|clipes?|clips|melhores momentos)\b", nome, re.IGNORECASE))


def _canal_url(entry: dict) -> str | None:
    return entry.get("uploader_url") or entry.get("channel_url")


def sync_config_podcasts(cfg: dict):
    """Podcasts escritos no config.yaml passam a ser acompanhados.

    O config.yaml só é reaplicado quando a permissão escrita nele muda. Assim o que
    você muda na tela (ignorar, mudar a permissão) não é desfeito na rodada seguinte.
    """
    for nicho_id, nicho in cfg["nichos"].items():
        for p in nicho["podcasts"]:
            url = p["canal"].rstrip("/")
            perm = p.get("permissao", "desconhecido")
            existing = db.one("SELECT * FROM podcasts WHERE canal_url = ?", url)
            if not existing:
                db.run("INSERT INTO podcasts (nicho, nome, canal_url, permissao_config, permissao_yaml, prova,"
                       " status, atualizado_em) VALUES (?,?,?,?,?,?, 'acompanhando', ?)",
                       nicho_id, p.get("nome", url), url, perm, perm, p.get("prova"), db.now())
                continue
            campos = {"nicho": nicho_id, "nome": p.get("nome", existing["nome"])}
            if existing.get("permissao_yaml") != perm:
                campos.update(permissao_config=perm, permissao_yaml=perm, status="acompanhando")
            if p.get("prova") and not existing.get("prova"):
                campos["prova"] = p["prova"]
            db.update("podcasts", existing["id"], **campos)


def podcasts_do_config(cfg: dict) -> dict[str, str]:
    """canal_url → permissão escrita no config.yaml."""
    return {p["canal"].rstrip("/"): p.get("permissao", "desconhecido")
            for n in cfg["nichos"].values() for p in n["podcasts"]}


def _avaliar_canal(url: str, min_dur: int) -> dict:
    ch = yt.channel_videos(url, 20)
    longos = [e for e in ch["entries"] if (e.get("duration") or 0) >= min_dur and e.get("view_count")]
    views = [e["view_count"] for e in longos] or [e.get("view_count") or 0 for e in ch["entries"]] or [0]
    mediana = int(statistics.median(views))
    seguidores = int(ch.get("channel_follower_count") or 0)
    # Regras: descrição do canal + descrição dos 2 episódios mais recentes
    textos = [ch.get("description") or ""]
    for e in longos[:2]:
        try:
            textos.append(yt.video_info(f"https://www.youtube.com/watch?v={e['id']}").get("description") or "")
        except Exception as ex:  # vídeo privado, com restrição etc.
            log.debug("Sem descrição de %s: %s", e.get("id"), ex)
    perm, evid = rules.detect(*textos)
    nota = max(0.0, min(10.0, (math.log10(max(mediana, 1)) - 3) / 3 * 10))
    return {
        "nome": (ch.get("channel") or ch.get("uploader") or url),
        "seguidores": seguidores, "media_views": mediana, "nota": round(nota, 1),
        "permissao_detectada": perm, "evidencia": evid,
    }


def avaliar_e_cadastrar(url: str, nicho: str, cfg: dict, permissao: str = "desconhecido",
                        prova: str | None = None) -> dict:
    """Cadastra um podcast pelo link do canal (Ajustes → Podcasts)."""
    url = url.strip().rstrip("/")
    for sufixo in ("/videos", "/featured", "/streams", "/shorts"):
        url = url.removesuffix(sufixo)
    if db.one("SELECT id FROM podcasts WHERE canal_url = ?", url):
        return {"ok": False, "msg": "Esse podcast já está na lista."}
    min_dur = cfg["limites"]["duracao_minima_episodio_min"] * 60
    try:
        info = _avaliar_canal(url, min_dur)
    except Exception as ex:
        return {"ok": False, "msg": f"Não consegui abrir esse canal no YouTube: {str(ex)[:200]}"}
    status = "acompanhando" if permissao in rules.ALLOWED else "sugerido"
    db.run("INSERT INTO podcasts (nicho, nome, canal_url, permissao_config, permissao_detectada, evidencia,"
           " seguidores, media_views, nota, prova, prova_em, status, atualizado_em)"
           " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
           nicho, info["nome"], url, permissao, info["permissao_detectada"], info["evidencia"], info["seguidores"],
           info["media_views"], info["nota"], prova or None, db.now()[:10] if prova else None, status, db.now())
    log.info("Podcast cadastrado pela tela: %s (%s, regras detectadas: %s)", info["nome"], permissao,
             info["permissao_detectada"])
    return {"ok": True, "msg": f"{info['nome']} adicionado ({status})."}


def buscas_liberados(nicho: dict) -> list[str]:
    """Buscas extras que tendem a achar podcasts com cortes liberados (Ajustes → Nichos)."""
    tema = " ".join(str(nicho.get("descricao", "")).split(",")[0].split()[:4])
    extras = [f"podcast {tema} cortes liberados"] if tema else []
    if nicho.get("buscas"):
        extras.append(f"{nicho['buscas'][0]} cortes liberados")
    return extras


def descobrir_podcasts(cfg: dict, so_nicho: str | None = None, buscas_extras: bool = False):
    min_dur = cfg["limites"]["duracao_minima_episodio_min"] * 60
    n = cfg["descoberta"]["resultados_por_busca"]
    auto = cfg["descoberta"].get("auto_acompanhar_liberados", False)
    for nicho_id, nicho in cfg["nichos"].items():
        if so_nicho and nicho_id != so_nicho:
            continue
        canais: dict[str, int] = defaultdict(int)
        for busca in list(nicho["buscas"]) + (buscas_liberados(nicho) if buscas_extras else []):
            try:
                for e in yt.search(busca, n):
                    if _canal_de_cortes(e.get("channel") or ""):
                        continue  # canal que já é de cortes: não é fonte original
                    if (e.get("duration") or 0) >= min_dur and _canal_url(e):
                        canais[_canal_url(e).rstrip("/")] += 1
            except Exception as ex:
                log.warning("Busca '%s' falhou: %s", busca, ex)
        for url, _hits in sorted(canais.items(), key=lambda kv: -kv[1]):
            existing = db.one("SELECT * FROM podcasts WHERE canal_url = ?", url)
            if existing and existing["atualizado_em"] and \
                    datetime.fromisoformat(existing["atualizado_em"]) > datetime.now() - timedelta(days=7):
                continue
            try:
                info = _avaliar_canal(url, min_dur)
            except Exception as ex:
                log.warning("Não consegui avaliar %s: %s", url, ex)
                continue
            status = "sugerido"
            if auto and info["permissao_detectada"] in ("liberado", "campanha"):
                status = "acompanhando"
            if existing:
                db.update("podcasts", existing["id"], atualizado_em=db.now(), **info)
            else:
                db.run("INSERT INTO podcasts (nicho, nome, canal_url, permissao_detectada, evidencia, seguidores,"
                       " media_views, nota, status, atualizado_em) VALUES (?,?,?,?,?,?,?,?,?,?)",
                       nicho_id, info["nome"], url, info["permissao_detectada"], info["evidencia"],
                       info["seguidores"], info["media_views"], info["nota"], status, db.now())
            log.info("[%s] %s — nota %.1f, regras: %s", nicho_id, info["nome"], info["nota"], info["permissao_detectada"])


# ---------------------------------------------------------------- episódios
def _nota_episodio(views: int, publicado: datetime, mediana: int | None, comentarios: int | None = None,
                   agora: datetime | None = None) -> float:
    """Compara views com o que o canal costuma fazer na mesma idade, mais um bônus por comentários.

    - idade: views acumulam rápido no começo e devagar depois (curva de potência até 7 dias);
    - 1× o esperado = 5, 2× = 6,5, 4× = 8; só um ponto fora da curva (~10×) chega perto de 10;
    - muitos comentários por view indicam debate forte (bom para cortes): até +1,5;
    - canal sem views conhecidas: não dá para comparar, a parte das views fica neutra (5).
    """
    horas = max(1.0, ((agora or datetime.now()) - publicado).total_seconds() / 3600)
    ratio = 1.0
    if mediana:
        esperado = max(1.0, mediana * min(1.0, (horas / 168) ** 0.45))
        ratio = max(views or 0, 1) / esperado
    nota = 5 + 1.5 * math.log2(ratio)
    if comentarios and views:
        taxa = comentarios / views
        nota += 1.5 if taxa > 0.01 else 1.0 if taxa > 0.005 else 0.5 if taxa > 0.0025 else 0.0
    return round(max(0.0, min(10.0, nota)), 1)


def _mediana_canal(p: dict, longos: list[dict]) -> int:
    """Views típicas de um episódio do canal. Alguns canais (G4) escondem as views na listagem:
    aí usa as views dos episódios já registrados (vêm da página de cada vídeo) ou a média guardada."""
    vistas = [e["view_count"] for e in longos if e.get("view_count")]
    if len(vistas) < max(3, len(longos) // 2):
        vistas = [r["views"] for r in db.q("SELECT views FROM episodios WHERE podcast_id = ? AND views > 0",
                                            p["id"])] or vistas
    if vistas:
        return int(statistics.median(vistas))
    return p.get("media_views") or 0


def data_publicacao(info: dict) -> datetime:
    ts = info.get("timestamp") or info.get("release_timestamp")
    if ts:
        return datetime.fromtimestamp(ts)
    return datetime.strptime(info.get("upload_date") or "19700101", "%Y%m%d")


def _situacao(info: dict, publicado: datetime, cfg: dict) -> tuple[str, str | None]:
    """Status de um episódio pronto para entrar na fila (já passou da carência)."""
    max_idade = timedelta(days=cfg["limites"]["idade_maxima_episodio_dias"])
    if datetime.now() - publicado > max_idade:
        return "ignorado", "episódio antigo"
    if info.get("live_status") in ("is_live", "is_upcoming"):
        return "ignorado", "ao vivo/agendado"
    if (bloq := rules.episode_blocked(info.get("description") or "")):
        return "ignorado", f"descrição proíbe cortes: {bloq}"
    return "novo", None


def descobrir_episodios(cfg: dict):
    lim = cfg["limites"]
    min_dur = lim["duracao_minima_episodio_min"] * 60
    carencia = timedelta(hours=lim.get("carencia_horas", 48))
    for p in db.q("SELECT * FROM podcasts WHERE status = 'acompanhando'"):
        if not rules.allowed(p):
            log.info("Pulando %s: cortes não autorizados (%s)", p["nome"], rules.effective(p))
            continue
        try:
            ch = yt.channel_videos(p["canal_url"], 25)
        except Exception as ex:
            log.warning("Falha ao listar %s: %s", p["nome"], ex)
            continue
        # Vários podcasts (PrimoCast, Os Sócios, Irmãos Dias) lançam o episódio completo como live:
        # ele fica na aba "Ao vivo", e a aba "Vídeos" só tem os cortes curtos.
        try:
            vistos = {e["id"] for e in ch["entries"]}
            ch["entries"] += [e for e in yt.channel_videos(p["canal_url"], 15, aba="streams")["entries"]
                              if e["id"] not in vistos]
        except Exception as ex:  # canal sem aba de lives (G4)
            log.debug("Sem lives em %s: %s", p["nome"], ex)
        longos = [e for e in ch["entries"] if (e.get("duration") or 0) >= min_dur]
        mediana = _mediana_canal(p, longos)
        if not mediana:
            log.warning("%s: sem views para comparar; a nota dos episódios fica neutra", p["nome"])
        campos = {"seguidores": int(ch.get("channel_follower_count") or 0) or p.get("seguidores")}
        if mediana:
            campos["media_views"] = mediana
        db.update("podcasts", p["id"], **campos)
        for e in longos:
            existente = db.one("SELECT * FROM episodios WHERE id = ?", e["id"])
            if existente:
                # na fila: recalcula a nota com as views novas (e corrige notas antigas que travaram em 10)
                if existente["status"] in ("novo", "aguardando") and existente["publicado_em"]:
                    views = e.get("view_count") or existente["views"] or 0
                    nota = _nota_episodio(views, datetime.fromisoformat(existente["publicado_em"]), mediana,
                                          existente.get("comentarios"))
                    db.update("episodios", e["id"], views=views, nota=nota)
                continue
            url = f"https://www.youtube.com/watch?v={e['id']}"
            try:
                info = yt.video_info(url)
            except Exception as ex:
                log.warning("Sem metadados de %s: %s", url, ex)
                continue
            publicado = data_publicacao(info)
            libera = publicado + carencia
            if datetime.now() < libera:
                status, erro = "aguardando", None  # entra na fila quando a carência acabar
            else:
                status, erro = _situacao(info, publicado, cfg)
            nota = _nota_episodio(info.get("view_count") or 0, publicado, mediana, info.get("comment_count"))
            db.run("INSERT INTO episodios (id, podcast_id, nicho, titulo, url, publicado_em, duracao, views, nota,"
                   " status, erro, libera_em, comentarios, criado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   e["id"], p["id"], p["nicho"], info.get("title"), url, publicado.isoformat(timespec="seconds"),
                   info.get("duration"), info.get("view_count"), nota, status, erro,
                   libera.isoformat(timespec="seconds"), info.get("comment_count"), db.now())
            log.info("Episódio %s — nota %s (%s)", info.get("title"), "–" if nota is None else f"{nota:.1f}", status)


def liberar_aguardando(cfg: dict):
    """Episódios cuja carência acabou: confere de novo (views, regras) e põe na fila."""
    agora = db.now()
    for e in db.q("SELECT e.*, p.media_views FROM episodios e JOIN podcasts p ON p.id = e.podcast_id"
                  " WHERE e.status = 'aguardando' AND (e.libera_em IS NULL OR e.libera_em <= ?)", agora):
        try:
            info = yt.video_info(e["url"])
        except Exception as ex:
            if not re.search(r"unavailable|private|removed|deleted|terminated|indispon", str(ex), re.I):
                log.warning("Não consegui conferir %s agora (tento de novo depois): %s", e["titulo"], ex)
                continue  # sem internet ou YouTube instável: o episódio continua esperando
            log.warning("Episódio %s indisponível: %s", e["titulo"], ex)
            db.update("episodios", e["id"], status="ignorado", erro=f"vídeo indisponível: {str(ex)[:200]}")
            continue
        publicado = data_publicacao(info)
        status, erro = _situacao(info, publicado, cfg)
        if e.get("prioridade") and erro == "episódio antigo":
            status, erro = "novo", None  # pedido por você: a idade não importa
        nota = _nota_episodio(info.get("view_count") or 0, publicado, e.get("media_views"), info.get("comment_count"))
        db.update("episodios", e["id"], status=status, erro=erro, views=info.get("view_count"), nota=nota,
                  comentarios=info.get("comment_count"),
                  titulo=info.get("title") or e["titulo"], duracao=info.get("duration") or e["duracao"])
        log.info("Carência terminou: %s → %s", e["titulo"], status)


FILA_SQL = ("SELECT e.*, p.nome AS podcast, p.permissao_config, p.permissao_detectada, p.status AS podcast_status "
            "FROM episodios e JOIN podcasts p ON p.id = e.podcast_id "
            "WHERE e.status IN ('novo', 'pausado') "
            "AND ((e.prioridade > 0 AND p.status != 'pausado') OR p.status = 'acompanhando')")


def fila(cfg: dict, vagas_automaticas: int) -> list[dict]:
    """Próximos episódios: os interrompidos (retomam de onde pararam), os pedidos por você e depois
    os melhores automáticos pela nota ajustada pela idade (`prioridade`)."""
    expirar_antigos(cfg)
    eps = [e for e in db.q(FILA_SQL) if rules.allowed(e)]
    eps.sort(key=lambda e: (e["status"] != "pausado", not e["prioridade"], -prioridade(e, cfg),
                            -(datetime.fromisoformat(e["publicado_em"]).timestamp() if e["publicado_em"] else 0)))
    pedidos = [e for e in eps if e["status"] == "pausado" or e["prioridade"]]
    auto = [e for e in eps if e not in pedidos][:max(0, vagas_automaticas)]
    return pedidos + auto


def expirar_antigos(cfg: dict) -> int:
    """Episódio 'novo' que passou da idade máxima sai da lista (a idade só era checada ao registrar).
    Os pedidos por você ficam: a idade não importa para eles."""
    limite = datetime.now() - timedelta(days=cfg["limites"]["idade_maxima_episodio_dias"])
    antigos = [e["id"] for e in db.q("SELECT id, publicado_em FROM episodios WHERE status = 'novo'"
                                     " AND COALESCE(prioridade, 0) = 0")
               if e["publicado_em"] and datetime.fromisoformat(e["publicado_em"]) < limite]
    for eid in antigos:
        db.update("episodios", eid, status="ignorado", erro="episódio antigo")
    if antigos:
        log.info("%d episódio(s) passaram da idade máxima e saíram da lista", len(antigos))
    return len(antigos)


def prioridade(e: dict, cfg: dict) -> float:
    """Nota ajustada pela idade: a nota compara com o canal na mesma idade, mas para cortar o
    episódio novo vale mais (menos canais de cortes já postaram, o assunto ainda está quente).
    Até 3 dias conta inteira; depois cai até a metade na idade máxima."""
    nota = e.get("nota") or 0
    if not e.get("publicado_em"):
        return nota
    dias = (datetime.now() - datetime.fromisoformat(e["publicado_em"])).total_seconds() / 86400
    maximo = cfg["limites"]["idade_maxima_episodio_dias"]
    return nota * (1 - 0.5 * min(max(dias - 3, 0) / max(maximo - 3, 1), 1))


def proximos_episodios(cfg: dict) -> list[dict]:
    """Os episódios da próxima rodada (mesma ordem que a rodada usa)."""
    return fila(cfg, cfg["limites"]["episodios_por_execucao"])
