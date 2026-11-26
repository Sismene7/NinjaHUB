"""Tela do Garimpo: ranking por nicho, escolher/ignorar e rodar a rotina com progresso."""
from __future__ import annotations

import contextlib
import io
import json
import threading
from datetime import datetime

from flask import Flask, abort, jsonify, redirect, render_template, request, send_file
from jinja2 import DictLoader

from . import db
from .modelos import PASTA_NICHOS, Nicho

app = Flask(__name__)


@app.context_processor
def _contexto():
    """Embutido no AutoClips (DLC): só o miolo da página, com prefixo nos endereços."""
    return {"embed": request.headers.get("X-Garimpo-Embed") == "1",
            "P": request.headers.get("X-Garimpo-Prefixo", "").rstrip("/")}


@app.template_filter("mil")
def _mil(n) -> str:
    """54519 -> '54 mil'; 1234 -> '1,2 mil'; 950 -> '950'."""
    if n is None:
        return "–"
    n = float(n)
    if n >= 10_000:
        return f"{n / 1000:.0f} mil"
    if n >= 1000:
        return f"{n / 1000:.1f} mil".replace(".", ",").replace(",0 mil", " mil")
    return f"{n:.0f}"


@app.template_filter("reais")
def _reais(v) -> str:
    return "–" if v is None else f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _url(caminho: str) -> str:
    return request.headers.get("X-Garimpo-Prefixo", "").rstrip("/") + caminho


# ---------- rotina em segundo plano ----------
class _Saida(io.TextIOBase):
    def __init__(self):
        self.linhas: list[str] = []

    def write(self, s):
        for ln in s.splitlines():
            if ln.strip():
                self.linhas.append(ln)
        return len(s)


class Rotina:
    def __init__(self):
        self.rodando = False
        self.saida = _Saida()
        self.inicio = self.fim = None
        self.resumo = None

    def iniciar(self, nichos=None):
        if self.rodando:
            return False
        self.rodando, self.saida, self.resumo = True, _Saida(), None
        self.inicio, self.fim = datetime.now(), None
        threading.Thread(target=self._rodar, args=(nichos,), daemon=True).start()
        return True

    def _rodar(self, nichos):
        from . import rodar
        try:
            with contextlib.redirect_stdout(self.saida), contextlib.redirect_stderr(self.saida):
                self.resumo = rodar(nichos)
        except Exception as e:
            self.saida.write(f"erro: {e!r}")
        finally:
            self.rodando, self.fim = False, datetime.now()

    def estado(self):
        return {"rodando": self.rodando, "linhas": self.saida.linhas[-12:],
                "inicio": self.inicio.strftime("%H:%M") if self.inicio else None,
                "fim": self.fim.strftime("%H:%M") if self.fim else None,
                "resumo": self.resumo}


ROTINA = Rotina()


# ---------- consultas ----------
def nichos() -> list[str]:
    return sorted(p.stem for p in PASTA_NICHOS.glob("*.yaml"))


NOMES_PARTES = {"vendas": "Vendas", "tracao": "Subindo (7 dias)", "satisfacao": "Satisfação",
                "comissao": "Comissão", "video": "Vídeos (bônus)", "saturacao": "Saturação (−)"}


def partes_nota(detalhe: dict, pesos: dict) -> list[dict]:
    """Cada parte da nota com o peso, para o detalhe ao clicar na nota."""
    comp = detalhe.get("componentes") or {}
    out = []
    for k, nome in NOMES_PARTES.items():
        v, peso = comp.get(k), pesos.get(k, 0)
        if v is None or not peso:
            continue
        out.append({"nome": nome, "valor": round(v * 100), "peso": peso, "negativo": peso < 0})
    return out


def destaques(d: dict, hoje: str, nicho_tem_historico: bool) -> list[tuple[str, str]]:
    """Selos automáticos (texto, tipo) para a lista não parecer toda igual antes dos 7 dias."""
    out = []
    rank, compras = d.get("posicao_rank"), d.get("compras_mes") or 0
    # top 3 com muitas avaliações, ou selo de 5 mil+ compras no mês
    if compras >= 5000 or (rank and rank <= 3 and (d.get("n_avaliacoes") or 0) >= 1000):
        out.append(("🔥 muito vendido", "quente"))
    h = d.get("historico") or []
    if len(h) >= 2:
        delta = h[0] - h[-1]
        if delta >= 3:
            out.append((f"📈 subiu {delta}", "bom"))
        elif delta <= -3:
            out.append((f"📉 caiu {-delta}", "ruim"))
    if nicho_tem_historico and d.get("primeira_vez") == hoje:
        out.append(("🆕 novo hoje", "info"))
    if (d.get("n_semana") or 0) >= 5:
        out.append(("⚠ muitos vídeos", "ruim"))
    return out


def produtos(con, nicho: str, classes: list[str], preco_max: float | None, so_subindo: bool, busca: str,
             limite: int = 60) -> list[dict]:
    from datetime import date

    from .carrossel import nome_vitrine
    n = Nicho.carregar(nicho)
    hoje = date.today().isoformat()
    tem_hist = con.execute("SELECT 1 FROM snapshots s JOIN ofertas o ON o.id=s.oferta_id WHERE o.nicho=? AND s.data<? LIMIT 1",
                           (n.nome, hoje)).fetchone() is not None
    marcas = ",".join("?" * len(classes))
    linhas = con.execute(
        f"""SELECT o.id, o.titulo, o.url, o.imagem, o.fonte, o.status, o.categoria, o.primeira_vez, n.nota, n.detalhe,
                   s.preco, s.posicao_rank, s.nota AS estrelas, s.n_avaliacoes, s.comissao, n.data,
                   (SELECT compras_mes FROM detalhes WHERE oferta_id=o.id ORDER BY data DESC LIMIT 1) compras_mes,
                   (SELECT n_mes FROM videos WHERE oferta_id=o.id ORDER BY data DESC LIMIT 1) videos_mes,
                   (SELECT n_semana FROM videos WHERE oferta_id=o.id ORDER BY data DESC LIMIT 1) n_semana
            FROM ofertas o
            JOIN notas n ON n.oferta_id = o.id AND n.data = (SELECT MAX(data) FROM notas WHERE oferta_id = o.id)
            JOIN snapshots s ON s.oferta_id = o.id AND s.data = n.data
            WHERE o.nicho = ? AND o.status IN ({marcas})
            ORDER BY n.nota DESC""", (n.nome, *classes)).fetchall()
    out = []
    for r in linhas:
        d = dict(r)
        d["detalhe"] = json.loads(d["detalhe"] or "{}")
        if preco_max and (d["preco"] or 0) > preco_max:
            continue
        if busca and busca.lower() not in (d["titulo"] or "").lower():
            continue
        hist = [h[0] for h in con.execute(
            "SELECT posicao_rank FROM snapshots WHERE oferta_id=? AND posicao_rank IS NOT NULL ORDER BY data DESC LIMIT 14",
            (d["id"],))][::-1]
        d["historico"] = hist
        d["subindo"] = len(hist) >= 2 and hist[-1] < hist[0]
        if so_subindo and not d["subindo"]:
            continue
        d["nome"] = nome_vitrine(d["titulo"] or "", 8)
        com = d["comissao"]
        if com is None:
            com = n.comissao_padrao.get(f"{d['fonte']}:{d['categoria']}", n.comissao_padrao.get(d["fonte"]))
        d["comissao_rs"] = com * d["preco"] if com and d["preco"] else None
        d["partes"] = partes_nota(d["detalhe"], n.pesos)
        d["selos"] = destaques(d, hoje, tem_hist)
        out.append(d)
        if len(out) >= limite:
            break
    return out


def contagem(con, nicho: str) -> dict:
    return {r[0]: r[1] for r in con.execute(
        "SELECT status, COUNT(*) FROM ofertas WHERE nicho=? GROUP BY status", (nicho,))}


def grafico(hist: list[int], w: int = 90, h: int = 26) -> str:
    """Mini gráfico da posição no ranking (para cima = melhor)."""
    if len(hist) < 2:
        return ""
    lo, hi = min(hist), max(hist)
    esp = max(hi - lo, 1)
    pts = " ".join(f"{i * w / (len(hist) - 1):.1f},{(p - lo) / esp * (h - 4) + 2:.1f}" for i, p in enumerate(hist))
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" aria-label="posição nos últimos dias">'
            f'<polyline points="{pts}" fill="none" stroke="currentColor" stroke-width="2"/></svg>')


# ---------- rotas ----------
@app.get("/")
def inicio():
    ns = nichos()
    return redirect(_url(f"/nicho/{ns[0]}")) if ns else "Nenhum nicho em nichos/"


@app.get("/saude")
def saude():
    return jsonify(ok=True, app="garimpo")


@app.get("/nicho/<nicho>")
def ranking(nicho):
    con = db.conectar()
    aba = request.args.get("aba", "ranking")
    classes = {"ranking": request.args.getlist("classe") or ["A", "B", "observacao"],
               "escolhidos": ["escolhido"], "ignorados": ["ignorado"]}[aba]
    preco_max = request.args.get("preco_max", type=float)
    so_subindo = request.args.get("subindo") == "1"
    busca = request.args.get("q", "").strip()
    vista = "grade" if request.args.get("vista") == "grade" else "lista"
    itens = produtos(con, Nicho.carregar(nicho).nome, classes, preco_max, so_subindo, busca)
    return render_template(
        "ranking.html", nicho=nicho, nichos=nichos(), itens=itens, aba=aba, classes=classes,
        preco_max=preco_max or "", subindo=so_subindo, q=busca, cont=contagem(con, nicho),
        grafico=grafico, estado=ROTINA.estado(), vista=vista)


@app.get("/produto/<int:oid>")
def ver_ficha(oid):
    from . import ficha
    f = ficha(db.conectar(), oid)
    if not f:
        return "Produto não encontrado", 404
    from .config import link_afiliado
    from . import config
    from .carrossel import nome_vitrine
    locais = len(fotos_locais(oid, f["nicho"]))
    cars = carrosseis(oid, f["nicho"])
    cfg = config.carregar()
    palavra = Nicho.carregar(f["nicho"]).cta_palavra
    link = link_afiliado(f["fonte"], f["url"])
    ctas = {k: v.format(palavra=palavra) for k, v in cfg["cta"].items()}
    from . import teste
    posts = teste.posts_do_produto(db.conectar(), oid)
    passos = [
        {"n": 1, "nome": "Ficha", "dica": "página + IA", "feito": bool(f.get("analises"))},
        {"n": 2, "nome": "Material", "dica": "fotos e vídeo", "feito": locais > 0},
        {"n": 3, "nome": "Carrossel", "dica": "3 ganchos", "feito": bool(cars)},
        {"n": 4, "nome": "Postar", "dica": f"{len(posts)} post(s)" if posts else "baixar e copiar", "feito": bool(posts)},
    ]
    atual = next((p["n"] for p in passos if not p["feito"]), 4)
    g = request.args.get("g", type=int)
    g = g if g in cars else (min(cars) if cars else 0)
    pasta = pasta_produto(oid, f["nicho"])
    videos = []
    for k in range(3):
        arq = pasta / f"video-gancho{k + 1}.mp4" if pasta else None
        if arq and arq.exists():
            info = arq.with_suffix(".json")
            meta = json.loads(info.read_text(encoding="utf-8")) if info.exists() else {}
            videos.append({"g": k, "duracao": meta.get("duracao"), "formato": meta.get("formato")})
    job = JOBS_VIDEO.get(oid) or {"rodando": False, "msg": "", "erro": None}
    return render_template("ficha.html", f=f, nichos=nichos(), link=link, locais=locais, cars=cars, g=g,
                           videos=videos, job=job,
                           passos=passos, atual=atual, ctas=ctas, nome=nome_vitrine(f["titulo"], 8),
                           comentario=f"Link do produto: {link}", posts=posts, PLATAFORMAS=teste.PLATAFORMAS,
                           FORMATOS=teste.FORMATOS)


def pasta_produto(oid: int, nicho: str):
    """Pasta exportada do produto (data/exportar/<nicho>/<id>-*), ou None."""
    from . import config
    from .modelos import RAIZ
    base = RAIZ / config.carregar()["exportar"]["pasta"] / Nicho.carregar(nicho).nome
    achadas = sorted(p for p in base.glob(f"{oid}-*") if p.is_dir())
    return achadas[0] if achadas else None


def fotos_locais(oid: int, nicho: str) -> list:
    """Fotos já baixadas na exportação (…/fotos/NN.jpg)."""
    pasta = pasta_produto(oid, nicho)
    return sorted((pasta / "fotos").glob("*.jpg")) if pasta and (pasta / "fotos").exists() else []


def carrosseis(oid: int, nicho: str) -> dict:
    """{gancho (0..2): {"slides": n, "legenda": texto}} dos carrosséis já gerados."""
    pasta = pasta_produto(oid, nicho)
    out = {}
    for g in range(3):
        c = pasta / f"carrossel-gancho{g + 1}" if pasta else None
        if c and c.exists():
            leg = c / "legenda.txt"
            out[g] = {"slides": len(list(c.glob("0*.jpg"))), "legenda": leg.read_text(encoding="utf-8") if leg.exists() else ""}
    return out


def _oferta_nicho(oid: int) -> str | None:
    o = db.conectar().execute("SELECT nicho FROM ofertas WHERE id=?", (oid,)).fetchone()
    return o["nicho"] if o else None


@app.get("/slide/<int:oid>/<int:g>/<int:n>")
def slide(oid, g, n):
    nicho = _oferta_nicho(oid)
    pasta = pasta_produto(oid, nicho) if nicho else None
    arq = pasta / f"carrossel-gancho{g + 1}" / f"{n:02d}.jpg" if pasta else None
    if not arq or not arq.exists():
        abort(404)
    return send_file(arq, mimetype="image/jpeg", max_age=0)


@app.get("/slides/<int:oid>/<int:g>.zip")
def slides_zip(oid, g):
    import zipfile
    nicho = _oferta_nicho(oid)
    pasta = pasta_produto(oid, nicho) if nicho else None
    c = pasta / f"carrossel-gancho{g + 1}" if pasta else None
    if not c or not c.exists():
        abort(404)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for arq in sorted(c.iterdir()):
            if arq.suffix in (".jpg", ".txt"):
                z.write(arq, arq.name)
    buf.seek(0)
    return send_file(buf, mimetype="application/zip", as_attachment=True,
                     download_name=f"{pasta.name}-gancho{g + 1}.zip")


@app.get("/foto/<int:oid>/<int:n>")
def foto(oid, n):
    o = db.conectar().execute("SELECT nicho FROM ofertas WHERE id=?", (oid,)).fetchone()
    fotos = fotos_locais(oid, o["nicho"]) if o else []
    if not 0 <= n < len(fotos):
        abort(404)
    r = send_file(fotos[n], mimetype="image/jpeg", max_age=86400)
    return r


@app.post("/produto/<int:oid>/postei")
def postei(oid):
    from . import teste
    con = db.conectar()
    try:
        teste.registrar(con, oid, request.form.get("plataforma", ""), request.form.get("formato", "carrossel"),
                        request.form.get("gancho", type=int), request.form.get("url", ""), request.form.get("data") or None)
    except ValueError as e:
        return jsonify(ok=False, erro=str(e)), 400
    return jsonify(ok=True)


@app.post("/post/<int:pid>/numeros")
def post_numeros(pid):
    from . import teste
    teste.atualizar_numeros(db.conectar(), pid, request.form)
    return jsonify(ok=True)


@app.post("/post/<int:pid>/apagar")
def post_apagar(pid):
    from . import teste
    teste.apagar(db.conectar(), pid)
    return jsonify(ok=True)


@app.get("/teste")
def painel_teste():
    from . import teste
    nicho = request.args.get("nicho") or None
    return render_template("teste.html", r=teste.resumo(db.conectar(), nicho), nicho=nicho, nichos=nichos(),
                           PLATAFORMAS=teste.PLATAFORMAS)


# ---------- vídeos em segundo plano ----------
JOBS_VIDEO: dict[int, dict] = {}


def _rodar_videos(oid: int, ganchos: list[int]):
    from . import video_produto
    job = JOBS_VIDEO[oid]
    try:
        for n, g in enumerate(ganchos, 1):
            job["msg"] = f"Gerando vídeo {n} de {len(ganchos)} (gancho {g + 1})…"
            video_produto(oid, g, refazer_fala=job.get("refazer", False))
    except Exception as e:
        job["erro"] = str(e)
    finally:
        job["rodando"] = False
        job["msg"] = job["erro"] or "Vídeos prontos."


@app.post("/produto/<int:oid>/video")
def video_gerar(oid):
    job = JOBS_VIDEO.get(oid)
    if job and job["rodando"]:
        return jsonify(ok=True, ja=True)
    g = request.args.get("g", type=int)
    JOBS_VIDEO[oid] = {"rodando": True, "msg": "Começando…", "erro": None,
                       "refazer": request.args.get("refazer") == "1"}
    threading.Thread(target=_rodar_videos, args=(oid, [g] if g is not None else [0, 1, 2]), daemon=True).start()
    return jsonify(ok=True)


@app.get("/produto/<int:oid>/video/estado")
def video_estado(oid):
    return jsonify(JOBS_VIDEO.get(oid) or {"rodando": False, "msg": "", "erro": None})


@app.get("/video/<int:oid>/<int:g>.mp4")
def video_arquivo(oid, g):
    nicho = _oferta_nicho(oid)
    pasta = pasta_produto(oid, nicho) if nicho else None
    arq = pasta / f"video-gancho{g + 1}.mp4" if pasta else None
    if not arq or not arq.exists():
        abort(404)
    return send_file(arq, mimetype="video/mp4", conditional=True, max_age=0)


@app.post("/produto/<int:oid>/aprofundar")
def aprofundar_rota(oid):
    from . import aprofundar
    try:
        aprofundar(oid, com_ia=request.args.get("ia", "1") == "1")
        return jsonify(ok=True)
    except Exception as e:
        return jsonify(ok=False, erro=str(e)), 500


@app.post("/produto/<int:oid>/exportar")
def exportar_rota(oid):
    from . import exportar_produto
    try:
        return jsonify(ok=True, pasta=str(exportar_produto(oid)))
    except Exception as e:
        return jsonify(ok=False, erro=str(e)), 500


@app.post("/produto/<int:oid>/carrossel")
def carrossel_rota(oid):
    from . import carrossel_produto
    try:
        pastas = [str(carrossel_produto(oid, g)) for g in (0, 1, 2)]
        return jsonify(ok=True, pastas=pastas)
    except Exception as e:
        return jsonify(ok=False, erro=str(e)), 500


@app.post("/produto/<int:oid>/<acao>")
def marcar(oid, acao):
    novo = {"escolher": "escolhido", "ignorar": "ignorado", "voltar": "observacao"}[acao]
    con = db.conectar()
    con.execute("UPDATE ofertas SET status=? WHERE id=?", (novo, oid))
    if acao == "voltar":   # recupera a classe da última nota
        ult = con.execute("SELECT classe FROM notas WHERE oferta_id=? ORDER BY data DESC LIMIT 1", (oid,)).fetchone()
        if ult:
            con.execute("UPDATE ofertas SET status=? WHERE id=?", (ult[0], oid))
    con.commit()
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(ok=True, status=novo)
    return redirect(request.referrer or _url("/"))


@app.post("/rodar")
def rodar_agora():
    ROTINA.iniciar(request.form.getlist("nicho") or None)
    return jsonify(ROTINA.estado())


@app.get("/rodar/estado")
def rodar_estado():
    return jsonify(ROTINA.estado())


def servir(porta: int = 8766):
    from werkzeug.serving import WSGIRequestHandler
    WSGIRequestHandler.log_request = lambda *a, **k: None   # sem log de cada acesso
    print(f"Garimpo em http://localhost:{porta}")
    app.run(host="127.0.0.1", port=porta, debug=False, threaded=True)




BASE = r'''{% if not embed %}<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark"><title>{% block titulo %}Garimpo{% endblock %}</title>
<style>
:root{--g-bg:#f6f5f2;--g-card:#fff;--g-card2:#f1efe9;--g-tx:#1c1d21;--g-mut:#6b6f7a;--g-borda:#e4e2dc;--g-acc:#e8562a;--g-on-acc:#fff;--g-ok:#1f8a4c;--g-b:#2f6fd6;--g-raio:12px}
@media (prefers-color-scheme:dark){:root{--g-bg:#141518;--g-card:#1d1f24;--g-card2:#23262c;--g-tx:#ecedf0;--g-mut:#9aa0ab;--g-borda:#2c2f36}}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--g-bg);color:var(--g-tx)}
.gp-top{display:flex;align-items:center;gap:12px;padding:12px 20px;border-bottom:1px solid var(--g-borda);background:var(--g-card)}
.gp-top h1{font-size:18px;margin:0}.gp-top h1 b{color:var(--g-acc)}
.gp{max-width:1100px;margin:0 auto;padding:16px 20px 60px}
</style></head><body><div class="gp-top"><h1>⛏ <b>Garimpo</b></h1></div>
{% else %}
<style>
/* DLC dentro do AutoClips: usa as cores e o tema dele */
.gp{--g-bg:var(--bg);--g-card:var(--card);--g-card2:var(--card2);--g-tx:var(--fg);--g-mut:var(--mut);--g-borda:var(--line);
    --g-acc:var(--brand);--g-on-acc:var(--on-brand);--g-ok:var(--ok);--g-b:var(--info);--g-raio:var(--raio-m)}
</style>
{% endif %}
<style>
.gp{color:var(--g-tx)}
.gp select,.gp input:not([type=checkbox]),.gp button{font:inherit;color:inherit;background:var(--g-card);border:1px solid var(--g-borda);border-radius:9px;padding:7px 11px}
.gp input[type=checkbox]{width:16px;height:16px;margin:0;accent-color:var(--g-acc)}
.gp .g-chips{display:inline-flex;gap:6px;flex-wrap:wrap}
.gp label.g-chipf{display:inline-flex;margin:0;padding:0;cursor:pointer;color:var(--g-tx)}
.gp label.g-chipf input{position:absolute;opacity:0;width:1px;height:1px;pointer-events:none}
.gp label.g-chipf span{display:inline-block;padding:6px 13px;border-radius:99px;border:1px solid var(--g-borda);background:var(--g-card);font-size:14px;line-height:1.2;user-select:none}
.gp label.g-chipf:hover span{border-color:var(--g-mut)}
.gp label.g-chipf input:checked + span{background:var(--g-acc);border-color:var(--g-acc);color:var(--g-on-acc);font-weight:650}
.gp label.g-chipf input:focus-visible + span{outline:2px solid var(--g-b);outline-offset:2px}
.gp button{cursor:pointer}.gp button:disabled{opacity:.6;cursor:wait}
.gp button.pri{background:var(--g-acc);border-color:var(--g-acc);color:var(--g-on-acc);font-weight:650}
.gp a{color:inherit}
.gp .g-barra{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:14px}
.gp .g-abas{display:flex;gap:4px;background:var(--g-card2);border:1px solid var(--g-borda);border-radius:11px;padding:3px}
.gp .g-abas a{color:var(--g-mut);text-decoration:none;padding:6px 12px;border-radius:8px;font-size:14px}
.gp .g-abas a.on{background:var(--g-card);color:var(--g-tx);font-weight:650}
.gp form.filtros{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:12px;color:var(--g-mut);font-size:14px}
.gp form.filtros label{display:flex;gap:6px;align-items:center}
.gp .g-cont{color:var(--g-mut);font-size:13px;margin-bottom:12px}
.gp .g-item2{display:grid;grid-template-columns:96px minmax(0,1fr) auto;gap:14px;background:var(--g-card);border:1px solid var(--g-borda);border-radius:var(--g-raio);padding:12px 14px;margin-bottom:10px;align-items:start}
.gp .g-item2 .g-foto{width:96px;height:96px;object-fit:contain;background:#fff;border-radius:10px;display:block}
.gp .g-nome{font-weight:650;font-size:15.5px;text-decoration:none;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.gp .g-nome:hover{text-decoration:underline}
.gp .g-linha{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:7px}
.gp .g-preco{font-weight:750;font-size:16px;margin-right:4px;font-variant-numeric:tabular-nums}
.gp .g-sin{display:inline-flex;align-items:center;gap:4px;font-size:12.5px;padding:3px 9px;border-radius:99px;background:var(--g-card2);border:1px solid var(--g-borda);color:var(--g-tx);white-space:nowrap}
.gp .g-sin i{font-style:normal;color:var(--g-mut)}
.gp .g-selo{font-size:12.5px;font-weight:650;padding:3px 9px;border-radius:99px;white-space:nowrap}
.gp .g-selo.quente{background:#ffe2d1;color:#9a3412}.gp .g-selo.bom{background:#dcf5e6;color:#166534}
.gp .g-selo.ruim{background:#fde2e1;color:#991b1b}.gp .g-selo.info{background:#e0ecfd;color:#1e40af}
@media (prefers-color-scheme:dark){.gp .g-selo.quente{background:#3b1d0e;color:#fdba8c}.gp .g-selo.bom{background:#0f2c1c;color:#86efac}.gp .g-selo.ruim{background:#3a1414;color:#fca5a5}.gp .g-selo.info{background:#13233f;color:#93c5fd}}
:root[data-theme="dark"] .gp .g-selo.quente{background:#3b1d0e;color:#fdba8c}:root[data-theme="dark"] .gp .g-selo.bom{background:#0f2c1c;color:#86efac}:root[data-theme="dark"] .gp .g-selo.ruim{background:#3a1414;color:#fca5a5}:root[data-theme="dark"] .gp .g-selo.info{background:#13233f;color:#93c5fd}
:root[data-theme="light"] .gp .g-selo.quente{background:#ffe2d1;color:#9a3412}:root[data-theme="light"] .gp .g-selo.bom{background:#dcf5e6;color:#166534}:root[data-theme="light"] .gp .g-selo.ruim{background:#fde2e1;color:#991b1b}:root[data-theme="light"] .gp .g-selo.info{background:#e0ecfd;color:#1e40af}
.gp .g-lado{display:flex;flex-direction:column;align-items:flex-end;gap:8px;min-width:118px}
.gp details.g-nota2{position:relative}
.gp details.g-nota2 summary{list-style:none;cursor:pointer;display:flex;align-items:baseline;gap:6px}
.gp details.g-nota2 summary::-webkit-details-marker{display:none}
.gp .g-num{font-size:28px;font-weight:800;font-variant-numeric:tabular-nums;line-height:1}
.gp .g-cl{display:inline-block;font-size:11.5px;font-weight:700;padding:2px 8px;border-radius:99px;color:#fff;background:var(--g-mut)}
.gp .g-pop{position:absolute;right:0;top:calc(100% + 6px);z-index:5;width:260px;background:var(--g-card);border:1px solid var(--g-borda);border-radius:12px;padding:12px 14px;box-shadow:0 12px 32px rgba(0,0,0,.25);font-size:13px}
.gp .g-pop h4{margin:0 0 8px;font-size:13px}
.gp .g-barra-p{display:grid;grid-template-columns:110px 1fr 34px;gap:8px;align-items:center;margin:5px 0}
.gp .g-barra-p .t{height:7px;border-radius:9px;background:var(--g-card2);overflow:hidden}
.gp .g-barra-p .t b{display:block;height:100%;background:var(--g-ok);border-radius:9px}
.gp .g-barra-p.neg .t b{background:#d9534f}
.gp .g-barra-p span:last-child{text-align:right;color:var(--g-mut);font-variant-numeric:tabular-nums}
.gp .g-botoes{display:flex;gap:6px;align-items:center}
.gp details.g-mais{position:relative}
.gp details.g-mais summary{list-style:none;cursor:pointer;border:1px solid var(--g-borda);border-radius:9px;padding:6px 10px;background:var(--g-card);line-height:1}
.gp details.g-mais summary::-webkit-details-marker{display:none}
.gp .g-menu{position:absolute;right:0;top:calc(100% + 4px);z-index:5;min-width:190px;background:var(--g-card);border:1px solid var(--g-borda);border-radius:12px;padding:6px;box-shadow:0 12px 32px rgba(0,0,0,.25);display:flex;flex-direction:column}
.gp .g-menu a,.gp .g-menu button{all:unset;cursor:pointer;padding:8px 10px;border-radius:8px;font-size:14px}
.gp .g-menu a:hover,.gp .g-menu button:hover{background:var(--g-card2)}
.gp .g-vista{display:inline-flex;border:1px solid var(--g-borda);border-radius:9px;overflow:hidden}
.gp .g-vista a{padding:6px 11px;text-decoration:none;color:var(--g-mut);font-size:14px}
.gp .g-vista a.on{background:var(--g-card2);color:var(--g-tx);font-weight:650}
.gp .g-grade{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px}
.gp .g-grade .g-item2{grid-template-columns:1fr;margin:0;padding:10px}
.gp .g-grade .g-item2 .g-foto{width:100%;height:170px}
.gp .g-grade .g-lado{flex-direction:row;justify-content:space-between;align-items:center;min-width:0}
.gp .g-grade .g-linha .g-sin.extra{display:none}
.gp .g-grade .g-pop{right:auto;left:0}
@media (max-width:640px){.gp .g-item2{grid-template-columns:72px minmax(0,1fr)}.gp .g-item2 .g-foto{width:72px;height:72px}.gp .g-lado{grid-column:1/-1;flex-direction:row;justify-content:space-between;align-items:center}}
.gp .g-cabeca{display:flex;gap:14px;align-items:center;margin-bottom:14px}
.gp .g-cabeca img{width:72px;height:72px;object-fit:contain;background:#fff;border-radius:12px;flex:none}
.gp .g-titulo{margin:0;font-size:21px;line-height:1.25}
.gp ol.g-passos{list-style:none;margin:0 0 12px;padding:0;display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.gp ol.g-passos li{display:flex;gap:10px;align-items:center;background:var(--g-card);border:1px solid var(--g-borda);border-radius:12px;padding:10px 12px;color:var(--g-mut)}
.gp ol.g-passos li small{display:block;font-size:12px}
.gp ol.g-passos li b{color:var(--g-tx);font-weight:650}
.gp ol.g-passos .bola{width:28px;height:28px;border-radius:99px;display:grid;place-items:center;border:2px solid var(--g-borda);font-weight:700;flex:none}
.gp ol.g-passos li.feito .bola{background:var(--g-ok);border-color:var(--g-ok);color:#fff}
.gp ol.g-passos li.atual{border-color:var(--g-acc);box-shadow:inset 0 0 0 1px var(--g-acc)}
.gp ol.g-passos li.atual .bola{border-color:var(--g-acc);color:var(--g-tx)}
.gp .g-acao{display:flex;gap:12px;align-items:center;background:var(--g-card2);border:1px solid var(--g-borda);border-radius:12px;padding:12px 14px;margin-bottom:16px}
.gp .g-acao > div{flex:1;font-size:14px}
.gp .g-slides{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px;margin:10px 0}
.gp .g-slides img{width:100%;aspect-ratio:4/5;object-fit:cover;border-radius:10px;border:1px solid var(--g-borda);display:block}
.gp .g-leg{width:100%;font:13px/1.5 inherit;resize:vertical}
.gp a.g-btn{display:inline-block;border:1px solid var(--g-borda);border-radius:9px;padding:7px 11px;text-decoration:none;background:var(--g-card)}
.gp .g-copias{display:flex;flex-direction:column;gap:6px}
.gp .g-copia{display:grid;grid-template-columns:130px minmax(0,1fr) auto;gap:10px;align-items:center;padding:6px 0;border-top:1px solid var(--g-borda)}
.gp .g-copia:first-child{border-top:0}
.gp .g-copia small{color:var(--g-mut)}.gp .g-copia span{overflow-wrap:anywhere}
.gp .g-copia button{padding:5px 10px;font-size:13px}
.gp ol.g-roteiro{margin:0;padding-left:18px}.gp ol.g-roteiro li{margin:5px 0}
@media (max-width:760px){.gp .g-videos{grid-template-columns:1fr 1fr}.gp ol.g-passos{grid-template-columns:repeat(2,1fr)}.gp .g-slides{grid-template-columns:repeat(3,minmax(0,1fr))}.gp .g-copia{grid-template-columns:1fr auto}.gp .g-copia small{grid-column:1/-1}}
.gp .g-videos{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.gp .g-videos figure{margin:0}.gp .g-videos video{width:100%;aspect-ratio:9/16;background:#000;border-radius:12px;display:block;object-fit:contain}
.gp .g-videos figcaption{display:flex;gap:8px;align-items:center;justify-content:space-between;margin-top:6px;font-size:13px}
.gp .g-form{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end;padding:12px;margin-bottom:10px;background:var(--g-card2);border:1px solid var(--g-borda);border-radius:12px}
.gp .g-form label{display:flex;flex-direction:column;gap:4px;font-size:12.5px;color:var(--g-mut)}
.gp .g-form[hidden]{display:none}
.gp .g-tabela-wrap{overflow-x:auto}
.gp table.g-tabela{width:100%;border-collapse:collapse;font-size:13.5px}
.gp table.g-tabela th{text-align:left;font-weight:600;color:var(--g-mut);font-size:12px;padding:6px 6px;border-bottom:1px solid var(--g-borda);white-space:nowrap}
.gp table.g-tabela td{padding:6px;border-bottom:1px solid var(--g-borda);vertical-align:middle}
.gp table.g-tabela td.n{text-align:right;font-variant-numeric:tabular-nums}
.gp input.g-num-in{width:78px;padding:5px 7px;text-align:right;font-variant-numeric:tabular-nums}
.gp .g-ver{display:inline-block;font-size:12.5px;font-weight:700;padding:3px 10px;border-radius:99px;white-space:nowrap}
.gp .g-ver.bom{background:#dcf5e6;color:#166534}.gp .g-ver.ruim{background:#fde2e1;color:#991b1b}
.gp .g-ver.alerta{background:#fcefd3;color:#965a00}.gp .g-ver.neutro{background:var(--g-card2);color:var(--g-mut);border:1px solid var(--g-borda)}
.gp .g-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-bottom:14px}
.gp .g-kpi{background:var(--g-card);border:1px solid var(--g-borda);border-radius:12px;padding:12px 14px}
.gp .g-kpi small{color:var(--g-mut);display:block;font-size:12.5px}.gp .g-kpi b{font-size:24px;font-variant-numeric:tabular-nums}
.gp .g-sub td{color:var(--g-mut);font-size:12.5px;padding-left:24px}
@media (max-width:640px){.gp .g-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}
.gp .g-item{display:grid;grid-template-columns:84px minmax(0,1fr) auto;gap:14px;background:var(--g-card);border:1px solid var(--g-borda);border-radius:var(--g-raio);padding:12px;margin-bottom:10px;align-items:center}
.gp .g-item img{width:84px;height:84px;object-fit:contain;background:#fff;border-radius:8px}
.gp .g-tit{font-weight:650;text-decoration:none}.gp .g-tit:hover{text-decoration:underline}
.gp .g-mot{color:var(--g-mut);font-size:13px;margin-top:4px}
.gp .g-meta{display:flex;gap:10px;align-items:center;margin-top:6px;font-size:13px;color:var(--g-mut);flex-wrap:wrap}
.gp .g-nota{font-size:26px;font-weight:750;text-align:right;font-variant-numeric:tabular-nums}
.gp .g-cl{display:inline-block;font-size:12px;font-weight:700;padding:2px 8px;border-radius:99px;color:#fff;background:var(--g-mut)}
.gp .g-cl.A{background:var(--g-ok)}.gp .g-cl.B{background:var(--g-b)}.gp .g-cl.escolhido{background:var(--g-acc);color:var(--g-on-acc)}
.gp .g-acoes{display:flex;flex-direction:column;gap:6px;align-items:flex-end}
.gp .g-subindo{color:var(--g-ok)}.gp .g-caindo{color:#d9534f}
.gp #painel{background:var(--g-card);border:1px solid var(--g-borda);border-radius:var(--g-raio);padding:12px 14px;margin-bottom:14px;font:13px/1.5 ui-monospace,monospace;white-space:pre-wrap;display:none}
.gp .g-vazio{color:var(--g-mut);padding:40px 0;text-align:center}
.gp .g-grade{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:18px}
.gp .g-caixa{background:var(--g-card);border:1px solid var(--g-borda);border-radius:var(--g-raio);padding:14px 16px;margin-bottom:14px}
.gp .g-caixa h2{font-size:15px;margin:0 0 8px}.gp .g-caixa ul{margin:0;padding-left:18px}.gp .g-caixa li{margin:3px 0}
.gp .g-fotos{display:grid;grid-template-columns:repeat(auto-fill,minmax(90px,1fr));gap:8px}
.gp .g-fotos img{width:100%;aspect-ratio:1;object-fit:contain;background:#fff;border-radius:8px}
.gp .g-selo{font-size:18px;font-weight:750;color:var(--g-ok)}
.gp .g-gancho{font-size:17px;font-weight:650;border-left:3px solid var(--g-acc);padding:4px 10px;margin:6px 0}
.gp .g-rev{border-top:1px solid var(--g-borda);padding:8px 0;font-size:14px}.gp .g-rev:first-child{border:0}
.gp .g-chip{display:inline-block;background:var(--g-card2);border:1px solid var(--g-borda);border-radius:99px;padding:2px 10px;margin:2px;font-size:13px}
.gp h2.titulo{margin:4px 0 6px;font-size:20px}
@media (max-width:760px){.gp .g-grade{grid-template-columns:1fr}}
@media (max-width:640px){.gp .g-item{grid-template-columns:64px minmax(0,1fr)}.gp .g-item img{width:64px;height:64px}.gp .g-acoes{grid-column:1/-1;flex-direction:row;justify-content:space-between;align-items:center}}
</style>
<div class="gp">
<div id="painel"></div>
{% block conteudo %}{% endblock %}
</div>
<script>
const P = "{{ P }}";
const painel = document.getElementById('painel');
function log(t){ painel.style.display='block'; painel.textContent=t; }
function aviso(t, tipo){ if (window.autoclipsToast) autoclipsToast(t, tipo || 'ok'); else log(t); }
async function post(url){ const r = await fetch(P+url,{method:'POST',headers:{'X-Requested-With':'fetch'}}); try{return await r.json()}catch(e){return {ok:false,erro:'resposta inválida ('+r.status+')'}} }
</script>
{% block script %}{% endblock %}
{% if not embed %}</body></html>{% endif %}'''

RANKING = r'''{% extends "base.html" %}{% block titulo %}Garimpo · {{ nicho }}{% endblock %}
{% block conteudo %}
<div class="g-barra">
  <select aria-label="Nicho" onchange="location=P+'/nicho/'+this.value">{% for n in nichos %}<option {{ 'selected' if n==nicho }}>{{ n }}</option>{% endfor %}</select>
  <nav class="g-abas">
    <a class="{{ 'on' if aba=='ranking' }}" href="?aba=ranking">Ranking</a>
    <a class="{{ 'on' if aba=='escolhidos' }}" href="?aba=escolhidos">Escolhidos ({{ cont.get('escolhido',0) }})</a>
    <a class="{{ 'on' if aba=='ignorados' }}" href="?aba=ignorados">Ignorados ({{ cont.get('ignorado',0) }})</a>
    <a href="{{ P }}/teste?nicho={{ nicho }}">Teste</a>
  </nav>
  <span style="flex:1"></span>
  {% set qs = request.args.to_dict(flat=False) %}
  <span class="g-vista" role="group" aria-label="Vista">
    <a class="{{ 'on' if vista=='lista' }}" href="?{{ request.query_string.decode()|replace('vista=grade','')|replace('&&','&') }}">Lista</a>
    <a class="{{ 'on' if vista=='grade' }}" href="?{{ request.query_string.decode()|replace('vista=grade','')|replace('&&','&') }}&vista=grade">Grade</a>
  </span>
  <button class="pri" id="btnRodar" onclick="rodar()">{{ 'Rodando…' if estado.rodando else 'Rodar agora' }}</button>
</div>
{% if aba=='ranking' %}
<form class="g-filtros">
  <input type="hidden" name="aba" value="ranking">
  <span class="g-chips" role="group" aria-label="Classes">{% for c in ['A','B','C','observacao'] %}<label class="g-chipf"><input type="checkbox" name="classe" value="{{c}}" {{ 'checked' if c in classes }} onchange="this.form.submit()"><span>{{ 'observação' if c=='observacao' else c }}</span></label>{% endfor %}</span>
  <label>até R$ <input name="preco_max" value="{{ preco_max }}" size="5" inputmode="decimal"></label>
  <label class="g-chipf"><input type="checkbox" name="subindo" value="1" {{ 'checked' if subindo }} onchange="this.form.submit()"><span>só subindo ↑</span></label>
  <input name="q" value="{{ q }}" placeholder="buscar no título">
  <button>Filtrar</button>
</form>
{% endif %}
<div class="g-cont">A {{ cont.get('A',0) }} · B {{ cont.get('B',0) }} · C {{ cont.get('C',0) }} · observação {{ cont.get('observacao',0) }} · descartados {{ cont.get('descartado',0) }}
  {% if cont.get('observacao',0) and not cont.get('A',0) and not cont.get('B',0) %} — A/B aparecem depois de 7 dias de coleta{% endif %}</div>
{% macro cartao(p) %}
<div class="g-item2" id="p{{ p.id }}">
  <a href="{{ P }}/produto/{{ p.id }}" tabindex="-1"><img class="g-foto" src="{{ p.imagem }}" alt="" loading="lazy"></a>
  <div style="min-width:0">
    <a class="g-nome" href="{{ P }}/produto/{{ p.id }}" title="{{ p.titulo }}">{{ p.nome }}</a>
    <div class="g-linha">
      <span class="g-preco">{{ p.preco|reais }}</span>
      {% for t, tipo in p.selos %}<span class="g-selo {{ tipo }}">{{ t }}</span>{% endfor %}
    </div>
    <div class="g-linha">
      {% if p.compras_mes %}<span class="g-sin" title="compras no mês passado (selo da Amazon)">🛒 +{{ p.compras_mes|mil }}/mês</span>{% endif %}
      {% if p.posicao_rank %}<span class="g-sin" title="posição em Mais vendidos">#{{ p.posicao_rank }}</span>{% endif %}
      {% if p.estrelas %}<span class="g-sin" title="{{ p.n_avaliacoes }} avaliações">★ {{ ('%.1f'|format(p.estrelas)).replace('.', ',') }} <i>({{ p.n_avaliacoes|mil }})</i></span>{% endif %}
      {% if p.videos_mes is not none %}<span class="g-sin extra" title="vídeos do produto no YouTube no último mês">🎥 {{ p.videos_mes }}</span>{% endif %}
      {% if p.comissao_rs %}<span class="g-sin extra" title="comissão estimada por venda">💰 {{ p.comissao_rs|reais }}</span>{% endif %}
      {% if p.historico|length > 1 %}<span class="{{ 'g-subindo' if p.subindo else 'g-caindo' }}" title="posição: {{ p.historico|join(' → ') }}">{{ grafico(p.historico, 70, 20)|safe }}</span>{% endif %}
    </div>
  </div>
  <div class="g-lado">
    <details class="g-nota2">
      <summary title="Ver de onde vem a nota"><span class="g-num">{{ '%.0f'|format(p.nota) }}</span>
        <span class="g-cl {{ p.status }}">{{ 'observação' if p.status=='observacao' else p.status }}</span></summary>
      <div class="g-pop" role="dialog" aria-label="Partes da nota">
        <h4>Nota {{ '%.0f'|format(p.nota) }} de 100</h4>
        {% for x in p.partes %}<div class="g-barra-p {{ 'neg' if x.negativo }}"><span>{{ x.nome }}</span>
          <span class="t"><b style="width:{{ x.valor }}%"></b></span><span>{{ x.valor }}</span></div>{% endfor %}
        <div class="g-mot" style="margin-top:8px">{{ p.detalhe.motivo }}</div>
        {% if p.status == 'observacao' %}<div class="g-mot">A/B/C saem com 7 dias de histórico.</div>{% endif %}
      </div>
    </details>
    <div class="g-botoes">
      {% if aba=='ranking' %}
        <button class="pri" onclick="marcar({{p.id}},'escolher')">Escolher</button>
      {% else %}
        <button onclick="marcar({{p.id}},'voltar')">Voltar</button>
      {% endif %}
      <details class="g-mais"><summary aria-label="Mais ações">⋯</summary>
        <div class="g-menu">
          <a href="{{ P }}/produto/{{ p.id }}">Abrir ficha</a>
          <a href="{{ p.url }}" target="_blank" rel="noopener">Ver na {{ p.fonte|capitalize }} ↗</a>
          {% if aba=='ranking' %}<button onclick="marcar({{p.id}},'ignorar')">Ignorar</button>{% endif %}
        </div>
      </details>
    </div>
  </div>
</div>
{% endmacro %}
{% if itens %}
<div class="{{ 'g-grade' if vista=='grade' }}">{% for p in itens %}{{ cartao(p) }}{% endfor %}</div>
{% else %}
<div class="g-vazio">Nada aqui ainda.{% if aba=='ranking' %} A coleta roda sozinha às 10h, ou clique em <b>Rodar agora</b>.{% endif %}</div>
{% endif %}
{% endblock %}
{% block script %}<script>
document.addEventListener('click', e => {
  document.querySelectorAll('.gp details[open]').forEach(d => { if (!d.contains(e.target)) d.removeAttribute('open'); });
});
async function marcar(id, acao){
  const j = await post(`/produto/${id}/${acao}`);
  if (j.ok === false) return aviso('Erro: '+(j.erro||''), 'bad');
  document.getElementById('p'+id).remove();
  aviso({escolher:'Produto escolhido: está na aba Escolhidos.', ignorar:'Produto ignorado.', voltar:'Voltou ao ranking.'}[acao]);
}
const btn = document.getElementById('btnRodar');
function mostrar(e){
  if(!e.inicio) return;
  log((e.rodando ? `Rodando desde ${e.inicio}…\n` : `Última rodada: ${e.inicio}–${e.fim}\n`) + e.linhas.join('\n'));
  btn.textContent = e.rodando ? 'Rodando…' : 'Rodar agora'; btn.disabled = e.rodando;
}
async function acompanhar(){
  const e = await (await fetch(P+'/rodar/estado')).json(); mostrar(e);
  if(e.rodando) setTimeout(acompanhar, 2000); else if(window._rodou) location.reload();
}
async function rodar(){
  if(!confirm('Rodar a coleta de todos os nichos agora? Leva uns 10 minutos por nicho.')) return;
  window._rodou = true; mostrar(await post('/rodar')); acompanhar();
}
{% if estado.rodando %}window._rodou=true;acompanhar();{% endif %}
</script>{% endblock %}'''

FICHA = r'''{% extends "base.html" %}{% block titulo %}Garimpo · {{ nome }}{% endblock %}
{% block conteudo %}
{% set a = f.analises.resultado if f.analises else None %}
<div class="g-barra">
  <a href="{{ P }}/nicho/{{ f.nicho }}" style="color:var(--g-mut);text-decoration:none">← {{ f.nicho }}</a>
  <span style="flex:1"></span>
  <a href="{{ f.url }}" target="_blank" rel="noopener" style="color:var(--g-mut)">ver na {{ f.fonte|capitalize }} ↗</a>
</div>

<div class="g-cabeca">
  {% if f.imagem %}<img src="{{ f.imagem }}" alt="">{% endif %}
  <div style="min-width:0">
    <h2 class="g-titulo" title="{{ f.titulo }}">{{ nome }}</h2>
    <div class="g-linha">
      <span class="g-preco">{{ f.snapshot.preco|reais }}</span>
      <span class="g-cl {{ f.status }}">{{ 'observação' if f.status=='observacao' else f.status }}</span>
      {% if f.nota %}<span class="g-sin">nota {{ '%.0f'|format(f.nota.nota) }}</span>{% endif %}
      {% if f.detalhes and f.detalhes.selo %}<span class="g-sin">🛒 {{ f.detalhes.selo }}</span>{% endif %}
    </div>
  </div>
</div>

<ol class="g-passos" aria-label="Passos">
  {% for p in passos %}
  <li class="{{ 'feito' if p.feito }} {{ 'atual' if p.n == atual }}">
    <span class="bola">{{ '✓' if p.feito else p.n }}</span><span><b>{{ p.nome }}</b><small>{{ p.dica }}</small></span>
  </li>
  {% endfor %}
</ol>

<div class="g-acao">
  {% if atual == 1 %}
    <div><b>Passo 1: fazer a ficha.</b> Baixa a página do produto (selo de compras, fotos, avaliações) e a IA escreve ganchos, dores e objeções. ~30 s.</div>
    <button class="pri" id="btnAp" onclick="aprofundar(1)">Fazer ficha</button>
  {% elif atual == 2 %}
    <div><b>Passo 2: baixar o material.</b> Fotos em alta, vídeo do anúncio, roteiro e avaliações numa pasta.</div>
    <button class="pri" id="btnEx" onclick="exportar()">Baixar material</button>
  {% elif atual == 3 %}
    <div><b>Passo 3: gerar os carrosséis.</b> 5 slides para cada um dos 3 ganchos. ~1 min.</div>
    <button class="pri" id="btnCa" onclick="carrossel()">Gerar carrosséis</button>
  {% else %}
    <div><b>Passo 4: postar.</b> Baixe o .zip, copie a legenda, poste e registre aqui. Depois preencha os números de cada post.</div>
    <button class="pri" onclick="document.getElementById('formPost').hidden=false; document.getElementById('formPost').scrollIntoView({behavior:'smooth', block:'center'})">Postei</button>
  {% endif %}
  <details class="g-mais"><summary aria-label="Mais ações">⋯</summary>
    <div class="g-menu">
      <button onclick="aprofundar(1)">Refazer ficha (página + IA)</button>
      <button onclick="aprofundar(0)">Atualizar só a página</button>
      <button onclick="exportar()">Baixar material de novo</button>
      <button onclick="carrossel()">Gerar carrosséis de novo</button>
    </div>
  </details>
</div>

{% if cars %}
<section class="g-caixa">
  <div class="g-barra" style="margin-bottom:10px">
    <h2 style="margin:0">Carrossel</h2>
    <span class="g-abas" role="group" aria-label="Gancho">
      {% for k in cars %}<a class="{{ 'on' if k == g }}" href="?g={{ k }}">Gancho {{ k + 1 }}</a>{% endfor %}
    </span>
    <span style="flex:1"></span>
    <a class="g-btn" href="{{ P }}/slides/{{ f.id }}/{{ g }}.zip">Baixar .zip</a>
    <button class="pri" onclick="copiar(document.getElementById('leg').value, 'Legenda copiada.')">Copiar legenda</button>
  </div>
  {% if a and a.ganchos and g < a.ganchos|length %}<div class="g-gancho" style="margin-top:0">“{{ a.ganchos[g] }}”</div>{% endif %}
  <div class="g-slides">
    {% for n in range(1, cars[g].slides + 1) %}
    <a href="{{ P }}/slide/{{ f.id }}/{{ g }}/{{ n }}" target="_blank" rel="noopener"><img src="{{ P }}/slide/{{ f.id }}/{{ g }}/{{ n }}" alt="Slide {{ n }}"></a>
    {% endfor %}
  </div>
  <textarea id="leg" class="g-leg" rows="5" aria-label="Legenda">{{ cars[g].legenda }}</textarea>
</section>
{% endif %}

{% if a %}
<section class="g-caixa" id="videos">
  <div class="g-barra" style="margin-bottom:10px">
    <h2 style="margin:0">Vídeos de venda</h2>
    <span class="g-mot">9:16 · um formato por gancho · material real do produto</span>
    <span style="flex:1"></span>
    <button class="{{ '' if videos else 'pri' }}" id="btnVid" onclick="gerarVideos()" {{ 'disabled' if job.rodando }}>
      {{ 'Gerando…' if job.rodando else ('Gerar de novo' if videos else 'Gerar vídeos (3 ganchos)') }}</button>
  </div>
  <div id="vidmsg" class="g-mot" {{ '' if (job.rodando or job.erro) else 'hidden' }}>{{ job.msg }}</div>
  {% if videos %}
  <div class="g-videos">
    {% for v in videos %}
    <figure><video controls preload="metadata" playsinline src="{{ P }}/video/{{ f.id }}/{{ v.g }}.mp4#t=0.1"></video>
      <figcaption><span><b>Gancho {{ v.g + 1 }}</b>{% if v.formato %} · {{ v.formato }}{% endif %}{% if v.duracao %} · {{ v.duracao|round|int }} s{% endif %}</span>
        <a class="g-btn" href="{{ P }}/video/{{ f.id }}/{{ v.g }}.mp4" download>Baixar</a></figcaption></figure>
    {% endfor %}
  </div>
  {% elif not job.rodando %}<div class="g-mot">Ainda sem vídeos. Cada um leva cerca de 40 s (a IA escreve a locução, a voz lê e o vídeo é montado).</div>{% endif %}
</section>
{% endif %}

<section class="g-caixa" id="posts">
  <div class="g-barra" style="margin-bottom:8px"><h2 style="margin:0">Posts deste produto</h2><span style="flex:1"></span>
    <a href="{{ P }}/teste" style="color:var(--g-mut)">painel do teste →</a></div>
  <form id="formPost" class="g-form" {% if posts %}hidden{% endif %} onsubmit="return postei(event)">
    <label>Onde <select name="plataforma">{% for k, v in PLATAFORMAS.items() %}<option value="{{ k }}">{{ v }}</option>{% endfor %}</select></label>
    <label>Formato <select name="formato">{% for k, v in FORMATOS.items() %}<option value="{{ k }}">{{ v }}</option>{% endfor %}</select></label>
    <label>Gancho <select name="gancho">{% for k in range(3) %}<option value="{{ k }}" {{ 'selected' if k == g }}>{{ k + 1 }}</option>{% endfor %}</select></label>
    <label>Dia <input type="date" name="data"></label>
    <label style="flex:1;min-width:200px">Link do post (opcional) <input name="url" placeholder="https://..."></label>
    <button class="pri">Registrar post</button>
  </form>
  {% if posts %}
  <div class="g-tabela-wrap"><table class="g-tabela">
    <thead><tr><th>Dia</th><th>Onde</th><th>Gancho</th><th>Views</th><th>Retenção 3 s %</th><th>Coment.</th><th>Cliques</th><th>Vendas</th><th></th></tr></thead>
    <tbody>{% for p in posts %}
      <tr data-post="{{ p.id }}">
        <td>{{ p.data[8:10] }}/{{ p.data[5:7] }}</td>
        <td>{% if p.url %}<a href="{{ p.url }}" target="_blank" rel="noopener">{{ PLATAFORMAS[p.plataforma] }} ↗</a>{% else %}{{ PLATAFORMAS[p.plataforma] }}{% endif %}<br><small>{{ FORMATOS[p.formato] }}</small></td>
        <td>{{ (p.gancho + 1) if p.gancho is not none else '–' }}</td>
        {% for c in ['views','retencao','comentarios','cliques','vendas'] %}<td><input class="g-num-in" name="{{ c }}" value="{{ '' if p[c] is none else (('%.0f'|format(p[c])) if c != 'retencao' else p[c]) }}" inputmode="decimal" aria-label="{{ c }}"></td>{% endfor %}
        <td style="white-space:nowrap"><button onclick="salvarNumeros({{ p.id }})">Salvar</button>
          <button title="Apagar este registro" onclick="apagarPost({{ p.id }})">✕</button></td>
      </tr>{% endfor %}</tbody>
  </table></div>
  <button style="margin-top:8px" onclick="document.getElementById('formPost').hidden=false">+ Registrar outro post</button>
  {% elif atual < 4 %}<div class="g-mot">Nenhum post ainda. Termine os passos acima e clique em <b>Postei</b>.</div>{% endif %}
</section>

{% if a %}
<section class="g-caixa">
  <h2>Textos prontos</h2>
  <div class="g-copias">
    {% for gh in a.ganchos %}<div class="g-copia"><small>Gancho {{ loop.index }}</small><span>{{ gh }}</span>
      <button onclick="copiar(this.previousElementSibling.textContent)">Copiar</button></div>{% endfor %}
    <div class="g-copia"><small>CTA Instagram</small><span>{{ ctas.instagram }}</span><button onclick="copiar(this.previousElementSibling.textContent)">Copiar</button></div>
    <div class="g-copia"><small>CTA TikTok</small><span>{{ ctas.tiktok }}</span><button onclick="copiar(this.previousElementSibling.textContent)">Copiar</button></div>
    <div class="g-copia"><small>Comentário fixado</small><span>{{ comentario }}</span><button onclick="copiar(this.previousElementSibling.textContent)">Copiar</button></div>
    <div class="g-copia"><small>Link</small><span>{{ link }}</span><button onclick="copiar(this.previousElementSibling.textContent)">Copiar</button></div>
  </div>
  {% if 'tag=' not in link %}<div class="g-mot" style="margin-top:8px">Link sem ID de afiliado (config.yaml → afiliados.amazon).</div>{% endif %}
</section>
{% endif %}

<div class="g-grade">
  <div>
    {% if a %}
    <div class="g-caixa"><h2>Roteiro de 30 s</h2>
      <ol class="g-roteiro">
        <li><b>0–2 s · Gancho</b> — um dos ganchos acima, na cena mais forte.</li>
        <li><b>2–10 s · Demonstração</b> — {{ a.demonstracao }}</li>
        {% if a.objecoes %}<li><b>10–22 s · Objeção</b> — “{{ a.objecoes[0].duvida }}” {{ a.objecoes[0].resposta }}</li>{% endif %}
        <li><b>22–28 s · Preço + CTA</b> — {{ f.snapshot.preco|reais }} e a chamada, sem despedida.</li>
      </ol></div>
    <div class="g-caixa"><h2>Dores</h2><ul>{% for d in a.dores %}<li>{{ d }}</li>{% endfor %}</ul></div>
    <div class="g-caixa"><h2>Objeções e respostas</h2><ul>{% for o in a.objecoes %}<li><b>{{ o.duvida }}</b> — {{ o.resposta }}</li>{% endfor %}</ul></div>
    <div class="g-caixa"><h2>Avaliação da IA</h2>
      <span class="g-chip">encaixe no nicho {{ a.encaixe_nicho }}/10</span>
      <span class="g-chip">fácil de mostrar {{ a.facil_de_mostrar }}/10</span>
      <span class="g-chip">{{ 'achadinho' if a.achadinho else 'produto comum/marca' }}</span>
      {% if a.riscos %}<div class="g-mot" style="margin-top:8px">⚠ {{ a.riscos|join(' · ') }}</div>{% endif %}</div>
    {% endif %}
  </div>
  <div>
    {% if f.detalhes %}
    <div class="g-caixa"><h2>Fotos reais ({{ f.detalhes.fotos|length }}) · vídeos do anúncio: {{ f.detalhes.videos|length }}</h2>
      <div class="g-fotos">{% for u in f.detalhes.fotos %}{% set src = (P ~ '/foto/' ~ f.id ~ '/' ~ loop.index0) if loop.index0 < locais else u %}<a href="{{ src }}" target="_blank" rel="noopener"><img src="{{ src }}" alt="Foto {{ loop.index }} do produto"></a>{% endfor %}</div></div>
    <div class="g-caixa"><h2>Sobre o item</h2><ul>{% for t in f.detalhes.topicos %}<li>{{ t }}</li>{% endfor %}</ul></div>
    {% if f.detalhes.reviews %}<div class="g-caixa"><h2>Avaliações em destaque ({{ f.detalhes.reviews|length }})</h2>
      {% for r in f.detalhes.reviews %}<div class="g-rev"><b>{{ r.estrelas }}★ {{ r.titulo }}</b><br>{{ r.texto }}</div>{% endfor %}</div>{% endif %}
    {% endif %}
    {% if f.nota %}<div class="g-caixa"><h2>Por que essa nota</h2><div class="g-mot">{{ f.nota.detalhe.motivo }}</div></div>{% endif %}
  </div>
</div>
{% endblock %}
{% block script %}<script>
async function copiar(t, msg){ try { await navigator.clipboard.writeText(t.trim()); aviso(msg || 'Copiado.'); } catch(e) { aviso('Não consegui copiar.', 'bad'); } }
function ocupar(on, txt){ document.querySelectorAll('.g-acao button.pri').forEach(b => { b.disabled = on; if (txt) b.textContent = txt; }); }
async function acao(url, ocupado, ok){
  document.querySelectorAll('.gp details[open]').forEach(d => d.removeAttribute('open'));
  ocupar(true, ocupado); aviso(ocupado, 'info');
  const j = await post(url);
  if (j.ok) { if (ok) ok(j); location.reload(); } else { ocupar(false, 'Tentar de novo'); aviso('Erro: '+j.erro, 'bad'); }
}
async function enviar(url, dados){
  const r = await fetch(P+url, {method:'POST', body:dados, headers:{'X-Requested-With':'fetch'}});
  try { return await r.json(); } catch(e) { return {ok:false, erro:'resposta inválida ('+r.status+')'}; }
}
async function postei(ev){
  ev.preventDefault();
  const j = await enviar('/produto/{{ f.id }}/postei', new FormData(ev.target));
  if (j.ok) { aviso('Post registrado. Volte em 1–2 dias para preencher os números.'); location.hash='posts'; location.reload(); }
  else aviso('Erro: '+j.erro, 'bad');
  return false;
}
async function salvarNumeros(id){
  const fd = new FormData();
  document.querySelectorAll(`tr[data-post="${id}"] input`).forEach(i => fd.append(i.name, i.value));
  const j = await enviar(`/post/${id}/numeros`, fd);
  aviso(j.ok ? 'Números salvos.' : 'Erro: '+j.erro, j.ok ? 'ok' : 'bad');
}
async function apagarPost(id){
  if (!confirm('Apagar este registro de post? (o post na rede não é afetado)')) return;
  const j = await post(`/post/${id}/apagar`); if (j.ok) location.reload();
}
let _pollVid = null;
async function acompanharVideos(){
  const e = await (await fetch(P+'/produto/{{ f.id }}/video/estado')).json();
  const m = document.getElementById('vidmsg'); m.hidden = false; m.textContent = e.msg || '';
  if (e.rodando) { _pollVid = setTimeout(acompanharVideos, 3000); return; }
  if (e.erro) { aviso('Erro: '+e.erro, 'bad'); document.getElementById('btnVid').disabled = false; document.getElementById('btnVid').textContent = 'Tentar de novo'; }
  else { aviso('Vídeos prontos.'); location.hash = 'videos'; location.reload(); }
}
async function gerarVideos(){
  const b = document.getElementById('btnVid'); b.disabled = true; b.textContent = 'Gerando…';
  const j = await post('/produto/{{ f.id }}/video');
  if (!j.ok) { b.disabled = false; return aviso('Erro: '+j.erro, 'bad'); }
  aviso('Gerando os 3 vídeos em segundo plano (~2 min). Pode sair da tela.', 'info'); acompanharVideos();
}
{% if job.rodando %}acompanharVideos();{% endif %}
const aprofundar = ia => acao(`/produto/{{ f.id }}/aprofundar?ia=${ia}`, ia ? 'Fazendo a ficha… (~30 s)' : 'Atualizando a página…');
const exportar = () => acao('/produto/{{ f.id }}/exportar', 'Baixando material…');
const carrossel = () => acao('/produto/{{ f.id }}/carrossel', 'Gerando carrosséis… (~1 min)');
document.addEventListener('click', e => {
  document.querySelectorAll('.gp details[open]').forEach(d => { if (!d.contains(e.target)) d.removeAttribute('open'); });
});
</script>{% endblock %}'''

TESTE = r'''{% extends "base.html" %}{% block titulo %}Garimpo · teste de vendas{% endblock %}
{% block conteudo %}
<div class="g-barra">
  <select aria-label="Nicho" onchange="location=P+'/teste'+(this.value?'?nicho='+this.value:'')">
    <option value="">todos os nichos</option>{% for n in nichos %}<option {{ 'selected' if n==nicho }}>{{ n }}</option>{% endfor %}</select>
  <nav class="g-abas">
    <a href="{{ P }}/nicho/{{ nicho or nichos[0] }}?aba=ranking">Ranking</a>
    <a href="{{ P }}/nicho/{{ nicho or nichos[0] }}?aba=escolhidos">Escolhidos</a>
    <a class="on" href="#">Teste</a>
  </nav>
</div>

{% if r.sem_numeros %}
<div class="g-acao"><div><b>{{ r.sem_numeros|length }} post(s) sem números há 2 dias ou mais.</b> Preencha views e cliques para a decisão sair.
  {% for p in r.sem_numeros[:5] %}<br>· <a href="{{ P }}/produto/{{ p.oferta_id }}#posts">{{ p.titulo[:60] }}</a> ({{ PLATAFORMAS[p.plataforma] }}, {{ p.data[8:10] }}/{{ p.data[5:7] }}){% endfor %}</div></div>
{% endif %}

<div class="g-kpis">
  <div class="g-kpi"><small>Posts</small><b>{{ r.total.posts }}</b></div>
  <div class="g-kpi"><small>Views</small><b>{{ r.total.views|mil }}</b></div>
  <div class="g-kpi"><small>Cliques</small><b>{{ r.total.cliques }}</b>{% if r.total.views %} <small>{{ '%.1f'|format(r.total.cliques / r.total.views * 1000) }} por mil views</small>{% endif %}</div>
  <div class="g-kpi"><small>Vendas</small><b>{{ r.total.vendas }}</b>{% if r.total.inicio %} <small>desde {{ r.total.inicio[8:10] }}/{{ r.total.inicio[5:7] }}</small>{% endif %}</div>
</div>

{% if r.produtos %}
<div class="g-caixa g-tabela-wrap">
<table class="g-tabela">
  <thead><tr><th>Produto</th><th>Posts</th><th>Views</th><th>Retenção 3 s</th><th>Coment./mil</th><th>Cliques/mil</th><th>Vendas</th><th>Decisão</th></tr></thead>
  <tbody>
  {% for x in r.produtos %}
    <tr>
      <td><a href="{{ P }}/produto/{{ x.id }}#posts" style="font-weight:650">{{ x.titulo[:70] }}</a></td>
      <td class="n">{{ x.posts }}</td><td class="n">{{ x.get('views', 0)|mil }}</td>
      <td class="n">{{ ('%.0f%%'|format(x.retencao)) if x.retencao is not none else '–' }}</td>
      <td class="n">{{ ('%.1f'|format(x.coment_mil)) if x.coment_mil is not none else '–' }}</td>
      <td class="n">{{ ('%.1f'|format(x.cliques_mil)) if x.cliques_mil is not none else '–' }}</td>
      <td class="n">{{ x.get('vendas', 0) }}</td>
      <td><span class="g-ver {{ x.veredito[1] }}">{{ x.veredito[0] }}</span></td>
    </tr>
    {% if x.ganchos|length > 1 %}{% for gk, gv in x.ganchos|dictsort %}
    <tr class="g-sub"><td>gancho {{ (gk + 1) if gk is not none else '–' }}</td><td class="n">{{ gv.posts }}</td><td class="n">{{ gv.get('views', 0)|mil }}</td>
      <td class="n">{{ ('%.0f%%'|format(gv.retencao)) if gv.retencao is not none else '–' }}</td>
      <td class="n">{{ ('%.1f'|format(gv.coment_mil)) if gv.coment_mil is not none else '–' }}</td>
      <td class="n">{{ ('%.1f'|format(gv.cliques_mil)) if gv.cliques_mil is not none else '–' }}</td>
      <td class="n">{{ gv.get('vendas', 0) }}</td><td><span class="g-ver {{ gv.veredito[1] }}">{{ gv.veredito[0] }}</span></td></tr>
    {% endfor %}{% endif %}
  {% endfor %}
  </tbody>
</table>
</div>
<div class="g-mot">Regra: com 500+ views, cliques ≥ 10 por mil = <b>fazer vídeo</b>; abaixo de 3 por mil = <b>trocar produto</b>.
  3+ posts somando menos de 300 views = <b>rever gancho/conta</b> (o problema não é o produto). Sem cliques medidos, vale 5+ comentários por mil views.</div>
{% else %}
<div class="g-vazio">Nenhum post registrado ainda. Na ficha de um produto, depois de postar, clique em <b>Postei</b>.</div>
{% endif %}
{% endblock %}'''

app.jinja_loader = DictLoader({
    "base.html": BASE,
    "ranking.html": RANKING,
    "ficha.html": FICHA,
    "teste.html": TESTE,
})
