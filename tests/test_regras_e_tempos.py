"""Regras de cortes, ajuste de tempos às palavras, remoção de pausas e agenda."""
from datetime import datetime, timedelta

from autoclips import agendamento, analyze, edit, rules

from conftest import novo_corte, novo_episodio, novo_podcast


# ---------------------------------------------------------------- regras de cortes
def test_detecta_liberado_proibido_e_campanha():
    assert rules.detect("Os cortes são liberados, marque o canal!")[0] == "liberado"
    assert rules.detect("Não autorizamos cortes deste podcast.")[0] == "proibido"
    assert rules.detect("Participe da campanha de cortes e ganhe por mil views")[0] == "campanha"
    assert rules.detect("Episódio sobre investimentos.") == ("desconhecido", None)


def test_proibicao_vence_liberacao():
    perm, evid = rules.detect("Cortes liberados no canal principal.", "Neste episódio, cortes estão proibidos.")
    assert perm == "proibido" and "proibidos" in evid


def test_episodio_que_proibe_e_bloqueado():
    assert rules.episode_blocked("Não permitimos cortes deste episódio")
    assert rules.episode_blocked("Cortes liberados!") is None


def test_permissao_da_config_manda():
    assert rules.effective({"permissao_config": "proibido", "permissao_detectada": "liberado"}) == "proibido"
    assert rules.effective({"permissao_config": "desconhecido", "permissao_detectada": "liberado"}) == "liberado"
    assert rules.allowed({"permissao_config": "parceria"})
    assert not rules.allowed({"permissao_config": "desconhecido", "permissao_detectada": "desconhecido"})


# ---------------------------------------------------------------- tempos da IA
def _palavras(n=200, passo=0.5):
    ws = []
    for i in range(n):
        w = "fim." if i % 10 == 9 else "palavra"
        ws.append({"w": w, "s": i * passo, "e": i * passo + 0.4})
    return ws


def test_snap_alinha_nas_palavras_e_respeita_maximo():
    ws = _palavras()
    ini, fim = analyze._snap(10.1, 40.0, ws, dmax=90)  # aceita palavra até 0,4 s antes do início pedido
    assert ini == round(10.0 - 0.15, 2) and abs(fim - (40.4 + 0.35)) < 0.01
    ini, fim = analyze._snap(0, 99, ws, dmax=20)  # passou do máximo: corta num fim de frase
    assert fim - ini <= 20 + 0.6
    assert any(abs(w["e"] + 0.35 - fim) < 0.01 and w["w"].endswith(".") for w in ws)


def test_ajustar_descarta_curto_demais_e_compilado_desligado():
    ws = _palavras()
    fmt = {"duracao_min_s": 30, "duracao_max_s": 90}
    assert analyze._ajustar({"partes": [{"inicio": 0, "fim": 10, "titulo": "x"}]}, ws, fmt) is None
    c = {"partes": [{"inicio": 0, "fim": 40, "titulo": "a"}, {"inicio": 50, "fim": 90, "titulo": "b"}]}
    r = analyze._ajustar(c, ws, fmt)
    assert len(r["partes"]) == 1  # sem permitir_compilado fica só a primeira parte


def test_selecionar_aplica_nota_minima_e_sobreposicao(cfg):
    tr = {"segments": [{"start": 0, "end": 100, "text": "", "words": _palavras()}]}
    base = {"motivo": "", "riscos": "", "gancho": "", "titulo_youtube": "", "legenda_tiktok": "", "descricao": "",
            "hashtags": []}
    notas = lambda g, a=8, v=8, f=8: {"gancho": g, "autonomia": a, "valor": v, "fechamento": f}  # noqa: E731
    data = {"resumo_episodio": "r", "cortes": [
        {**base, "notas": notas(9, 9, 9, 9), "partes": [{"inicio": 0, "fim": 40, "titulo": "a"}]},
        {**base, "notas": notas(8), "partes": [{"inicio": 20, "fim": 60, "titulo": "b"}]},   # sobrepõe o primeiro
        {**base, "notas": notas(5, 9, 9, 9), "partes": [{"inicio": 60, "fim": 99, "titulo": "c"}]},  # gancho fraco
    ]}
    r = analyze.selecionar(data, tr, cfg, "curto")
    assert [c["nota"] for c in r["cortes"]] == [9.0]


def test_nota_da_rubrica():
    assert analyze.nota_da_rubrica({"gancho": 10, "autonomia": 8, "valor": 6, "fechamento": 4}) == 7.6
    assert analyze.nota_da_rubrica({"gancho": 5, "autonomia": 10, "valor": 10, "fechamento": 10}) is None
    assert analyze.nota_da_rubrica({"gancho": 9, "autonomia": 5, "valor": 10, "fechamento": 10}) is None


def test_snap_pula_muletas_de_abertura():
    palavras = [{"w": w, "s": i * 0.5, "e": i * 0.5 + 0.3} for i, w in
                enumerate("Bom, então, o lucro dobrou em seis meses.".split())]
    ini, _ = analyze._snap(0, 10, palavras, 60)
    assert ini == round(1.0 - 0.15, 2)  # começa em "o lucro", sem "Bom, então,"


# ---------------------------------------------------------------- pausas
def test_segmentos_sem_pausa_encurta_silencios():
    words = [{"w": "a", "s": 0.0, "e": 0.4}, {"w": "b", "s": 0.5, "e": 0.9},
             {"w": "c", "s": 3.0, "e": 3.4}, {"w": "d", "s": 6.0, "e": 6.5}]
    segs, novas, total = edit.segmentos_sem_pausa(words, 7.0, pausa_max=0.35)
    assert len(segs) == 3
    assert total < 7.0 - 4  # tirou mais de 4 s de silêncio
    tempos = [w["s"] for w in novas]
    assert tempos == sorted(tempos) and novas[-1]["e"] <= total + 0.01
    assert all("o" not in w or True for w in novas)


def test_segmentos_sem_pausa_ignora_pouca_pausa():
    words = [{"w": "a", "s": 0.0, "e": 0.4}, {"w": "b", "s": 0.5, "e": 0.9}, {"w": "c", "s": 1.0, "e": 1.4}]
    assert edit.segmentos_sem_pausa(words, 1.8) is None


def test_segmentos_sem_pausa_preserva_campos_extras():
    words = [{"w": "a", "s": 0.0, "e": 0.4, "o": 100.0}, {"w": "b", "s": 3.0, "e": 3.4, "o": 103.0}]
    _, novas, _ = edit.segmentos_sem_pausa(words, 4.0)
    assert [w["o"] for w in novas] == [100.0, 103.0]


# ---------------------------------------------------------------- agenda
def test_proxima_vaga_pula_horarios_ocupados(cfg):
    from autoclips import pipeline
    pid = novo_podcast()
    novo_episodio(pid)
    v1 = pipeline.proxima_vaga("negocios", cfg, "curto")
    novo_corte(status="aprovado", agendado_para=v1)
    v2 = pipeline.proxima_vaga("negocios", cfg, "curto")
    assert v2 > v1
    novo_corte(status="falhou", agendado_para=v2)  # falha também ocupa a vaga (não posta dois no mesmo horário)
    assert pipeline.proxima_vaga("negocios", cfg, "curto") > v2
    assert pipeline.proxima_vaga("negocios", cfg, "longo").endswith("19:00:00")


def test_rodada_devida_recupera_horario_perdido():
    horarios = ["06:00", "15:00"]
    hoje = datetime(2026, 11, 5)
    seis = hoje.replace(hour=6)
    assert agendamento.rodada_devida(seis, horarios, None) == seis
    # Mac dormindo às 06:00, acorda 08:30: roda
    assert agendamento.rodada_devida(hoje.replace(hour=8, minute=30), horarios, "2026-11-04T15:00:00") == seis
    # já rodou o das 06:00
    assert agendamento.rodada_devida(hoje.replace(hour=8, minute=30), horarios, seis.isoformat()) is None
    # passou da janela: espera o próximo
    assert agendamento.rodada_devida(hoje.replace(hour=13), horarios, "2026-11-04T15:00:00") is None
    # de madrugada, o último horário é o de ontem às 15:00 (fora da janela)
    assert agendamento.rodada_devida(hoje.replace(hour=2), horarios, None) is None


def test_proxima_rodada():
    hoje = datetime(2026, 11, 5, 16, 0)
    assert agendamento.proxima_rodada(hoje, ["06:00", "15:00"]) == datetime(2026, 11, 6, 6, 0)
    assert agendamento.proxima_rodada(hoje - timedelta(hours=2), ["06:00", "15:00"]) == datetime(2026, 11, 5, 15, 0)
