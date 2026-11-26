"""Grava mudanças no config.yaml mantendo os comentários e o resto do arquivo como está.

Usado por Ajustes → Nichos (criar e editar nicho) e pelos horários de rodada e de postagem.
Antes de gravar, guarda uma cópia em data/config-backups/ (as 20 mais recentes).
"""
from __future__ import annotations

import os
import re
import shutil
from datetime import datetime

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq
from ruamel.yaml.scalarstring import DoubleQuotedScalarString

from .config import CONFIG_PATH, DATA, ROOT, log

ID_NICHO = re.compile(r"^[a-z][a-z0-9_]{1,30}$")
HORARIO = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
FORMATOS = ("curto", "longo")


def _yaml() -> YAML:
    y = YAML()
    y.preserve_quotes = True
    y.width = 4096
    y.indent(mapping=2, sequence=4, offset=2)
    return y


def _ler():
    y = _yaml()
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return y, y.load(f)


def _salvar(y: YAML, dados):
    pasta = DATA / "config-backups"
    pasta.mkdir(parents=True, exist_ok=True)
    shutil.copy2(CONFIG_PATH, pasta / f"config-{datetime.now():%Y%m%d-%H%M%S-%f}.yaml")
    for velho in sorted(pasta.glob("config-*.yaml"))[:-20]:
        velho.unlink(missing_ok=True)
    tmp = CONFIG_PATH.with_suffix(".yaml.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        y.dump(dados, f)
    tmp.replace(CONFIG_PATH)


def _seq(valores, fluxo: bool = False, aspas: bool = False) -> CommentedSeq:
    s = CommentedSeq([DoubleQuotedScalarString(v) if aspas else v for v in valores])
    if fluxo:
        s.fa.set_flow_style()
    return s


def salvar_nicho(nome: str, descricao: str, buscas: list[str], hashtags: list[str], formatos: list[str],
                 contas: dict[str, str], novo: bool) -> str | None:
    """Cria ou edita um nicho. Devolve uma mensagem de erro, ou None se deu certo."""
    nome = nome.strip()
    if not ID_NICHO.match(nome):
        return "O nome do nicho deve começar com letra e ter só letras minúsculas, números e _ (ex.: financas)."
    descricao = descricao.strip()
    if not descricao:
        return "Escreva a descrição do nicho (o tema do canal)."
    buscas = [b.strip() for b in buscas if b.strip()]
    if not buscas:
        return "Coloque pelo menos uma busca."
    formatos = [f for f in formatos if f in FORMATOS] or ["curto"]
    hashtags = [t if t.startswith("#") else f"#{t}" for t in (h.strip() for h in hashtags) if t.strip("#")]
    y, d = _ler()
    nichos = d.get("nichos")
    if nichos is None:
        nichos = d["nichos"] = CommentedMap()
    if novo and nome in nichos:
        return "Já existe um nicho com esse nome."
    if not novo and nome not in nichos:
        return "Esse nicho não existe no config.yaml."
    n = CommentedMap() if novo else nichos[nome]
    n["descricao"] = descricao
    n["buscas"] = _seq(buscas, aspas=True)
    n["hashtags"] = _seq(hashtags, fluxo=True, aspas=True)
    n["formatos"] = _seq(formatos, fluxo=True)
    c = CommentedMap([("youtube", (contas.get("youtube") or nome).strip()), ("tiktok", (contas.get("tiktok") or nome).strip())])
    c.fa.set_flow_style()
    n["contas"] = c
    if novo:
        n["podcasts"] = CommentedSeq()
        nichos[nome] = n
    _salvar(y, d)
    log.info("config.yaml: nicho %s %s", nome, "criado" if novo else "atualizado")
    return None


def _horarios(lista: list[str]) -> list[str] | str:
    limpos = sorted({h.strip() for h in lista if h.strip()})
    ruins = [h for h in limpos if not HORARIO.match(h)]
    if ruins:
        return f"Horário inválido: {', '.join(ruins)}. Use HH:MM (ex.: 18:00)."
    if not limpos:
        return "Coloque pelo menos um horário."
    return limpos


def definir_horarios_postagem(formato: str, lista: list[str]) -> str | None:
    if formato not in FORMATOS:
        return "Formato desconhecido."
    horas = _horarios(lista)
    if isinstance(horas, str):
        return horas
    y, d = _ler()
    hp = d["agenda"].get("horarios_postagem")
    if not isinstance(hp, dict):  # formato antigo (lista única): vira um por formato
        hp = d["agenda"]["horarios_postagem"] = CommentedMap([("curto", _seq(hp or [], True, True))])
    hp[formato] = _seq(horas, fluxo=True, aspas=True)
    _salvar(y, d)
    log.info("config.yaml: horários de postagem (%s) = %s", formato, ", ".join(horas))
    return None


def definir_horarios_rodada(lista: list[str]) -> str | None:
    horas = _horarios(lista)
    if isinstance(horas, str):
        return horas
    y, d = _ler()
    d["agenda"]["rodar_pipeline_as"] = _seq(horas, fluxo=True, aspas=True)
    _salvar(y, d)
    log.info("config.yaml: rodadas automáticas = %s", ", ".join(horas))
    return None


def definir_brand_kit(legenda_preset: str, layout: str, fundo_pasta: str) -> str | None:
    """Atualiza `edicao.legenda_preset`, `edicao.layout` e `edicao.fundo_pasta` no config.yaml."""
    y, d = _ler()
    ed = d.setdefault("edicao", CommentedMap())
    if legenda_preset:
        ed["legenda_preset"] = legenda_preset
    else:
        ed.pop("legenda_preset", None)
    if layout:
        ed["layout"] = layout
    else:
        ed["layout"] = "auto"
    if fundo_pasta.strip():
        ed["fundo_pasta"] = fundo_pasta.strip()
    else:
        ed.pop("fundo_pasta", None)
    _salvar(y, d)
    log.info("config.yaml: brand kit atualizado (legenda=%s, layout=%s)", legenda_preset or "padrao", layout or "auto")
    return None


def salvar_launcher(nome: str, nicho: str, legenda_preset: str, layout: str, plataformas: list[str]) -> str | None:
    """Cria ou atualiza um Launcher nomeado em `launchers:` no config.yaml."""
    nome = (nome or "").strip()
    if not nome:
        return "Dê um nome ao Launcher."
    y, d = _ler()
    lista = d.get("launchers")
    if not isinstance(lista, list):
        lista = d["launchers"] = CommentedSeq()
    plats = [p for p in (plataformas or []) if p in ("youtube", "tiktok")] or ["youtube", "tiktok"]
    novo = CommentedMap([
        ("nome", nome),
        ("nicho", nicho.strip()),
        ("legenda_preset", legenda_preset.strip()),
        ("layout", layout.strip() or "auto"),
        ("plataformas", _seq(plats, fluxo=True)),
    ])
    for i, item in enumerate(lista):
        if isinstance(item, dict) and item.get("nome") == nome:
            lista[i] = novo
            break
    else:
        lista.append(novo)
    _salvar(y, d)
    log.info("config.yaml: launcher '%s' salvo", nome)
    return None


def remover_launcher(nome: str) -> str | None:
    """Remove um Launcher pelo nome do config.yaml."""
    y, d = _ler()
    lista = d.get("launchers")
    if isinstance(lista, list):
        d["launchers"] = CommentedSeq([it for it in lista if not (isinstance(it, dict) and it.get("nome") == nome)])
        _salvar(y, d)
    return None


def definir_ia(motor_ia: str, modelo_ia: str, base_url: str = "", api_key_env: str = "") -> str | None:
    """Atualiza `motor_ia`, `modelo_ia` e o bloco opcional `ia` no config.yaml."""
    motor = (motor_ia or "auto").strip().lower()
    modelo = (modelo_ia or "").strip()
    if not modelo:
        return "Informe o nome do modelo de IA."
    y, d = _ler()
    d["motor_ia"] = motor
    d["modelo_ia"] = modelo
    ia = d.get("ia")
    if not isinstance(ia, dict):
        ia = CommentedMap()
    if base_url.strip():
        ia["base_url"] = base_url.strip()
    else:
        ia.pop("base_url", None)
    if api_key_env.strip():
        ia["api_key_env"] = api_key_env.strip()
    else:
        ia.pop("api_key_env", None)
    if ia:
        d["ia"] = ia
    elif "ia" in d:
        d.pop("ia", None)
    _salvar(y, d)
    log.info("config.yaml: IA atualizada (motor=%s, modelo=%s)", motor, modelo)
    return None


def salvar_chave_env(var_nome: str, valor: str) -> str | None:
    """Grava ou atualiza uma chave no `.env` e já aplica no processo atual."""
    var_nome = (var_nome or "").strip()
    valor = (valor or "").strip()
    if not var_nome or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", var_nome):
        return "Nome da variável de ambiente inválido."
    if not valor:
        return None
    env_arq = ROOT / ".env"
    linhas = env_arq.read_text(encoding="utf-8").splitlines() if env_arq.exists() else []
    nova_linha = f"{var_nome}={valor}"
    trocou = False
    out = []
    for ln in linhas:
        if ln.strip().startswith(var_nome + "="):
            out.append(nova_linha)
            trocou = True
        else:
            out.append(ln)
    if not trocou:
        out.append(nova_linha)
    env_arq.write_text("\n".join(out) + "\n", encoding="utf-8")
    try:
        env_arq.chmod(0o600)
    except OSError:
        pass
    os.environ[var_nome] = valor
    log.info(".env: chave %s atualizada", var_nome)
    return None


def definir_regras(eps_por_exec: int, nota_min: float, carencia_h: int, idade_max_d: int,
                   dur_min_ep: int, cortar_sozinho: bool, auto_acompanhar: bool) -> str | None:
    """Atualiza `limites.*`, `agenda.cortar_sozinho` e `descoberta.auto_acompanhar_liberados`."""
    y, d = _ler()
    lim = d.setdefault("limites", CommentedMap())
    lim["episodios_por_execucao"] = max(1, min(20, int(eps_por_exec)))
    lim["nota_minima"] = max(1.0, min(10.0, float(nota_min)))
    lim["carencia_horas"] = max(0, min(168, int(carencia_h)))
    lim["idade_maxima_episodio_dias"] = max(1, min(365, int(idade_max_d)))
    lim["duracao_minima_episodio_min"] = max(5, min(120, int(dur_min_ep)))
    d.setdefault("agenda", CommentedMap())["cortar_sozinho"] = bool(cortar_sozinho)
    d.setdefault("descoberta", CommentedMap())["auto_acompanhar_liberados"] = bool(auto_acompanhar)
    _salvar(y, d)
    return None


def definir_publicacao_e_limpeza(yt_modo: str, yt_priv: str, yt_agendar: bool, tt_modo: str,
                                 tt_metricas: bool, canal: str, credito: str,
                                 rej_dias: int, pub_dias: int) -> str | None:
    """Atualiza preferências de publicação (YouTube, TikTok, assinatura) e limpeza de disco."""
    y, d = _ler()
    pub = d.setdefault("publicacao", CommentedMap())
    yt_c = pub.setdefault("youtube", CommentedMap())
    if yt_modo in ("api", "manual"):
        yt_c["modo"] = yt_modo
    if yt_priv in ("public", "unlisted", "private"):
        yt_c["privacidade"] = yt_priv
    yt_c["agendar_no_youtube"] = bool(yt_agendar)
    tt_c = pub.setdefault("tiktok", CommentedMap())
    if tt_modo in ("manual", "rascunho", "direto"):
        tt_c["modo"] = tt_modo
    tt_c["coletar_metricas"] = bool(tt_metricas)
    if canal.strip():
        pub["canal"] = canal.strip()
    if credito.strip():
        pub["credito"] = credito.strip()
    limp = d.setdefault("limpeza", CommentedMap())
    limp["rejeitados_dias"] = max(1, min(365, int(rej_dias)))
    limp["publicados_dias"] = max(1, min(365, int(pub_dias)))
    _salvar(y, d)
    return None


def definir_edicao_avancada(cor_destaque: str, cor_kw: str, palavras_leg: int, escala_ativa: float,
                            remover_pausas: bool, pausa_max: float, zoom: bool, zoom_suave: bool,
                            emoji: bool, cartoes: bool, tarja: bool, baixar_comp: bool,
                            vinheta_s: float, vinheta_curto: str, selo: str, codificador: str) -> str | None:
    """Atualiza parâmetros avançados de legenda, cortes, vinheta e encoder em `edicao`."""
    y, d = _ler()
    ed = d.setdefault("edicao", CommentedMap())
    if re.fullmatch(r"#[0-9a-fA-F]{6}", (cor_destaque or "").strip()):
        ed["cor_destaque"] = cor_destaque.strip().upper()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", (cor_kw or "").strip()):
        ed["cor_palavra_chave"] = cor_kw.strip().upper()
    ed["palavras_por_legenda"] = max(1, min(8, int(palavras_leg)))
    ed["palavra_ativa_escala"] = max(1.0, min(1.5, round(float(escala_ativa), 2)))
    ed["remover_pausas"] = bool(remover_pausas)
    ed["pausa_maxima_s"] = max(0.15, min(2.0, round(float(pausa_max), 2)))
    ed["zoom"] = bool(zoom)
    ed["zoom_suave"] = bool(zoom_suave)
    ed["emoji"] = bool(emoji)
    ed["cartoes"] = bool(cartoes)
    ed["tarja"] = bool(tarja)
    ed["baixar_episodio_completo"] = bool(baixar_comp)
    if codificador in ("auto", "videotoolbox", "nvenc", "libx264"):
        ed["codificador"] = codificador
    vin = ed.setdefault("vinheta", CommentedMap())
    vin["segundos"] = max(0, min(15, round(float(vinheta_s), 1)))
    if vinheta_curto in ("vinheta", "selo"):
        vin["curto"] = vinheta_curto
    if selo.strip():
        vin["selo"] = selo.strip()
    _salvar(y, d)
    return None


def salvar_canal_dark(canal_id: str, nome: str, arroba: str, tema: str,
                      minutos: float, motor_voz: str, i2v_padrao: str) -> str | None:
    """Cria ou atualiza um canal Dark e o modo I2V padrão em `dark` no config.yaml."""
    cid = (canal_id or "").strip().lower()
    if not ID_NICHO.match(cid):
        return "ID do canal Dark deve ter letras minúsculas/números/underline (ex.: meu_canal)."
    y, d = _ler()
    dk = d.setdefault("dark", CommentedMap())
    if i2v_padrao in ("off", "ken_burns", "fal", "replicate"):
        i2v_b = dk.setdefault("i2v", CommentedMap())
        i2v_b["provedor"] = i2v_padrao
    canais = dk.setdefault("canais", CommentedMap())
    c = canais.setdefault(cid, CommentedMap())
    c["nome"] = nome.strip() or cid
    c["canal"] = arroba.strip() or f"@{cid}"
    c["tema"] = tema.strip()
    c["minutos"] = max(1, min(15, round(float(minutos), 1)))
    if motor_voz in ("chatterbox", "kokoro"):
        c["motor_voz"] = motor_voz
    c.setdefault("contas", CommentedMap([("youtube", cid)]))
    c.setdefault("categoria_youtube", "27")
    _salvar(y, d)
    return None
