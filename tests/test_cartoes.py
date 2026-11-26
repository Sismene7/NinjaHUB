"""Cartões de número dos curtos: a conferência só aceita número que foi dito ali."""
from autoclips import cartoes, edit


def _w(texto, ini=100.0, passo=0.4):
    return [{"w": w, "s": ini + i * passo, "e": ini + i * passo + 0.3} for i, w in enumerate(texto.split())]


def test_le_numeros_com_algarismo_e_por_extenso():
    falados = dict(cartoes.numeros_na_fala(_w("eram 6 ,7 trabalhadores e hoje são noventa por cento em dois mil e vinte")))
    assert "67" in falados and "90" in falados and "2020" in falados
    milhoes = [d for d, _ in cartoes.numeros_na_fala(_w("faturou quatro milhões no ano"))]
    assert "4" in milhoes and "4000000" in milhoes          # a tela escreve "4 milhões"
    assert [d for d, _ in cartoes.numeros_na_fala(_w("vinte e cinco anos"))] == ["25"]
    assert cartoes.digitos("R$ 4,2 bi e 90%") == ["42", "90"]
    # dois números seguidos não viram um só (caso real: "60 % de presença ... para 90%, 93%")
    seguidos = [d for d, _ in cartoes.numeros_na_fala(_w("de 60 % de presença para 90%, 93%. então"))]
    assert seguidos == ["60", "90", "93"]
    assert [d for d, _ in cartoes.numeros_na_fala(_w("eram 6, 7 por idoso"))] == ["67"]


def test_conferir_aceita_so_numero_dito_perto():
    words = _w("noventa por cento das empresas quebram em 5 anos e o resto sobrevive")
    ok = cartoes.conferir([{"texto": "90% quebram em 5 anos", "tempo": 100.0}], words)
    assert ok == [{"texto": "90% quebram em 5 anos", "o": 100.0}]
    # número que ninguém disse: fora
    assert cartoes.conferir([{"texto": "80% quebram", "tempo": 100.0}], words) == []
    # número dito, mas longe do instante indicado: fora
    assert cartoes.conferir([{"texto": "90% quebram", "tempo": 140.0}], words) == []
    # sem número: não é cartão
    assert cartoes.conferir([{"texto": "quase todas quebram", "tempo": 100.0}], words) == []
    # no máximo 2, a 3 s um do outro
    longo = _w("10 anos 20 anos 30 anos 40 anos", passo=2.0)
    sug = [{"texto": f"{n} anos", "tempo": 100.0 + i * 4} for i, n in enumerate((10, 20, 30, 40))]
    assert len(cartoes.conferir(sug, longo)) == 2


def test_janelas_nao_brigam_com_gancho_nem_selo():
    j = edit.janelas_cartoes([("A 1", 2.5), ("B 2", 10.0), ("C 3", 28.0)], dur=30.0, gancho_ate=3.5, selo_de=27.5)
    assert [t for t, *_ in j] == ["A 1", "B 2"]               # C bate no selo do fim
    assert j[0][1] == 3.7                                     # A adiado para depois do gancho
    assert edit.janelas_cartoes([("A 1", 0.5)], 30.0, 3.5, None) == []   # adiaria demais: sai
    assert len(edit.janelas_cartoes([("A 1", 10.0), ("B 2", 11.0)], 30.0, 3.5, None)) == 1  # nunca dois juntos
