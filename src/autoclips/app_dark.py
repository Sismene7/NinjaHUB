"""Aba Dark da tela: pedir vídeo, revisar roteiro cena a cena, acompanhar a produção e revisar o vídeo.

Rotas registradas no mesmo `app` de app.py (importado no fim dele). O trabalho pesado roda na thread
`produtor_dark` (fila em dark/fila.py); a tela só lê e grava a tabela `videos_dark`.
"""
from __future__ import annotations

import io
import json
import threading
import time
import traceback
from pathlib import Path

from flask import abort, render_template, request, send_file

from . import db
from .app import _eventos, app, htmx, pagina, parcial, recarregar, so_aviso
from .config import load, log
from .dark import cenas, fila, montar

_acordar = threading.Event()
COM_FOTO = ("abertura", "foto", "manchete")
HOSTS_IMAGEM = ("upload.wikimedia.org", "images.pexels.com")
TIPOS = list(cenas.MODELOS)
NOMES_TIPO = {"abertura": "Abertura (título grande)", "capitulo": "Cartela de capítulo", "numero": "Número grande",
              "frase": "Frase na tela", "lista": "Lista", "linha_tempo": "Linha do tempo", "grafico": "Gráfico de barras",
              "comparacao": "Comparação A × B", "citacao": "Citação", "foto": "Foto real",
              "manchete": "Manchete da época"}
STATUS = {"roteiro": ("IA escrevendo o roteiro", "info"), "revisar_roteiro": ("Roteiro para revisar", "warn"),
          "produzir": ("Na fila", "info"), "produzindo": ("Produzindo", "info"), "revisar": ("Vídeo para revisar", "warn"),
          "aprovado": ("Aprovado", "ok"), "publicado": ("Publicado", "ok"), "rejeitado": ("Rejeitado", ""),
          "erro": ("Erro", "bad")}


def acordar():
    _acordar.set()


def produtor_dark():
    """Thread da tela: escreve roteiros e produz vídeos pedidos na aba Dark, um por vez."""
    fila.recuperar_interrompidos()
    while True:
        _acordar.wait(15)
        _acordar.clear()
        try:
            while fila.trabalhar(load()):
                pass
        except Exception as ex:
            log.error("Produtor dark: %s\n%s", ex, traceback.format_exc())


@app.context_processor
def _ctx_dark():
    return {"dark_status": STATUS, "nomes_tipo": NOMES_TIPO}


def _video_ou_404(vid: int) -> dict:
    v = fila.video(vid)
    if not v:
        abort(404)
    return v


def _pos(cap: int, j: int, v: dict) -> tuple[int, int]:
    r = v["roteiro_d"]
    if not r or cap >= len(r["capitulos"]) or j >= len(r["capitulos"][cap]["cenas"]):
        abort(404)
    return cap, j


def _editavel(v: dict) -> bool:
    return v["status"] in fila.EDITAVEL


# ================================================================ páginas
@app.route("/dark")
def dark_inicio():
    cfg = load()
    todos = db.q("SELECT * FROM videos_dark ORDER BY id DESC LIMIT 60")
    return pagina("dark.html", cfg, canais=fila.canais(cfg), todos=todos, andamento=fila.andamento())


@app.route("/dark/roteiros")
def dark_roteiros():
    return pagina("dark_lista.html", titulo="Roteiros para revisar",
                  itens=fila.lista("revisar_roteiro", "roteiro", "erro"), vazio="Nenhum roteiro esperando revisão.")


@app.route("/dark/producao")
def dark_producao():
    return pagina("dark_producao.html", itens=fila.lista("produzir", "produzindo", "roteiro"),
                  andamento=fila.andamento())


@app.route("/dark/revisar")
def dark_revisar():
    cfg = load()
    itens = [fila.video(v["id"]) for v in fila.lista("revisar", "aprovado")]
    for v in itens:
        canal = fila.canais(cfg).get(v["canal"]) or {}
        marcas = (v["conferencia_d"] or {}).get("capitulos") or []
        v["descricao_pronta"] = montar.descricao(v["roteiro_d"], marcas, canal.get("hashtags"),
                                                 (v["conferencia_d"] or {}).get("musicas"))
    return pagina("dark_revisar.html", cfg, itens=itens)


@app.route("/dark/<int:vid>")
def dark_editor(vid):
    v = _video_ou_404(vid)
    if not v["roteiro_d"]:
        return pagina("dark_lista.html", titulo=v["tema"], itens=[v], vazio="")
    sus = {tuple(s["pos"]): s["palavras"] for s in (v["conferencia_d"] or {}).get("suspeitas", [])}
    return pagina("dark_roteiro.html", v=v, r=v["roteiro_d"], tipos=TIPOS, suspeitas=sus,
                  pendentes=fila.fatos_pendentes(v["roteiro_d"]), editavel=_editavel(v))


# ================================================================ ações
@app.route("/dark/novo", methods=["POST"])
def dark_novo():
    cfg = load()
    canal = request.form.get("canal") or next(iter(fila.canais(cfg)), "")
    tema = (request.form.get("tema") or "").strip()
    if not tema or canal not in fila.canais(cfg):
        return so_aviso("Escreva o tema do vídeo.", "warn")
    fontes = request.form.get("fontes") or ""
    arq = request.files.get("arquivo_fontes")
    if arq and arq.filename:
        fontes = (fontes + "\n\n" + arq.read().decode("utf-8", errors="replace")).strip()
    try:
        minutos = max(1.0, min(15.0, float(request.form.get("minutos") or 5)))
    except ValueError:
        minutos = 5.0
    vid = fila.criar(canal, tema, minutos, fontes)
    estilo = (request.form.get("estilo") or "padrao").strip()
    animar_i2v = (request.form.get("i2v") or "").strip()
    if (estilo and estilo != "padrao") or animar_i2v:
        v = fila.video(vid)
        if v:
            p_v = fila.pasta(v)
            if estilo and estilo != "padrao":
                (p_v / "estilo.txt").write_text(estilo, encoding="utf-8")
            if animar_i2v:
                (p_v / "i2v.txt").write_text(animar_i2v, encoding="utf-8")
    acordar()
    return recarregar(f"Pedido #{vid} criado: a IA está escrevendo o roteiro (1–3 min).", destino="/dark")


@app.route("/dark/<int:vid>/geral", methods=["POST"])
def dark_geral(vid):
    v = _video_ou_404(vid)
    if not _editavel(v):
        return so_aviso("Este vídeo não pode ser editado agora.", "warn")
    r = v["roteiro_d"]
    f = request.form
    for chave in ("titulo_video", "miniatura_texto", "miniatura_destaque", "descricao", "contrato"):
        if chave in f:
            r[chave] = f[chave].strip()
    if "titulos_alt" in f:
        r["titulos_alt"] = [t.strip() for t in f.getlist("titulos_alt") if t.strip()]
    for i, cap in enumerate(r["capitulos"]):
        if f"cap{i}" in f:
            cap["titulo"] = f[f"cap{i}"].strip() or cap["titulo"]
    fila.salvar_roteiro(vid, r)
    return so_aviso("Salvo")


def _cena_do_form(f) -> dict:
    pontos = []
    for linha in (f.get("pontos") or "").splitlines():
        if linha.strip():
            rot, _, val = linha.partition("|")
            pontos.append({"rotulo": rot.strip(), "valor": val.strip()})
    return fila.limpar_cena({
        "fala": f.get("fala", ""), "tipo": f.get("tipo", "frase"), "titulo": f.get("titulo", ""),
        "destaque": f.get("destaque", ""), "valor": f.get("valor", ""), "legenda": f.get("legenda", ""),
        "tom": f.get("tom", ""), "itens": (f.get("itens") or "").splitlines(), "pontos": pontos,
        "busca_imagem": f.get("busca_imagem", ""), "checar": f.get("checar", ""),
        "conferido": f.get("conferido") == "1"})


def _render_cena(v, cap, j, **extra):
    return render_template("_dark_cena.html", v=v, r=v["roteiro_d"], ci=cap, j=j,
                           c=v["roteiro_d"]["capitulos"][cap]["cenas"][j], tipos=TIPOS,
                           editavel=_editavel(v), suspeitas={}, agora=time.time(), **extra)


@app.route("/dark/<int:vid>/cena/<int:cap>/<int:j>", methods=["POST"])
def dark_cena_salvar(vid, cap, j):
    v = _video_ou_404(vid)
    cap, j = _pos(cap, j, v)
    if not _editavel(v):
        return so_aviso("Este vídeo não pode ser editado agora.", "warn")
    antiga = v["roteiro_d"]["capitulos"][cap]["cenas"][j]
    nova = _cena_do_form(request.form)
    if antiga.get("imagem") and nova["busca_imagem"] == antiga.get("busca_imagem", ""):
        nova["imagem"] = antiga["imagem"]          # mexer no texto não troca a foto
    v["roteiro_d"]["capitulos"][cap]["cenas"][j] = nova
    if nova["tipo"] in COM_FOTO and nova["busca_imagem"] and not nova.get("imagem"):
        from .dark import imagens
        imagens.resolver(v["roteiro_d"], fila.pasta(v))  # busca nova: escolhe a melhor foto já
    fila.salvar_roteiro(vid, v["roteiro_d"])
    pend = fila.fatos_pendentes(v["roteiro_d"])
    return parcial(_render_cena(v, cap, j), eventos={"dark-pendentes": pend}, destino=f"/dark/{vid}")


@app.route("/dark/<int:vid>/cena/<int:cap>/<int:j>/<acao>", methods=["POST"])
def dark_cena_acao(vid, cap, j, acao):
    v = _video_ou_404(vid)
    cap, j = _pos(cap, j, v)
    if not _editavel(v):
        return so_aviso("Este vídeo não pode ser editado agora.", "warn")
    cenas_cap = v["roteiro_d"]["capitulos"][cap]["cenas"]
    if acao == "apagar":
        if len(cenas_cap) == 1:
            return so_aviso("O capítulo precisa ter pelo menos uma cena.", "warn")
        cenas_cap.pop(j)
    elif acao == "subir" and j > 0:
        cenas_cap[j - 1], cenas_cap[j] = cenas_cap[j], cenas_cap[j - 1]
    elif acao == "descer" and j + 1 < len(cenas_cap):
        cenas_cap[j + 1], cenas_cap[j] = cenas_cap[j], cenas_cap[j + 1]
    elif acao == "nova":
        cenas_cap.insert(j + 1, fila.nova_cena())
    elif acao == "reescrever":
        try:
            cenas_cap[j] = fila.reescrever(v, (cap, j), request.form.get("pedido", ""), load())
        except Exception as ex:
            return so_aviso(f"A IA não conseguiu reescrever: {ex}", "bad")
        fila.salvar_roteiro(vid, v["roteiro_d"])
        return parcial(_render_cena(v, cap, j), "Cena reescrita pela IA", destino=f"/dark/{vid}")
    else:
        abort(400)
    fila.salvar_roteiro(vid, v["roteiro_d"])
    return recarregar(destino=f"/dark/{vid}")


@app.route("/dark/<int:vid>/cena/<int:cap>/<int:j>/ouvir", methods=["POST"])
def dark_cena_ouvir(vid, cap, j):
    v = _video_ou_404(vid)
    cap, j = _pos(cap, j, v)
    if not v["roteiro_d"]["capitulos"][cap]["cenas"][j].get("fala", "").strip():
        return so_aviso("A cena não tem fala.", "warn")
    try:
        arq = fila.ouvir(v, (cap, j), load())
    except Exception as ex:
        return so_aviso(f"Não consegui gerar a voz: {ex}", "bad")
    return parcial(f'<audio controls autoplay src="/dark/{vid}/arquivo/voz/{arq.name}"></audio>')


@app.route("/dark/<int:vid>/cena/<int:cap>/<int:j>/opcoes")
def dark_cena_opcoes(vid, cap, j):
    """Outras fotos para a cena (busca da cena ou a digitada)."""
    from .dark import imagens
    v = _video_ou_404(vid)
    cap, j = _pos(cap, j, v)
    c = v["roteiro_d"]["capitulos"][cap]["cenas"][j]
    busca = (request.args.get("busca") or c.get("busca_imagem") or "").strip()
    return render_template("_dark_opcoes.html", v=v, ci=cap, j=j, busca=busca,
                           opcoes=imagens.candidatos(busca, 12) if busca else [])


@app.route("/dark/<int:vid>/cena/<int:cap>/<int:j>/escolher", methods=["POST"])
def dark_cena_escolher(vid, cap, j):
    from urllib.parse import urlparse

    from .dark import imagens
    v = _video_ou_404(vid)
    cap, j = _pos(cap, j, v)
    if not _editavel(v):
        return so_aviso("Este vídeo não pode ser editado agora.", "warn")
    c = v["roteiro_d"]["capitulos"][cap]["cenas"][j]
    f = request.form
    if "arquivo" in request.files and request.files["arquivo"].filename:
        arq = request.files["arquivo"]
        try:
            c["imagem"] = imagens.enviada(arq.read(), fila.pasta(v), arq.filename)
        except Exception as ex:
            return so_aviso(f"Não consegui abrir a imagem: {ex}", "bad")
    else:
        if urlparse(f.get("url", "")).hostname not in HOSTS_IMAGEM:
            abort(400)
        cand = {k: f.get(k, "") for k in ("origem", "id", "url", "titulo", "autor", "licenca", "pagina")}
        try:
            c["imagem"] = imagens.baixar(cand, fila.pasta(v))
        except Exception as ex:
            return so_aviso(f"Não consegui baixar a imagem: {ex}", "bad")
        if f.get("busca"):
            c["busca_imagem"] = f["busca"]
    if c["tipo"] not in COM_FOTO:
        c["tipo"] = "foto"
    fila.salvar_roteiro(vid, v["roteiro_d"])
    return parcial(_render_cena(v, cap, j), "Imagem trocada", destino=f"/dark/{vid}#c{cap}-{j}")


@app.route("/dark/<int:vid>/previa/<int:cap>/<int:j>.jpg")
def dark_previa(vid, cap, j):
    v = _video_ou_404(vid)
    cap, j = _pos(cap, j, v)
    r = v["roteiro_d"]
    seq = montar.plano(r)
    c = next((x for x in seq if x.get("_pos") == (cap, j)), None) or r["capitulos"][cap]["cenas"][j]
    img = montar.previa(c, montar.estilo(fila.bloco_canal(v, load())), len(r["capitulos"]))
    buf = io.BytesIO()
    img.resize((640, 360)).save(buf, "JPEG", quality=82)
    buf.seek(0)
    r = send_file(buf, mimetype="image/jpeg")
    r.headers["Cache-Control"] = "no-store"
    return r


@app.route("/dark/<int:vid>/produzir", methods=["POST"])
def dark_produzir(vid):
    _video_ou_404(vid)
    motivo = fila.produzir(vid, mesmo_sem_conferir=request.form.get("mesmo_assim") == "1")
    if motivo:
        return so_aviso(motivo, "warn")
    acordar()
    return recarregar("Na fila de produção. Só as cenas que mudaram são refeitas.", destino="/dark/producao")


@app.route("/dark/<int:vid>/parar", methods=["POST"])
def dark_parar(vid):
    fila.pedir_parada(vid)
    if db.update_se("videos_dark", vid, ("produzir",), status="revisar_roteiro"):
        return recarregar("Tirado da fila.")
    return so_aviso("Vai parar na próxima cena.", "info")


@app.route("/dark/<int:vid>/tentar", methods=["POST"])
def dark_tentar(vid):
    v = _video_ou_404(vid)
    novo = "produzir" if v["roteiro_d"] else "roteiro"
    db.update_se("videos_dark", vid, ("erro",), status=novo, erro=None)
    acordar()
    return recarregar("Tentando de novo.")


@app.route("/dark/<int:vid>/<decisao>", methods=["POST"])
def dark_decidir(vid, decisao):
    v = _video_ou_404(vid)
    if decisao == "aprovar":
        ok, msg = fila.decidir(vid, "aprovado"), "Aprovado. Os textos para postar estão no cartão."
    elif decisao == "rejeitar":
        ok, msg = (db.update_se("videos_dark", vid, ("revisar", "revisar_roteiro", "erro"), status="rejeitado",
                                decidido_em=db.now()), "Rejeitado.")
    elif decisao == "postei":
        ok, msg = (db.update_se("videos_dark", vid, ("aprovado",), status="publicado", publicado_em=db.now()),
                   "Marcado como publicado.")
    elif decisao == "reabrir":
        ok, msg = (db.update_se("videos_dark", vid, ("aprovado", "rejeitado"), status="revisar"),
                   "Voltou para a revisão.")
    else:
        abort(400)
    if not ok:
        return so_aviso(f"Não deu: o vídeo está “{STATUS.get(v['status'], (v['status'],))[0]}”.", "warn")
    return recarregar(msg)


@app.route("/dark/<int:vid>/arquivo/<path:nome>")
def dark_arquivo(vid, nome):
    v = _video_ou_404(vid)
    base = fila.pasta(v).resolve()
    arq = (base / nome).resolve()
    if base not in arq.parents or not arq.is_file():
        abort(404)
    return send_file(arq, conditional=True)


@app.route("/dark/estado")
def dark_estado():
    """Andamento da produção para a barra (a tela pergunta a cada 2 s)."""
    a = fila.andamento()
    if a:
        a["decorrido"] = round(time.time() - a.get("inicio", time.time()))
    if htmx():
        modelo = "_dark_aviso_andamento.html" if request.args.get("aviso") else "_dark_andamento.html"
        return render_template(modelo, andamento=a)
    return json.dumps(a or {})
