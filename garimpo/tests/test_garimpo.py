import json
from datetime import date, timedelta

import garimpo
from garimpo import db, nota
from garimpo.coletores.mercadolivre import oferta_de_item
from garimpo.modelos import Nicho, Oferta

NICHO = "casa-cozinha"


def oferta(i, preco=50, vendidos=1000, n=4.8, aval=500, titulo="Porta tempero giratório", pos=None):
    return Oferta("mercadolivre", f"MLB{i}", titulo, f"https://x/{i}", preco, "MLB1574",
                  vendidos=vendidos, nota=n, n_avaliacoes=aval, posicao_rank=pos)


def test_oferta_de_item():
    o = oferta_de_item({"id": "MLB1", "title": "T", "price": 39.9, "permalink": "u", "sold_quantity": 800,
                        "pictures": [{"secure_url": "f1"}], "shipping": {"free_shipping": True}},
                       {"rating_average": 4.7, "paging": {"total": 321}}, 3)
    assert (o.vendidos, o.nota, o.n_avaliacoes, o.posicao_rank, o.imagem) == (800, 4.7, 321, 3, "f1")


def test_filtros():
    f = Nicho.carregar(NICHO).filtros
    base = {"preco": 50, "vendidos": 1000, "nota": 4.8, "n_avaliacoes": 500, "comissao": 0.1}
    assert nota.motivo_descarte(base, "Porta tempero", f) is None
    assert "faixa" in nota.motivo_descarte({**base, "preco": 300}, "x", f)
    assert "vendidos" in nota.motivo_descarte({**base, "vendidos": 10}, "x", f)
    assert "bloqueada" in nota.motivo_descarte(base, "Mop USADO", f)
    assert nota.motivo_descarte({**base, "vendidos": None}, "x", f) is None   # sem dado não reprova


class Falso:
    nome = "mercadolivre"
    lote: list = []

    def buscar(self, consulta):
        return iter(self.lote)


def test_fluxo_com_historico(tmp_path):
    con = db.conectar(tmp_path / "g.db")
    hoje = date.today()
    antes = (hoje - timedelta(days=7)).isoformat()
    # 7 dias atrás: o 1 tinha 1.000 vendas, o 2 tinha 5.000
    db.salvar_oferta(con, NICHO, oferta(1, vendidos=1000), antes)
    db.salvar_oferta(con, NICHO, oferta(2, vendidos=5000), antes)
    Falso.lote = [oferta(1, vendidos=1800),            # +80%: em alta
                  oferta(2, vendidos=5050),            # +1%: parado
                  oferta(3, vendidos=900),             # novo: observação
                  oferta(4, preco=500)]                # fora da faixa
    res = garimpo.coletar(NICHO, con=con, coletores={"amazon": Falso})
    assert res["coletadas"] == 4 and res["descartado"] == 1 and res["observacao"] == 1
    rk = garimpo.ranking(NICHO, con=con)
    ids = [r["url"][-1] for r in rk]
    assert ids[0] == "1" and rk[0]["status"] == "A"
    assert "+80% em 7 dias" in rk[0]["detalhe"]["motivo"]
    status = {r["url"][-1]: r["status"] for r in garimpo.ranking(NICHO, ("A", "B", "C", "observacao"), con=con)}
    assert status["3"] == "observacao" and status["2"] in ("B", "C")


def test_parse_amazon():
    from pathlib import Path
    from garimpo.coletores.amazon import eh_bloqueio, parse_lista
    html = (Path(__file__).parent / "fixtures/amazon_bestsellers_kitchen.html").read_text()
    ofs = parse_lista(html, "bestsellers", "kitchen")
    assert len(ofs) == 50 and not eh_bloqueio(html)
    o = ofs[0]
    assert o.id_externo == "B0F256HPZJ" and o.posicao_rank == 1
    assert (o.preco, o.nota, o.n_avaliacoes) == (64.90, 4.7, 4999)
    assert "Filtro" in o.titulo and o.url.endswith("/dp/B0F256HPZJ")
    assert sum(1 for x in ofs if x.nota) > 40


def test_consulta_e_relevancia():
    from garimpo.coletores.videos import consulta_do_titulo, relevantes, resumir
    q = consulta_do_titulo("Mixer de mão Electrolux Preto 400W com Tecnologia TruFlow 1 velocidade")
    assert q == "mixer mão electrolux 400w tecnologia"
    ent = [{"title": "Mixer de mão Electrolux 400W review", "view_count": 1000, "duration": 40},
           {"title": "TOP 5 liquidificadores 2026", "view_count": 9999, "duration": 600}]
    rel = relevantes(ent, q)
    assert len(rel) == 1
    r = resumir(rel, [])
    assert (r["n_mes"], r["views_mes"], r["shorts_mes"], r["n_semana"]) == (1, 1000, 1, 0)


def test_video_entra_na_nota(tmp_path):
    con = db.conectar(tmp_path / "g.db")
    Falso.lote = [oferta(1, vendidos=1000), oferta(2, vendidos=1000)]
    garimpo.coletar(NICHO, con=con, coletores={"amazon": Falso})

    class Medidor:
        def medir(self, titulo):
            return {"consulta": "x", "n_mes": 12, "views_mes": 200_000, "shorts_mes": 10, "n_semana": 2, "top": []}

    garimpo.videos(NICHO, top=1, con=con, medidor=Medidor())
    rk = garimpo.ranking(NICHO, con=con)
    assert rk[0]["detalhe"]["componentes"]["video"] == 1.0
    assert "12 vídeos no mês" in rk[0]["detalhe"]["motivo"]
    assert rk[1]["detalhe"]["componentes"]["video"] is None


def test_subcategorias():
    from pathlib import Path
    from garimpo.coletores.amazon import parse_subcategorias
    html = (Path(__file__).parent / "fixtures/amazon_bestsellers_kitchen.html").read_text()
    subs = parse_subcategorias(html, "kitchen")
    assert subs["kitchen/17124717011"] == "Organização"
    assert len(subs) == 9 and not any(v.startswith(("Qualquer", "Próxima")) for v in subs.values())


def test_rodar_resume_novos_A(tmp_path):
    con = db.conectar(tmp_path / "g.db")
    antes = (date.today() - timedelta(days=7)).isoformat()
    db.salvar_oferta(con, NICHO, oferta(1, vendidos=1000), antes)
    Falso.lote = [oferta(1, vendidos=1800)]

    class SemVideo:
        def medir(self, titulo):
            return {"consulta": "x", "n_mes": 0, "views_mes": 0, "shorts_mes": 0, "n_semana": 0, "top": []}

    r = garimpo.rodar([NICHO], con=con, coletores={"amazon": Falso}, medidor=SemVideo())[0]
    assert r["coleta"]["A"] == 1 and len(r["novos_A"]) == 1 and "erro" not in r


def test_tela(tmp_path, monkeypatch):
    from garimpo import web
    caminho = tmp_path / "g.db"
    con = db.conectar(caminho)
    antes = (date.today() - timedelta(days=7)).isoformat()
    db.salvar_oferta(con, NICHO, oferta(1, vendidos=1000, pos=9), antes)
    Falso.lote = [oferta(1, vendidos=1800, pos=2), oferta(2, vendidos=900)]
    garimpo.coletar(NICHO, con=con, coletores={"amazon": Falso})
    original = db.conectar
    monkeypatch.setattr(web.db, "conectar", lambda *a: original(caminho))
    web.app.testing = True
    cli = web.app.test_client()
    html = cli.get(f"/nicho/{NICHO}").get_data(as_text=True)
    assert "Porta tempero" in html and "<polyline" in html and 'class="g-cl A"' in html
    assert cli.post("/produto/1/escolher", headers={"X-Requested-With": "fetch"}).json["status"] == "escolhido"
    assert 'id="p1"' not in cli.get(f"/nicho/{NICHO}").get_data(as_text=True)
    assert 'id="p1"' in cli.get(f"/nicho/{NICHO}?aba=escolhidos").get_data(as_text=True)
    cli.post("/produto/1/voltar")
    assert con.execute("SELECT status FROM ofertas WHERE id=1").fetchone()[0] == "A"


def test_parse_produto():
    from pathlib import Path
    from garimpo.coletores.amazon import compras_mes, parse_produto
    assert compras_mes("Mais de 1 mil compras no mês passado") == 1000
    assert compras_mes("50+ compras no mês passado") == 50
    d = parse_produto((Path(__file__).parent / "fixtures/amazon_produto.html").read_text())
    assert d["compras_mes"] == 10000 and len(d["fotos"]) >= 5 and d["topicos"]
    assert len(d["reviews"]) >= 5 and all("double tap" not in r["texto"] for r in d["reviews"])
    assert d["reviews"][0]["estrelas"] == 5


def test_aprofundar_e_ficha(tmp_path, monkeypatch):
    from garimpo import web
    caminho = tmp_path / "g.db"
    original = db.conectar
    con = original(caminho)
    o = oferta(1)
    o.fonte = "amazon"
    Falso.lote = [o]
    garimpo.coletar(NICHO, con=con, coletores={"amazon": Falso})
    det = {"selo": "Mais de 2 mil compras no mês passado", "compras_mes": 2000, "topicos": ["Gira 360°"],
           "fotos": ["https://f/1.jpg"], "videos": [], "reviews": [{"estrelas": 5, "titulo": "Ótimo", "texto": "Organizou tudo"}]}
    analise = {"resumo": "Porta tempero giratório", "dores": ["armário bagunçado"], "beneficios": ["acha rápido"],
               "objecoes": [{"duvida": "É firme?", "resposta": "Base de metal"}], "ganchos": ["G1", "G2", "G3"],
               "demonstracao": "girar", "encaixe_nicho": 9, "facil_de_mostrar": 9, "achadinho": True, "riscos": []}
    garimpo.aprofundar(1, con, detalhar=lambda asin: det, analisar=lambda *a: analise)
    garimpo.nota.classificar(con, Nicho.carregar(NICHO))
    f = garimpo.ficha(con, 1)
    assert f["detalhes"]["compras_mes"] == 2000 and f["analises"]["resultado"]["ganchos"][0] == "G1"
    assert "+2.000 compras no mês" in f["nota"]["detalhe"]["motivo"]
    monkeypatch.setattr(web.db, "conectar", lambda *a: original(caminho))
    web.app.testing = True
    html = web.app.test_client().get("/produto/1").get_data(as_text=True)
    assert "Mais de 2 mil compras" in html and "<span>G1</span>" in html and "É firme?" in html
    assert "Passo 2: baixar o material" in html     # ficha feita, sem material ainda


def test_link_afiliado():
    from garimpo.config import link_afiliado
    cfg = {"afiliados": {"amazon": "meucanal-20"}}
    assert link_afiliado("amazon", "https://www.amazon.com.br/dp/B1?psc=1", cfg) == "https://www.amazon.com.br/dp/B1?tag=meucanal-20"
    assert link_afiliado("amazon", "https://www.amazon.com.br/dp/B1", {"afiliados": {"amazon": ""}}) == "https://www.amazon.com.br/dp/B1"


def test_exportar(tmp_path, monkeypatch):
    from garimpo import exportar as ex
    con = db.conectar(tmp_path / "g.db")
    o = oferta(1)
    o.fonte, o.url = "amazon", "https://www.amazon.com.br/dp/B1"
    Falso.lote = [o]
    garimpo.coletar(NICHO, con=con, coletores={"amazon": Falso})
    det = {"selo": "Mais de 2 mil compras no mês passado", "compras_mes": 2000, "topicos": [], "fotos": [],
           "videos": [], "reviews": [{"estrelas": 5, "titulo": "Bom", "texto": "Organizou"}]}
    an = {"resumo": "r", "dores": ["d"], "beneficios": ["b"], "objecoes": [{"duvida": "É firme?", "resposta": "Sim."}],
          "ganchos": ["Gancho um", "G2", "G3"], "demonstracao": "girar", "encaixe_nicho": 8,
          "facil_de_mostrar": 9, "achadinho": True, "riscos": []}
    garimpo.aprofundar(1, con, detalhar=lambda a: det, analisar=lambda *a: an)
    monkeypatch.setattr(ex, "RAIZ", tmp_path)
    cfg = {"afiliados": {"amazon": "tag-20"}, "exportar": {"pasta": "out", "max_fotos": 3, "baixar_video": False},
           "cta": {"tiktok": "sacola", "instagram": "Comenta {palavra}", "shorts": "fixado"}}
    pasta = ex.exportar(con, 1, cfg, baixar=False)
    r = (pasta / "roteiro.md").read_text()
    assert pasta.parent.name == NICHO and '1. "Gancho um"' in r and "?tag=tag-20" in r
    assert "Comenta QUERO" in r and "É firme?" in r
    assert json.loads((pasta / "ficha.json").read_text())["link_afiliado"].endswith("tag=tag-20")


def test_sugerir(tmp_path):
    from garimpo.api import nome_curto, sugerir
    assert nome_curto("Hábitos Atômicos: um Método Fácil") == "habitos atomicos"
    con = db.conectar(tmp_path / "g.db")
    livros = [oferta(1, titulo="Hábitos Atômicos: um método"), oferta(2, titulo="Deixa pra lá: A teoria Let Them"),
              oferta(3, titulo="Como fazer amigos e influenciar pessoas")]
    for o in livros:
        o.fonte = "amazon"
    Falso.lote = livros
    garimpo.coletar(NICHO, con=con, coletores={"amazon": Falso})
    assert sugerir(NICHO, "eu li o livro Hábitos Atômicos", con)["id"] == 1
    assert sugerir(NICHO, "aí eu falei deixa pra lá e segui", con) is None          # frase comum, sem contexto
    assert sugerir(NICHO, "como fazer amigos e influenciar pessoas é clássico", con)["id"] == 3   # nome longo
    assert sugerir(NICHO, "disciplina e foco todo dia", con) is None


def test_carrossel(tmp_path):
    from PIL import Image
    from garimpo.carrossel import gerar, legenda, nome_vitrine
    assert nome_vitrine("Electrolux, Pote Hermetico, 12 unidades, A23122901, cinza | BPA") == "Electrolux Pote Hermetico 12 unidades cinza"
    foto = tmp_path / "f.jpg"
    Image.new("RGB", (800, 600), (200, 50, 50)).save(foto)
    f = {"titulo": "Porta tempero giratório", "snapshot": {"preco": 39.9, "nota": 4.7, "n_avaliacoes": 1234},
         "detalhes": {"selo": "Mais de 1 mil compras no mês passado", "topicos": [],
                      "reviews": [{"estrelas": 5, "titulo": "Bom", "texto": "Organizou meu armário inteiro, recomendo muito"}]},
         "analises": {"resultado": {"ganchos": ["G1", "Gancho dois"], "dores": ["d1"], "beneficios": ["b1"], "resumo": "r"}}}
    saidas = gerar(f, [foto], tmp_path / "c", gancho=1, cta="Comenta LINK")
    assert len(saidas) == 5 and Image.open(saidas[0]).size == (1080, 1350)
    assert legenda(f, 1, "Comenta LINK", "#x").startswith("Gancho dois")


def test_tela_embutida(tmp_path, monkeypatch):
    from garimpo import web
    caminho = tmp_path / "g.db"
    original = db.conectar
    con = original(caminho)
    Falso.lote = [oferta(1)]
    garimpo.coletar(NICHO, con=con, coletores={"amazon": Falso})
    monkeypatch.setattr(web.db, "conectar", lambda *a: original(caminho))
    web.app.testing = True
    cli = web.app.test_client()
    h = {"X-Garimpo-Embed": "1", "X-Garimpo-Prefixo": "/produtos"}
    html = cli.get(f"/nicho/{NICHO}", headers=h).get_data(as_text=True)
    assert "<!doctype" not in html and 'href="/produtos/produto/1"' in html and 'const P = "/produtos"' in html
    assert "var(--brand)" in html                                   # usa as cores do AutoClips
    assert cli.get("/", headers=h).headers["Location"].startswith("/produtos/nicho/")
    sozinho = cli.get(f"/nicho/{NICHO}").get_data(as_text=True)
    assert sozinho.startswith("<!doctype") and 'href="/produto/1"' in sozinho
    assert cli.get("/saude").json["app"] == "garimpo"


def test_foto_local_e_chips(tmp_path, monkeypatch):
    from PIL import Image
    from garimpo import web
    caminho = tmp_path / "g.db"
    original = db.conectar
    con = original(caminho)
    Falso.lote = [oferta(1)]
    garimpo.coletar(NICHO, con=con, coletores={"amazon": Falso})
    pasta = tmp_path / "fotos"
    pasta.mkdir()
    Image.new("RGB", (10, 10)).save(pasta / "01.jpg")
    monkeypatch.setattr(web.db, "conectar", lambda *a: original(caminho))
    monkeypatch.setattr(web, "fotos_locais", lambda oid, nicho: [pasta / "01.jpg"])
    web.app.testing = True
    cli = web.app.test_client()
    r = cli.get("/foto/1/0")
    assert r.status_code == 200 and r.mimetype == "image/jpeg"
    assert cli.get("/foto/1/5").status_code == 404
    html = cli.get(f"/nicho/{NICHO}").get_data(as_text=True)
    assert 'class="g-chipf"' in html and "só subindo" in html


def test_destaques_e_partes():
    from garimpo.web import _mil, destaques, partes_nota
    assert (_mil(54519), _mil(1234), _mil(950)) == ("55 mil", "1,2 mil", "950")
    base = {"posicao_rank": 2, "n_avaliacoes": 5000, "historico": [20, 3], "primeira_vez": "2026-11-09"}
    selos = [t for t, _ in destaques(base, "2026-11-09", True)]
    assert any("muito vendido" in t for t in selos) and "📈 subiu 17" in selos and "🆕 novo hoje" in selos
    assert destaques({"posicao_rank": 30, "historico": []}, "2026-11-09", False) == []
    p = partes_nota({"componentes": {"vendas": 1.0, "video": None, "saturacao": 0.5}},
                    {"vendas": 25, "video": 10, "saturacao": -10})
    assert p == [{"nome": "Vendas", "valor": 100, "peso": 25, "negativo": False},
                 {"nome": "Saturação (−)", "valor": 50, "peso": -10, "negativo": True}]


def test_slides_e_zip(tmp_path, monkeypatch):
    import io as _io
    import zipfile
    from PIL import Image
    from garimpo import web
    caminho = tmp_path / "g.db"
    original = db.conectar
    con = original(caminho)
    Falso.lote = [oferta(1)]
    garimpo.coletar(NICHO, con=con, coletores={"amazon": Falso})
    pasta = tmp_path / "1-porta-tempero"
    (pasta / "carrossel-gancho2").mkdir(parents=True)
    for n in range(1, 6):
        Image.new("RGB", (10, 12)).save(pasta / "carrossel-gancho2" / f"{n:02d}.jpg")
    (pasta / "carrossel-gancho2" / "legenda.txt").write_text("Legenda do gancho 2")
    monkeypatch.setattr(web.db, "conectar", lambda *a: original(caminho))
    monkeypatch.setattr(web, "pasta_produto", lambda oid, nicho: pasta)
    web.app.testing = True
    cli = web.app.test_client()
    assert web.carrosseis(1, NICHO) == {1: {"slides": 5, "legenda": "Legenda do gancho 2"}}
    assert cli.get("/slide/1/1/3").mimetype == "image/jpeg"
    assert cli.get("/slide/1/0/1").status_code == 404
    z = zipfile.ZipFile(_io.BytesIO(cli.get("/slides/1/1.zip").data))
    assert sorted(z.namelist()) == ["01.jpg", "02.jpg", "03.jpg", "04.jpg", "05.jpg", "legenda.txt"]
    html = cli.get("/produto/1").get_data(as_text=True)
    assert "/slide/1/1/5" in html and "Legenda do gancho 2" in html and "Baixar .zip" in html


def test_registro_de_posts_e_painel(tmp_path, monkeypatch):
    from garimpo import teste, web
    caminho = tmp_path / "g.db"
    original = db.conectar
    con = original(caminho)
    Falso.lote = [oferta(1), oferta(2, titulo="Mop giratório")]
    garimpo.coletar(NICHO, con=con, coletores={"amazon": Falso})
    antigo = (date.today() - timedelta(days=3)).isoformat()
    a = teste.registrar(con, 1, "instagram", "carrossel", 0, dia=antigo)
    b = teste.registrar(con, 1, "tiktok", "carrossel", 1)
    teste.atualizar_numeros(con, a, {"views": "1.200", "retencao": "62,5", "comentarios": "9", "cliques": "15", "vendas": "1"})
    teste.registrar(con, 2, "instagram", "carrossel", 0, dia=antigo)        # sem números há 3 dias
    r = teste.resumo(con)
    p1 = next(x for x in r["produtos"] if x["id"] == 1)
    assert (p1["posts"], p1["views"], p1["cliques"], p1["retencao"]) == (2, 1200, 15, 62.5)
    assert p1["veredito"] == ("fazer vídeo", "bom") and p1["ganchos"][0]["veredito"][0] == "fazer vídeo"
    assert r["total"]["vendas"] == 1 and len(r["sem_numeros"]) == 1 and r["produtos"][0]["id"] == 1
    monkeypatch.setattr(web.db, "conectar", lambda *a: original(caminho))
    web.app.testing = True
    cli = web.app.test_client()
    assert cli.post("/produto/2/postei", data={"plataforma": "shorts", "formato": "video", "gancho": "2"}).json["ok"]
    assert cli.post("/produto/2/postei", data={"plataforma": "orkut"}).status_code == 400
    html = cli.get("/teste").get_data(as_text=True)
    assert "fazer vídeo" in html and "sem números" in html
    ficha = cli.get("/produto/1").get_data(as_text=True)
    assert 'data-post="%d"' % b in ficha and "2 post(s)" in ficha
    assert cli.post(f"/post/{b}/apagar").json["ok"] and len(teste.posts_do_produto(con, 1)) == 1



def test_rotas_de_video(tmp_path, monkeypatch):
    import time
    from garimpo import web
    caminho = tmp_path / "g.db"
    original = db.conectar
    con = original(caminho)
    o = oferta(1)
    o.fonte = "amazon"
    Falso.lote = [o]
    garimpo.coletar(NICHO, con=con, coletores={"amazon": Falso})
    an = {"resumo": "r", "dores": ["d"], "beneficios": ["b"], "objecoes": [], "ganchos": ["G1", "G2", "G3"],
          "demonstracao": "x", "encaixe_nicho": 8, "facil_de_mostrar": 8, "achadinho": True, "riscos": []}
    det = {"selo": "", "compras_mes": None, "topicos": [], "fotos": [], "videos": [], "reviews": []}
    garimpo.aprofundar(1, con, detalhar=lambda a: det, analisar=lambda *a: an)
    pasta = tmp_path / "1-porta-tempero"
    pasta.mkdir()
    feitos = []

    def falso_video(oid, g, con=None, refazer_fala=False):
        (pasta / f"video-gancho{g + 1}.mp4").write_bytes(b"\x00\x00\x00\x18ftypmp42")
        (pasta / f"video-gancho{g + 1}.json").write_text('{"duracao": 26.8}')
        feitos.append(g)

    monkeypatch.setattr(garimpo, "video_produto", falso_video)
    monkeypatch.setattr(web.db, "conectar", lambda *a: original(caminho))
    monkeypatch.setattr(web, "pasta_produto", lambda oid, nicho: pasta)
    web.JOBS_VIDEO.clear()
    web.app.testing = True
    cli = web.app.test_client()
    assert cli.post("/produto/1/video").json["ok"]
    for _ in range(50):
        e = cli.get("/produto/1/video/estado").json
        if not e["rodando"]:
            break
        time.sleep(0.05)
    assert e["erro"] is None and feitos == [0, 1, 2] and e["msg"] == "Vídeos prontos."
    assert cli.get("/video/1/1.mp4").mimetype == "video/mp4" and cli.get("/video/1/5.mp4").status_code == 404
    html = cli.get("/produto/1").get_data(as_text=True)
    assert 'src="/video/1/2.mp4' in html and "27 s" in html and "Gerar de novo" in html


TRECHOS = [{"inicio": 0.0, "fim": 3.0, "palavras": [(0.0, 0.5, "Olha"), (0.5, 1.0, "essa"), (1.0, 1.6, "bagunça"), (1.6, 2.2, "aqui")]},
           {"inicio": 3.0, "fim": 7.0, "palavras": [(3.0, 4.0, "quatro"), (4.0, 5.0, "potes")]},
           {"inicio": 7.0, "fim": 12.0, "palavras": [(7.0, 8.0, "veda"), (8.0, 9.0, "mesmo")]},
           {"inicio": 12.0, "fim": 19.0, "palavras": [(12.0, 13.0, "sessenta"), (13.0, 14.0, "reais")]}]
FATOS = {"compras_mes": 1000, "nota": 4.8, "n_avaliacoes": 5907, "posicao_rank": 4, "qtd": 4, "preco_unitario": 16.6,
         "reviews": [{"estrelas": 5, "texto": "Vedação excelente, deixou minha bancada linda. Recomendo demais para todo mundo que cozinha."}]}


def test_fotos_e_recorte_da_voz(tmp_path):
    from PIL import Image
    from garimpo.video import escolher_fotos, recorte_fala
    uso, medidas, principal = tmp_path / "02.jpg", tmp_path / "03.jpg", tmp_path / "01.jpg"
    Image.new("RGB", (100, 100), (140, 90, 50)).save(uso)
    Image.new("RGB", (100, 100), (255, 255, 255)).save(medidas)
    Image.new("RGB", (100, 100), (255, 255, 255)).save(principal)
    assert escolher_fotos([principal, medidas, uso, uso]) == [principal, uso, uso]
    ini, fim = recorte_fala([(0.10, 0.5, "a"), (0.5, 2.0, "b")], 2.9)      # tira o silêncio das pontas
    assert abs(ini - 0.06) < 1e-6 and abs(fim - 2.12) < 1e-6
    assert recorte_fala([], 1.5) == (0.0, 1.5)


def test_legenda_palavra_a_palavra_com_cores():
    from garimpo.video import AMARELO, VERDE, VERMELHO, blocos, cor_palavra, linhas_fala
    assert (cor_palavra("bagunça"), cor_palavra("sessenta"), cor_palavra("R$16"), cor_palavra("avaliações"), cor_palavra("pote")) == \
        (VERMELHO, VERDE, VERDE, AMARELO, AMARELO)
    assert [len(b) for b in blocos(TRECHOS[0]["palavras"])] == [2, 2]          # sem palavra sozinha no fim
    linhas = linhas_fala(TRECHOS)
    assert len(linhas) == 10                                                   # uma linha por palavra falada
    ativa = next(l for l in linhas if "BAGUNÇA{" in l)
    assert VERMELHO in ativa and "\\fscx116" in ativa and ativa.endswith("{\\c%s\\fscx100\\fscy100\\t(0,70,\\fscx116\\fscy116)}BAGUNÇA{\\r} AQUI" % VERMELHO)
    assert "\\kf" not in "".join(linhas) and ",FalaMeio," in linhas_fala(TRECHOS, "FalaMeio")[0]


def test_tarjas_so_com_dados_reais(tmp_path):
    from garimpo.video import legenda_ass, linhas_tarjas
    linhas, sons = linhas_tarjas(TRECHOS, 19.0, FATOS, "frenetico", "R$ 66,40", "Comenta LINK que eu te mando")
    txt = "\n".join(linhas)
    assert "+1 MIL COMPRAS NO MÊS PASSADO" in txt and "★★★★★" in txt and "5.907 AVALIAÇÕES" in txt
    assert "SAI R$ 16,60 CADA" in txt and "COMENTA LINK QUE EU TE MANDO" in txt and ",Preco," in txt
    assert sons == {"pop": 0.0, "duplo": 7.0, "chime": 12.15}
    for proibido in ("ANTES QUE", "OFERTA HOJE", "ÚLTIMAS", "VERIFICADA", "DA AMAZON"):
        assert proibido not in txt.upper()
    vit, _ = linhas_tarjas(TRECHOS, 19.0, FATOS, "vitrine", "R$ 66,40", "")
    vit = "\n".join(vit)
    assert "#4 MAIS VENDIDO NA CATEGORIA" in vit and "Vedação excelente" in vit and "avaliação de cliente na Amazon" in vit
    sem, sons2 = linhas_tarjas(TRECHOS, 19.0, {}, "frenetico", "R$ 39,90", "")      # sem dados: só o preço
    assert len(sem) == 1 and "CADA" not in sem[0] and "duplo" not in sons2
    sons3 = legenda_ass(TRECHOS, "R$ 66,40", 19.0, tmp_path / "l.ass", cta="x", fatos=FATOS, modo="split")
    ass = (tmp_path / "l.ass").read_text(encoding="utf-8")
    assert ",FalaMeio," in ass and "Style: Cta" in ass and sons3["chime"] == 12.15
    # áreas seguras: chamada e legenda acima da faixa de baixo (y > 1500), tarjas abaixo da faixa de cima (y < 190)
    estilos = {l.split(",")[0].split(": ")[1]: l.split(",") for l in ass.splitlines() if l.startswith("Style: ")}
    assert int(estilos["Cta"][21]) >= 430 and int(estilos["Fala"][21]) >= 430 and int(estilos["Tarja"][21]) >= 200


def test_ritmo_e_formatos():
    from garimpo.video import MODOS, planejar
    plano = planejar(TRECHOS)
    assert abs(sum(d for _, d, _ in plano) - 19.0) < 1e-6                 # cobre o vídeo todo, sem sobra
    assert plano[0][0] and all(not v for v, _, _ in plano[-3:])           # abre com vídeo, termina só com fotos
    assert len([1 for _, _, k in planejar(TRECHOS, 1.0) if k == 0]) > len([1 for _, _, k in plano if k == 0])
    assert {v for v, _, k in plano if k == 2} == {True, False}            # prova alterna vídeo e foto
    assert MODOS == ("frenetico", "split", "vitrine")


def test_fatos_e_preco_por_unidade(tmp_path):
    from garimpo.ia import texto_fatos
    from garimpo.modelos import quantidade_kit
    assert quantidade_kit("Potes com Tampa de Bambu - 4 unidades") == 4 and quantidade_kit("Kit 10 Potes de Vidro") == 10
    assert quantidade_kit("Mixer Elgin 3 em 1 200W") is None and quantidade_kit("Moedor para Sal") is None
    con = db.conectar(tmp_path / "g.db")
    o = oferta(1, preco=66.4, titulo="Potes de Vidro - 4 unidades", n=4.8, aval=5907, pos=4)
    o.fonte = "amazon"
    Falso.lote = [o]
    garimpo.coletar(NICHO, con=con, coletores={"amazon": Falso})
    recebido = {}

    def analisar(titulo, preco, nicho, d, fatos):
        recebido.update(fatos)
        return {"ganchos": ["a", "b", "c"]}

    det = {"selo": "Mais de 1 mil compras no mês passado", "compras_mes": 1000, "topicos": [], "fotos": [], "videos": [], "reviews": []}
    garimpo.aprofundar(1, con, detalhar=lambda a: det, analisar=analisar)
    assert (recebido["qtd"], recebido["preco_unitario"], recebido["compras_mes"], recebido["nota"]) == (4, 16.6, 1000, 4.8)
    txt = texto_fatos(garimpo.fatos_produto(con, 1))
    assert "mais de 1000" in txt and "4.8 de 5, com 5907 avaliações" in txt and "#4" in txt and "R$ 16.60 cada" in txt
    assert texto_fatos({}) == "-"
