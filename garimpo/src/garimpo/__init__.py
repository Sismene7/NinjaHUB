"""Garimpo: acha produtos já validados (vendas, avaliações, tração) para qualquer nicho."""
import argparse
import json
import sys
from datetime import datetime

from . import db, nota
from .coletores import COLETORES
from .coletores.mercadolivre import SemLogin, trocar_codigo, url_login
from .modelos import Nicho


def coletar(nome_nicho: str, con=None, coletores=None) -> dict:
    nicho = Nicho.carregar(nome_nicho)
    con = con or db.conectar()
    total = 0
    for fonte in nicho.fontes:
        col = (coletores or COLETORES)[fonte]()
        inicio, n, erros = datetime.now().isoformat(timespec="seconds"), 0, []
        try:
            for o in col.buscar(nicho.consulta(fonte)):
                db.salvar_oferta(con, nicho.nome, o)
                n += 1
                if n % 20 == 0:
                    con.commit()
                    print(f"  {fonte}: {n} ofertas…", flush=True)
        except SemLogin:
            raise
        except Exception as e:  # uma fonte com erro não derruba as outras
            erros.append(repr(e))
            print(f"  {fonte}: erro {e!r}", file=sys.stderr)
        db.registrar_execucao(con, fonte, nicho.nome, inicio, n, erros)
        con.commit()
        total += n
    return {"coletadas": total, **nota.classificar(con, nicho)}


def videos(nome_nicho: str, top: int = 20, con=None, medidor=None, dias_cache: int = 3) -> dict:
    """Mede o sinal de vídeo dos `top` melhores produtos e recalcula as notas."""
    from datetime import date, timedelta

    from .coletores.videos import Bloqueado, SinalVideo
    nicho = Nicho.carregar(nome_nicho)
    con = con or db.conectar()
    hoje = date.today().isoformat()
    desde = (date.today() - timedelta(days=dias_cache)).isoformat()
    alvos = con.execute(
        """SELECT o.id, o.titulo FROM ofertas o
           JOIN notas n ON n.oferta_id = o.id AND n.data = (SELECT MAX(data) FROM notas WHERE oferta_id = o.id)
           WHERE o.nicho = ? AND o.status IN ('A','B','observacao')
             AND NOT EXISTS (SELECT 1 FROM videos v WHERE v.oferta_id = o.id AND v.data >= ?)
           ORDER BY n.nota DESC LIMIT ?""", (nicho.nome, desde, top)).fetchall()
    medidor = medidor or SinalVideo()
    feitos, parou = 0, None
    for r in alvos:
        try:
            m = medidor.medir(r["titulo"])
        except Bloqueado as e:
            parou = str(e)
            break
        con.execute("""INSERT OR REPLACE INTO videos (oferta_id, data, consulta, n_mes, views_mes, shorts_mes, n_semana, top)
                       VALUES (?,?,?,?,?,?,?,?)""",
                    (r["id"], hoje, m["consulta"], m["n_mes"], m["views_mes"], m["shorts_mes"], m["n_semana"],
                     json.dumps(m["top"], ensure_ascii=False)))
        con.commit()
        feitos += 1
        print(f"  {feitos}/{len(alvos)} {m['consulta']}: {m['n_mes']} vídeos, {m['views_mes']} views", flush=True)
    return {"medidos": feitos, **({"parou": parou} if parou else {}), **nota.classificar(con, nicho)}


def rodar(nichos: list[str] | None = None, top_videos: int = 20, con=None, coletores=None, medidor=None) -> list[dict]:
    """Rotina diária: coleta + sinal de vídeo de cada nicho e resumo do que mudou."""
    from .modelos import PASTA_NICHOS
    con = con or db.conectar()
    nomes = nichos or sorted(p.stem for p in PASTA_NICHOS.glob("*.yaml"))
    resumos = []
    for nome in nomes:
        print(f"▶ {nome}", flush=True)
        r = {"nicho": nome}
        try:
            r["coleta"] = coletar(nome, con=con, coletores=coletores)
            r["videos"] = videos(nome, top_videos, con=con, medidor=medidor)
        except Exception as e:   # um nicho com problema não para os outros
            r["erro"] = repr(e)
        r["novos_A"] = novos_A(con, Nicho.carregar(nome).nome)
        resumos.append(r)
    return resumos


def novos_A(con, nicho: str) -> list[dict]:
    """Produtos que viraram classe A na última nota (antes não eram A)."""
    return [dict(r) for r in con.execute(
        """SELECT o.titulo, o.url, n.nota FROM ofertas o
           JOIN notas n ON n.oferta_id = o.id AND n.data = (SELECT MAX(data) FROM notas WHERE oferta_id = o.id)
           WHERE o.nicho = ? AND n.classe = 'A' AND NOT EXISTS (
             SELECT 1 FROM notas a WHERE a.oferta_id = o.id AND a.data < n.data AND a.classe = 'A')
           ORDER BY n.nota DESC""", (nicho,))]


def fatos_produto(con, oferta_id: int, detalhe: dict | None = None) -> dict:
    """Números reais do produto para a IA e para as tarjas do vídeo (só o que existe no banco)."""
    from .modelos import quantidade_kit
    o = con.execute("SELECT titulo FROM ofertas WHERE id=?", (oferta_id,)).fetchone()
    s = con.execute("SELECT * FROM snapshots WHERE oferta_id=? ORDER BY data DESC LIMIT 1", (oferta_id,)).fetchone()
    s = dict(s) if s else {}
    if detalhe is None:
        d = con.execute("SELECT compras_mes, reviews FROM detalhes WHERE oferta_id=? ORDER BY data DESC LIMIT 1",
                        (oferta_id,)).fetchone()
        detalhe = {"compras_mes": d["compras_mes"], "reviews": json.loads(d["reviews"] or "[]")} if d else {}
    qtd = quantidade_kit(o["titulo"]) if o else None
    preco = s.get("preco")
    return {"compras_mes": detalhe.get("compras_mes"), "reviews": detalhe.get("reviews") or [],
            "nota": s.get("nota"), "n_avaliacoes": s.get("n_avaliacoes"), "posicao_rank": s.get("posicao_rank"),
            "qtd": qtd, "preco_unitario": round(preco / qtd, 2) if preco and qtd else None}


def aprofundar(oferta_id: int, con=None, com_ia: bool = True, detalhar=None, analisar=None) -> dict:
    """Página do produto (selo de compras, fotos, avaliações) + análise da IA. Guarda tudo no banco."""
    from datetime import date

    from . import ia
    from .coletores.amazon import detalhar_produto
    con = con or db.conectar()
    o = con.execute("""SELECT o.*, (SELECT preco FROM snapshots WHERE oferta_id=o.id ORDER BY data DESC LIMIT 1) preco
                       FROM ofertas o WHERE id=?""", (oferta_id,)).fetchone()
    if not o:
        raise ValueError(f"produto {oferta_id} não existe")
    if o["fonte"] != "amazon":
        raise ValueError("por enquanto só produtos da Amazon têm página detalhada")
    hoje = date.today().isoformat()
    d = (detalhar or detalhar_produto)(o["id_externo"])
    con.execute("""INSERT OR REPLACE INTO detalhes (oferta_id, data, selo, compras_mes, topicos, fotos, videos, reviews)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (oferta_id, hoje, d["selo"], d["compras_mes"], *(json.dumps(d[k], ensure_ascii=False)
                                                                 for k in ("topicos", "fotos", "videos", "reviews"))))
    con.commit()
    res = {"detalhe": d}
    if com_ia:
        a = (analisar or ia.analisar)(o["titulo"], o["preco"] or 0, o["nicho"], d, fatos_produto(con, oferta_id, d))
        con.execute("INSERT OR REPLACE INTO analises (oferta_id, data, modelo, resultado) VALUES (?,?,?,?)",
                    (oferta_id, hoje, ia.MODELO, json.dumps(a, ensure_ascii=False)))
        con.commit()
        res["analise"] = a
    nota.classificar(con, Nicho.carregar(o["nicho"]))   # o selo de compras entra na nota na hora
    return res


def aprofundar_nicho(nome_nicho: str, top: int = 10, com_ia: bool = True, con=None) -> dict:
    """Aprofunda os escolhidos + os `top` melhores que ainda não têm ficha de hoje."""
    from datetime import date
    con = con or db.conectar()
    nicho = Nicho.carregar(nome_nicho)
    ids = [r[0] for r in con.execute(
        """SELECT o.id FROM ofertas o
           JOIN notas n ON n.oferta_id = o.id AND n.data = (SELECT MAX(data) FROM notas WHERE oferta_id = o.id)
           WHERE o.nicho = ? AND o.fonte = 'amazon' AND o.status IN ('escolhido','A','B','observacao')
             AND NOT EXISTS (SELECT 1 FROM detalhes d WHERE d.oferta_id = o.id AND d.data = ?)
           ORDER BY o.status = 'escolhido' DESC, n.nota DESC LIMIT ?""",
        (nicho.nome, date.today().isoformat(), top))]
    feitos, erros = 0, []
    for i in ids:
        try:
            r = aprofundar(i, con, com_ia)
            feitos += 1
            print(f"  {feitos}/{len(ids)} #{i}: {r['detalhe']['selo'] or 'sem selo'}", flush=True)
        except Exception as e:
            erros.append(f"#{i}: {e}")
            print(f"  #{i}: erro {e}", flush=True)
            if "recusou" in str(e) or "limite" in str(e):
                break
    return {"aprofundados": feitos, "erros": erros, **nota.classificar(con, nicho)}


def ficha(con, oferta_id: int) -> dict | None:
    o = con.execute("SELECT * FROM ofertas WHERE id=?", (oferta_id,)).fetchone()
    if not o:
        return None
    f = dict(o)
    for tabela, campos in (("detalhes", ("topicos", "fotos", "videos", "reviews")), ("analises", ("resultado",))):
        r = con.execute(f"SELECT * FROM {tabela} WHERE oferta_id=? ORDER BY data DESC LIMIT 1", (oferta_id,)).fetchone()
        if r:
            r = dict(r)
            for c in campos:
                r[c] = json.loads(r[c] or "null")
        f[tabela] = r
    n = con.execute("SELECT * FROM notas WHERE oferta_id=? ORDER BY data DESC LIMIT 1", (oferta_id,)).fetchone()
    f["nota"] = {**dict(n), "detalhe": json.loads(n["detalhe"])} if n else None
    f["snapshot"] = dict(con.execute("SELECT * FROM snapshots WHERE oferta_id=? ORDER BY data DESC LIMIT 1",
                                     (oferta_id,)).fetchone() or {})
    return f


def exportar_produto(oferta_id: int, con=None, baixar: bool = True):
    """Aprofunda se ainda não tem ficha e exporta a pasta do produto."""
    from .exportar import exportar
    con = con or db.conectar()
    if not con.execute("SELECT 1 FROM detalhes WHERE oferta_id=?", (oferta_id,)).fetchone():
        aprofundar(oferta_id, con)
    return exportar(con, oferta_id, baixar=baixar)


def carrossel_produto(oferta_id: int, gancho: int = 0, con=None):
    """Exporta (fotos + ficha) e gera os 5 slides em <pasta>/carrossel/. Retorna a pasta."""
    from . import config
    from .carrossel import gerar, legenda
    con = con or db.conectar()
    pasta = exportar_produto(oferta_id, con)
    f = ficha(con, oferta_id)
    cfg = config.carregar()
    palavra = Nicho.carregar(f["nicho"]).cta_palavra
    from .video import escolher_fotos
    fotos = escolher_fotos(sorted((pasta / "fotos").glob("*.jpg")))
    destino = pasta / f"carrossel-gancho{gancho + 1}"
    gerar(f, fotos, destino, gancho, cfg["cta"]["carrossel"].format(palavra=palavra))
    tags = "#achadinhos #achadosamazon #casa #organizacao #utilidades"
    (destino / "legenda.txt").write_text(
        legenda(f, gancho, cfg["cta"]["instagram"].format(palavra=palavra), tags), encoding="utf-8")
    return destino


def video_produto(oferta_id: int, gancho: int = 0, con=None, refazer_fala: bool = False):
    """Roteiro falado (IA) + voz + montagem. Retorna o caminho do .mp4."""
    from . import config, ia
    from .video import gerar
    con = con or db.conectar()
    pasta = exportar_produto(oferta_id, con)
    f = ficha(con, oferta_id)
    a = (f.get("analises") or {}).get("resultado")
    if not a:
        raise RuntimeError("faça a ficha (página + IA) antes do vídeo")
    cfg = config.carregar()
    palavra = Nicho.carregar(f["nicho"]).cta_palavra
    cta = cfg["cta"]["instagram"].format(palavra=palavra)
    fatos = fatos_produto(con, oferta_id)
    arq_fala = pasta / f"fala-gancho{gancho + 1}.json"
    if arq_fala.exists() and not refazer_fala:
        falas = json.loads(arq_fala.read_text(encoding="utf-8"))
    else:
        g = a["ganchos"][gancho % len(a["ganchos"])]
        falas = ia.roteiro_falado(f["titulo"], f["snapshot"].get("preco") or 0, a, g, cta, fatos, gancho)
        arq_fala.write_text(json.dumps(falas, ensure_ascii=False, indent=2), encoding="utf-8")
    v = cfg["video"]
    return gerar(f, falas, pasta, gancho, v["voz"], v["velocidade"], v.get("musica", ""),
                 cta=cfg["cta"]["carrossel"].format(palavra=palavra), fatos=fatos, sfx=v.get("sfx", True))


def ranking(nome_nicho: str, classes=("A", "B", "observacao"), limite=30, con=None) -> list[dict]:
    con = con or db.conectar()
    marcas = ",".join("?" * len(classes))
    linhas = con.execute(
        f"""SELECT o.id, o.titulo, o.url, o.fonte, o.status, n.nota, n.detalhe, s.preco
            FROM ofertas o
            JOIN notas n ON n.oferta_id = o.id AND n.data = (SELECT MAX(data) FROM notas WHERE oferta_id = o.id)
            JOIN snapshots s ON s.oferta_id = o.id AND s.data = n.data
            WHERE o.nicho = ? AND o.status IN ({marcas})
            ORDER BY n.nota DESC LIMIT ?""", (Nicho.carregar(nome_nicho).nome, *classes, limite)).fetchall()
    return [{**dict(r), "detalhe": json.loads(r["detalhe"])} for r in linhas]


def main() -> None:
    ap = argparse.ArgumentParser(prog="garimpo")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("login-ml", help="login OAuth no Mercado Livre")
    p = sub.add_parser("coletar", help="busca ofertas do nicho e dá nota")
    p.add_argument("--nicho", required=True)
    p = sub.add_parser("tela", help="abre a tela em http://localhost:8766")
    p.add_argument("--porta", type=int, default=8766)
    p = sub.add_parser("rodar", help="rotina diária: coleta + vídeos de todos os nichos")
    p.add_argument("--nicho", nargs="*", help="só estes nichos (padrão: todos em nichos/)")
    p.add_argument("--top", type=int, default=20, help="quantos produtos medir no YouTube por nicho")
    p = sub.add_parser("categorias", help="mapa de categorias da Amazon")
    p.add_argument("caminho", nargs="?", default="", help='ex.: "kitchen" (vazio = departamentos)')
    p.add_argument("--buscar", help="procura pelo nome no mapa já baixado")
    p = sub.add_parser("aprofundar", help="página do produto + análise da IA (escolhidos e top N)")
    p.add_argument("--nicho")
    p.add_argument("--id", type=int, help="só este produto")
    p.add_argument("--top", type=int, default=10)
    p.add_argument("--sem-ia", action="store_true")
    p = sub.add_parser("exportar", help="pasta pronta para o vídeo: fotos, vídeo do anúncio, roteiro, links")
    p.add_argument("--id", type=int, nargs="*", help="produtos (padrão: todos os escolhidos)")
    p.add_argument("--nicho", help="com --id vazio: escolhidos só deste nicho")
    p.add_argument("--sem-midia", action="store_true", help="não baixa fotos/vídeo")
    p = sub.add_parser("sugerir", help="produto do nicho citado num texto (lê o texto da entrada padrão); saída JSON")
    p.add_argument("--nicho", required=True)
    p = sub.add_parser("carrossel", help="5 slides prontos para postar (Instagram / TikTok Photo Mode)")
    p.add_argument("--id", type=int, nargs="+", required=True)
    p.add_argument("--gancho", type=int, default=0, help="0, 1 ou 2 (qual dos 3 ganchos); -1 = os três")
    p = sub.add_parser("video", help="vídeo de venda 9:16 com voz, legenda e preço (material real do produto)")
    p.add_argument("--id", type=int, required=True)
    p.add_argument("--gancho", type=int, default=0, help="0, 1 ou 2; -1 = os três")
    p.add_argument("--refazer-fala", action="store_true", help="pede à IA uma locução nova")
    p = sub.add_parser("videos", help="mede vídeos recentes dos melhores produtos (YouTube)")
    p.add_argument("--nicho", required=True)
    p.add_argument("--top", type=int, default=20)
    p = sub.add_parser("ranking", help="mostra os melhores produtos")
    p.add_argument("--nicho", required=True)
    p.add_argument("--classe", nargs="*", default=["A", "B", "observacao"])
    p.add_argument("--limite", type=int, default=30)
    p.add_argument("--json", action="store_true")
    a = ap.parse_args()

    try:
        if a.cmd == "login-ml":
            print("1) Abra e autorize:\n  " + url_login())
            print("2) Você volta para o redirect_uri com ?code=... na barra de endereço.")
            trocar_codigo(input("Cole o code: "))
            print("Login salvo em secrets/mercadolivre.json")
        elif a.cmd == "coletar":
            print(coletar(a.nicho))
        elif a.cmd == "tela":
            from .web import servir
            servir(a.porta)
        elif a.cmd == "rodar":
            for r in rodar(a.nicho, a.top):
                print(f"\n■ {r['nicho']}")
                if "erro" in r:
                    print(f"  erro: {r['erro']}")
                c = r.get("coleta", {})
                if c:
                    print(f"  {c['coletadas']} ofertas · A {c['A']} · B {c['B']} · C {c['C']} · "
                          f"observação {c['observacao']} · descartadas {c['descartado']}")
                if r.get("videos", {}).get("parou"):
                    print(f"  vídeos: {r['videos']['parou']}")
                for n in r["novos_A"][:5]:
                    print(f"  ★ novo A ({n['nota']:.0f}): {n['titulo'][:70]}\n    {n['url']}")
                if not r["novos_A"]:
                    print("  nenhum produto novo na classe A hoje")
        elif a.cmd == "categorias":
            from .coletores.amazon import explorar_categorias, ler_mapa
            if a.buscar:
                from .coletores.videos import _norm
                achados = {k: v for k, v in ler_mapa().items() if _norm(a.buscar) in _norm(v)}
            else:
                achados = explorar_categorias(a.caminho)
            for k, v in sorted(achados.items(), key=lambda kv: kv[1]):
                print(f"  {k:<32} {v}")
            if not achados:
                print("  nada encontrado (rode `garimpo categorias <caminho>` para baixar mais do mapa)")
        elif a.cmd == "aprofundar":
            if a.id:
                r = aprofundar(a.id, com_ia=not a.sem_ia)
                print(json.dumps(r, ensure_ascii=False, indent=2)[:4000])
            elif a.nicho:
                print(aprofundar_nicho(a.nicho, a.top, not a.sem_ia))
            else:
                sys.exit("use --nicho X ou --id N")
        elif a.cmd == "exportar":
            con = db.conectar()
            ids = a.id or [r[0] for r in con.execute(
                "SELECT id FROM ofertas WHERE status='escolhido'" + (" AND nicho=?" if a.nicho else ""),
                (a.nicho,) if a.nicho else ())]
            if not ids:
                sys.exit("Nenhum produto escolhido. Use --id N ou escolha produtos na tela.")
            for i in ids:
                print(f"  #{i} → {exportar_produto(i, con, not a.sem_midia)}", flush=True)
        elif a.cmd == "sugerir":
            from .api import sugerir
            print(json.dumps(sugerir(a.nicho, sys.stdin.read()), ensure_ascii=False))
        elif a.cmd == "carrossel":
            for i in a.id:
                for g in ([0, 1, 2] if a.gancho < 0 else [a.gancho]):
                    print(f"  #{i} gancho {g + 1} → {carrossel_produto(i, g)}", flush=True)
        elif a.cmd == "video":
            for g in ([0, 1, 2] if a.gancho < 0 else [a.gancho]):
                print(f"  #{a.id} gancho {g + 1} → {video_produto(a.id, g, refazer_fala=a.refazer_fala)}", flush=True)
        elif a.cmd == "videos":
            print(videos(a.nicho, a.top))
        elif a.cmd == "ranking":
            rk = ranking(a.nicho, a.classe, a.limite)
            if a.json:
                print(json.dumps(rk, ensure_ascii=False, indent=2))
            for r in [] if a.json else rk:
                print(f"{r['nota']:5.1f}  {r['status']:<10} R$ {r['preco']:>8.2f}  {r['titulo'][:70]}")
                print(f"       {r['detalhe']['motivo']}\n       {r['url']}")
    except SemLogin as e:
        sys.exit(str(e))
