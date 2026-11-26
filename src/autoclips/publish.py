"""Publicação no YouTube e no TikTok. Só publica cortes que você aprovou.

Segurança contra post duplicado:
- só uma publicação roda por vez, mesmo entre a tela e o terminal (trava em arquivo);
- cada corte é marcado como "publicando" antes do envio, e o resultado de cada
  plataforma é salvo assim que ela termina.

Falhas: espera 5 min e depois 30 min antes de tentar de novo. Depois de 3 tentativas
(ou de um erro que não melhora tentando, como conta não conectada), o corte fica
como "falhou" e aparece em Postar com o botão "Tentar de novo".
"""
from __future__ import annotations

import json
import os
import re
import shutil
import time
import traceback
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

import requests

from . import db, estado, sistema
from .config import EXPORTS_DIR, SECRETS, load, log

MAX_TENTATIVAS = 3
ESPERA_MIN = [5, 30]  # minutos antes da 2ª e da 3ª tentativa
NOME_PLAT = {"youtube": "YouTube", "tiktok": "TikTok"}


class ErroDefinitivo(RuntimeError):
    """Erro que não melhora tentando de novo (conta não conectada, configuração faltando)."""


# ================================================================ texto
def montar_textos(c: dict, cfg: dict) -> dict:
    ep = db.one("SELECT e.*, p.nome AS podcast FROM episodios e JOIN podcasts p ON p.id = e.podcast_id"
                " WHERE e.id = ?", c["episodio_id"]) or {}
    nicho = cfg["nichos"].get(c["nicho"], {})
    tags = json.loads(c["hashtags"] or "[]")
    tags = list(dict.fromkeys(tags + nicho.get("hashtags", [])))[:10]
    credito = cfg["publicacao"]["credito"].format(podcast=ep.get("podcast", ""), link=ep.get("url", ""))
    formato = c.get("formato") or "curto"
    if formato == "compilado":  # crédito de cada episódio usado, na ordem em que aparecem
        ids = list(dict.fromkeys(p.get("episodio") for p in json.loads(c["partes"] or "[]") if p.get("episodio")))
        eps = [db.one("SELECT e.*, p.nome AS podcast FROM episodios e JOIN podcasts p ON p.id = e.podcast_id"
                      " WHERE e.id = ?", i) for i in ids]
        credito = "🎙️ Trechos de:\n" + "\n".join(f"• {e['podcast']}: {e['url']}" for e in eps if e)
    longo = formato in ("longo", "compilado")
    cap = ""
    if longo:
        from .pipeline import capitulos
        cap = capitulos(c)
    pergunta, opcoes = _comentario(c)
    campos = {"credito": credito, "descricao": (c.get("descricao") or "").strip(),
              "capitulos": f"Capítulos:\n{cap}" if cap else "", "hashtags": " ".join(tags),
              "legenda": (c.get("legenda_tiktok") or "").strip(), "canal": cfg["publicacao"].get("canal", ""),
              "pergunta": pergunta, "produto": produto_texto(c, cfg),
              "opcoes": ("\n".join(f"{NUMEROS[i]} {o}" for i, o in enumerate(opcoes)) + "\n\nResponde com o número 👇")
              if opcoes else ""}
    modelos = {**MODELOS, **(cfg["publicacao"].get("modelos") or {})}
    yt_desc = _preencher(modelos["descricao_longo" if longo else "descricao_curto"], campos)
    tk = _preencher(modelos["legenda_tiktok"], campos)
    comentario = _preencher(modelos["comentario_fixado"], campos) if pergunta else ""
    return {"titulo": c["titulo_youtube"][:100], "descricao_youtube": yt_desc[:4900], "tags": tags,
            "legenda_tiktok": tk[:2200], "comentario_fixado": comentario[:1200], "longo": longo,
            "miniatura": miniatura_escolhida(c)}


NUMEROS = ["1️⃣", "2️⃣", "3️⃣"]
# usados quando o config.yaml não tem `publicacao.modelos`
MODELOS = {
    "descricao_curto": "{credito}\n\n{descricao}\n\n{hashtags} #shorts",
    "descricao_longo": "{credito}\n\n{descricao}\n\n{capitulos}\n\n{hashtags}",
    "legenda_tiktok": "{legenda}\n\n{credito}\n{hashtags}",
    "comentario_fixado": "{pergunta}\n\n{opcoes}\n\n{credito}",
}


def _comentario(c: dict) -> tuple[str, list[str]]:
    """Pergunta e opções do comentário fixado. Cortes antigos (sem a coluna) usam a pergunta da legenda."""
    d = json.loads(c.get("comentario") or "{}")
    pergunta, opcoes = (d.get("pergunta") or "").strip(), d.get("opcoes") or []
    if not pergunta:
        frases = re.findall(r"[^.!?\n]*\?", c.get("legenda_tiktok") or "")
        pergunta = frases[-1].strip() if frases else ""
    if pergunta and not opcoes and not pergunta.endswith("👇"):
        pergunta += " 👇"
    return pergunta, opcoes


def _fala_do_corte(c: dict) -> str:
    """Texto falado no corte (transcrição entre início e fim; compilado: cada parte no seu episódio)."""
    from .config import EPISODES_DIR
    partes = json.loads(c.get("partes") or "[]") or [{"inicio": c["inicio"], "fim": c["fim"]}]
    trs, falas = {}, [c.get("titulo_youtube") or "", c.get("descricao") or ""]
    for p in partes:
        ep = p.get("episodio") or c["episodio_id"]
        if ep not in trs:
            arq = EPISODES_DIR / ep / "transcricao.json"
            trs[ep] = json.loads(arq.read_text(encoding="utf-8"))["segments"] if arq.exists() else []
        falas += [s["text"] for s in trs[ep] if s["end"] > p["inicio"] and s["start"] < p["fim"]]
    return " ".join(falas)


def produto_citado(c: dict, cfg: dict) -> dict | None:
    """Pergunta ao Garimpo (../garimpo) qual produto do nicho é citado na fala. Guarda em cortes.produto."""
    if c.get("produto") is not None:
        return json.loads(c["produto"]) or None
    g = cfg.get("garimpo") or {}
    nicho = (cfg["nichos"].get(c["nicho"]) or {}).get("garimpo_nicho")
    pasta = (Path(__file__).resolve().parents[2] / g.get("pasta", "")).resolve() if g.get("pasta") else None
    if not nicho or not pasta or not (pasta / "pyproject.toml").exists() or not shutil.which("uv"):
        return None
    import subprocess
    try:
        r = subprocess.run(["uv", "run", "-q", "--project", str(pasta), "garimpo", "sugerir", "--nicho", nicho],
                           input=_fala_do_corte(c), capture_output=True, text=True, timeout=120)
        prod = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else None
    except Exception as e:  # Garimpo fora do ar não pode travar a revisão
        log.warning("Garimpo: não consegui sugerir produto para o corte %s: %s", c.get("id"), e)
        return None
    if r.returncode != 0:
        log.warning("Garimpo: erro no corte %s: %s", c.get("id"), r.stderr[-300:])
        return None
    db.run("UPDATE cortes SET produto = ? WHERE id = ?", json.dumps(prod or {}, ensure_ascii=False), c["id"])
    c["produto"] = json.dumps(prod or {}, ensure_ascii=False)
    return prod


def produto_texto(c: dict, cfg: dict) -> str:
    p = produto_citado(c, cfg)
    if not p:
        return ""
    modelo = (cfg.get("garimpo") or {}).get("texto", "📚 Citado no vídeo: {nome} → {link}")
    nome = re.split(r"[:|(]", p["titulo"], maxsplit=1)[0].strip()
    return modelo.format(nome=nome, link=p["link"], titulo=p["titulo"])


def _preencher(modelo: str, campos: dict) -> str:
    """Preenche o modelo; linha que fica vazia por falta de valor some, e no máximo 1 linha em branco seguida."""
    linhas = []
    for linha in modelo.strip().split("\n"):
        cheia = linha.format(**campos) if "{" in linha else linha
        if "{" in linha and not cheia.strip():
            continue
        linhas.append(cheia.rstrip())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(linhas)).strip()


def texto_manual(textos: dict, plataforma: str) -> str:
    """O que você cola ao postar à mão."""
    if plataforma == "youtube":
        return f"{textos['titulo']}\n\n{textos['descricao_youtube']}"
    return textos["legenda_tiktok"]


# ================================================================ contas
def conta_conectada(plataforma: str, conta: str) -> bool:
    return (SECRETS / f"{plataforma}_{conta}.json").exists()


def situacao_contas(cfg: dict, nicho: str) -> dict[str, dict]:
    """Por plataforma: modo, conta e se o envio vai funcionar."""
    contas = cfg["nichos"].get(nicho, {}).get("contas", {})
    out = {}
    for plat in ("youtube", "tiktok"):
        conta = contas.get(plat, nicho)
        modo = cfg["publicacao"].get(plat, {}).get("modo", "manual")
        conectado = conta_conectada(plat, conta)
        aviso = None
        if modo != "manual" and not conectado:
            aviso = (f"{NOME_PLAT[plat]} da conta “{conta}” não está conectado: o envio vai falhar. "
                     f"Conecte com: autoclips login-{plat} {conta}")
        out[plat] = {"conta": conta, "modo": modo, "conectado": conectado, "aviso": aviso}
    return out


# ================================================================ YouTube
YT_SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]
YT_ANALYTICS = "https://www.googleapis.com/auth/yt-analytics.readonly"  # retenção e inscritos (painel)
YT_CLIENT = SECRETS / "youtube_client_secret.json"


def extrair_id(plataforma: str, link: str | None) -> str | None:
    """Id do vídeo a partir do link (YouTube: 11 caracteres; TikTok: número depois de /video/)."""
    if not link:
        return None
    if plataforma == "youtube":
        m = re.search(r"(?:shorts/|[?&]v=|youtu\.be/|/live/)([\w-]{11})", link)
    else:
        m = re.search(r"/video/(\d+)", link)
    return m.group(1) if m else None


def youtube_login(conta: str):
    from google_auth_oauthlib.flow import InstalledAppFlow
    if not YT_CLIENT.exists():
        raise SystemExit(f"Falta o arquivo {YT_CLIENT}. Veja o passo a passo no LEIAME.md.")
    flow = InstalledAppFlow.from_client_secrets_file(str(YT_CLIENT), YT_SCOPES + [YT_ANALYTICS])
    creds = flow.run_local_server(port=0, prompt="consent")
    (SECRETS / f"youtube_{conta}.json").write_text(creds.to_json())
    canal = (_yt_service(conta).channels().list(part="snippet", mine=True).execute().get("items") or [{}])[0]
    nome = canal.get("snippet", {}).get("title", "?")
    print(f"YouTube conectado para a conta '{conta}': canal \"{nome}\" ({canal.get('id', '?')}).\n"
          "Se não for o canal certo, rode de novo e escolha o canal (conta de marca) na tela do Google.")


def yt_credenciais(conta: str):
    """Login salvo do canal (com as permissões que foram dadas no login, sem pedir outras)."""
    path = SECRETS / f"youtube_{conta}.json"
    if not path.exists():
        raise ErroDefinitivo(f"YouTube da conta '{conta}' não conectado. Rode: autoclips login-youtube {conta}")
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    creds = Credentials.from_authorized_user_file(str(path))
    if not creds.valid and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError as ex:
            raise ErroDefinitivo(f"O login do YouTube da conta '{conta}' expirou. "
                                 f"Rode de novo: autoclips login-youtube {conta}") from ex
        path.write_text(creds.to_json())
    return creds


def _yt_service(conta: str):
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=yt_credenciais(conta), cache_discovery=False)


def youtube_miniatura(conta: str, video_id: str, arquivo: str):
    """Sobe a miniatura escolhida (o canal precisa poder usar miniatura personalizada)."""
    from googleapiclient.http import MediaFileUpload
    _yt_service(conta).thumbnails().set(videoId=video_id,
                                        media_body=MediaFileUpload(arquivo, mimetype="image/jpeg")).execute()


def youtube_upload(arquivo: str, textos: dict, conta: str, privacidade: str, publicar_em: str | None = None,
                   categoria: str = "22") -> str:
    """Envia pela API oficial. Com `publicar_em` no futuro, o vídeo sobe privado e o próprio YouTube
    publica na hora marcada (não depende do computador ligado nesse horário)."""
    yt = _yt_service(conta)  # primeiro: conta não conectada já para aqui
    from googleapiclient.http import MediaFileUpload
    status = {"privacyStatus": privacidade, "selfDeclaredMadeForKids": False,
              "containsSyntheticMedia": False}  # cortes reais, nada gerado por IA
    if publicar_em and datetime.fromisoformat(publicar_em) > datetime.now() + timedelta(minutes=10):
        status.update(privacyStatus="private", publishAt=datetime.fromisoformat(publicar_em).astimezone().isoformat())
    body = {
        "snippet": {"title": textos["titulo"], "description": textos["descricao_youtube"],
                    "tags": [t.lstrip("#") for t in textos["tags"]], "categoryId": str(categoria),
                    "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR"},
        "status": status,
    }
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(arquivo, mimetype="video/mp4", chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    if textos.get("longo"):
        return f"https://www.youtube.com/watch?v={resp['id']}"
    return f"https://youtube.com/shorts/{resp['id']}"


# ================================================================ TikTok
TT_API = "https://open.tiktokapis.com/v2"


def _tt_env():
    k, s, r = (os.environ.get(x) for x in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REDIRECT_URI"))
    if not (k and s and r):
        raise ErroDefinitivo("Preencha TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET e TIKTOK_REDIRECT_URI no arquivo .env")
    return k, s, r


def tiktok_login(conta: str):
    try:
        key, secret, redirect = _tt_env()
    except ErroDefinitivo as ex:
        raise SystemExit(str(ex)) from ex
    state = os.urandom(8).hex()
    escopos = "user.info.basic,video.upload,video.publish"
    if load()["publicacao"].get("tiktok", {}).get("coletar_metricas"):
        escopos += ",video.list,user.info.stats"  # números do painel (o app do TikTok precisa ter esses escopos)
    url = "https://www.tiktok.com/v2/auth/authorize/?" + urlencode({
        "client_key": key, "scope": escopos,
        "response_type": "code", "redirect_uri": redirect, "state": state})
    print("1. Abra este link logado na conta do TikTok desse nicho:\n\n" + url + "\n")
    print("2. Autorize. O navegador vai para o seu redirect_uri. Copie o endereço completo da barra.")
    back = input("3. Cole o endereço aqui: ").strip()
    qs = parse_qs(urlparse(back).query)
    if qs.get("state", [""])[0] != state:
        raise SystemExit("O endereço colado não corresponde a este login. Tente de novo.")
    r = requests.post(f"{TT_API}/oauth/token/", data={
        "client_key": key, "client_secret": secret, "code": qs["code"][0],
        "grant_type": "authorization_code", "redirect_uri": redirect}, timeout=30)
    _tt_save(conta, r.json())
    print(f"TikTok conectado para a conta '{conta}'.")


def _tt_save(conta, tok):
    if "access_token" not in tok:
        raise RuntimeError(f"TikTok recusou o login: {tok}")
    tok["expires_at"] = time.time() + int(tok.get("expires_in", 0)) - 120
    (SECRETS / f"tiktok_{conta}.json").write_text(json.dumps(tok))


def _tt_token(conta: str) -> str:
    path = SECRETS / f"tiktok_{conta}.json"
    if not path.exists():
        raise ErroDefinitivo(f"TikTok da conta '{conta}' não conectado. Rode: autoclips login-tiktok {conta}")
    tok = json.loads(path.read_text())
    if time.time() > tok["expires_at"]:
        key, secret, _ = _tt_env()
        r = requests.post(f"{TT_API}/oauth/token/", data={
            "client_key": key, "client_secret": secret, "grant_type": "refresh_token",
            "refresh_token": tok["refresh_token"]}, timeout=30)
        _tt_save(conta, r.json())
        tok = json.loads(path.read_text())
    return tok["access_token"]


def _tt_post(path: str, token: str, body: dict) -> dict:
    r = requests.post(f"{TT_API}{path}", json=body, timeout=60,
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"})
    data = r.json()
    if data.get("error", {}).get("code") not in (None, "ok"):
        raise RuntimeError(f"TikTok: {data['error']}")
    return data.get("data", {})


def tiktok_upload(arquivo: str, legenda: str, conta: str, modo: str, privacidade: str, duracao: float = 0) -> str:
    token = _tt_token(conta)
    size = os.path.getsize(arquivo)
    chunk = size if size <= 64 * 1024 * 1024 else 10 * 1024 * 1024
    total = max(1, size // chunk)
    source = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": total}
    if modo == "direto":
        info = _tt_post("/post/publish/creator_info/query/", token, {})
        limite = info.get("max_video_post_duration_sec")
        if limite and duracao > limite:
            raise ErroDefinitivo(f"Vídeo de {duracao:.0f} s passa do limite desta conta no TikTok ({limite} s)")
        opts = info.get("privacy_level_options") or []
        if privacidade not in opts:
            privacidade = "SELF_ONLY" if "SELF_ONLY" in opts else (opts or ["SELF_ONLY"])[0]
        data = _tt_post("/post/publish/video/init/", token, {
            "post_info": {"title": legenda, "privacy_level": privacidade, "disable_duet": False,
                          "disable_comment": False, "disable_stitch": False},
            "source_info": source})
    else:  # rascunho: vai para a caixa de entrada do app; você finaliza no celular
        data = _tt_post("/post/publish/inbox/video/init/", token, {"source_info": source})
    with open(arquivo, "rb") as f:
        for i in range(total):
            start = i * chunk
            end = size - 1 if i == total - 1 else start + chunk - 1
            f.seek(start)
            part = f.read(end - start + 1)
            r = requests.put(data["upload_url"], data=part, timeout=300, headers={
                "Content-Type": "video/mp4", "Content-Range": f"bytes {start}-{end}/{size}",
                "Content-Length": str(len(part))})
            r.raise_for_status()
    for _ in range(60):
        st = _tt_post("/post/publish/status/fetch/", token, {"publish_id": data["publish_id"]})
        s = st.get("status")
        if s in ("PUBLISH_COMPLETE", "SEND_TO_USER_INBOX"):
            ids = st.get("publicaly_available_post_id") or []
            texto = f"TikTok: {s.lower()} ({privacidade if modo == 'direto' else 'rascunho no app'})"
            return {"link": texto, "video_id": str(ids[0]) if ids else None}
        if s == "FAILED":
            raise RuntimeError(f"TikTok falhou: {st.get('fail_reason')}")
        time.sleep(5)
    return {"link": "TikTok: enviado, processamento ainda em andamento", "video_id": None}


# ================================================================ manual
def exportar_manual(c: dict, plataforma: str, conta: str, texto: str) -> str:
    pasta = EXPORTS_DIR / plataforma / conta
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"corte_{c['id']}.mp4"
    shutil.copy2(c["arquivo"], destino)
    destino.with_suffix(".txt").write_text(texto, encoding="utf-8")
    mini = miniatura_escolhida(c)
    if plataforma == "youtube" and mini:
        shutil.copy2(mini, pasta / f"corte_{c['id']}_miniatura.jpg")
    return str(destino)


def miniatura_escolhida(c: dict) -> str | None:
    """Caminho da miniatura escolhida na revisão (vídeos longos e compilados), se o arquivo existir."""
    m = c.get("miniatura")
    return m if m and os.path.exists(m) and (c.get("formato") or "curto") in ("longo", "compilado") else None


def adiantar_youtube(cfg: dict) -> bool:
    """YouTube pela API com `agendar_no_youtube`: sobe logo depois de aprovar e o YouTube publica na hora."""
    yt = cfg["publicacao"].get("youtube", {})
    return yt.get("modo") == "api" and bool(yt.get("agendar_no_youtube"))


def falta_youtube_adiantado(c: dict, cfg: dict) -> bool:
    """Corte agendado para depois cujo envio ao YouTube já pode ser feito (e ainda não foi)."""
    if not adiantar_youtube(cfg) or "youtube" not in json.loads(c["plataformas"] or "[]"):
        return False
    r = json.loads(c["resultado"] or "{}").get("youtube", {})
    return not concluida(r) and not esgotada(r)


# ================================================================ situação de cada plataforma
def concluida(r: dict) -> bool:
    """A parte do sistema acabou (enviado pela API, ou exportado para você postar)."""
    return bool(r.get("ok") or r.get("manual"))


def esgotada(r: dict) -> bool:
    return not concluida(r) and r.get("tentativas", 0) >= MAX_TENTATIVAS


def situacao(resultado: dict, plataformas: list[str]) -> tuple[str, str | None]:
    """(status do corte, próxima tentativa) depois de uma passada de envio."""
    pendentes = [resultado.get(p, {}) for p in plataformas
                 if not concluida(resultado.get(p, {})) and not esgotada(resultado.get(p, {}))]
    if pendentes:
        proximas = [r["proxima"] for r in pendentes if r.get("proxima")]
        return "aprovado", (min(proximas) if proximas else None)
    if any(esgotada(resultado.get(p, {})) for p in plataformas):
        return "falhou", None
    return "publicado", None


# ================================================================ fila
def publicar_corte(c: dict, cfg: dict) -> str:
    """Envia o corte para as plataformas que faltam. Devolve o novo status."""
    pub = cfg["publicacao"]
    contas = cfg["nichos"].get(c["nicho"], {}).get("contas", {})
    textos = montar_textos(c, cfg)
    resultado = json.loads(c["resultado"] or "{}")
    plataformas = json.loads(c["plataformas"] or "[]")
    em_dia = not c.get("agendado_para") or c["agendado_para"] <= db.now()
    for plat in plataformas:
        r = resultado.get(plat, {})
        if concluida(r) or esgotada(r):
            continue
        if r.get("proxima") and datetime.fromisoformat(r["proxima"]) > datetime.now():
            continue  # esperando a próxima tentativa
        conta = contas.get(plat, c["nicho"])
        modo = pub.get(plat, {}).get("modo", "manual")
        if not em_dia and not (plat == "youtube" and adiantar_youtube(cfg)):
            continue  # só o YouTube pela API sobe antes (agendado nele); o resto espera o horário
        try:
            if modo == "manual":
                resultado[plat] = {"manual": exportar_manual(c, plat, conta, texto_manual(textos, plat)),
                                   "exportado_em": db.now()}
                sistema.notificar("AutoClips: hora de postar", f"{NOME_PLAT.get(plat, plat)}: {textos['titulo']}")
            elif plat == "youtube":
                link = youtube_upload(c["arquivo"], textos, conta, pub["youtube"].get("privacidade", "public"),
                                      c.get("agendado_para") if pub["youtube"].get("agendar_no_youtube") else None,
                                      cfg["nichos"].get(c["nicho"], {}).get("categoria_youtube", "22"))
                resultado[plat] = {"ok": True, "postado_em": db.now(), "link": link,
                                   "video_id": extrair_id("youtube", link)}
                if not em_dia:
                    resultado[plat]["agendado"] = c["agendado_para"]  # o YouTube publica no horário
                mini = miniatura_escolhida(c)
                if mini and resultado[plat]["video_id"]:
                    try:
                        youtube_miniatura(conta, resultado[plat]["video_id"], mini)
                        resultado[plat]["miniatura"] = True
                    except Exception as ex:  # canal sem miniatura personalizada: o vídeo fica, só sem ela
                        log.warning("Corte %s: miniatura não subiu (o canal está verificado?): %s", c["id"], ex)
                        resultado[plat]["miniatura_erro"] = str(ex)[:200]
            elif plat == "tiktok":
                dur = json.loads(c["analise"] or "{}").get("duracao", 0)
                r_tk = tiktok_upload(c["arquivo"], textos["legenda_tiktok"], conta, modo,
                                     pub["tiktok"].get("privacidade", "PUBLIC_TO_EVERYONE"), dur)
                if isinstance(r_tk, str):  # compatibilidade
                    r_tk = {"link": r_tk}
                resultado[plat] = {"ok": True, "postado_em": db.now(), **r_tk}
            else:
                raise ErroDefinitivo(f"Plataforma desconhecida: {plat}")
            log.info("Corte %s → %s: %s", c["id"], plat, resultado[plat])
        except Exception as ex:
            n = MAX_TENTATIVAS if isinstance(ex, ErroDefinitivo) else r.get("tentativas", 0) + 1
            log.error("Corte %s → %s falhou (tentativa %d): %s\n%s", c["id"], plat, n, ex, traceback.format_exc())
            novo = {"erro": str(ex)[:300], "tentativas": n}
            if n < MAX_TENTATIVAS:
                novo["proxima"] = (datetime.now() + timedelta(minutes=ESPERA_MIN[n - 1])).isoformat(timespec="seconds")
            resultado[plat] = novo
        db.update("cortes", c["id"], resultado=resultado)  # salva já: se o programa cair, não reenvia
    status, proxima = situacao(resultado, plataformas)
    campos = {"resultado": resultado, "status": status, "proxima_tentativa": proxima, "publicando_desde": None}
    if status == "publicado":
        campos["publicado_em"] = max(db.now(), c.get("agendado_para") or "")
    if status == "falhou":
        sistema.notificar("AutoClips: publicação falhou", textos["titulo"])
    db.update("cortes", c["id"], **campos)
    return status


def publicar_pendentes(cfg: dict | None = None) -> int:
    """Publica os aprovados cujo horário chegou. Devolve quantos cortes tentou enviar."""
    with estado.trava("publicacao", espera=0) as ok:
        if not ok:
            return 0  # outra publicação em andamento (tela ou terminal)
        cfg = cfg or load()
        agora = db.now()
        n = 0
        for c in db.q("SELECT * FROM cortes WHERE status = 'aprovado' AND agendado_para IS NOT NULL"
                      " AND (proxima_tentativa IS NULL OR proxima_tentativa <= ?) ORDER BY agendado_para", agora):
            if c["agendado_para"] > agora and not falta_youtube_adiantado(c, cfg):
                continue  # ainda não é a hora
            if not db.update_se("cortes", c["id"], ("aprovado",), status="publicando", publicando_desde=db.now()):
                continue  # mudou no meio do caminho (ex.: voltou para revisão)
            try:
                publicar_corte(c, cfg)
            except Exception as ex:
                log.error("Corte %s: erro ao publicar: %s\n%s", c["id"], ex, traceback.format_exc())
                db.update("cortes", c["id"], status="falhou", publicando_desde=None, erro=str(ex)[:300])
            n += 1
        return n


def recuperar_interrompidos() -> int:
    """Envios que ficaram pela metade (programa fechado durante o upload)."""
    with estado.trava("publicacao", espera=0) as ok:
        if not ok:
            return 0
        return db.execute("UPDATE cortes SET status = 'falhou', publicando_desde = NULL, erro = ?"
                          " WHERE status = 'publicando'",
                          "O envio foi interrompido (o programa fechou no meio). Confira no YouTube/TikTok "
                          "se o vídeo subiu antes de tentar de novo.")


def tentar_de_novo(cid: int) -> bool:
    """Zera as tentativas das plataformas que falharam e publica assim que possível."""
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    if not c or c["status"] != "falhou":
        return False
    resultado = {p: r for p, r in json.loads(c["resultado"] or "{}").items() if concluida(r)}
    return db.update_se("cortes", cid, ("falhou",), status="aprovado", agendado_para=db.now(),
                        proxima_tentativa=None, resultado=resultado, erro=None)


# ================================================================ postagem manual
def postar_a_mao(cid: int) -> int:
    """Corte agendado (ou que falhou) que você quer postar à mão já: as plataformas que faltam vão para
    "Para você postar", sem esperar o horário nem a API. Devolve quantas plataformas foram para lá."""
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    if not c or c["status"] not in ("aprovado", "falhou") or not c.get("arquivo") or not Path(c["arquivo"]).exists():
        return 0
    resultado = json.loads(c["resultado"] or "{}")
    plataformas = json.loads(c["plataformas"] or "[]")
    n = 0
    for plat in plataformas:
        if concluida(resultado.get(plat, {})):
            continue  # já subiu pela API ou já está para postar
        resultado[plat] = {"manual": c["arquivo"], "exportado_em": db.now()}
        n += 1
    if not n:
        return 0
    status, _ = situacao(resultado, plataformas)
    campos = {"resultado": resultado, "status": status, "agendado_para": db.now(), "proxima_tentativa": None,
              "erro": None}
    if status == "publicado":
        campos["publicado_em"] = db.now()
    if not db.update_se("cortes", cid, ("aprovado", "falhou"), **campos):
        return 0  # começou a ser publicado no meio do caminho
    log.info("Corte %s: %d plataforma(s) para você postar à mão", cid, n)
    return n


def falta_postar(c: dict) -> bool:
    """Alguma plataforma do corte ainda espera você postar à mão (o vídeo ainda vai ser usado)."""
    return any(r.get("manual") and not r.get("postado") and not r.get("ok")
               for r in json.loads(c.get("resultado") or "{}").values())


def refazer_para_postar(cid: int) -> bool:
    """Corte em "Para postar" cujo vídeo sumiu do computador: volta para a fila de refazer. Depois de
    refeito, ele cai na revisão; aprove de novo (ou use "Postar à mão" na agenda)."""
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    if not c or c["status"] not in ("publicado", "aprovado", "falhou") or not falta_postar(c):
        return False
    resultado = {p: r for p, r in json.loads(c["resultado"] or "{}").items()
                 if not (r.get("manual") and not r.get("postado") and not r.get("ok"))}
    ok = db.update_se("cortes", cid, (c["status"],), status="refazer", resultado=resultado, agendado_para=None,
                      publicado_em=None, proxima_tentativa=None, erro=None, decidido_em=db.now())
    if ok:
        log.info("Corte %s: vídeo sumiu antes de postar, na fila para refazer", cid)
    return ok


def pendencias_manuais() -> list[dict]:
    """Uma linha por plataforma exportada que você ainda não marcou como postada."""
    out = []
    for c in db.q("SELECT c.*, e.titulo AS ep_titulo, p.nome AS podcast FROM cortes c"
                  " JOIN episodios e ON e.id = c.episodio_id JOIN podcasts p ON p.id = e.podcast_id"
                  " WHERE c.resultado LIKE '%\"manual\"%' ORDER BY c.agendado_para"):
        for plat, r in json.loads(c["resultado"] or "{}").items():
            # "ok" sem "postado": marcado como postado à mão pela versão anterior (ou pelo chat)
            if r.get("manual") and not r.get("postado") and not r.get("ok"):
                out.append({"corte": c, "plataforma": plat, "r": r})
    return out


def marcar_postado(cid: int, plataforma: str, link: str | None = None, postado: bool = True) -> bool:
    c = db.one("SELECT resultado FROM cortes WHERE id = ?", cid)
    if not c:
        return False
    resultado = json.loads(c["resultado"] or "{}")
    r = resultado.get(plataforma)
    if not r or not r.get("manual"):
        return False
    if postado:
        link = (link or "").strip()
        link = link if link.startswith("http") else None
        r.update(postado=True, postado_em=db.now(), link=link, video_id=extrair_id(plataforma, link))
    else:
        for k in ("postado", "postado_em", "link", "video_id"):
            r.pop(k, None)
    db.update("cortes", cid, resultado=resultado)
    log.info("Corte %s → %s: %s", cid, plataforma, "postado por você" if postado else "voltou para 'para postar'")
    return True


def youtube_teste(cid: int, privacidade: str = "unlisted") -> str:
    """Sobe um corte só para testar a conexão (não muda nada no banco). Apague o vídeo depois no Studio."""
    cfg = load()
    c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
    if not c or not c.get("arquivo") or not Path(c["arquivo"]).exists():
        raise SystemExit(f"Corte {cid} sem arquivo de vídeo")
    conta = cfg["nichos"].get(c["nicho"], {}).get("contas", {}).get("youtube", c["nicho"])
    textos = montar_textos(c, cfg)
    textos["titulo"] = ("[TESTE] " + textos["titulo"])[:100]
    link = youtube_upload(c["arquivo"], textos, conta, privacidade,
                          categoria=cfg["nichos"].get(c["nicho"], {}).get("categoria_youtube", "22"))
    if textos.get("miniatura") and (vid := extrair_id("youtube", link)):
        try:
            youtube_miniatura(conta, vid, textos["miniatura"])
        except Exception as ex:
            print(f"A miniatura não subiu (o canal está verificado?): {ex}")
    print(f"Enviado ({privacidade}): {link}")
    return link
