"""Painel de desempenho: coleta os números dos cortes publicados e calcula o que a aba Resultados mostra.

Coleta (a cada 6 h, cortes publicados nos últimos 90 dias):
- YouTube Data API: views, curtidas, comentários e situação do vídeo (rejeitado/removido → vigia).
- YouTube Analytics (se o login tiver a permissão): % assistido, duração média e inscritos ganhos.
- TikTok (escopo video.list): views, curtidas, comentários e compartilhamentos.
Links colados em "Já postei" também contam. Sem contas conectadas, nada é coletado.
"""
from __future__ import annotations

import json
import statistics
from collections import defaultdict
from datetime import date, datetime, timedelta

import requests

from . import db, publish, vigia
from .config import log

JANELA_DIAS = 90


def _lotes(lista: list, n: int):
    for i in range(0, len(lista), n):
        yield lista[i:i + n]


def videos_publicados(dias: int = JANELA_DIAS) -> list[dict]:
    """Cada vídeo no ar: corte, plataforma, conta e id do vídeo."""
    limite = (datetime.now() - timedelta(days=dias)).isoformat(timespec="seconds")
    out = []
    for c in db.q("SELECT id, nicho, formato, resultado, COALESCE(publicado_em, agendado_para) AS quando FROM cortes"
                  " WHERE resultado LIKE '%link%' AND COALESCE(publicado_em, agendado_para) >= ?", limite):
        for plat, r in json.loads(c["resultado"] or "{}").items():
            if r.get("derrubado"):
                continue
            vid = r.get("video_id") or publish.extrair_id(plat, r.get("link"))
            if vid and (r.get("ok") or r.get("postado")):
                out.append({"corte_id": c["id"], "nicho": c["nicho"], "plataforma": plat, "video_id": vid,
                            "quando": c["quando"]})
    return out


def _gravar(corte_id, plat, vid, **numeros):
    db.run("INSERT INTO metricas (corte_id, plataforma, video_id, coletado_em, views, curtidas, comentarios,"
           " compartilhamentos, retencao_pct, duracao_media_s, inscritos) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
           corte_id, plat, vid, db.now(), numeros.get("views"), numeros.get("curtidas"), numeros.get("comentarios"),
           numeros.get("compartilhamentos"), numeros.get("retencao_pct"), numeros.get("duracao_media_s"),
           numeros.get("inscritos"))


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _coletar_youtube(conta: str, nicho: str, videos: list[dict], resumo: dict):
    creds = publish.yt_credenciais(conta)  # primeiro: conta não conectada já para aqui
    from googleapiclient.discovery import build
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    retencao = {}
    if creds.has_scopes([publish.YT_ANALYTICS]):
        try:
            ana = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)
            inicio = min(v["quando"][:10] for v in videos)
            for lote in _lotes([v["video_id"] for v in videos], 50):
                rel = ana.reports().query(ids="channel==MINE", startDate=inicio, endDate=date.today().isoformat(),
                                          metrics="views,averageViewPercentage,averageViewDuration,subscribersGained",
                                          dimensions="video", filters="video==" + ",".join(lote)).execute()
                for linha in rel.get("rows", []):
                    retencao[linha[0]] = {"retencao_pct": linha[2], "duracao_media_s": linha[3], "inscritos": linha[4]}
        except Exception as ex:
            log.warning("YouTube Analytics (%s): %s", conta, ex)
    else:
        resumo["avisos"].add(f"Para ver a retenção do YouTube ({conta}), refaça o login: autoclips login-youtube {conta}")
    por_id = {v["video_id"]: v for v in videos}
    vistos = set()
    for lote in _lotes(list(por_id), 50):
        resp = yt.videos().list(part="statistics,status", id=",".join(lote)).execute()
        for item in resp.get("items", []):
            vid = item["id"]
            vistos.add(vid)
            st, est = item.get("statistics", {}), item.get("status", {})
            if est.get("uploadStatus") in ("rejected", "deleted", "failed"):
                vigia.derrubado(por_id[vid]["corte_id"], "youtube",
                                f"{est.get('uploadStatus')} ({est.get('rejectionReason') or est.get('failureReason') or 'sem motivo'})")
                continue
            _gravar(por_id[vid]["corte_id"], "youtube", vid, views=_int(st.get("viewCount")),
                    curtidas=_int(st.get("likeCount")), comentarios=_int(st.get("commentCount")), **retencao.get(vid, {}))
            resumo["youtube"] += 1
    for vid in set(por_id) - vistos:  # sumiu da API: removido ou privado
        vigia.derrubado(por_id[vid]["corte_id"], "youtube", "não aparece mais no YouTube (removido ou privado)")
    canal = yt.channels().list(part="statistics", mine=True).execute().get("items", [])
    if canal:
        st = canal[0].get("statistics", {})
        db.run("INSERT INTO canais (nicho, plataforma, conta, coletado_em, seguidores, views_total, videos)"
               " VALUES (?, 'youtube', ?, ?, ?, ?, ?)", nicho, conta, db.now(), _int(st.get("subscriberCount")),
               _int(st.get("viewCount")), _int(st.get("videoCount")))


def _coletar_tiktok(conta: str, nicho: str, videos: list[dict], resumo: dict):
    token = publish._tt_token(conta)
    cab = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"}
    por_id = {v["video_id"]: v for v in videos}
    vistos = set()
    for lote in _lotes(list(por_id), 20):
        r = requests.post(f"{publish.TT_API}/video/query/",
                          params={"fields": "id,view_count,like_count,comment_count,share_count"},
                          json={"filters": {"video_ids": lote}}, headers=cab, timeout=60)
        dados = r.json()
        erro = dados.get("error", {}).get("code")
        if erro not in (None, "ok"):
            resumo["avisos"].add(f"TikTok ({conta}): {dados['error'].get('message') or erro}. "
                                 "Ative coletar_metricas e refaça o login.")
            return
        for v in dados.get("data", {}).get("videos", []):
            vid = str(v["id"])
            vistos.add(vid)
            _gravar(por_id[vid]["corte_id"], "tiktok", vid, views=v.get("view_count"), curtidas=v.get("like_count"),
                    comentarios=v.get("comment_count"), compartilhamentos=v.get("share_count"))
            resumo["tiktok"] += 1
    for vid in set(por_id) - vistos:
        vigia.derrubado(por_id[vid]["corte_id"], "tiktok", "não aparece mais no TikTok (removido ou privado)")
    try:
        r = requests.get(f"{publish.TT_API}/user/info/", params={"fields": "follower_count,likes_count,video_count"},
                         headers=cab, timeout=30).json()
        u = r.get("data", {}).get("user", {})
        if u.get("follower_count") is not None:
            db.run("INSERT INTO canais (nicho, plataforma, conta, coletado_em, seguidores, views_total, videos)"
                   " VALUES (?, 'tiktok', ?, ?, ?, ?, ?)", nicho, conta, db.now(), u.get("follower_count"),
                   u.get("likes_count"), u.get("video_count"))
    except (requests.RequestException, ValueError) as ex:
        log.debug("TikTok user/info: %s", ex)


def coletar(cfg: dict) -> dict:
    """Busca os números de todos os vídeos publicados. Devolve um resumo (e avisos para a tela)."""
    resumo = {"youtube": 0, "tiktok": 0, "avisos": set(), "falhas": 0}
    grupos: dict[tuple, list] = defaultdict(list)
    for v in videos_publicados():
        conta = cfg["nichos"].get(v["nicho"], {}).get("contas", {}).get(v["plataforma"], v["nicho"])
        grupos[(v["plataforma"], conta, v["nicho"])].append(v)
    for (plat, conta, nicho), videos in grupos.items():
        try:
            if plat == "youtube":
                _coletar_youtube(conta, nicho, videos, resumo)
            elif plat == "tiktok":
                _coletar_tiktok(conta, nicho, videos, resumo)
        except publish.ErroDefinitivo as ex:
            resumo["avisos"].add(str(ex))
        except Exception as ex:
            resumo["falhas"] += 1
            log.warning("Coleta %s (%s): %s", plat, conta, ex)
    resumo["avisos"] = sorted(resumo["avisos"])
    log.info("Coleta do painel: %d vídeo(s) do YouTube, %d do TikTok", resumo["youtube"], resumo["tiktok"])
    return resumo


# ================================================================ números para a tela
def _spearman(xs: list[float], ys: list[float]) -> float | None:
    """Correlação por posição (de -1 a 1): a nota sobe junto com as views?"""
    if len(xs) < 3:
        return None

    def postos(v):
        ordem = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(ordem):
            j = i
            while j + 1 < len(ordem) and v[ordem[j + 1]] == v[ordem[i]]:
                j += 1
            for k in range(i, j + 1):
                r[ordem[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    a, b = postos(xs), postos(ys)
    ma, mb = statistics.mean(a), statistics.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5
    return round(num / den, 2) if den else None


def ultimos() -> dict[int, dict]:
    """Últimos números de cada corte: views somadas das plataformas e os detalhes de cada uma."""
    por_corte: dict[int, dict] = {}
    for m in db.q("SELECT m.* FROM metricas m JOIN (SELECT corte_id, plataforma, MAX(id) AS mid FROM metricas"
                  " GROUP BY corte_id, plataforma) u ON m.id = u.mid"):
        d = por_corte.setdefault(m["corte_id"], {"views": 0, "curtidas": 0, "plataformas": {}, "coletado_em": None})
        d["views"] += m["views"] or 0
        d["curtidas"] += m["curtidas"] or 0
        d["plataformas"][m["plataforma"]] = m
        d["coletado_em"] = max(d["coletado_em"] or "", m["coletado_em"])
    return por_corte


def painel(cfg: dict) -> dict:
    """Tudo o que a aba Resultados mostra."""
    numeros = ultimos()
    agora = datetime.now()
    cortes = []
    if numeros:
        marcas = ",".join("?" * len(numeros))
        for c in db.q("SELECT c.id, c.nicho, COALESCE(c.formato, 'curto') AS formato, c.titulo_youtube, c.nota,"
                      " c.thumb, c.analise, c.agendado_para, COALESCE(c.publicado_em, c.agendado_para) AS quando,"
                      " p.nome AS podcast FROM cortes c JOIN episodios e ON e.id = c.episodio_id"
                      f" JOIN podcasts p ON p.id = e.podcast_id WHERE c.id IN ({marcas})", *numeros):
            n = numeros[c["id"]]
            yt = n["plataformas"].get("youtube") or {}
            cortes.append({**c, "views": n["views"], "curtidas": n["curtidas"], "plataformas": n["plataformas"],
                           "retencao": yt.get("retencao_pct"), "hora": (c["agendado_para"] or "")[11:16],
                           "dias": max(0.0, (agora - datetime.fromisoformat(c["quando"])).total_seconds() / 86400)
                           if c["quando"] else None})
    def soma(lista, dias):
        return sum(c["views"] for c in lista if c["dias"] is not None and c["dias"] <= dias)

    nichos = {}
    for nome in cfg["nichos"]:
        lista = [c for c in cortes if c["nicho"] == nome]
        nichos[nome] = {"views_7d": soma(lista, 7), "views_28d": soma(lista, 28), "cortes": len(lista),
                        "mediana": int(statistics.median([c["views"] for c in lista])) if lista else 0,
                        "metas": _metas(cfg, nome, lista)}

    def agrupar(chave, minimo=1):
        g = defaultdict(list)
        for c in cortes:
            g[c[chave]].append(c["views"])
        return sorted(({"nome": k, "n": len(v), "mediana": int(statistics.median(v)), "total": sum(v)}
                       for k, v in g.items() if len(v) >= minimo and k not in (None, "")),
                      key=lambda x: -x["mediana"])

    por_hora = {}
    for formato in ("curto", "longo"):
        g = defaultdict(list)
        for c in cortes:
            if c["formato"] == formato and c["hora"]:
                g[c["hora"]].append(c["views"])
        por_hora[formato] = sorted(({"nome": h, "n": len(v), "mediana": int(statistics.median(v))}
                                    for h, v in g.items()), key=lambda x: x["nome"])
    validos = [c for c in cortes if c["nota"] is not None and c["dias"] is not None and c["dias"] >= 2]
    return {
        "cortes": cortes,
        "top": sorted(cortes, key=lambda c: -c["views"])[:10],
        "piores": sorted([c for c in cortes if c["dias"] and c["dias"] >= 2], key=lambda c: c["views"])[:5],
        "nichos": nichos,
        "por_podcast": agrupar("podcast"),
        "por_formato": agrupar("formato"),
        "por_hora": por_hora,
        "por_nota": sorted(agrupar("nota"), key=lambda x: x["nome"]),
        "correlacao_nota": _spearman([c["nota"] for c in validos], [c["views"] for c in validos]),
        "n_nota": len(validos),
        "coletado_em": max((n["coletado_em"] for n in numeros.values()), default=None),
    }


def _ultimo_canal(nicho: str, plataforma: str) -> dict | None:
    return db.one("SELECT * FROM canais WHERE nicho = ? AND plataforma = ? ORDER BY id DESC LIMIT 1", nicho, plataforma)


def _metas(cfg: dict, nicho: str, cortes: list[dict]) -> list[dict]:
    """Progresso até as metas de monetização (configuráveis em `monetizacao:`). São estimativas."""
    m = cfg.get("monetizacao", {})
    out = []
    yt, tk = m.get("youtube", {}), m.get("tiktok", {})
    canal_yt, canal_tk = _ultimo_canal(nicho, "youtube"), _ultimo_canal(nicho, "tiktok")

    def views(plat, formato, dias):
        total = 0
        for c in cortes:
            p = c["plataformas"].get(plat)
            if p and (formato is None or c["formato"] == formato) and c["dias"] is not None and c["dias"] <= dias:
                total += p["views"] or 0
        return total

    if yt.get("inscritos"):
        out.append({"nome": "YouTube: inscritos", "atual": (canal_yt or {}).get("seguidores"), "meta": yt["inscritos"]})
    if yt.get("views_shorts_90d"):
        out.append({"nome": "YouTube: views de Shorts em 90 dias", "atual": views("youtube", "curto", 90),
                    "meta": yt["views_shorts_90d"]})
    if yt.get("horas_longos_12m"):
        horas = 0.0
        for c in cortes:
            p = c["plataformas"].get("youtube")
            if p and c["formato"] == "longo" and c["dias"] is not None and c["dias"] <= 365:
                media = p["duracao_media_s"] or (json.loads(c["analise"] or "{}").get("duracao") or 0) * 0.4
                horas += (p["views"] or 0) * media / 3600
        out.append({"nome": "YouTube: horas assistidas (longos, 12 meses)", "atual": round(horas),
                    "meta": yt["horas_longos_12m"]})
    if tk.get("seguidores"):
        out.append({"nome": "TikTok: seguidores", "atual": (canal_tk or {}).get("seguidores"), "meta": tk["seguidores"]})
    if tk.get("views_30d"):
        out.append({"nome": "TikTok: views em 30 dias", "atual": views("tiktok", None, 30), "meta": tk["views_30d"]})
    for x in out:
        x["pct"] = None if x["atual"] is None else min(100, round(100 * x["atual"] / x["meta"]))
    return out
