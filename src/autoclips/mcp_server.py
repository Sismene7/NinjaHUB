"""Servidor MCP (Model Context Protocol) local do AutoClips via stdio (JSON-RPC 2.0).

Uso:
    uv run python -m autoclips.mcp_server

Não requer dependências externas além da biblioteca padrão do Python.
"""
from __future__ import annotations

import json
import sys
from typing import Any

from . import db, legendas, pipeline
from .config import load
from .dark import fila as dark_fila

PROTOCOL_VERSION = "2024-11-05"

TOOLS = [
    {
        "name": "status_rodada",
        "description": "Mostra se há rodada de cortes rodando agora e a contagem de cortes por status.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "listar_revisao",
        "description": "Lista cortes aguardando revisão (id, título, gancho, nota, nicho, formato).",
        "inputSchema": {
            "type": "object",
            "properties": {"limite": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20}},
            "additionalProperties": False,
        },
    },
    {
        "name": "aprovar_corte",
        "description": "Aprova um corte em revisão e agenda na próxima vaga do nicho.",
        "inputSchema": {
            "type": "object",
            "properties": {"corte_id": {"type": "integer"}},
            "required": ["corte_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "rejeitar_corte",
        "description": "Rejeita um corte em revisão com motivo opcional.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "corte_id": {"type": "integer"},
                "motivo": {"type": "string", "default": "rejeitado via MCP"},
            },
            "required": ["corte_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "cortar_por_link",
        "description": "Coloca um link de vídeo ou episódio do YouTube na fila para cortar.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "nicho": {"type": "string"},
                "confirmo": {"type": "boolean", "default": False},
            },
            "required": ["url"],
            "additionalProperties": False,
        },
    },
    {
        "name": "criar_roteiro_dark",
        "description": "Cria um pedido de vídeo Dark para a IA escrever o roteiro.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "tema": {"type": "string"},
                "canal": {"type": "string"},
                "minutos": {"type": "number", "minimum": 1, "maximum": 15, "default": 5},
                "estilo": {"type": "string", "default": "padrao"},
            },
            "required": ["tema"],
            "additionalProperties": False,
        },
    },
    {
        "name": "listar_presets_legenda",
        "description": "Lista todos os presets de legenda dinâmica disponíveis no AutoClips.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
]


def chamar_tool(nome: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
    """Executa uma ferramenta MCP e retorna um dicionário serializável."""
    a = args or {}
    cfg = load()
    if nome == "status_rodada":
        cont = {
            r["status"]: r["n"]
            for r in db.q("SELECT status, COUNT(*) AS n FROM cortes GROUP BY status")
        }
        return {"rodada": pipeline.painel_rodada(), "cortes": cont}

    if nome == "listar_revisao":
        lim = max(1, min(100, int(a.get("limite", 20))))
        rows = db.q(
            "SELECT id, nicho, formato, nota, gancho, titulo_youtube, inicio, fim "
            "FROM cortes WHERE status = 'revisar' ORDER BY nota DESC, id DESC LIMIT ?",
            lim,
        )
        return {"itens": rows}

    if nome == "aprovar_corte":
        cid = int(a["corte_id"])
        c = db.one("SELECT * FROM cortes WHERE id = ?", cid)
        if not c:
            return {"ok": False, "erro": "Corte não encontrado."}
        if not c.get("arquivo"):
            return {"ok": False, "erro": "Corte ainda não tem arquivo de vídeo."}
        quando = pipeline.proxima_vaga(c["nicho"], cfg, c["formato"] or "curto", cid)
        ok = db.update_se("cortes", cid, ("revisar",), status="aprovado", agendado_para=quando,
                          decidido_em=db.now(), proxima_tentativa=None)
        return {"ok": bool(ok), "corte_id": cid, "agendado_para": quando if ok else None}

    if nome == "rejeitar_corte":
        cid = int(a["corte_id"])
        motivo = (a.get("motivo") or "rejeitado via MCP").strip()
        ok = db.update_se("cortes", cid, ("revisar",), status="rejeitado",
                          motivo_rejeicao=motivo, decidido_em=db.now())
        return {"ok": bool(ok), "corte_id": cid, "motivo": motivo}

    if nome == "cortar_por_link":
        nicho = (a.get("nicho") or next(iter(cfg.get("nichos") or {}), "")).strip()
        return pipeline.enfileirar_url(str(a["url"]).strip(), nicho, cfg, confirmo=bool(a.get("confirmo", False)))

    if nome == "criar_roteiro_dark":
        canais = dark_fila.canais(cfg)
        canal = (a.get("canal") or next(iter(canais), "")).strip()
        if canal not in canais:
            return {"ok": False, "erro": f"Canal Dark inválido: {canal}"}
        minutos = max(1.0, min(15.0, float(a.get("minutos", 5.0))))
        vid = dark_fila.criar(canal, str(a["tema"]).strip(), minutos, "")
        estilo = (a.get("estilo") or "padrao").strip()
        if estilo and estilo != "padrao":
            v = dark_fila.video(vid)
            if v:
                (dark_fila.pasta(v) / "estilo.txt").write_text(estilo, encoding="utf-8")
        return {"ok": True, "id": vid, "canal": canal, "estilo": estilo}

    if nome == "listar_presets_legenda":
        return {"presets": legendas.listar_presets()}

    raise KeyError(f"Ferramenta desconhecida: {nome}")


def processar_mensagem(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Processa uma requisição JSON-RPC 2.0 do protocolo MCP."""
    mid = msg.get("id")
    metodo = msg.get("method")
    params = msg.get("params") or {}

    if metodo == "notifications/initialized" or mid is None:
        return None

    if metodo == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": mid,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "autoclips-mcp", "version": "1.0.0"},
            },
        }

    if metodo == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}

    if metodo == "tools/call":
        nome = params.get("name", "")
        args = params.get("arguments") or {}
        try:
            res = chamar_tool(nome, args)
            return {
                "jsonrpc": "2.0",
                "id": mid,
                "result": {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=2)}]},
            }
        except Exception as ex:
            return {
                "jsonrpc": "2.0",
                "id": mid,
                "result": {"content": [{"type": "text", "text": f"Erro: {ex}"}], "isError": True},
            }

    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Método não suportado: {metodo}"}}


def main():
    db.init()
    for linha in sys.stdin:
        linha = linha.strip()
        if not linha:
            continue
        try:
            msg = json.loads(linha)
        except ValueError:
            continue
        resp = processar_mensagem(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
