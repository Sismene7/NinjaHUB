"""AutoClips — cortes de podcast automáticos para YouTube Shorts e TikTok."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PLIST = Path.home() / "Library/LaunchAgents/com.autoclips.plist"
UNIDADE = Path.home() / ".config/systemd/user/autoclips.service"


def _verificar():
    from . import checagens
    from .config import load
    cfg = load()
    print("Verificando instalação:")
    itens = checagens.instalacao(cfg)
    for i in itens:
        marca = "  ✓ " if i["ok"] else ("  ⚠ " if i["aviso"] else "  ✗ ")
        print(marca + i["item"] + ("" if i["ok"] else f"\n      → {i['dica']}"))
    print("\nContas (opcional, só para postar pela API):")
    for c in checagens.contas(cfg):
        print(f"  {c['nicho']:12} {c['plataforma']:8} {c['texto']}")
    ok = all(i["ok"] or i["aviso"] for i in itens)
    print("\nTudo certo para gerar cortes." if ok else "\nCorrija os itens marcados com ✗.")


def _status():
    """Situação da rodada, da fila e da revisão (para o chat responder "como está a rodada?")."""
    from datetime import datetime

    from . import agendamento, db, discover, estado, pipeline, publish, ui
    from .config import load
    cfg = load()
    p = estado.ler_progresso()
    if p:
        if p.get("tipo") == "refazer":
            print(f"Refazendo cortes: {p.get('etapa')}")
        else:
            ep = p.get("ep") or {}
            linha = "Rodada pausada" if pipeline.CONTROLE.pausado else "Rodada em andamento"
            if p.get("tipo") == "compilado":
                linha = p.get("episodio") or "Compilado em andamento"
            elif ep:
                linha += f" — episódio {p.get('ep_n')} de {p.get('ep_total')}: {ep.get('titulo')} ({ep.get('podcast')})"
            print(linha)
            print(f"  etapa: {p.get('etapa')}")
            if p.get("fases"):
                print("  " + " · ".join(f"{f['nome']}: {f['detalhe'] or f['estado']}" for f in p["fases"]))
            if p.get("previsao_fim"):
                print(f"  previsão de término: {ui.quando(p['previsao_fim'])}")
            if estado.parada_pedida():
                print("  vai parar depois deste episódio")
    else:
        prox = agendamento.proxima_rodada(datetime.now(), cfg["agenda"]["rodar_pipeline_as"])
        if prox and cfg["agenda"].get("cortar_sozinho"):
            print(f"Nenhuma rodada em andamento. Próxima rodada automática: {ui.quando(prox)}.")
        elif prox:
            print(f"Nenhuma rodada em andamento. Próxima busca automática: {ui.quando(prox)} "
                  "(você confirma o corte na tela Rodada).")
        else:
            print("Nenhuma rodada em andamento.")
    fila = discover.proximos_episodios(cfg)
    razao = pipeline.razao_processamento()
    if fila:
        total = sum(pipeline.estimativa_s(e, razao) for e in fila)
        print(f"\nPróxima rodada: {len(fila)} episódio(s), cerca de {ui.duracao(total)}")
        for e in fila:
            extra = (" — pausado, continua de onde parou" if e["status"] == "pausado"
                     else " — pedido por você" if e["prioridade"] else "")
            print(f"  · {e['titulo']} ({e['podcast']}){extra}")
    aguardando = db.q("SELECT titulo, libera_em FROM episodios WHERE status = 'aguardando' ORDER BY libera_em")
    if aguardando:
        print(f"\nEsperando a carência: {len(aguardando)}")
        for e in aguardando[:5]:
            print(f"  · {e['titulo']} (libera {ui.quando(e['libera_em'])})")
    n = {r["status"]: r["n"] for r in db.q("SELECT status, COUNT(*) AS n FROM cortes GROUP BY status")}
    from . import alertas
    abertos = alertas.abertos()
    if abertos:
        print(f"\nAlertas ({len(abertos)}):")
        for x in abertos[:5]:
            print(f"  ⚠ {x['texto']}")
    print(f"\nCortes: {n.get('revisar', 0)} para revisar, {n.get('aprovado', 0)} agendados, "
          f"{len(publish.pendencias_manuais())} para você postar, {n.get('falhou', 0)} com falha na publicação, "
          f"{n.get('erro', 0)} com erro na edição.")


def _instalar_agendamento():
    from .config import DATA, ROOT
    exe = Path(sys.executable).parent / "autoclips"
    if sys.platform.startswith("linux"):
        UNIDADE.parent.mkdir(parents=True, exist_ok=True)
        UNIDADE.write_text(f"""[Unit]
Description=AutoClips (tela de revisão e agendador)
After=network-online.target

[Service]
ExecStart={exe} iniciar --sem-navegador
WorkingDirectory={ROOT}
Environment=PATH={Path.home()}/.local/bin:/usr/local/bin:/usr/bin:/bin
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
""")
        subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
        subprocess.run(["systemctl", "--user", "enable", "--now", "autoclips.service"], check=True)
        print("AutoClips vai rodar sozinho sempre que você entrar no computador.\n"
              "Tela de revisão: http://localhost:8765\n"
              "Para rodar mesmo sem você entrar: loginctl enable-linger $USER\n"
              "Para desligar: autoclips remover-agendamento")
        return
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.autoclips</string>
  <key>ProgramArguments</key><array><string>{exe}</string><string>iniciar</string><string>--sem-navegador</string></array>
  <key>WorkingDirectory</key><string>{ROOT}</string>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:{Path.home()}/.local/bin:/usr/bin:/bin</string></dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>{DATA / 'launchd.log'}</string>
  <key>StandardErrorPath</key><string>{DATA / 'launchd.log'}</string>
</dict></plist>
""")
    subprocess.run(["launchctl", "unload", str(PLIST)], capture_output=True)
    subprocess.run(["launchctl", "load", str(PLIST)], check=True)
    print("AutoClips vai rodar sozinho sempre que você ligar o Mac.\n"
          "Tela de revisão: http://localhost:8765\n"
          "Para desligar: autoclips remover-agendamento")


def _remover_agendamento():
    if sys.platform.startswith("linux"):
        subprocess.run(["systemctl", "--user", "disable", "--now", "autoclips.service"], capture_output=True)
        UNIDADE.unlink(missing_ok=True)
        subprocess.run(["systemctl", "--user", "daemon-reload"], capture_output=True)
    else:
        subprocess.run(["launchctl", "unload", str(PLIST)], capture_output=True)
        PLIST.unlink(missing_ok=True)
    print("Agendamento removido.")


def main():
    ap = argparse.ArgumentParser(prog="autoclips", description="Cortes de podcast automáticos")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("iniciar", help="abre a tela de revisão e liga o agendador")
    s.add_argument("--porta", type=int, default=8765)
    s.add_argument("--sem-navegador", action="store_true")
    sub.add_parser("rodar", help="uma rodada agora: procura episódios e corta os melhores")
    sub.add_parser("descobrir", help="só procura podcasts e episódios")
    s = sub.add_parser("processar", help="corta um episódio específico (que você sabe que pode cortar)")
    s.add_argument("url")
    s.add_argument("--nicho", required=True)
    sub.add_parser("status", help="como está a rodada, a fila e a revisão")
    sub.add_parser("parar", help="a rodada em andamento para depois do episódio atual")
    sub.add_parser("pausar", help="pausa a rodada no próximo ponto seguro (continue com: autoclips continuar)")
    sub.add_parser("continuar", help="continua a rodada pausada")
    sub.add_parser("publicar", help="publica os cortes aprovados cujo horário chegou")
    sub.add_parser("limpar", help="apaga vídeos que não serão mais usados")
    sub.add_parser("coletar", help="busca agora os números dos cortes publicados (painel)")
    sub.add_parser("vigiar", help="relê agora a regra de cortes dos podcasts acompanhados")
    s = sub.add_parser("login-youtube", help="conecta o canal do YouTube de um nicho")
    s.add_argument("conta")
    s = sub.add_parser("teste-youtube", help="sobe um corte como não listado só para testar a API")
    s.add_argument("corte", type=int)
    s.add_argument("--privacidade", default="unlisted", choices=["unlisted", "private"])
    s = sub.add_parser("login-tiktok", help="conecta a conta do TikTok de um nicho")
    s.add_argument("conta")
    sub.add_parser("verificar", help="confere se tudo está instalado e configurado")
    sub.add_parser("instalar-agendamento", help="liga o AutoClips sozinho ao iniciar o computador")
    sub.add_parser("remover-agendamento")
    s = sub.add_parser("benchmark", help="mede a velocidade desta máquina com um episódio fixo")
    s.add_argument("--repeticoes", type=int, default=3)
    s.add_argument("--com-ia", action="store_true", help="mede também a análise da IA (à parte)")
    s.add_argument("--maquina", help="nome da máquina no resultado (padrão: mac ou pc-linux)")
    s.add_argument("--simultaneos", type=int, help="cortes editados ao mesmo tempo (padrão: config.yaml)")
    sub.add_parser("benchmark-relatorio", help="junta os resultados e gera benchmark/relatorio.md")
    s = sub.add_parser("dark", help="protótipo: vídeo de canal dark (roteiro, voz local, cenas, trilha)")
    s.add_argument("tema", nargs="?", default="", help="tema do vídeo")
    s.add_argument("--minutos", type=float, default=5)
    s.add_argument("--motor-voz", default="chatterbox", choices=["chatterbox", "kokoro"])
    s.add_argument("--voz", default="", help="chatterbox: um .wav de 10–20 s para imitar (ex.: sua voz); "
                                             "kokoro: pm_alex, pm_santa ou pf_dora")
    s.add_argument("--velocidade", type=float, default=1.0)
    s.add_argument("--fontes", help="arquivo .txt com a pesquisa (fatos) para o roteiro")
    s.add_argument("--roteiro", help="refaz o vídeo a partir de um roteiro.json já escrito (pode editar antes)")
    s.add_argument("--canal", default="@canaldark")
    a = ap.parse_args()

    from . import config  # noqa: F401  (carrega .env e cria pastas)
    if a.cmd == "iniciar":
        from .app import iniciar
        iniciar(a.porta, not a.sem_navegador)
    elif a.cmd == "rodar":
        from .pipeline import rodar
        if not rodar(cortar=True):
            print("Já existe uma rodada em andamento (pela tela ou pelo agendamento). Acompanhe com: autoclips status")
    elif a.cmd == "descobrir":
        from .pipeline import buscar
        if not buscar(config.load()):
            print("Já existe uma busca em andamento.")
    elif a.cmd == "processar":
        from .pipeline import enfileirar_url, rodar
        cfg = config.load()
        r = enfileirar_url(a.url, a.nicho, cfg, confirmo=True)
        print(r["msg"])
        if r["ok"] and r.get("pronto") and not rodar(cfg, descobrir_podcasts=False, so_prioritarios=True):
            print("Há uma rodada em andamento: ela corta este episódio em seguida.")
        if not r["ok"]:
            sys.exit(1)
    elif a.cmd == "status":
        _status()
    elif a.cmd == "parar":
        from . import estado
        if estado.ocupada("rodada"):
            estado.pedir_parada(True)
            print("A rodada vai parar depois do episódio atual. Os cortes já feitos ficam.")
        else:
            print("Nenhuma rodada em andamento.")
    elif a.cmd in ("pausar", "continuar"):
        from . import estado
        from .pipeline import CONTROLE
        if not estado.ocupada("rodada"):
            print("Nenhuma rodada em andamento.")
        else:
            getattr(CONTROLE, a.cmd)()
            print("A rodada pausa no próximo ponto seguro." if a.cmd == "pausar" else "A rodada continua.")
    elif a.cmd == "publicar":
        from .publish import publicar_pendentes
        n = publicar_pendentes()
        print(f"{n} corte(s) enviados." if n else "Nada para publicar agora (ou outra publicação em andamento).")
    elif a.cmd == "limpar":
        from . import limpeza, ui
        r = limpeza.limpar(config.load())
        print(f"{r['arquivos']} arquivo(s) apagados, {ui.tamanho(r['bytes'])} liberados.")
    elif a.cmd == "coletar":
        from . import estado, metricas
        from .db import now
        r = metricas.coletar(config.load())
        estado.put("ultima_coleta", now())
        print(f"Números coletados: {r['youtube']} vídeo(s) do YouTube, {r['tiktok']} do TikTok.")
        for aviso in r["avisos"]:
            print("  ⚠ " + aviso)
    elif a.cmd == "vigiar":
        from . import estado, vigia
        from .db import now
        r = vigia.checar_regras(config.load())
        estado.put("ultima_vigia", now())
        print(f"Regras relidas: {r['lidos']} podcast(s), {r['pausados']} pausado(s), {r['falhas']} falha(s).")
    elif a.cmd == "login-youtube":
        from .publish import youtube_login
        youtube_login(a.conta)
    elif a.cmd == "teste-youtube":
        from .publish import youtube_teste
        youtube_teste(a.corte, a.privacidade)
    elif a.cmd == "login-tiktok":
        from .publish import tiktok_login
        tiktok_login(a.conta)
    elif a.cmd == "verificar":
        _verificar()
    elif a.cmd == "instalar-agendamento":
        _instalar_agendamento()
    elif a.cmd == "remover-agendamento":
        _remover_agendamento()
    elif a.cmd == "benchmark":
        from .benchmark import rodar_benchmark
        rodar_benchmark(a.repeticoes, a.com_ia, a.maquina, a.simultaneos)
    elif a.cmd == "benchmark-relatorio":
        from .benchmark import gerar_relatorio
        gerar_relatorio()
    elif a.cmd == "dark":
        from pathlib import Path

        from .dark.montar import produzir
        config.setup_logging()
        if not a.tema and not a.roteiro:
            ap.error("diga o tema ou --roteiro <arquivo>")
        fontes = Path(a.fontes).read_text(encoding="utf-8") if a.fontes else ""
        print(produzir(a.tema, config.load(), a.minutos, a.voz, a.velocidade, fontes,
                       Path(a.roteiro) if a.roteiro else None, a.canal, a.motor_voz))
