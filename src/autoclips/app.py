"""Tela (http://localhost:8765) e os trabalhos em segundo plano: agendador, publicador e refazer.

As páginas ficam em templates/ e o visual em static/. As ações usam o htmx
(static/htmx.min.js): só o pedaço que mudou é trocado, sem recarregar a página.
Sem JavaScript, os formulários continuam funcionando com recarga normal.
"""
from __future__ import annotations

import json
import re
import secrets
import threading
import time
import traceback
import unicodedata
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, urlparse

from flask import (Flask, abort, flash, make_response, redirect, render_template, request, send_file,
                   url_for)

from . import (agendamento, alertas, analyze, aprendizado, checagens, config_yaml, db, discover, dublagem, estado,
               icones, legendas, limpeza, lives, metricas, pipeline, publish, rules, sistema, ui, vagas, vigia, yt)
from .config import CLIPS_DIR, EPISODES_DIR, EXPORTS_DIR, LOG_PATH, load, log

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)  # só para as mensagens entre uma página e outra
ui.registrar(app)
app.jinja_env.globals["icone"] = icones.icone

ESTATICOS = Path(app.static_folder)
VERSAO = str(int(max(p.stat().st_mtime for p in ESTATICOS.rglob("*"))))
HOSTS = {"localhost", "127.0.0.1", "::1"}
# As 5 abas: (endereço, nome, ícone, contador que aparece no menu)
MENU = [("/", "Revisar", "revisar", "revisar"), ("/cortar", "Cortar", "cortar", None),
        ("/postar", "Postar", "postar", "postar_menu"), ("/resultados", "Resultados", "resultados", None),
        ("/ajustes", "Ajustes", "ajustes", "pausados")]
# Sub-abas de cada aba: (endereço, nome, contador)
SUBABAS = {
    "/cortar": [("/cortar", "Episódios novos", None), ("/cortar/lives", "Ao vivo", None),
                ("/cortar/compilado", "Compilado", None), ("/cortar/episodios", "Todos os episódios", None)],
    "/postar": [("/postar", "Para postar", "postar_menu"), ("/postar/agenda", "Agendados", "agendados"),
                ("/postar/publicados", "Publicados", None)],
    "/dark": [("/dark", "Novo vídeo", None), ("/dark/roteiros", "Roteiros", "dark_roteiros"),
              ("/dark/producao", "Produção", "dark_fila"), ("/dark/revisar", "Revisar", "dark_revisar")],
    "/ajustes": [("/ajustes/podcasts", "Podcasts", "pausados"), ("/ajustes/nichos", "Nichos e horários", None),
                 ("/ajustes/sistema", "Sistema", None), ("/ajustes/log", "Log", None)],
}
# Endereços das telas antigas (favoritos, links de alertas e do LEIAME continuam funcionando)
ANTIGOS = {"/rodada": "/cortar", "/episodios": "/cortar/episodios", "/compilado": "/cortar/compilado",
           "/agenda": "/postar/agenda", "/fila": "/postar/agenda", "/desempenho": "/resultados",
           "/podcasts": "/ajustes/podcasts", "/nichos": "/ajustes/nichos", "/contas": "/ajustes/sistema",
           "/log": "/ajustes/log", "/ajustes": "/ajustes/podcasts"}
CLIPS_SQL = ("SELECT c.*, e.titulo AS ep_titulo, e.url AS ep_url, e.resumo AS ep_resumo,"
             " e.publicado_em AS ep_publicado, p.nome AS podcast FROM cortes c "
             "JOIN episodios e ON e.id = c.episodio_id JOIN podcasts p ON p.id = e.podcast_id ")

_acordar_publicador = threading.Event()
_acordar_refazer = threading.Event()
_tarefas: dict[str, threading.Lock] = {"coleta": threading.Lock(), "vigia": threading.Lock(), "procura": threading.Lock(),
                                       "liberar": threading.Lock()}


# ================================================================ segurança
@app.before_request
def _proteger():
    """Só atende o próprio computador, e ações só vindas desta tela.

    Impede que um site aberto no navegador aprove ou publique um corte
    (pedido de outra origem) ou finja ser o localhost (DNS rebinding).
    """
    host = request.host or ""
    nome = host[1:host.find("]")] if host.startswith("[") else host.rsplit(":", 1)[0]  # [::1]:8765
    if nome not in HOSTS:
        abort(403)
    if request.method == "POST":
        origem = request.headers.get("Origin")
        if origem and urlparse(origem).netloc != request.host:
            abort(403)
        if request.headers.get("Sec-Fetch-Site") not in (None, "same-origin", "none"):
            abort(403)


# ================================================================ ajudantes
def htmx() -> bool:
    return request.headers.get("HX-Request") == "true"


def _eventos(r, toast=None, tipo="ok", eventos=None):
    gatilhos = dict(eventos or {})
    if toast:
        gatilhos["toast"] = {"msg": toast, "tipo": tipo}
    if gatilhos:
        r.headers["HX-Trigger"] = json.dumps(gatilhos)  # ASCII: cabeçalho HTTP não aceita “aspas curvas”
    return r


def parcial(html: str, toast=None, tipo="ok", eventos=None, destino=None):
    """Resposta para o htmx; sem JavaScript, volta para a página com a mensagem."""
    if not htmx():
        if toast:
            flash(toast, tipo)
        return redirect(destino or request.referrer or url_for("revisar"))
    return _eventos(make_response(html), toast, tipo, eventos)


def so_aviso(toast, tipo="ok", eventos=None, destino=None):
    """Só mostra um aviso, sem trocar nada na página."""
    r = parcial("", toast, tipo, eventos, destino)
    if htmx():
        r.headers["HX-Reswap"] = "none"
    return r


def recarregar(msg=None, tipo="ok", destino=None):
    """Recarrega a página inteira (agenda, episódios) com uma mensagem no topo."""
    if msg:
        flash(msg, tipo)
    if htmx():
        r = make_response("")
        r.headers["HX-Refresh"] = "true"
        return r
    return redirect(destino or request.referrer or url_for("revisar"))


def contagens() -> dict:
    por_status = {r["status"]: r["n"] for r in db.q("SELECT status, COUNT(*) AS n FROM cortes GROUP BY status")}
    ultimo = db.one("SELECT MAX(id) AS m FROM cortes WHERE status IN ('revisar', 'cortando')") or {}
    pausados = (db.one("SELECT COUNT(*) AS n FROM podcasts WHERE status = 'pausado'") or {}).get("n", 0)
    postar, falhou = len(publish.pendencias_manuais()), por_status.get("falhou", 0)
    from .dark import fila as dark_fila
    dk = dark_fila.contagem()
    return {"dark": dk["roteiros"] + dk["revisar"], "dark_roteiros": dk["roteiros"], "dark_revisar": dk["revisar"],
            "dark_fila": dk["fila"],
            "revisar": por_status.get("revisar", 0), "problemas": por_status.get("erro", 0),
            "falhou": falhou, "rejeitados": por_status.get("rejeitado", 0), "postar": postar,
            "postar_menu": postar + falhou, "agendados": por_status.get("aprovado", 0),
            "ultimo": ultimo.get("m") or 0, "pausados": pausados}


def status_rodada(cfg: dict) -> dict:
    p = estado.ler_progresso()
    s = {"rodando": p is not None, "p": p or {}, "parar": estado.parada_pedida(),
         "pausado": bool(p) and pipeline.CONTROLE.pausado, "parando": bool(p) and pipeline.CONTROLE.parando,
         "proxima": agendamento.proxima_rodada(datetime.now(), cfg["agenda"]["rodar_pipeline_as"]),
         "fila": 0 if p else len(discover.proximos_episodios(cfg)), "pct": None,
         "cortar_sozinho": cfg["agenda"].get("cortar_sozinho", False)}
    frac = p and (p.get("geral") if p.get("geral") is not None else p.get("episodio_frac"))
    if frac is not None and p and p.get("episodio"):
        s["pct"] = max(1, min(99, round(frac * 100)))  # a rodada toda (no compilado, o episódio)
    return s


def menu_atual() -> list:
    """Abas fixas + Dark (se há canal dark no config.yaml) + Produtos (DLC Garimpo, se ../garimpo existe)."""
    from . import dlc_garimpo
    from .dark import fila as dark_fila
    extras = []
    if dark_fila.ativo(load()):
        extras.append(("/dark", "Dark", "ia", "dark"))
    if dlc_garimpo.instalado():
        extras.append((dlc_garimpo.PREFIXO, "Produtos", "sacola", None))
    return MENU[:-1] + extras + MENU[-1:]


def pagina(template: str, cfg: dict | None = None, **ctx):
    cfg = cfg or load()
    secao = "/" + request.path.strip("/").split("/")[0]
    return render_template(template, menu=menu_atual(), secao=secao, subabas=SUBABAS.get(secao, []), caminho=request.path,
                           s=status_rodada(cfg), contagem=contagens(), versao=VERSAO, cfg=cfg, agora=db.now(),
                           ia_st=analyze.status_ia(cfg), **ctx)


def _redirecionar_antigo():
    """Telas antigas: leva para a aba nova, mantendo os filtros (?ver=...)."""
    novo = ANTIGOS[request.path.rstrip("/") or "/"]
    qs = request.query_string.decode()
    return redirect(novo + (f"?{qs}" if qs else ""))


for _antigo in ANTIGOS:
    app.add_url_rule(_antigo, "antigo" + _antigo.replace("/", "_"), _redirecionar_antigo)


def em_segundo_plano(nome: str, alvo, *args) -> bool:
    """Roda uma tarefa demorada (coleta, vigia, procura) numa thread, uma de cada tipo por vez."""
    trava = _tarefas[nome]
    if trava.locked():
        return False

    def rodar():
        with trava:
            try:
                alvo(*args)
            except Exception as ex:
                log.error("%s: %s\n%s", nome, ex, traceback.format_exc())
    threading.Thread(target=rodar, daemon=True, name=nome).start()
    return True


def _slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "-", t).strip("-").lower()[:60] or "corte"


# ================================================================ cortes
def _lista_minis(c: dict) -> list[str]:
    """Opções de miniatura que existem no disco (a escolhida entra mesmo se veio de antes das opções)."""
    minis = [m for m in json.loads(c.get("miniaturas") or "[]") if Path(m).exists()]
    if c.get("miniatura") and Path(c["miniatura"]).exists() and c["miniatura"] not in minis:
        minis.insert(0, c["miniatura"])
    return minis


def _clip_ctx(c: dict, cfg: dict, completo: bool = False) -> dict:
    c = dict(c)
    c["hashtags_txt"] = " ".join(json.loads(c["hashtags"] or "[]"))
    c["analise_d"] = a = json.loads(c["analise"] or "{}")
    c["plats"] = json.loads(c["plataformas"] or "[]")
    c["res"] = json.loads(c["resultado"] or "{}")
    c["dur"] = a.get("duracao") or ((c["fim"] or 0) - (c["inicio"] or 0))
    c["formato"] = c.get("formato") or "curto"
    c["partes_l"] = pipeline.partes_do_corte(c)
    c["cartoes_l"] = json.loads(c.get("cartoes") or "[]")
    c["andamento"] = pipeline.andamento_refazer(c) if c.get("status") in ("refazer", "cortando") else None
    c["link_trecho"] = f"https://www.youtube.com/watch?v={c['episodio_id']}&t={int(c['inicio'] or 0)}s"
    c["gancho_renderizado"] = a.get("gancho_renderizado", c["gancho"] or "")
    c["gancho_mudou"] = (c["gancho"] or "") != c["gancho_renderizado"]
    v = quote(a.get("renderizado_em") or "")
    c["video_url"] = f"/video/{c['id']}?v={v}" if c.get("arquivo") else ""
    c["thumb_url"] = f"/thumb/{c['id']}?v={v}" if c.get("thumb") else ""
    c["contas"] = publish.situacao_contas(cfg, c["nicho"])
    alt = json.loads(c.get("alternativas") or "{}")
    titulos = alt.get("titulos") or json.loads(c.get("titulos_alt") or "[]")
    c["alt_titulos"] = [t for t in titulos if t and t != c["titulo_youtube"]]
    c["alt_ganchos"] = [g for g in alt.get("ganchos", []) if g != c["gancho"]]
    c["minis"] = _lista_minis(c)
    c["mini_escolhida"] = c["minis"].index(c["miniatura"]) + 1 if c.get("miniatura") in c["minis"] else 0
    c["minis_v"] = [int(Path(m).stat().st_mtime) for m in c["minis"]]
    c["mini_l"] = (json.loads(c.get("miniatura_texto") or "[]") + ["", "", ""])[:3]
    c["mini_estilo"] = bool(c.get("miniatura_texto"))
    from . import dlc_garimpo
    c["produto_d"] = dlc_garimpo.produto_do_corte(c)
    c["produto_dlc"] = dlc_garimpo.instalado()
    c["notas_d"] = json.loads(c.get("notas") or "{}")
    c["coment_d"] = json.loads(c.get("comentario") or "{}")
    c["tem_arquivo"] = bool(c.get("arquivo")) and Path(c["arquivo"]).exists()
    if completo:
        c["vaga"] = pipeline.proxima_vaga(c["nicho"], cfg, c["formato"])
        try:  # quanto sobra para a legenda e a descrição depois do modelo (crédito, hashtags, canal)
            vazio = publish.montar_textos({**c, "legenda_tiktok": "", "descricao": ""}, cfg)
            c["max_legenda"] = 2200 - len(vazio["legenda_tiktok"])
            c["max_descricao"] = 4900 - len(vazio["descricao_youtube"])
        except Exception as ex:  # texto quebrado no config não pode derrubar a revisão
            log.warning("Textos do corte %s: %s", c.get("id"), ex)
            c["max_legenda"], c["max_descricao"] = 2200, 4900
    return c


def _corte(cid: int) -> dict | None:
    return db.one(CLIPS_SQL + "WHERE c.id = ?", cid)


def _render_corte(cid: int, cfg: dict, erro: str | None = None) -> str:
    c = _corte(cid) or abort(404)
    return render_template("_corte.html", corte=_clip_ctx(c, cfg, completo=c["status"] == "revisar"),
                           erro=erro, rodando=estado.ocupada("rodada"), agora=db.now(),
                           motivos=aprendizado.MOTIVOS)


def _cartao(cid, cfg, erro=None, toast=None, tipo="ok", eventos=None):
    return parcial(_render_corte(cid, cfg, erro), toast, tipo, eventos)


def _grupos(clips: list[dict]) -> list[dict]:
    grupos: dict[str, dict] = {}
    for c in clips:
        g = grupos.setdefault(c["episodio_id"], {
            "id": c["episodio_id"], "titulo": c["ep_titulo"], "podcast": c["podcast"], "resumo": c["ep_resumo"],
            "url": c["ep_url"], "publicado": c["ep_publicado"], "cortes": []})
        g["cortes"].append(c)
    for g in grupos.values():
        g["cortes"].sort(key=lambda c: (c["formato"] != "curto", -(c["nota"] or 0), c["id"]))
        g["n_curto"] = sum(1 for c in g["cortes"] if c["formato"] == "curto")
        g["n_longo"] = len(g["cortes"]) - g["n_curto"]
        g["melhor"] = max((c["nota"] or 0) for c in g["cortes"])
    return sorted(grupos.values(), key=lambda g: (-g["melhor"], g["titulo"] or ""))


@app.get("/")
def revisar():
    cfg = load()
    filtro = request.args.get("formato", "")
    ver = request.args.get("ver", "")
    abertos = [_clip_ctx(c, cfg, completo=c["status"] == "revisar") for c in db.q(
        CLIPS_SQL + "WHERE c.status IN ('revisar', 'refazer', 'cortando') ORDER BY c.nota DESC, c.id")]
    problemas = [_clip_ctx(c, cfg) for c in db.q(CLIPS_SQL + "WHERE c.status = 'erro' ORDER BY c.id DESC")]
    decidir = [c for c in abertos if c["status"] == "revisar"]  # o mesmo número do menu
    n = {"todos": len(decidir), "curto": sum(1 for c in decidir if c["formato"] == "curto"),
         "longo": sum(1 for c in decidir if c["formato"] != "curto"), "problemas": len(problemas)}
    rejeitados = []
    if ver == "rejeitados":
        rejeitados = [_clip_ctx(c, cfg) for c in db.q(
            CLIPS_SQL + "WHERE c.status = 'rejeitado' ORDER BY COALESCE(c.decidido_em, c.criado_em) DESC LIMIT 100")]
    lista = [c for c in abertos if not filtro or (c["formato"] == "curto") == (filtro == "curto")]
    # conta não conectada: um aviso só no topo (no cartão fica só "não conectado" na plataforma)
    avisos_contas = []
    for c in abertos:
        for plat in c["plats"]:
            aviso = c["contas"].get(plat, {}).get("aviso")
            if aviso and aviso not in avisos_contas:
                avisos_contas.append(aviso)
    return pagina("revisar.html", cfg, grupos=_grupos(lista), problemas=problemas, rejeitados=rejeitados,
                  filtro=filtro, ver=ver, n=n, rodando=estado.ocupada("rodada"),
                  ultimo=max((c["id"] for c in abertos), default=0), motivos=aprendizado.MOTIVOS,
                  alertas=alertas.abertos(5), avisos_contas=avisos_contas)


@app.get("/corte/<int:cid>")
def ver_corte(cid):
    return _render_corte(cid, load())


def _salvar_textos(cid: int, f) -> bool:
    campos = {}
    for nome in ("titulo_youtube", "legenda_tiktok", "descricao", "gancho", "quem_fala"):
        if nome in f:
            campos[nome] = f.get(nome, "").strip()
    if "hashtags" in f:
        campos["hashtags"] = [t if t.startswith("#") else f"#{t}" for t in f.get("hashtags", "").split()
                              if t.strip("#")]
    if f.get("plat_presente"):
        campos["plataformas"] = f.getlist("plat")
    if "comentario_pergunta" in f or "comentario_opcoes" in f:
        campos["comentario"] = analyze.comentario_json({
            "comentario_pergunta": f.get("comentario_pergunta", ""),
            "comentario_opcoes": f.get("comentario_opcoes", "").splitlines()})
    if "mini" in f:
        campos["miniatura_texto"] = [t.strip().upper() for t in f.getlist("mini")]
    if f.get("cartoes_presente"):  # cartões de número: corrigir o texto ou apagar (vazio = sem cartão)
        atual = db.one("SELECT cartoes FROM cortes WHERE id = ?", cid) or {}
        guardados = json.loads(atual.get("cartoes") or "[]")
        campos["cartoes"] = [{**cart, "texto": " ".join(f.get(f"cartao_{i}", cart.get("texto", "")).split())}
                             for i, cart in enumerate(guardados) if f.get(f"cartao_{i}", cart.get("texto", "")).strip()]
    return bool(campos) and db.update_se("cortes", cid, ("revisar", "erro"), **campos)


@app.post("/corte/<int:cid>/salvar")
def salvar_corte(cid):
    if not _salvar_textos(cid, request.form):
        return so_aviso("Este corte não está mais em revisão; a mudança não foi salva.", "warn")
    return so_aviso(None, eventos={"salvo": {"id": cid}, f"previa-{cid}": True})


@app.post("/corte/<int:cid>")
def acao_corte(cid):
    cfg = load()
    c = _corte(cid) or abort(404)
    f = request.form
    acao = f.get("acao", "salvar")
    if c["status"] != "revisar":
        return _cartao(cid, cfg, toast="Este corte já tinha sido decidido.", tipo="warn")
    _salvar_textos(cid, f)
    if acao == "salvar":
        return so_aviso("Textos salvos.", eventos={"salvo": {"id": cid}, f"previa-{cid}": True})
    if acao == "rejeitar" or acao.startswith("rejeitar:"):  # "rejeitar:comeco" já leva o motivo
        motivo = acao.partition(":")[2]
        campos = {"motivo_rejeicao": motivo} if motivo in aprendizado.MOTIVOS else {}
        if db.update_se("cortes", cid, ("revisar",), status="rejeitado", decidido_em=db.now(), **campos):
            n, tam = pipeline.apagar_arquivos_corte(cid)
            log.info("Corte %s rejeitado (%s): %d arquivo(s) apagados (%s)", cid,
                     aprendizado.MOTIVOS.get(motivo, "sem motivo"), n, ui.tamanho(tam))
        return _cartao(cid, cfg)
    if acao == "postado":  # você postou à mão: vira publicado e o vídeo sai do disco
        plats = json.loads(c["plataformas"] or "[]")
        if db.update_se("cortes", cid, ("revisar",), status="publicado", agendado_para=db.now(), decidido_em=db.now(),
                        publicado_em=db.now(), resultado={p: {"ok": True, "manual": "postado à mão", "postado": True,
                                                              "postado_em": db.now()} for p in plats}):
            n, tam = pipeline.apagar_arquivos_corte(cid)
            log.info("Corte %s marcado como postado: %d arquivo(s) apagados (%s)", cid, n, ui.tamanho(tam))
        return _cartao(cid, cfg, toast="Marcado como postado. O vídeo saiu do computador.")
    if acao == "refazer":
        pipeline.pedir_refazer(cid)
        _acordar_refazer.set()
        extra = " Começa depois do episódio que está sendo cortado." if estado.ocupada("rodada") else ""
        return _cartao(cid, cfg, toast="Na fila para refazer o vídeo." + extra)
    if acao not in ("aprovar", "agora"):
        abort(400)
    c = _corte(cid)
    plats = json.loads(c["plataformas"] or "[]")
    a = json.loads(c["analise"] or "{}")
    erro = None
    if not plats:
        erro = "Marque pelo menos uma plataforma (YouTube ou TikTok) antes de aprovar."
    elif (c["gancho"] or "") != a.get("gancho_renderizado", c["gancho"] or ""):
        erro = "Você mudou o gancho. Clique em “Salvar e refazer vídeo” antes de aprovar."
    elif not c.get("arquivo"):
        erro = "Este corte não tem vídeo. Clique em “Salvar e refazer vídeo”."
    if erro:
        return _cartao(cid, cfg, erro=erro, toast=erro, tipo="bad")
    quando = db.now() if acao == "agora" else pipeline.proxima_vaga(c["nicho"], cfg, c["formato"] or "curto", cid)
    if not db.update_se("cortes", cid, ("revisar",), status="aprovado", agendado_para=quando,
                        decidido_em=db.now(), proxima_tentativa=None):
        return _cartao(cid, cfg, toast="Este corte já tinha sido decidido.", tipo="warn")
    log.info("Corte %s aprovado para %s", cid, quando)
    if acao == "agora":
        _acordar_publicador.set()
    formato = c["formato"] or "curto"
    vaga = ui.quando(pipeline.proxima_vaga(c["nicho"], cfg, formato))
    return _cartao(cid, cfg, eventos={"vagas": {f"{c['nicho']}-{formato}": vaga}})


@app.post("/corte/<int:cid>/desfazer")
def desfazer_corte(cid):
    cfg = load()
    c = _corte(cid) or abort(404)
    resultado = {p: r for p, r in json.loads(c["resultado"] or "{}").items() if publish.concluida(r)}
    ok = db.update_se("cortes", cid, ("aprovado", "rejeitado", "refazer"), status="revisar", agendado_para=None,
                      decidido_em=None, proxima_tentativa=None, resultado=resultado)
    if not ok:
        msg = ("Já está sendo publicado; não dá mais para desfazer." if c["status"] == "publicando"
               else "Não dá mais para desfazer.")
        return _cartao(cid, cfg, toast=msg, tipo="warn")
    log.info("Corte %s voltou para revisão", cid)
    formato = c["formato"] or "curto"
    vaga = ui.quando(pipeline.proxima_vaga(c["nicho"], cfg, formato))
    return _cartao(cid, cfg, toast="Desfeito: o corte voltou para revisão.",
                   eventos={"vagas": {f"{c['nicho']}-{formato}": vaga}})


@app.post("/corte/<int:cid>/trecho")
def trecho_corte(cid):
    cfg = load()
    try:
        inicio, fim = float(request.form["inicio"]), float(request.form["fim"])
    except (KeyError, ValueError):
        return so_aviso("Escolha onde o corte começa e termina.", "warn")
    excluir = []
    raw_exc = (request.form.get("excluir") or "").strip()
    if raw_exc:
        try:
            excluir = [(float(a), float(b)) for a, b in json.loads(raw_exc)]
        except (TypeError, ValueError):
            excluir = []
    _salvar_textos(cid, request.form)
    ok, msg = pipeline.definir_trecho(cid, inicio, fim, cfg, excluir=excluir)
    if not ok:
        return so_aviso(msg, "bad")
    _acordar_refazer.set()
    return _cartao(cid, cfg, toast=msg)


@app.post("/corte/<int:cid>/tentar")
def tentar_corte(cid):
    if pipeline.pedir_refazer(cid):
        _acordar_refazer.set()
    return _cartao(cid, load(), toast="Na fila para refazer o vídeo.")


@app.post("/corte/<int:cid>/descartar")
def descartar_corte(cid):
    db.update_se("cortes", cid, ("erro",), status="rejeitado", decidido_em=db.now())
    return _cartao(cid, load(), toast="Corte descartado.")


@app.post("/corte/<int:cid>/estilo")
def estilo_corte(cid):
    cfg = load()
    c = _corte(cid) or abort(404)
    if c["status"] not in ("revisar", "erro"):
        return so_aviso("Este corte não está mais em revisão.", "warn")
    legenda_preset = (request.form.get("legenda_preset") or "").strip()
    layout_pref = (request.form.get("layout") or "").strip()
    analise_d = json.loads(c.get("analise") or "{}")
    ed = {}
    if legenda_preset:
        ed["legenda_preset"] = legenda_preset
    if layout_pref:
        ed["layout"] = layout_pref
    if ed:
        analise_d["edicao"] = ed
    else:
        analise_d.pop("edicao", None)
    db.update("cortes", cid, analise=analise_d)
    pipeline.pedir_refazer(cid)
    _acordar_refazer.set()
    return _cartao(cid, cfg, toast="Estilo salvo. Refazendo o vídeo…")


@app.post("/corte/<int:cid>/dublar")
def dublar_corte_rota(cid):
    cfg = load()
    idioma = (request.form.get("idioma") or "en").strip().lower()
    try:
        r = dublagem.dublar_corte(cid, idioma, cfg)
    except Exception as ex:
        log.exception("Erro ao dublar corte %s (%s)", cid, idioma)
        return so_aviso(f"Falha ao dublar: {ex}", "bad")
    if not r["ok"]:
        return so_aviso(r["msg"], "bad")
    return _cartao(cid, cfg, toast=r["msg"])


@app.get("/corte/<int:cid>/dublado/<idioma>")
def baixar_dublado(cid, idioma):
    idioma = idioma.strip().lower()
    if idioma not in dublagem.IDIOMAS_DUBLAGEM:
        abort(404)
    arq = CLIPS_DIR / f"corte_{cid}_{idioma}.mp4"
    return send_file(arq, conditional=True) if arq.exists() else abort(404)


@app.get("/lives/ativas")
def lives_ativas():
    cfg = load()
    proxy = ((cfg.get("lives") or {}).get("proxy") or "").strip() or None
    podcasts = db.q("SELECT id, nome, canal_url, nicho FROM podcasts WHERE status = 'acompanhando'")
    ativas = lives.lives_ativas_podcasts(podcasts, proxy=proxy) if proxy else lives.lives_ativas_podcasts(podcasts)
    return {"ativas": ativas, "monitores": lives.monitores_ativos()}


@app.get("/lives/painel")
def lives_painel():
    cfg = load()
    proxy = ((cfg.get("lives") or {}).get("proxy") or "").strip() or None
    podcasts = db.q("SELECT id, nome, canal_url, nicho FROM podcasts WHERE status = 'acompanhando'")
    ativas = lives.lives_ativas_podcasts(podcasts, proxy=proxy) if proxy else lives.lives_ativas_podcasts(podcasts)
    return render_template("_lives_painel.html", ativas=ativas, monitores=lives.monitores_ativos())


@app.post("/lives/capturar")
def lives_capturar():
    cfg = load()
    proxy = (request.form.get("proxy") or (cfg.get("lives") or {}).get("proxy") or "").strip() or None
    url = (request.form.get("url") or "").strip()
    titulo = (request.form.get("titulo") or "").strip()
    nicho = (request.form.get("nicho") or "").strip()
    pid = request.form.get("podcast_id")
    podcast_id = int(pid) if pid and str(pid).isdigit() else None
    modo = (request.form.get("modo") or "bloco").strip()
    if not url:
        return so_aviso("Cole o link da live (YouTube, Twitch ou Kick).", "warn")
    if not titulo:
        info = lives.checar_live(url, proxy=proxy)
        if not info:
            plat = lives.detectar_plataforma(url).capitalize()
            return so_aviso(f"Essa live ({plat}) não parece estar ao vivo agora.", "warn")
        titulo = info["titulo"]
        url = info["url"]
    max_blocos = 12 if modo == "continuo" else 1
    lives.iniciar_monitor_live(url, podcast_id, nicho, titulo, duracao_bloco_s=300, max_blocos=max_blocos, proxy=proxy)
    plat_lbl = lives.detectar_plataforma(url).capitalize()
    msg = (f"Monitorando {plat_lbl} “{titulo[:38]}” em blocos de 5 min."
           if modo == "continuo"
           else f"Capturando bloco de 5 min ({plat_lbl}) de “{titulo[:38]}”.")
    return parcial(render_template("_lives_painel.html", ativas=[], monitores=lives.monitores_ativos()),
                   toast=msg, destino=url_for("cortar"))


@app.post("/lives/parar")
def lives_parar():
    chave = (request.form.get("chave") or "").strip()
    if chave:
        lives.parar_monitor_live(chave)
    return parcial(render_template("_lives_painel.html", ativas=[], monitores=lives.monitores_ativos()),
                   toast="Monitor da live parado após concluir o bloco atual.", destino=url_for("cortar"))


@app.post("/corte/<int:cid>/revisar")
def reabrir_corte(cid):
    ok = db.update_se("cortes", cid, ("rejeitado",), status="revisar", decidido_em=None, motivo_rejeicao=None)
    if ok and not (_corte(cid) or {}).get("arquivo"):
        pipeline.pedir_refazer(cid)  # vídeo apagado na limpeza: refaz
        _acordar_refazer.set()
    return _cartao(cid, load(), toast="O corte voltou para revisão." if ok else "Não deu para reabrir.",
                   tipo="ok" if ok else "warn")


@app.get("/corte/<int:cid>/previa")
def previa_corte(cid):
    cfg = load()
    c = _corte(cid) or abort(404)
    return render_template("_previa.html", c=_clip_ctx(c, cfg), t=publish.montar_textos(c, cfg))


def _mapa_video(cid: int) -> list[tuple[float, float]]:
    """(tempo no episódio, tempo no vídeo pronto) de cada palavra; vazio em cortes antigos."""
    try:
        dados = json.loads((CLIPS_DIR / f"corte_{cid}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [(w["o"], w["s"]) for w in dados.get("palavras", [])]


def _tempo_no_video(mapa, ini: float, fim: float) -> float | None:
    for o, s in mapa:
        if ini - 0.05 <= o <= fim + 0.05:
            return round(s, 2)
    return None


@app.get("/corte/<int:cid>/transcricao")
def transcricao_corte(cid):
    cfg = load()
    c = _corte(cid) or abort(404)
    try:
        tr = pipeline.transcricao(c["episodio_id"])
    except (OSError, ValueError):
        return render_template("_transcricao.html", c=c, erro="A transcrição deste episódio não está mais no computador.")
    mapa = _mapa_video(cid)
    partes = pipeline.partes_do_corte(c)
    pode_ajustar = len(partes) == 1 and c["status"] == "revisar"
    contexto = 45 if pode_ajustar else 0
    analise_d = json.loads(c.get("analise") or "{}")
    excluidos = analise_d.get("cortes_internos") or []
    blocos = []
    for p in partes:
        segs = []
        for s in tr["segments"]:
            if s["end"] < p["inicio"] - contexto or s["start"] > p["fim"] + contexto:
                continue
            dentro = s["end"] > p["inicio"] + 0.2 and s["start"] < p["fim"] - 0.2
            excluida = dentro and any(s["end"] > ea + 0.1 and s["start"] < eb - 0.1 for ea, eb in excluidos)
            segs.append({"start": s["start"], "end": s["end"], "text": s["text"], "dentro": dentro,
                         "excluida": excluida,
                         "tv": _tempo_no_video(mapa, max(s["start"], p["inicio"]), s["end"]) if dentro else None})
        dentro = [s for s in segs if s["dentro"]]
        if dentro:
            dentro[0]["primeira"] = dentro[-1]["ultima"] = True
        blocos.append({"titulo": p.get("titulo"), "inicio": p["inicio"], "fim": p["fim"], "segmentos": segs})
    formato = c.get("formato") or "curto"
    fmt = cfg["formatos"].get(formato, {})
    limite = fmt.get("duracao_max_s", 90) if formato == "longo" else max(fmt.get("duracao_max_s", 90),
                                                                          pipeline.LIMITE_SHORTS_S)
    return render_template("_transcricao.html", c=c, partes=blocos, pode_ajustar=pode_ajustar,
                           tem_mapa=bool(mapa), limite=limite, erro=None)


@app.post("/corte/<int:cid>/miniatura")
def escolher_miniatura(cid):
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid) or abort(404)
    minis = _lista_minis(c)
    escolha = request.form.get("escolha", "")
    if escolha == "0":
        db.update("cortes", cid, miniatura="")
    elif escolha.isdigit() and 1 <= int(escolha) <= len(minis):
        db.update("cortes", cid, miniatura=minis[int(escolha) - 1])
    cfg = load()
    corte = _clip_ctx(_corte(cid), cfg)
    return parcial(render_template("_miniaturas.html", c=corte), destino=url_for("revisar"))


@app.post("/corte/<int:cid>/miniatura-texto")
def miniatura_texto(cid):
    """Refaz a miniatura do estilo do canal com as 3 linhas editadas (ou espelhando a pessoa)."""
    from . import miniatura as mini
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid) or abort(404)
    linhas = [t.strip().upper() for t in request.form.getlist("mini")][:3]
    if linhas:
        db.update("cortes", cid, miniatura_texto=(linhas + ["", "", ""])[:3])
    cfg = load()
    try:
        gerar = mini.espelhar if request.form.get("acao") == "espelhar" else mini.gerar
        arq = str(gerar(cid, cfg))
        minis = json.loads(c["miniaturas"] or "[]")
        if arq not in minis:
            minis.insert(0, arq)
        db.update("cortes", cid, miniatura=arq, miniaturas=minis)
        toast, tipo = "Miniatura refeita.", "ok"
    except Exception as ex:
        log.error("Miniatura do corte %s: %s", cid, ex)
        toast, tipo = f"A miniatura não foi refeita: {str(ex)[:150]}", "bad"
    corte = _clip_ctx(_corte(cid), cfg)
    return parcial(render_template("_miniaturas.html", c=corte), toast, tipo, destino=url_for("revisar"))


@app.get("/miniatura/<int:cid>/<int:k>")
def miniatura(cid, k):
    c = db.one("SELECT miniaturas, miniatura FROM cortes WHERE id = ?", cid) or abort(404)
    minis = _lista_minis(c)
    arquivo = c["miniatura"] if k == 0 else (minis[k - 1] if 1 <= k <= len(minis) else None)
    if not arquivo or not Path(arquivo).exists():
        abort(404)
    return send_file(arquivo, mimetype="image/jpeg", as_attachment=request.args.get("baixar") == "1",
                     download_name=f"miniatura-corte-{cid}.jpg")


@app.post("/corte/<int:cid>/motivo")
def motivo_rejeicao(cid):
    motivo = request.form.get("motivo", "")
    if motivo in aprendizado.MOTIVOS:
        db.update_se("cortes", cid, ("rejeitado",), motivo_rejeicao=motivo)
    return _cartao(cid, load())


@app.get("/video/<int:cid>")
def video(cid):
    c = db.one("SELECT id, arquivo, titulo_youtube, resultado FROM cortes WHERE id = ?", cid)
    if not c or not c["arquivo"] or not Path(c["arquivo"]).exists():
        abort(404)
    plat = request.args.get("baixar")
    if plat:
        exportado = json.loads(c["resultado"] or "{}").get(plat, {}).get("manual")
        arquivo = exportado if exportado and Path(exportado).exists() else c["arquivo"]
        return send_file(arquivo, mimetype="video/mp4", as_attachment=True,
                         download_name=f"corte_{cid}-{_slug(c['titulo_youtube'])}-{plat}.mp4")
    return send_file(c["arquivo"], mimetype="video/mp4", conditional=True)


@app.get("/thumb/<int:cid>")
def thumb(cid):
    c = db.one("SELECT thumb FROM cortes WHERE id = ?", cid)
    if not c or not c["thumb"] or not Path(c["thumb"]).exists():
        abort(404)
    return send_file(c["thumb"], mimetype="image/jpeg")


# ================================================================ postar: para postar, agendados e publicados
@app.get("/postar")
def postar():
    """O que precisa de você: postar à mão os cortes cujo horário chegou e os envios que falharam."""
    cfg = load()
    itens = []
    for it in publish.pendencias_manuais():
        c = _clip_ctx(it["corte"], cfg)
        texto = publish.texto_manual(publish.montar_textos(it["corte"], cfg), it["plataforma"])
        itens.append({"c": c, "plat": it["plataforma"], "r": it["r"], "texto": texto})
    rows = [_clip_ctx(c, cfg) for c in db.q(
        CLIPS_SQL + "WHERE c.status IN ('falhou', 'publicando') ORDER BY c.agendado_para")]
    proximos = [_clip_ctx(c, cfg) for c in db.q(
        CLIPS_SQL + "WHERE c.status = 'aprovado' ORDER BY c.agendado_para LIMIT 3")]
    return pagina("postar.html", cfg, itens=itens, falhas=[c for c in rows if c["status"] == "falhou"],
                  publicando=[c for c in rows if c["status"] == "publicando"], proximos=proximos)


@app.get("/postar/agenda")
def postar_agenda():
    cfg = load()
    grupos: dict[tuple, list] = {}
    for c in db.q(CLIPS_SQL + "WHERE c.status = 'aprovado' ORDER BY c.agendado_para"):
        c = _clip_ctx(c, cfg)
        grupos.setdefault((c["nicho"], c["formato"]), []).append(c)
    return pagina("postar_agenda.html", cfg, grupos=grupos)


@app.get("/postar/publicados")
def postar_publicados():
    cfg = load()
    publicados = [_clip_ctx(c, cfg) for c in db.q(
        CLIPS_SQL + "WHERE c.status = 'publicado' ORDER BY COALESCE(c.publicado_em, c.agendado_para) DESC LIMIT 60")]
    for c in publicados:
        c["ocupa"] = pipeline.tamanho_arquivos_corte(c["id"]) if c.get("arquivo") else 0
        c["falta_postar"] = publish.falta_postar(c)
    ocupado = sum(pipeline.tamanho_arquivos_corte(r["id"])
                  for r in db.q("SELECT id, resultado FROM cortes WHERE status = 'publicado' AND arquivo IS NOT NULL")
                  if not publish.falta_postar(r))
    postados = []
    for c in db.q(CLIPS_SQL + "WHERE c.resultado LIKE '%\"postado\"%' ORDER BY c.agendado_para DESC LIMIT 30"):
        for plat, r in json.loads(c["resultado"] or "{}").items():
            if r.get("postado"):
                postados.append({"c": _clip_ctx(c, cfg), "plat": plat, "r": r})
    postados.sort(key=lambda x: x["r"].get("postado_em") or "", reverse=True)
    return pagina("postar_publicados.html", cfg, publicados=publicados, ocupado=ocupado, postados=postados[:20])


@app.post("/apagar-video/<int:cid>")
def apagar_video(cid):
    c = db.one("SELECT status FROM cortes WHERE id = ?", cid) or abort(404)
    if c["status"] != "publicado":  # só apaga o que já está no ar
        return so_aviso("Só dá para apagar o vídeo de um corte já publicado.", "warn")
    if publish.falta_postar(db.one("SELECT resultado FROM cortes WHERE id = ?", cid)):
        return so_aviso("Este corte ainda está em “Para postar”: poste e marque “Já postei” antes de apagar.", "warn")
    n, tam = pipeline.apagar_arquivos_corte(cid)
    log.info("Vídeo do corte publicado %s apagado: %d arquivo(s) (%s)", cid, n, ui.tamanho(tam))
    return recarregar(f"Vídeo apagado do computador ({ui.tamanho(tam)}). Ele continua postado.",
                      destino=url_for("postar_publicados"))


@app.post("/apagar-publicados")
def apagar_publicados():
    n = tam = pulados = 0
    for c in db.q("SELECT id, resultado FROM cortes WHERE status = 'publicado' AND arquivo IS NOT NULL"):
        if publish.falta_postar(c):  # ainda em "Para postar": o vídeo vai ser usado
            pulados += 1
            continue
        a, b = pipeline.apagar_arquivos_corte(c["id"])
        n, tam = n + a, tam + b
    log.info("Vídeos dos publicados apagados: %d arquivo(s) (%s); %d esperando postar ficaram", n, ui.tamanho(tam),
             pulados)
    extra = f" {pulados} ainda em “Para postar” ficaram." if pulados else ""
    return recarregar(f"{ui.tamanho(tam)} liberados. Os vídeos continuam postados.{extra}",
                      destino=url_for("postar_publicados"))


def _aprovado(cid) -> dict:
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    if not c or c["status"] != "aprovado":
        abort(409)
    return c


@app.post("/agenda/<int:cid>/horario")
def mudar_horario(cid):
    c = _aprovado(cid)
    try:
        quando = datetime.fromisoformat(request.form.get("quando", ""))
    except ValueError:
        return recarregar("Horário inválido.", "bad")
    if quando <= datetime.now():
        return recarregar("Escolha um horário no futuro (ou use “Postar agora”).", "warn")
    iso = quando.replace(second=0).isoformat(timespec="seconds")
    if db.one("SELECT id FROM cortes WHERE id != ? AND nicho = ? AND COALESCE(formato, 'curto') = ? AND"
              " agendado_para = ? AND status IN ('aprovado', 'publicando', 'publicado')",
              cid, c["nicho"], c["formato"] or "curto", iso):
        return recarregar("Já existe um corte desse canal nesse horário.", "warn")
    db.update_se("cortes", cid, ("aprovado",), agendado_para=iso)
    return recarregar(f"Novo horário: {ui.quando(iso)}.")


@app.post("/agenda/<int:cid>/mover/<direcao>")
def mover(cid, direcao):
    c = _aprovado(cid)
    fila = db.q("SELECT id, agendado_para FROM cortes WHERE status = 'aprovado' AND nicho = ?"
                " AND COALESCE(formato, 'curto') = ? ORDER BY agendado_para", c["nicho"], c["formato"] or "curto")
    i = next(k for k, r in enumerate(fila) if r["id"] == cid)
    j = i - 1 if direcao == "cima" else i + 1
    if 0 <= j < len(fila):
        outro = fila[j]
        db.update_se("cortes", cid, ("aprovado",), agendado_para=outro["agendado_para"])
        db.update_se("cortes", outro["id"], ("aprovado",), agendado_para=c["agendado_para"])
    return recarregar()


@app.post("/agenda/<int:cid>/agora")
def postar_agora(cid):
    _aprovado(cid)
    db.update_se("cortes", cid, ("aprovado",), agendado_para=db.now(), proxima_tentativa=None)
    _acordar_publicador.set()
    return recarregar("Publicando agora. Atualize em alguns segundos para ver o resultado.")


@app.post("/agenda/<int:cid>/manual")
def agenda_manual(cid):
    if not publish.postar_a_mao(cid):
        return recarregar("Não deu: o vídeo não está no computador, ou o corte já está sendo publicado.", "warn")
    flash("O corte está em “Para você postar”: baixe o vídeo, copie o texto e marque “Já postei”.", "ok")
    if htmx():
        r = make_response("")
        r.headers["HX-Redirect"] = url_for("postar")
        return r
    return redirect(url_for("postar"))


@app.post("/agenda/<int:cid>/voltar")
def voltar_revisao(cid):
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid) or abort(404)
    resultado = {p: r for p, r in json.loads(c["resultado"] or "{}").items() if publish.concluida(r)}
    ok = db.update_se("cortes", cid, ("aprovado", "falhou"), status="revisar", agendado_para=None,
                      decidido_em=None, proxima_tentativa=None, resultado=resultado, erro=None)
    return recarregar("O corte voltou para revisão." if ok else "Não deu: o corte está sendo publicado agora.",
                      "ok" if ok else "warn")


@app.post("/agenda/<int:cid>/tentar")
def tentar_publicar(cid):
    ok = publish.tentar_de_novo(cid)
    if ok:
        _acordar_publicador.set()
    return recarregar("Tentando publicar de novo." if ok else "Não deu para tentar de novo.", "ok" if ok else "warn")


@app.post("/agenda/reorganizar/<nicho>/<formato>")
def reorganizar(nicho, formato):
    n = vagas.reorganizar(nicho, formato)
    return recarregar(f"Agenda reorganizada: {n} corte(s) trocaram de horário." if n else
                      "A agenda já estava espalhada; nada mudou.", destino=url_for("postar_agenda"))


@app.post("/abrir-exportados")
def abrir_exportados():
    sistema.abrir(EXPORTS_DIR)
    return so_aviso("Pasta de exportados aberta.", destino=url_for("postar"))


# ================================================================ postagem à mão
@app.post("/postar/<int:cid>/<plat>")
def marcar_postado(cid, plat):
    postado = request.form.get("postado", "1") == "1"
    if not publish.marcar_postado(cid, plat, request.form.get("link"), postado):
        return so_aviso("Não encontrei esse envio.", "bad", destino=url_for("postar"))
    return recarregar("Marcado como postado." if postado else "Voltou para a lista de postar.",
                      destino=url_for("postar"))


@app.post("/postar/<int:cid>/refazer")
def refazer_para_postar(cid):
    if not publish.refazer_para_postar(cid):
        return so_aviso("Não deu para refazer este corte.", "warn", destino=url_for("postar"))
    _acordar_refazer.set()
    return recarregar("Na fila para refazer o vídeo. Acompanhe em Revisar; depois aprove de novo para postar.",
                      destino=url_for("postar"))


@app.post("/postar/<int:cid>/<plat>/mostrar")
def mostrar_arquivo(cid, plat):
    c = db.one("SELECT resultado, arquivo FROM cortes WHERE id = ?", cid) or abort(404)
    exportado = json.loads(c["resultado"] or "{}").get(plat, {}).get("manual")
    arquivo = next((a for a in (exportado, c["arquivo"]) if a and Path(a).exists()), None)
    if not arquivo:
        return so_aviso("O vídeo deste corte não está mais no computador.", "warn", destino=url_for("postar"))
    sistema.revelar(arquivo)
    return so_aviso("Pasta do vídeo aberta no computador.", destino=url_for("postar"))


# ================================================================ episódios
FILTROS_EP = {"fila": ("novo", "pausado"), "aguardando": ("aguardando",), "processando": ("processando",),
              "prontos": ("pronto",), "erro": ("erro",), "ignorados": ("ignorado",),
              "fontes": ("fonte",), "todos": ()}


@app.get("/cortar/episodios")
def cortar_episodios():
    cfg = load()
    ver = request.args.get("ver", "fila")
    if ver not in FILTROS_EP:
        ver = "fila"
    podcast = request.args.get("podcast", "")
    where, args = [], []
    if FILTROS_EP[ver]:
        where.append(f"e.status IN ({','.join('?' * len(FILTROS_EP[ver]))})")
        args += FILTROS_EP[ver]
    if podcast:
        where.append("e.podcast_id = ?")
        args.append(podcast)
    ordem = ("e.status = 'pausado' DESC, e.prioridade DESC, COALESCE(e.nota, -1) DESC, e.publicado_em DESC"
             if ver == "fila"
             else "e.libera_em" if ver == "aguardando" else "e.criado_em DESC")
    eps = db.q("SELECT e.*, p.nome AS podcast, p.permissao_config, p.permissao_detectada,"
               " p.status AS podcast_status FROM episodios e JOIN podcasts p ON p.id = e.podcast_id "
               + (("WHERE " + " AND ".join(where)) if where else "") + f" ORDER BY {ordem} LIMIT 300", *args)
    cortes: dict[str, dict] = {}
    for r in db.q("SELECT episodio_id, status, COUNT(*) AS n FROM cortes GROUP BY episodio_id, status"):
        cortes.setdefault(r["episodio_id"], {})[r["status"]] = r["n"]
    proximos = [e["id"] for e in discover.proximos_episodios(cfg)]
    for e in eps:
        e["permitido"] = rules.allowed(e)
        e["cortes"] = cortes.get(e["id"], {})
        e["posicao"] = proximos.index(e["id"]) + 1 if e["id"] in proximos else None
    n = {r["status"]: r["n"] for r in db.q("SELECT status, COUNT(*) AS n FROM episodios GROUP BY status")}
    contagem_filtros = {k: (sum(n.get(s, 0) for s in v) if v else sum(n.values())) for k, v in FILTROS_EP.items()}
    podcasts_lista = db.q("SELECT id, nome FROM podcasts WHERE id IN (SELECT DISTINCT podcast_id FROM episodios)"
                          " ORDER BY nome")
    razao = pipeline.razao_processamento()
    return pagina("cortar_episodios.html", cfg, eps=eps, ver=ver, podcast=podcast, n=contagem_filtros,
                  podcasts=podcasts_lista, razao=razao, nichos=list(cfg["nichos"]), limite=cfg["limites"])


@app.post("/episodios/link")
def episodio_por_link():
    cfg = load()
    url, nicho = request.form.get("url", "").strip(), request.form.get("nicho", "")
    confirmo = request.form.get("confirmo") == "1"
    legenda_preset = (request.form.get("legenda_preset") or "").strip()
    layout_pref = (request.form.get("layout") or "").strip()
    plats_raw = [p.strip() for p in (request.form.get("plataformas") or "").split(",") if p.strip() in ("youtube", "tiktok")]
    if not url:
        r = {"ok": False, "msg": "Cole o link do episódio no YouTube."}
    else:
        r = pipeline.enfileirar_url(url, nicho, cfg, confirmo=confirmo)
    if not r["ok"]:
        if not htmx():
            flash(r["msg"], "bad")
            return redirect(url_for("cortar"))
        return render_template("_link.html", nichos=list(cfg["nichos"]), launchers=legendas.launchers_disponiveis(cfg),
                               url=url, nicho=nicho, erro=r["msg"],
                               confirmar=r.get("precisa_confirmar"), confirmo=confirmo, rodando=estado.ocupada("rodada"))
    if legenda_preset or layout_pref or plats_raw:
        vid = yt.video_id(url) if hasattr(yt, "video_id") else None
        if vid:
            ep_dir = EPISODES_DIR / vid
            ep_dir.mkdir(parents=True, exist_ok=True)
            ed_ov = {}
            if legenda_preset:
                ed_ov["legenda_preset"] = legenda_preset
            if layout_pref:
                ed_ov["layout"] = layout_pref
            if plats_raw:
                ed_ov["plataformas"] = plats_raw
            (ep_dir / "edicao.json").write_text(json.dumps(ed_ov, ensure_ascii=False), encoding="utf-8")
    msg = r["msg"]
    if r.get("pronto") and not pipeline.rodar_em_segundo_plano(descobrir_podcasts=False, so_prioritarios=True):
        msg += " A rodada em andamento corta este episódio em seguida."
    elif r.get("pronto"):
        msg += " A rodada começou."
    return recarregar(msg, destino=url_for("cortar"))


@app.post("/episodio/<eid>")
def episodio_acao(eid):
    e = db.one("SELECT * FROM episodios WHERE id = ?", eid) or abort(404)
    acao = request.form.get("acao")
    msg = None
    if acao == "fila" and e["status"] in ("erro", "ignorado"):
        db.update("episodios", eid, status="novo", erro=None, prioridade=1)
        msg = "Episódio na frente da fila." + (" Os cortes que já existem não são repetidos."
                                               if e["status"] == "erro" else "")
    elif acao == "frente" and e["status"] == "novo":
        db.update("episodios", eid, prioridade=1)
        msg = "Episódio passou para a frente da fila."
    elif acao == "tirar" and e["status"] in ("novo", "aguardando", "pausado"):
        db.update("episodios", eid, status="ignorado", erro="tirado da fila por você", prioridade=0)
        msg = "Episódio tirado da fila."
    elif acao == "de_novo" and e["status"] == "pronto":
        for arq in (EPISODES_DIR / eid).glob("analise_*.json"):
            arq.unlink()
        db.update("episodios", eid, status="novo", erro=None, prioridade=1)
        msg = "Episódio na fila para uma nova análise da IA. Pode repetir trechos que já viraram cortes."
    else:
        msg = "Essa ação não vale para o estado atual do episódio."
    log.info("Episódio %s: %s", eid, msg)
    return recarregar(msg, destino=url_for("cortar_episodios"))


# ================================================================ podcasts
@app.get("/ajustes/podcasts")
def ajustes_podcasts():
    cfg = load()
    ver = request.args.get("ver", "acompanhando")
    todos = db.q("SELECT * FROM podcasts ORDER BY CASE status WHEN 'acompanhando' THEN 0 WHEN 'sugerido' THEN 1"
                 " ELSE 2 END, nota DESC, nome")
    n = {"todos": len(todos)}
    for p in todos:
        n[p["status"]] = n.get(p["status"], 0) + 1
    lista = [p for p in todos if ver == "todos" or p["status"] == ver]
    do_config = discover.podcasts_do_config(cfg)
    for p in lista:
        _podcast_ctx(p, do_config)
    return pagina("ajustes_podcasts.html", cfg, podcasts=lista, ver=ver, n=n, nichos=list(cfg["nichos"]),
                  permissoes=rules.PERMISSOES, historico=db.q("SELECT * FROM alertas ORDER BY id DESC LIMIT 15"),
                  vigiando=_tarefas["vigia"].locked(), ultima_vigia=estado.get("ultima_vigia"))


def _podcast_ctx(p: dict, do_config: dict) -> dict:
    p["efetiva"] = rules.effective(p)
    p["permitido"] = rules.allowed(p)
    p["no_config"] = do_config.get(p["canal_url"])
    p["sem_prova"] = p["permitido"] and not p.get("prova")
    return p


@app.post("/podcast/<int:pid>")
def podcast_acao(pid):
    cfg = load()
    p = db.one("SELECT * FROM podcasts WHERE id = ?", pid) or abort(404)
    f = request.form
    toast, tipo = None, "ok"
    if "permissao" in f:
        perm = f["permissao"]
        if perm not in rules.PERMISSOES:
            abort(400)
        prova = f.get("prova", "").strip()
        campos = {"permissao_config": perm, "prova": prova or None}
        if prova != (p.get("prova") or ""):
            campos["prova_em"] = db.now()[:10] if prova else None
        db.update("podcasts", pid, **campos)
        log.info("Podcast %s: permissão %s (prova: %s)", p["nome"], perm, prova or "nenhuma")
        toast = f"{p['nome']}: {perm}."
        if perm in rules.ALLOWED and not prova:
            toast += " Guarde a prova da liberação (link do print ou e-mail)."
            tipo = "warn"
    if f.get("status") in ("acompanhando", "ignorado", "sugerido"):
        db.update("podcasts", pid, status=f["status"], pausa_motivo=None)
        toast = f"{p['nome']}: {f['status']}."
    p = _podcast_ctx(db.one("SELECT * FROM podcasts WHERE id = ?", pid), discover.podcasts_do_config(cfg))
    return parcial(render_template("_podcast.html", p=p, permissoes=rules.PERMISSOES), toast, tipo,
                   destino=url_for("ajustes_podcasts"))


@app.post("/podcasts/novo")
def podcast_novo():
    cfg = load()
    f = request.form
    url, nicho = f.get("url", "").strip(), f.get("nicho", "")
    perm, prova = f.get("permissao", "desconhecido"), f.get("prova", "").strip()
    if not url.startswith("http"):
        r = {"ok": False, "msg": "Cole o link do canal no YouTube (https://www.youtube.com/@...)."}
    elif nicho not in cfg["nichos"] or perm not in rules.PERMISSOES:
        r = {"ok": False, "msg": "Escolha o nicho e a permissão."}
    else:
        r = discover.avaliar_e_cadastrar(url, nicho, cfg, perm, prova)
    if r["ok"]:
        return recarregar(r["msg"], destino=url_for("ajustes_podcasts"))
    if not htmx():
        flash(r["msg"], "bad")
        return redirect(url_for("ajustes_podcasts"))
    return render_template("_podcast_novo.html", nichos=list(cfg["nichos"]), permissoes=rules.PERMISSOES,
                           url=url, nicho=nicho, permissao=perm, prova=prova, erro=r["msg"])


# ================================================================ desempenho
@app.get("/resultados")
def resultados():
    cfg = load()
    dados = metricas.painel(cfg)
    sugestoes = [x for x in (vagas.sugerir_horarios(dados["cortes"], cfg, f) for f in ("curto", "longo")) if x]
    aprendeu = []
    for nicho in cfg["nichos"]:
        for formato in cfg["nichos"][nicho].get("formatos", ["curto"]):
            texto = aprendizado.resumo(nicho, formato)
            aprendeu.append({"nicho": nicho, "formato": formato, "texto": texto})
    contas_ok = any(c["conectado"] and c["modo"] != "manual" for c in checagens.contas(cfg))
    return pagina("resultados.html", cfg, d=dados, sugestoes=sugestoes, aprendeu=aprendeu, contas_ok=contas_ok,
                  motivos=aprendizado.motivos_contagem(), nomes_motivos=aprendizado.MOTIVOS,
                  coletando=_tarefas["coleta"].locked(), ultima_coleta=estado.get("ultima_coleta"))


@app.post("/desempenho/coletar")
def coletar_agora():
    def coleta():
        r = metricas.coletar(load())
        estado.put("ultima_coleta", db.now())
        estado.put("avisos_coleta", r["avisos"])
    ok = em_segundo_plano("coleta", coleta)
    return so_aviso("Buscando os números no YouTube e no TikTok. Atualize a página em um minuto." if ok
                    else "A coleta já está rodando.", "ok" if ok else "warn", destino=url_for("resultados"))


@app.post("/vigia/agora")
def vigiar_agora():
    def vigiar():
        vigia.checar_regras(load())
        estado.put("ultima_vigia", db.now())
    ok = em_segundo_plano("vigia", vigiar)
    return so_aviso("Relendo as regras dos podcasts acompanhados. Os avisos aparecem no Revisar e aqui." if ok
                    else "O vigia já está rodando.", "ok" if ok else "warn", destino=url_for("ajustes_podcasts"))


@app.post("/desempenho/horarios")
def aplicar_horarios():
    formato = request.form.get("formato", "")
    erro = config_yaml.definir_horarios_postagem(formato, request.form.get("horarios", "").split(","))
    return recarregar(erro or f"Horários de postagem ({formato}) atualizados no config.yaml.",
                      "bad" if erro else "ok", destino=url_for("resultados"))


@app.post("/alerta/<int:aid>/visto")
def alerta_visto(aid):
    alertas.visto(aid)
    return make_response("") if htmx() else redirect(request.referrer or url_for("revisar"))


@app.post("/alertas/vistos")
def alertas_vistos():
    alertas.visto()
    return recarregar()


# ================================================================ nichos
def _nicho_form(cfg: dict, existente: str = "", novo: bool = True, **extra) -> dict:
    """Campos do formulário: os do nicho `existente` (para editar) e por cima o que veio em `extra`."""
    n = cfg["nichos"].get(existente, {}) if existente else {}
    base = {"nome": existente, "novo": novo, "descricao": n.get("descricao", ""), "buscas": "\n".join(n.get("buscas", [])),
            "hashtags": " ".join(n.get("hashtags", [])), "formatos": n.get("formatos", ["curto", "longo"]),
            "conta_youtube": n.get("contas", {}).get("youtube", ""), "conta_tiktok": n.get("contas", {}).get("tiktok", ""),
            "erro": None}
    base.update(extra)
    return base


@app.get("/ajustes/nichos")
def ajustes_nichos():
    cfg = load()
    contas_pod = {r["nicho"]: r for r in db.q(
        "SELECT nicho, SUM(status = 'acompanhando') AS acompanhando, SUM(status = 'sugerido') AS sugeridos,"
        " COUNT(*) AS total FROM podcasts GROUP BY nicho")}
    contas_cortes = {r["nicho"]: r for r in db.q(
        "SELECT nicho, SUM(status = 'revisar') AS revisar, SUM(status IN ('aprovado', 'publicando')) AS agendados,"
        " SUM(status = 'publicado') AS publicados FROM cortes GROUP BY nicho")}
    lista = []
    for nome, n in cfg["nichos"].items():
        lista.append({"nome": nome, **n, "pod": contas_pod.get(nome, {}), "cortes": contas_cortes.get(nome, {}),
                      "contas_s": publish.situacao_contas(cfg, nome), "form": _nicho_form(cfg, nome, novo=False)})
    return pagina("ajustes_nichos.html", cfg, nichos=lista, form=_nicho_form(cfg), procura=estado.get("procura"),
                  procurando=_tarefas["procura"].locked(), launchers=legendas.launchers_disponiveis(cfg))


@app.post("/nichos/salvar")
def salvar_nicho():
    cfg = load()
    f = request.form
    novo = f.get("novo") == "1"
    dados = {"descricao": f.get("descricao", ""), "buscas": f.get("buscas", "").splitlines(),
             "hashtags": f.get("hashtags", "").replace(",", " ").split(), "formatos": f.getlist("formatos"),
             "contas": {"youtube": f.get("conta_youtube", ""), "tiktok": f.get("conta_tiktok", "")}}
    nome = f.get("nome", "").strip().lower()
    erro = config_yaml.salvar_nicho(nome, novo=novo, **dados)
    if not erro:
        return recarregar(f"Nicho “{nome}” {'criado' if novo else 'salvo'} no config.yaml."
                          + (" Agora procure podcasts para ele." if novo else ""), destino=url_for("ajustes_nichos"))
    form = _nicho_form(cfg, nome if not novo else "", novo=novo, nome=nome, descricao=dados["descricao"],
                       buscas=f.get("buscas", ""), hashtags=f.get("hashtags", ""), formatos=dados["formatos"],
                       conta_youtube=dados["contas"]["youtube"], conta_tiktok=dados["contas"]["tiktok"], erro=erro)
    if not htmx():
        flash(erro, "bad")
        return redirect(url_for("ajustes_nichos"))
    return render_template("_nicho_form.html", form=form)


@app.post("/nichos/sugerir")
def sugerir_nicho():
    cfg = load()
    f = request.form
    novo = f.get("novo") == "1"
    form = _nicho_form(cfg, "" if novo else f.get("nome", ""), novo=novo, nome=f.get("nome", ""),
                       descricao=f.get("descricao", ""), buscas=f.get("buscas", ""), hashtags=f.get("hashtags", ""),
                       formatos=f.getlist("formatos") or ["curto"], conta_youtube=f.get("conta_youtube", ""),
                       conta_tiktok=f.get("conta_tiktok", ""))
    if not form["descricao"].strip():
        form["erro"] = "Escreva primeiro a descrição do nicho (o tema do canal)."
    else:
        try:
            s = analyze.sugerir_nicho(form["descricao"], cfg)
            form["buscas"] = "\n".join(s["buscas"]) or form["buscas"]
            form["hashtags"] = " ".join(s["hashtags"]) or form["hashtags"]
            form["sugerido"] = True
        except Exception as ex:
            form["erro"] = f"A IA não respondeu: {str(ex)[:200]}"
    return render_template("_nicho_form.html", form=form)


@app.post("/nicho/<nome>/procurar")
def procurar_podcasts(nome):
    cfg = load()
    if nome not in cfg["nichos"]:
        abort(404)

    def procurar():
        estado.put("procura", {"nicho": nome, "inicio": db.now()})
        discover.descobrir_podcasts(load(), so_nicho=nome, buscas_extras=True)
        estado.put("procura", {"nicho": nome, "inicio": estado.get("procura", {}).get("inicio"), "fim": db.now()})
    ok = em_segundo_plano("procura", procurar)
    return so_aviso(f"Procurando podcasts de “{nome}”. Os achados aparecem em Ajustes → Podcasts → Sugeridos." if ok
                    else "Já existe uma procura em andamento.", "ok" if ok else "warn",
                    destino=url_for("ajustes_nichos"))


@app.post("/nichos/rodadas")
def horarios_rodada():
    erro = config_yaml.definir_horarios_rodada(request.form.get("horarios", "").split(","))
    return recarregar(erro or "Horários das rodadas atualizados.", "bad" if erro else "ok",
                      destino=url_for("ajustes_nichos"))


@app.post("/nichos/postagem")
def horarios_postagem():
    formato = request.form.get("formato", "")
    erro = config_yaml.definir_horarios_postagem(formato, request.form.get("horarios", "").split(","))
    return recarregar(erro or f"Horários de postagem ({formato}) atualizados.", "bad" if erro else "ok",
                      destino=url_for("ajustes_nichos"))


# ================================================================ log
RE_LOG = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (DEBUG|INFO|WARNING|ERROR|CRITICAL) (.*)$")


def _cauda(caminho: Path, max_bytes: int = 600_000) -> list[str]:
    try:
        with open(caminho, "rb") as f:
            f.seek(0, 2)
            tamanho = f.tell()
            f.seek(max(0, tamanho - max_bytes))
            dados = f.read().decode("utf-8", errors="replace")
    except FileNotFoundError:
        return []
    linhas = dados.splitlines()
    return linhas[1:] if tamanho > max_bytes else linhas  # a primeira pode estar cortada


def ler_log(n: int = 400, so_erros: bool = False) -> list[dict]:
    registros: list[dict] = []
    for linha in _cauda(LOG_PATH):
        m = RE_LOG.match(linha)
        if m:
            registros.append({"quando": m[1], "nivel": m[2], "msg": m[3], "extra": []})
        elif registros:
            registros[-1]["extra"].append(linha)  # continuação (ex.: detalhes de um erro)
        elif linha.strip():
            registros.append({"quando": "", "nivel": "", "msg": linha, "extra": []})
    if so_erros:
        registros = [r for r in registros if r["nivel"] in ("WARNING", "ERROR", "CRITICAL")]
    return registros[-n:]


@app.post("/nichos/brand-kit")
def ajustes_brand_kit():
    legenda_preset = (request.form.get("legenda_preset") or "").strip()
    layout = (request.form.get("layout") or "auto").strip()
    fundo_pasta = (request.form.get("fundo_pasta") or "").strip()
    err = config_yaml.definir_brand_kit(legenda_preset, layout, fundo_pasta)
    return so_aviso(err or "Visual e Brand Kit salvos no config.yaml.", "bad" if err else "ok")


@app.post("/nichos/edicao-avancada")
def ajustes_edicao_avancada():
    f = request.form
    err = config_yaml.definir_edicao_avancada(
        f.get("cor_destaque", "#FFD400"),
        f.get("cor_palavra_chave", "#3DDC84"),
        int(f.get("palavras_por_legenda") or 3),
        float(f.get("palavra_ativa_escala") or 1.12),
        f.get("remover_pausas") == "1",
        float(f.get("pausa_maxima_s") or 0.35),
        f.get("zoom") == "1",
        f.get("zoom_suave") == "1",
        f.get("emoji") == "1",
        f.get("cartoes") == "1",
        f.get("tarja") == "1",
        f.get("baixar_episodio_completo") == "1",
        float(f.get("vinheta_segundos") or 0),
        f.get("vinheta_curto", "selo"),
        f.get("vinheta_selo", ""),
        f.get("codificador", "auto"),
    )
    return so_aviso(err or "Ajustes de edição salvos no config.yaml.", "bad" if err else "ok")


@app.post("/nichos/launchers")
def ajustes_launchers():
    acao = request.form.get("acao") or "salvar"
    nome = (request.form.get("nome") or "").strip()
    if acao == "remover":
        err = config_yaml.remover_launcher(nome)
        return recarregar(err or f"Launcher “{nome}” removido.", destino=url_for("ajustes_nichos"))
    nicho = (request.form.get("nicho") or "").strip()
    legenda_preset = (request.form.get("legenda_preset") or "").strip()
    layout = (request.form.get("layout") or "auto").strip()
    plats = request.form.getlist("plataformas")
    err = config_yaml.salvar_launcher(nome, nicho, legenda_preset, layout, plats)
    return recarregar(err or f"Launcher “{nome}” salvo.", destino=url_for("ajustes_nichos"))


@app.get("/ajustes/log")
def ajustes_log():
    so_erros = request.args.get("so") == "erros"
    registros = ler_log(so_erros=so_erros)
    if request.args.get("parcial"):
        return render_template("_log.html", registros=registros)
    return pagina("ajustes_log.html", registros=registros, so_erros=so_erros)


# ================================================================ contas e disco
@app.get("/ajustes/sistema")
def ajustes_sistema():
    cfg = load()
    return pagina("ajustes_sistema.html", cfg, itens=checagens.instalacao(cfg), contas=checagens.contas(cfg),
                  disco=limpeza.uso_disco(), motores_ia=analyze.MOTORES_IA, motor_ativo=analyze.motor_ia(cfg))


@app.post("/sistema/ia")
def sistema_ia():
    motor = request.form.get("motor_ia", "auto")
    modelo = request.form.get("modelo_ia", "")
    base_url = request.form.get("base_url", "")
    api_key_env = (request.form.get("api_key_env") or "").strip()
    api_key = (request.form.get("api_key") or "").strip()
    err = config_yaml.definir_ia(motor, modelo, base_url, api_key_env)
    if not err and api_key:
        cfg_tmp = load()
        env_dest = api_key_env or analyze.env_padrao_motor(analyze.motor_ia(cfg_tmp), cfg_tmp) or "OPENAI_API_KEY"
        err = config_yaml.salvar_chave_env(env_dest, api_key)
    if not err:
        estado.put("ia_erro", None)
    return recarregar(err or "Configuração de IA salva.", "bad" if err else "ok",
                      destino=url_for("ajustes_sistema"))


@app.post("/sistema/ia/testar")
def sistema_ia_testar():
    cfg = load()
    try:
        r = analyze.testar_motor(cfg)
    except Exception as ex:
        msg = f"Falha no motor ({analyze.motor_ia(cfg)}): {str(ex)[:200]}"
        return parcial(f'<div class="note bad" role="alert">{icones.icone("alerta")}<span>{msg}</span></div>',
                       toast=msg, tipo="bad", destino=url_for("ajustes_sistema"))
    msg = f"Conectado ✓ Motor {r['motor']} ({r['modelo']}) respondeu normalmente."
    return parcial(f'<div class="note ok" role="status">{icones.icone("check")}<span>{msg}</span></div>',
                   toast=msg, tipo="ok", destino=url_for("ajustes_sistema"))


@app.post("/sistema/regras")
def sistema_regras():
    f = request.form
    err = config_yaml.definir_regras(
        int(f.get("episodios_por_execucao") or 3),
        float(f.get("nota_minima") or 7),
        int(f.get("carencia_horas") or 48),
        int(f.get("idade_maxima_episodio_dias") or 21),
        int(f.get("duracao_minima_episodio_min") or 20),
        f.get("cortar_sozinho") == "1",
        f.get("auto_acompanhar_liberados") == "1",
    )
    return so_aviso(err or "Regras do pipeline salvas.", "bad" if err else "ok")


@app.post("/sistema/publicacao")
def sistema_publicacao():
    f = request.form
    err = config_yaml.definir_publicacao_e_limpeza(
        f.get("yt_modo", "manual"),
        f.get("yt_priv", "public"),
        f.get("yt_agendar") == "1",
        f.get("tt_modo", "manual"),
        f.get("tt_metricas") == "1",
        f.get("pub_canal", ""),
        f.get("pub_credito", ""),
        int(f.get("rejeitados_dias") or 7),
        int(f.get("publicados_dias") or 30),
    )
    return so_aviso(err or "Configurações de publicação e limpeza salvas.", "bad" if err else "ok")


@app.post("/sistema/dark-canal")
def sistema_dark_canal():
    f = request.form
    err = config_yaml.salvar_canal_dark(
        f.get("canal_id", ""),
        f.get("nome", ""),
        f.get("arroba", ""),
        f.get("tema", ""),
        float(f.get("minutos") or 10),
        f.get("motor_voz", "chatterbox"),
        f.get("i2v_padrao", "off"),
    )
    return recarregar(err or "Canal Dark salvo no config.yaml.", "bad" if err else "ok",
                      destino=url_for("ajustes_sistema"))


@app.post("/limpar")
def limpar():
    r = limpeza.limpar(load())
    if not r["arquivos"]:
        return recarregar("Nada para apagar agora.", destino=url_for("ajustes_sistema"))
    return recarregar(f"Limpeza feita: {r['arquivos']} arquivo(s), {ui.tamanho(r['bytes'])} liberados.",
                      destino=url_for("ajustes_sistema"))


# ================================================================ rodada
@app.get("/parcial/status")
def parcial_status():
    return render_template("_status.html", s=status_rodada(load()), contagem=contagens(), oob=True)


@app.post("/rodar")
def rodar():
    comecou = pipeline.rodar_em_segundo_plano(cortar=True)
    time.sleep(0.4)  # dá tempo de a rodada pegar a trava e aparecer como "em andamento"
    msg = "Rodada começou. Os cortes aparecem aqui conforme ficam prontos." if comecou \
        else "Já existe uma rodada em andamento."
    if not htmx():
        flash(msg, "ok" if comecou else "warn")
        return redirect(request.referrer or url_for("revisar"))
    html = render_template("_status.html", s=status_rodada(load()), contagem=contagens(), oob=True)
    return parcial(html, msg, "ok" if comecou else "warn")


@app.post("/parar")
def parar():
    sim = request.form.get("sim", "1") == "1"
    if not estado.ocupada("rodada"):
        msg, tipo = "Nenhuma rodada em andamento.", "warn"
    else:
        estado.pedir_parada(sim)
        msg, tipo = ("A rodada vai parar depois do episódio atual." if sim else "A rodada vai continuar."), "ok"
        log.info(msg)
    if not htmx():
        flash(msg, tipo)
        return redirect(request.referrer or url_for("revisar"))
    html = render_template("_status.html", s=status_rodada(load()), contagem=contagens(), oob=True)
    return parcial(html, msg, tipo)


# ================================================================ rodada (confirmar, pausar, continuar, parar)
def _atividade(n: int = 8) -> list[dict]:
    """Últimas linhas do log desde o começo da rodada (sem os tracebacks)."""
    p = estado.get("progresso") or {}
    corte = (p.get("inicio") or "").replace("T", " ")
    out = []
    for ln in reversed(_cauda(LOG_PATH, 60_000)):
        partes = ln.split(" ", 3)  # "2026-11-03 08:58:24 INFO texto"
        if len(partes) < 4 or len(partes[0]) != 10 or partes[0][4] != "-":
            continue
        if corte and f"{partes[0]} {partes[1]}" < corte:
            break
        out.append({"hora": partes[1][:5], "texto": partes[3], "erro": partes[2] in ("ERROR", "WARNING")})
        if len(out) >= n:
            break
    return out


def _estado_rodada() -> dict:
    e = pipeline.painel_rodada()
    e["atividade"] = _atividade() if e.get("rodando") else []
    e["parar_depois"] = bool(e.get("rodando")) and estado.parada_pedida()
    return e


@app.get("/cortar")
def cortar():
    """Aba Cortar: a rodada em andamento ou os episódios novos para escolher, e o corte por link."""
    cfg = load()
    n = cfg["limites"]["episodios_por_execucao"]
    eps, novos = pipeline.candidatos(cfg), 0
    razao = pipeline.razao_processamento()
    for e in eps:
        e["marcado"] = e["status"] == "pausado" or bool(e["prioridade"]) or (e["status"] == "novo" and novos < n)
        novos += e["status"] == "novo" and not e["prioridade"] and e["marcado"]
        e["estimativa"] = int(pipeline.estimativa_s(e, razao))
    return pagina("cortar.html", cfg, eps=eps, n=n, estado_rodada=_estado_rodada(),
                  ultima=estado.get("ultima_rodada"), ultima_busca=estado.get("ultima_busca"),
                  buscando=estado.ocupada("busca"), nichos=list(cfg["nichos"]),
                  launchers=legendas.launchers_disponiveis(cfg),
                  monitores=lives.monitores_ativos(),
                  esperando=db.q("SELECT id, libera_em FROM episodios WHERE status = 'aguardando'"
                                 " ORDER BY libera_em"))


@app.get("/rodada/estado")
def rodada_estado():
    return _estado_rodada()


@app.post("/rodada/buscar")
def rodada_buscar():
    ok = pipeline.buscar_em_segundo_plano()
    time.sleep(0.3)
    return recarregar("Procurando episódios novos nos podcasts acompanhados…" if ok else "Já está procurando.",
                      "ok" if ok else "warn", destino=url_for("cortar"))


@app.post("/rodada/cortar")
def rodada_cortar():
    ids = request.form.getlist("ep")
    if not ids:
        return recarregar("Marque pelo menos um episódio.", "warn", destino=url_for("cortar"))
    ok = pipeline.cortar_em_segundo_plano(ids)
    time.sleep(0.4)  # dá tempo de a rodada pegar a trava e aparecer como "em andamento"
    return recarregar(f"Cortando {len(ids)} episódio(s)." if ok else "Já existe uma rodada em andamento.",
                      "ok" if ok else "warn", destino=url_for("cortar"))


@app.post("/rodada/<acao>")
def rodada_controle(acao):
    if acao not in ("pausar", "continuar", "parar"):
        abort(404)
    if not estado.ocupada("rodada"):
        return recarregar("Nenhuma rodada em andamento.", "warn", destino=url_for("cortar"))
    getattr(pipeline.CONTROLE, acao)()
    msg = {"pausar": "A rodada pausa no próximo ponto seguro.", "continuar": "A rodada continua.",
           "parar": "A rodada para no próximo ponto seguro; o episódio fica pausado para continuar depois."}[acao]
    return recarregar(msg, destino=request.referrer or url_for("cortar"))


@app.get("/cortar/lives")
def cortar_lives():
    cfg = load()
    return pagina("cortar_lives.html", cfg, nichos=list(cfg["nichos"]),
                  ativas=[], monitores=lives.monitores_ativos())


@app.get("/cortar/compilado")
def cortar_compilado():
    from . import compilado
    cfg = load()
    mx = int(cfg["formatos"].get("compilado", {}).get("max_fontes", 4))
    return pagina("cortar_compilado.html", cfg, busca=compilado.BUSCA, nichos_c=compilado.nichos_com_compilado(cfg),
                  max_fontes=mx, marcar=min(3, mx), rodando=estado.ocupada("rodada"),
                  estado_rodada=pipeline.painel_rodada())


@app.post("/compilado/buscar")
def compilado_buscar():
    from . import compilado
    pessoa, nicho = request.form.get("pessoa", "").strip(), request.form.get("nicho", "")
    if pessoa and compilado.BUSCA.estado != "buscando":
        threading.Thread(target=compilado.buscar_fontes, args=(pessoa, nicho), daemon=True).start()
        time.sleep(0.3)
    return recarregar(destino=url_for("cortar_compilado"))


@app.post("/compilado/criar")
def compilado_criar():
    from . import compilado
    ids = request.form.getlist("ep")
    if not ids:
        return recarregar("Marque pelo menos um episódio.", "warn", destino=url_for("cortar_compilado"))
    if not compilado.criar_em_segundo_plano(request.form["pessoa"], request.form["nicho"], ids):
        return recarregar("Já existe uma rodada em andamento.", "warn", destino=url_for("cortar_compilado"))
    time.sleep(0.3)
    return recarregar("Compilado começou. Acompanhe aqui em Cortar.", destino=url_for("cortar"))


@app.errorhandler(409)
def _conflito(_):
    return recarregar("Esse corte mudou de situação. A página foi atualizada.", "warn")


# ================================================================ trabalhos em segundo plano
def agendador():
    """Rodadas nos horários do config.yaml (recupera horário perdido) e limpeza diária."""
    if estado.get("ultima_rodada_agendada") is None:  # primeira vez: não roda na hora
        ultimo = agendamento.ultimo_horario(datetime.now(), load()["agenda"]["rodar_pipeline_as"])
        estado.put("ultima_rodada_agendada", (ultimo or datetime.now()).isoformat(timespec="seconds"))
    while True:
        try:
            cfg = load()
            agora = datetime.now()
            devido = agendamento.rodada_devida(agora, cfg["agenda"]["rodar_pipeline_as"],
                                               estado.get("ultima_rodada_agendada"))
            if devido:
                estado.put("ultima_rodada_agendada", devido.isoformat(timespec="seconds"))
                if pipeline.rodar_em_segundo_plano(cfg=cfg):
                    log.info("Rodada agendada das %s começou", devido.strftime("%H:%M"))
                else:
                    log.info("Rodada agendada das %s: já havia uma rodada em andamento", devido.strftime("%H:%M"))
            if estado.get("ultima_limpeza") != agora.date().isoformat():
                estado.put("ultima_limpeza", agora.date().isoformat())
                limpeza.limpar(cfg)
            if _passou(estado.get("ultima_coleta"), horas=6):
                estado.put("ultima_coleta", db.now())

                def coleta():
                    estado.put("avisos_coleta", metricas.coletar(load())["avisos"])
                em_segundo_plano("coleta", coleta)
            if _passou(estado.get("ultima_liberacao"), horas=0.25) and db.one(
                    "SELECT id FROM episodios WHERE status = 'aguardando' AND libera_em <= ? LIMIT 1", db.now()):
                estado.put("ultima_liberacao", db.now())
                em_segundo_plano("liberar", liberar_aguardando, cfg)  # a carência acabou: entra na fila sem esperar busca
            if _passou(estado.get("ultima_vigia"), horas=72):
                estado.put("ultima_vigia", db.now())
                em_segundo_plano("vigia", vigia.checar_regras, load())
        except Exception as ex:
            log.error("Agendador: %s\n%s", ex, traceback.format_exc())
        time.sleep(30)


def liberar_aguardando(cfg: dict):
    """Põe na fila os episódios cuja carência acabou (fora da busca, que faz o mesmo)."""
    with estado.trava("busca", espera=0) as ok:
        if ok:  # se uma busca está rodando, ela mesma libera
            discover.liberar_aguardando(cfg)


def _passou(iso: str | None, horas: float) -> bool:
    try:
        return not iso or (datetime.now() - datetime.fromisoformat(iso)).total_seconds() >= horas * 3600
    except ValueError:
        return True


def publicador():
    """Publica os aprovados quando o horário chega (ou na hora, em "Postar agora")."""
    while True:
        _acordar_publicador.wait(30)
        _acordar_publicador.clear()
        try:
            publish.publicar_pendentes(load())
        except Exception as ex:
            log.error("Publicador: %s\n%s", ex, traceback.format_exc())


def refazedor():
    """Refaz os cortes pedidos na tela quando não há rodada (com rodada, ela mesma refaz)."""
    while True:
        _acordar_refazer.wait(20)
        _acordar_refazer.clear()
        try:
            if db.one("SELECT id FROM cortes WHERE status = 'refazer' LIMIT 1"):
                pipeline.refazer_avulso()
        except Exception as ex:
            log.error("Refazer: %s\n%s", ex, traceback.format_exc())


# ================================================================ DLC Garimpo (aba Produtos)
@app.route("/produtos", methods=["GET", "POST"])
@app.route("/produtos/<path:resto>", methods=["GET", "POST"])
def produtos_dlc(resto=""):
    """Mostra a tela do Garimpo (módulo ../garimpo) dentro do AutoClips."""
    from markupsafe import Markup

    from . import dlc_garimpo
    if not dlc_garimpo.instalado():
        abort(404)
    if not dlc_garimpo.garantir_servidor():
        return pagina("garimpo.html", miolo=None, erro="Não consegui ligar o Garimpo. Veja ../garimpo/data/tela.log.")
    try:
        r = dlc_garimpo.repassar(resto, request.method, request.args, request.form, request.headers)
    except Exception as e:
        return pagina("garimpo.html", miolo=None, erro=f"O Garimpo não respondeu: {e}")
    if r.is_redirect:
        destino = r.headers.get("Location", "/")
        if destino.startswith("/") and not destino.startswith(dlc_garimpo.PREFIXO):
            destino = dlc_garimpo.PREFIXO + destino
        return redirect(destino)
    tipo = r.headers.get("Content-Type", "")
    if request.method == "GET" and tipo.startswith("text/html") and r.status_code == 200:
        return pagina("garimpo.html", miolo=Markup(r.text), erro=None)
    return make_response(r.content, r.status_code, {"Content-Type": tipo or "text/plain"})


def iniciar(porta: int = 8765, abrir: bool = True):
    pipeline.recuperar_interrompidos()
    n = publish.recuperar_interrompidos()
    if n:
        log.warning("%d envio(s) interrompido(s) marcados como falha; confira em Postar", n)
    for alvo in (agendador, publicador, refazedor, app_dark.produtor_dark):
        threading.Thread(target=alvo, daemon=True, name=alvo.__name__).start()
    url = f"http://localhost:{porta}"
    log.info("AutoClips rodando em %s", url)
    if abrir:
        threading.Timer(1.5, lambda: sistema.abrir(url)).start()
    app.run(host="127.0.0.1", port=porta, debug=False, threaded=True)


from . import app_dark  # noqa: E402  (rotas da aba Dark; precisa do `app` e dos ajudantes acima)
