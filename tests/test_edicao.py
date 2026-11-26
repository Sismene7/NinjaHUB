"""Edição: tela dividida, palavras-chave, emoji, zoom, miniaturas e codificador (render de verdade com libx264)."""
import subprocess
from pathlib import Path

import pytest

from autoclips import edit, sistema


def _amostras(padrao: str, cortes: set[int] = frozenset()):
    """'2' = duas pessoas lado a lado, '1' = uma pessoa, '0' = ninguém (4 amostras por segundo)."""
    out = []
    for i, ch in enumerate(padrao):
        faces = {"0": [], "1": [(0.5, 2000, 0.45, 0.2)],
                 "2": [(0.28, 2000, 0.5, 0.2), (0.72, 1900, 0.5, 0.2)]}[ch]
        out.append((i / 4.0, faces, i in cortes))
    return out


def test_tela_dividida_por_plano_de_camera():
    # duas pessoas com o detector "piscando" no 1º plano; corte de câmera na amostra 12; uma pessoa no 2º plano
    s = _amostras("221112122121" + "1111111111", cortes={12})
    plano = edit.plano_dividido(s)
    assert plano[:12] == [True] * 12 and plano[12:] == [False] * 10


def test_tela_dividida_ignora_rostos_juntos_ou_pequenos():
    juntos = [(i / 4, [(0.48, 2000, 0.5, 0.2), (0.55, 1900, 0.5, 0.2)], False) for i in range(12)]
    assert not any(edit.plano_dividido(juntos))
    pequeno = [(i / 4, [(0.3, 2000, 0.5, 0.2), (0.7, 300, 0.5, 0.05)], False) for i in range(12)]
    assert not any(edit.plano_dividido(pequeno))


def test_suavizar_tira_trechos_curtos():
    assert edit._suavizar([True, True, False, True, True, True], 2) == [True] * 6
    assert edit._suavizar([False, True, False, False, False], 2) == [False] * 5


def test_trilhas_seguem_cada_pessoa():
    s = _amostras("2212")
    ts, esq, dir_, altura = edit.trilhas_dupla(s, [True] * 4)
    assert esq[0][0] < 0.4 < 0.6 < dir_[0][0] and abs(altura - 0.2) < 0.01


def test_palavras_chave_e_emoji():
    chaves, emojis = edit.mapa_destaques([{"palavra": "Faturamento", "emoji": "📈"}, {"palavra": "de", "emoji": "x"},
                                          {"palavra": "3 milhões", "emoji": "💰"}])
    assert chaves == {"faturamento", "3", "milhoes"} and emojis == {"faturamento": "📈", "3": "💰"}
    assert edit.norm("Milhões!") == "milhoes"


def test_zoom_nos_destaques_e_nos_pulos():
    assert edit.zoom_em(0.5, [], [1.0, 2.0]) == 1.0
    assert edit.zoom_em(1.5, [], [1.0, 2.0]) == 1.07  # entre o 1º e o 2º pulo: aproximado
    assert edit.zoom_em(2.5, [], [1.0, 2.0]) == 1.0
    assert abs(edit.zoom_em(5.6, [5.0], []) - 1.12) < 1e-6  # segurando o zoom da palavra-chave
    assert edit.zoom_em(9.0, [5.0], []) == 1.0
    words = [{"w": "lucro", "s": 1.0, "e": 1.3}, {"w": "lucro", "s": 2.0, "e": 2.3}, {"w": "lucro", "s": 6.0, "e": 6.3}]
    assert edit.tempos_destaque(words, {"lucro"}) == [1.0, 6.0]  # no máximo um a cada 4 s


def test_codificador_por_maquina(monkeypatch):
    monkeypatch.setattr(sistema, "_encoders_ffmpeg", lambda: "h264_videotoolbox h264_nvenc libx264")
    monkeypatch.setattr(sistema, "placa_nvidia", lambda: "NVIDIA GeForce RTX 5060")
    monkeypatch.setattr(sistema, "MAC", False)
    assert sistema.args_codificador("8M")[:2] == ["-c:v", "h264_nvenc"]
    monkeypatch.setattr(sistema, "placa_nvidia", lambda: None)
    assert sistema.codificador() == "libx264"
    monkeypatch.setattr(sistema, "MAC", True)
    assert sistema.codificador() == "h264_videotoolbox"
    assert sistema.codificador("libx264") == "libx264"  # edicao.codificador força


def test_fonte_com_alternativas(tmp_path):
    f = tmp_path / "f.ttf"
    f.write_bytes(b"x")
    assert sistema.fonte("/nao/existe.ttf", (str(f),)) == str(f)
    assert sistema.fonte([str(f)], ()) == str(f)
    assert sistema.fonte("/nao/existe.ttf", ()) is None


@pytest.fixture
def video_teste(tmp_path):
    """Vídeo 640x360 de 3 s com som, gerado pelo ffmpeg."""
    arq = tmp_path / "fonte.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=3",
                    "-f", "lavfi", "-i", "sine=frequency=330:duration=3", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(arq)], check=True)
    return arq


def test_render_tela_dividida_de_verdade(video_teste, tmp_path, cfg, monkeypatch):
    if not sistema.fonte(cfg["edicao"].get("fonte")):
        pytest.skip("sem fonte para a legenda")
    monkeypatch.setattr(edit, "track_faces", lambda *a, **k: _amostras("2" * 12))
    cfg["edicao"]["codificador"] = "libx264"
    words = [{"w": w, "s": i * 0.5, "e": i * 0.5 + 0.4} for i, w in enumerate("o lucro dobrou em seis meses".split())]
    out = tmp_path / "corte.mp4"
    info = edit.render(video_teste, out, 0, 3, words, "GANCHO DE TESTE", cfg, "vertical",
                       destaques=[{"palavra": "lucro", "emoji": "💰"}], pulos=[1.0])
    assert info["layout"] == "dividida" and info["dividida"] == 1.0
    assert edit.probe(out)["w"] == 1080 and edit.probe(out)["h"] == 1920


def test_render_com_zoom_sem_rosto(video_teste, tmp_path, cfg):
    cfg["edicao"]["codificador"] = "libx264"
    out = tmp_path / "longo.mp4"
    words = [{"w": "teste", "s": 0.2, "e": 0.6}]
    info = edit.render(video_teste, out, 0, 3, words, "", cfg, "horizontal", pulos=[1.5])
    assert info["layout"] == "original" and edit.probe(out)["w"] == 1920


def test_miniaturas(video_teste, tmp_path, cfg):
    if not sistema.fonte(cfg["edicao"].get("fonte")):
        pytest.skip("sem fonte")
    minis = edit.miniaturas([(video_teste, 0.0, 3.0)], "Ele vendeu o dobro em três meses", cfg, tmp_path / "corte_7")
    assert len(minis) == 3 and all(Path(m).exists() for m in minis)
    from PIL import Image
    assert Image.open(minis[0]).size == (1280, 720)


@pytest.mark.parametrize("modo", ["python", "ffmpeg"])
def test_render_corta_pausas_na_mesma_passada(video_teste, tmp_path, cfg, modo):
    """Os dois renders cortam o silêncio do meio sem vídeo intermediário (com o ffmpeg desta máquina)."""
    cfg["edicao"].update(codificador="libx264", render=modo)
    words = [{"w": "antes", "s": 0.1, "e": 0.6}, {"w": "lucro", "s": 2.3, "e": 2.8}]
    segs, novas, total = edit.pausas(3.0, words, 0.35)
    assert total < 2.0 and novas[1]["s"] < 1.5  # a palavra depois do silêncio vem para mais cedo
    out = tmp_path / f"corte_{modo}.mp4"
    info = edit.render(video_teste, out, 0, 3, novas, "GANCHO", cfg, "horizontal", segs=segs,
                       destaques=[{"palavra": "lucro", "emoji": "💰"}])
    vinheta = cfg["edicao"]["vinheta"]["segundos"]
    assert edit.probe(out)["w"] == 1920
    assert edit.probe(out)["dur"] == pytest.approx(total + vinheta, abs=0.25)
    assert info["thumb"] and Path(info["thumb"]).exists()


def test_render_ffmpeg_vertical_com_zoom(video_teste, tmp_path, cfg, monkeypatch):
    """Render pelo ffmpeg seguindo o rosto, com zoom na palavra-chave (recorte que muda de tamanho)."""
    monkeypatch.setattr(edit, "track_faces", lambda *a, **k: _amostras("1" * 12))
    cfg["edicao"].update(codificador="libx264", render="ffmpeg", tela_dividida=False)
    cfg["edicao"]["vinheta"] = {"segundos": 0}
    words = [{"w": w, "s": i * 0.5, "e": i * 0.5 + 0.4} for i, w in enumerate("o lucro dobrou em seis meses".split())]
    cmds = edit._comandos_zoom(3.0, 30, {"destaques": [0.5], "pulos": [], "z_max": 1.12, "cy": 0.42}, 1080, 1920)
    assert cmds and "scale@zoom w 1080" in cmds[0] and any("scale@zoom w 1208" in c for c in cmds)
    assert all("crop@zoom w" not in c for c in cmds)  # o tamanho do recorte nunca muda (travava o ffmpeg)
    out = tmp_path / "vertical.mp4"
    info = edit.render(video_teste, out, 0, 3, words, "GANCHO", cfg, "vertical",
                       destaques=[{"palavra": "lucro", "emoji": "💰"}])
    assert info["layout"] == "rosto"
    assert (edit.probe(out)["w"], edit.probe(out)["h"]) == (1080, 1920)
    assert edit.probe(out)["dur"] == pytest.approx(3.0, abs=0.2)


def test_render_ffmpeg_que_falha_refaz_em_python(video_teste, tmp_path, cfg, monkeypatch):
    def quebra(*a, **k):
        raise RuntimeError("filtro desconhecido")
    monkeypatch.setattr(edit, "_render_ffmpeg", quebra)
    cfg["edicao"].update(codificador="libx264", render="ffmpeg")
    out = tmp_path / "reserva.mp4"
    info = edit.render(video_teste, out, 0, 3, [{"w": "teste", "s": 0.2, "e": 0.6}], "", cfg, "horizontal",
                       vinheta=False)
    assert info["layout"] == "original" and edit.probe(out)["dur"] == pytest.approx(3.0, abs=0.2)


def test_opcao_do_filtro_por_versao_do_ffmpeg(monkeypatch):
    monkeypatch.setattr(sistema, "versao_ffmpeg", lambda: 6)
    assert sistema.args_filtro_arquivo("f.txt") == ["-filter_complex_script", "f.txt"]
    monkeypatch.setattr(sistema, "versao_ffmpeg", lambda: 7)
    assert sistema.args_filtro_arquivo("f.txt") == ["-/filter_complex", "f.txt"]


def test_zoom_sem_tremer_e_sem_pular():
    # recorte sempre par e com a mesma proporção: a imagem não treme durante a aproximação
    for i in range(300):
        for W, H in ((1920, 1080), (1080, 1920)):
            cw, ch, x0, y0 = edit._retangulo_zoom(W, H, 1 + 0.12 * i / 300, 0.45)
            assert cw % 2 == ch % 2 == x0 % 2 == y0 % 2 == 0
            assert abs(cw / ch - W / H) < 0.003 and x0 + cw <= W and y0 + ch <= H
    # emendas muito próximas não trocam o zoom (era o "pulando" dos vídeos longos)
    assert edit.espacar_pulos([1.0, 2.0, 2.5, 7.5, 8.0, 14.0], 6.0) == [7.5, 14.0]
    assert edit.espacar_pulos([0.5, 2.0, 2.4, 4.0], 1.5) == [2.0, 4.0]


def test_render_ffmpeg_aproxima_de_verdade(tmp_path, cfg):
    """O zoom pelo ffmpeg aparece no vídeo: um quadrado branco fica maior e continua no centro."""
    import numpy as np
    src = tmp_path / "quadrado.mp4"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x282828:s=1280x720:r=30:d=4",
                    "-f", "lavfi", "-i", "sine=duration=4", "-vf", "drawbox=x=540:y=260:w=200:h=200:c=white:t=fill",
                    "-t", "4", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                    str(src)], check=True)
    cfg["edicao"].update(codificador="libx264", render="ffmpeg", tela_dividida=False)
    cfg["edicao"]["vinheta"] = {"segundos": 0}
    cfg["edicao"]["logo"] = None
    words = [{"w": w, "s": i * 0.5, "e": i * 0.5 + 0.4} for i, w in enumerate("o lucro dobrou em seis meses".split())]
    out = tmp_path / "longo.mp4"
    edit.render(src, out, 0, 4, words, "", cfg, "horizontal", mostrar_gancho=False, vinheta=False,
                destaques=[{"palavra": "lucro", "emoji": "💰"}])
    W, H = edit.probe(out)["w"], edit.probe(out)["h"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-vf", "format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    quadros = np.frombuffer(raw, np.uint8).reshape(-1, H, W)
    larguras = [int((q[int(H * 0.5)] > 150).sum()) for q in quadros]
    antes, perto = larguras[5], max(larguras)
    assert perto > antes * 1.05  # aproximou
    i = larguras.index(perto)
    xs = np.where(quadros[i][int(H * 0.5)] > 150)[0]
    assert abs((xs.min() + xs.max()) / 2 - W / 2) < W * 0.02  # continua no centro
    saltos = [abs(b - a) for a, b in zip(larguras, larguras[1:])]
    assert max(saltos) < antes * 0.05  # sem pulos: cresce aos poucos


@pytest.mark.parametrize("motor", ["python", "ffmpeg"])
def test_render_avisa_o_progresso(video_teste, tmp_path, cfg, motor):
    """O refazer mostra a porcentagem da edição: os dois renders avisam o andamento."""
    cfg["edicao"].update(codificador="libx264", render=motor)
    avisos = []
    edit.acompanhar(lambda f, etapa: avisos.append((round(f, 2), etapa)))
    try:
        edit.render(video_teste, tmp_path / "p.mp4", 0, 3, [{"w": "teste", "s": 0.2, "e": 0.6}], "", cfg,
                    "horizontal", vinheta=False)
    finally:
        edit.acompanhar(None)
    fracs = [f for f, et in avisos if et == "editando"]
    assert fracs and fracs == sorted(fracs) and 0 <= fracs[0] <= fracs[-1] <= 1


# ---------------------------------------------------------------- longos: legenda, tarja
def _palavras(texto, passo=0.4):
    return [{"w": w, "s": i * passo, "e": i * passo + 0.3, "o": 100 + i * passo} for i, w in enumerate(texto.split())]


def test_legenda_documentario_no_horizontal(cfg):
    """No 16:9 a legenda é a frase inteira (até 7 palavras), sem trocar a cada palavra; no vertical não muda."""
    if not sistema.fonte(cfg["edicao"].get("fonte")):
        pytest.skip("sem fonte")
    words = _palavras("o pequeno empregador sente mais o fim da escala porque não tem caixa")
    doc = edit.Captions(words, cfg, edit.ESTILO["horizontal"], [{"palavra": "empregador", "emoji": "👷"}])
    assert doc.doc and not doc.emojis and max(len(b) for b in doc.blocks) == 7
    assert [k for *_, k in doc.estados()] == [-1] * len(doc.blocks)   # um estado por frase
    assert doc.imagem(doc.blocks[0], -1).width == 1920
    pendurada = edit.Captions(_palavras("quem emprega realmente vai sofrer impacto e o resto também sente"),
                              cfg, edit.ESTILO["horizontal"])
    assert [w["w"] for w in pendurada.blocks[0]][-1] == "impacto"      # o "e" foi para a frase seguinte
    assert [w["w"] for w in pendurada.blocks[1]][0] == "e"
    curto = edit.Captions(words, cfg, edit.ESTILO["vertical"])
    assert not curto.doc and max(len(b) for b in curto.blocks) == 3
    assert len(curto.estados()) == len(words)                         # palavra por palavra
    cfg["edicao"]["legenda_horizontal"] = {"estilo": "dinamica"}
    assert not edit.Captions(words, cfg, edit.ESTILO["horizontal"]).doc


@pytest.mark.parametrize("motor", ["python", "ffmpeg"])
def test_tarja_aparece_so_no_tempo_dela(video_teste, tmp_path, cfg, motor):
    if not sistema.fonte(cfg["edicao"].get("fonte")):
        pytest.skip("sem fonte")
    cfg["edicao"].update(codificador="libx264", render=motor)
    cfg["edicao"]["logo"] = {}
    out = tmp_path / "t.mp4"
    edit.TARJA_S, antes = 1.0, edit.TARJA_S
    try:
        edit.render(video_teste, out, 0, 3, [{"w": "oi", "s": 0.1, "e": 0.3}], "", cfg, "horizontal",
                    vinheta=False, tarja=("Olivia Carneiro", "no Flow", 1.0))
    finally:
        edit.TARJA_S = antes
    img_t, x, y = edit.imagem_tarja(cfg, "horizontal", "Olivia Carneiro", "no Flow")

    def recorte(t):  # a área da tarja num quadro do vídeo pronto
        png = tmp_path / f"q{t}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(out), "-frames:v", "1",
                        "-vf", f"crop={img_t.width}:{img_t.height}:{x}:{y}", str(png)], check=True)
        from PIL import Image
        import numpy as np
        return np.asarray(Image.open(png).convert("RGB")).astype(int)
    import numpy as np
    fora, dentro = recorte(0.4), recorte(1.5)
    assert np.abs(dentro - fora).mean() > 20     # a tarja mudou a imagem só no tempo dela


def test_tarja_da_parte_so_com_nome_e_tempo_certos():
    from autoclips.pipeline import _tarja_da_parte
    words = [{"w": "eu", "s": 2.0, "e": 2.3, "o": 6950.7}, {"w": "acho", "s": 2.4, "e": 2.8, "o": 6951.1}]
    p = {"inicio": 6933.5, "fim": 7232.6}
    pod = {"nome": "Flow"}
    c = {"quem_fala_s": 6950.7}
    assert _tarja_da_parte(c, "Olivia Carneiro", False, p, words, pod, False) == ("Olivia Carneiro", "no Flow", 2.0)
    assert _tarja_da_parte(c, "", False, p, words, pod, False) is None                 # sem nome
    assert _tarja_da_parte(c, "Olivia Carneiro", False, p, words, pod, True) is None   # já apareceu
    assert _tarja_da_parte({"quem_fala_s": 0}, "Olivia", False, p, words, pod, False) is None  # IA sem certeza
    assert _tarja_da_parte({}, "Flávio Augusto", True, p, words, pod, False) == ("Flávio Augusto", "no Flow", 0.3)


# ---------------------------------------------------------------- curtos: palavra maior, efeito no gancho
def test_palavra_ativa_maior_sem_mudar_as_linhas(cfg):
    if not sistema.fonte(cfg["edicao"].get("fonte")):
        pytest.skip("sem fonte")
    import numpy as np
    words = _palavras("o lucro dobrou")
    est = edit.ESTILO["vertical"]
    cfg["edicao"]["palavra_ativa_escala"] = 1.0
    normal = edit.Captions(words, cfg, est)
    cfg["edicao"]["palavra_ativa_escala"] = 1.12
    maior = edit.Captions(words, cfg, est)
    assert maior.faixa > normal.faixa                      # folga em cima para a palavra maior
    a = np.asarray(maior.imagem(maior.blocks[0], 1))[..., 3]
    b = np.asarray(normal.imagem(normal.blocks[0], 1))[..., 3]
    alt = lambda m: np.nonzero(m.any(axis=1))[0]
    assert (alt(a)[-1] - alt(a)[0]) > (alt(b)[-1] - alt(b)[0])   # a palavra dita ficou mais alta
    assert a[0].sum() == 0                                  # nada cortado na borda de cima
    # a mesma linha de base: o fim do texto (a base) fica na mesma distância do fim da imagem
    assert abs((a.shape[0] - alt(a)[-1]) - (b.shape[0] - alt(b)[-1])) <= 3
    # documentário (horizontal) não usa a palavra maior
    assert edit.Captions(words, cfg, edit.ESTILO["horizontal"]).faixa == 0


def _pcm(video):
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-f", "f32le", "-ac", "1", "-ar", "48000", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, dtype=np.float32)


def _diferenca(a, b, ini, fim):
    """Volume (RMS) da diferença entre dois áudios num intervalo: o que um tem a mais que o outro."""
    import numpy as np
    x, y = _pcm(a), _pcm(b)
    n = min(len(x), len(y))
    d = (x[:n] - y[:n])[int(ini * 48000):int(fim * 48000)]
    return float(np.sqrt(np.mean(d ** 2)))


@pytest.mark.parametrize("motor", ["python", "ffmpeg"])
def test_efeito_quando_o_gancho_entra(video_teste, tmp_path, cfg, motor, monkeypatch):
    if not sistema.fonte(cfg["edicao"].get("fonte")):
        pytest.skip("sem fonte")
    monkeypatch.setattr(edit, "track_faces", lambda *a, **k: _amostras("1" * 12))  # uma pessoa no meio
    cfg["edicao"].update(codificador="libx264", render=motor, logo={})
    words = [{"w": "oi", "s": 0.1, "e": 0.3}]
    cfg["edicao"]["efeito_gancho"] = 0
    sem = tmp_path / "sem.mp4"
    edit.render(video_teste, sem, 0, 3, words, "GANCHO", cfg, "vertical", vinheta=False)
    cfg["edicao"]["efeito_gancho"] = 0.25
    com = tmp_path / "com.mp4"
    edit.render(video_teste, com, 0, 3, words, "GANCHO", cfg, "vertical", vinheta=False)
    # o whoosh está no começo e só no começo (depois a diferença é só o ruído da codificação)
    assert _diferenca(com, sem, 0.05, 0.6) > 5 * _diferenca(com, sem, 1.5, 2.5)
    assert abs(edit.probe(com)["dur"] - edit.probe(sem)["dur"]) < 0.1
    # sem gancho (ex.: 2ª parte) não tem efeito
    sem_gancho = tmp_path / "sg.mp4"
    edit.render(video_teste, sem_gancho, 0, 3, words, "", cfg, "vertical", vinheta=False)
    assert _diferenca(sem_gancho, sem, 0.05, 0.6) < 0.2 * _diferenca(com, sem, 0.05, 0.6)


@pytest.mark.parametrize("motor", ["python", "ffmpeg"])
def test_cartao_de_numero_aparece_no_tempo(tmp_path, cfg, motor, monkeypatch):
    if not sistema.fonte(cfg["edicao"].get("fonte")):
        pytest.skip("sem fonte")
    import numpy as np
    from PIL import Image
    fonte = tmp_path / "f.mp4"   # 8 s: o gancho some aos 3,5 s e o cartão entra aos 5 s
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=0x404040:s=640x360:r=30:d=8",
                    "-f", "lavfi", "-i", "sine=frequency=330:duration=8", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(fonte)], check=True)
    monkeypatch.setattr(edit, "track_faces", lambda *a, **k: _amostras("1" * 32))
    cfg["edicao"].update(codificador="libx264", render=motor, logo={}, efeito_gancho=0)
    out = tmp_path / "c.mp4"
    edit.render(fonte, out, 0, 8, [{"w": "oi", "s": 0.1, "e": 0.3}], "GANCHO", cfg, "vertical", vinheta=False,
                cartoes=[("90% quebram", 5.0)])
    img, x, y = edit.imagem_cartao(cfg, "vertical", "90% quebram")

    def amarelo(t):
        png = tmp_path / f"q{t}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(out), "-frames:v", "1", "-vf",
                        f"crop={img.width - 40}:{img.height - 30}:{x + 20}:{y + 15}", str(png)], check=True)
        a = np.asarray(Image.open(png).convert("RGB")).astype(int)
        return float(((a[..., 0] > 200) & (a[..., 1] > 170) & (a[..., 2] < 90)).mean())
    assert amarelo(6.0) > 0.5 and amarelo(4.2) < 0.1         # só no tempo do cartão
