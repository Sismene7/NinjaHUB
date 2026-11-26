"""Banco SQLite com podcasts, episódios e cortes."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS podcasts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nicho TEXT NOT NULL,
    nome TEXT NOT NULL,
    canal_url TEXT NOT NULL UNIQUE,
    permissao_config TEXT DEFAULT 'desconhecido',
    permissao_detectada TEXT DEFAULT 'desconhecido',
    evidencia TEXT,
    seguidores INTEGER,
    media_views INTEGER,
    nota REAL,
    status TEXT DEFAULT 'sugerido',          -- acompanhando | sugerido | ignorado | pausado
    atualizado_em TEXT
);
CREATE TABLE IF NOT EXISTS episodios (
    id TEXT PRIMARY KEY,                      -- id do vídeo no YouTube
    podcast_id INTEGER REFERENCES podcasts(id),
    nicho TEXT,
    titulo TEXT,
    url TEXT,
    publicado_em TEXT,
    duracao REAL,
    views INTEGER,
    nota REAL,
    status TEXT DEFAULT 'novo',               -- aguardando | novo | processando | pronto | ignorado | erro
    erro TEXT,
    resumo TEXT,
    criado_em TEXT
);
CREATE TABLE IF NOT EXISTS cortes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    episodio_id TEXT REFERENCES episodios(id),
    nicho TEXT,
    inicio REAL, fim REAL,
    nota REAL,
    motivo TEXT, riscos TEXT, gancho TEXT,
    titulo_youtube TEXT, legenda_tiktok TEXT, descricao TEXT,
    hashtags TEXT,                            -- JSON
    arquivo TEXT, thumb TEXT,
    analise TEXT,                             -- JSON com checagens automáticas
    -- cortando | refazer | revisar | aprovado | publicando | publicado | falhou | rejeitado | erro
    status TEXT DEFAULT 'cortando',
    plataformas TEXT DEFAULT '["youtube","tiktok"]',
    agendado_para TEXT,
    resultado TEXT DEFAULT '{}',              -- JSON por plataforma
    erro TEXT,
    criado_em TEXT
);
CREATE TABLE IF NOT EXISTS videos_dark (       -- vídeos do canal dark (roteiro → voz → cenas), ver dark/fila.py
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    canal TEXT,                               -- chave em dark.canais do config.yaml
    tema TEXT,
    minutos REAL,
    fontes TEXT,                              -- pesquisa colada pelo usuário (base dos fatos)
    voz TEXT,                                 -- "" = a voz padrão do canal
    status TEXT,                              -- roteiro | revisar_roteiro | produzindo | revisar | aprovado | publicado | rejeitado | erro
    roteiro TEXT,                             -- JSON (dark/roteiro.py) com as marcas de conferido
    pasta TEXT,
    duracao REAL,
    titulo TEXT,
    conferencia TEXT,
    erro TEXT,
    criado_em TEXT, produzido_em TEXT, decidido_em TEXT, publicado_em TEXT
);
CREATE TABLE IF NOT EXISTS estado (           -- progresso da rodada, pedido de parada etc.
    chave TEXT PRIMARY KEY,
    valor TEXT,
    atualizado_em TEXT
);
CREATE TABLE IF NOT EXISTS metricas (         -- números de cada corte publicado, a cada coleta
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    corte_id INTEGER REFERENCES cortes(id),
    plataforma TEXT,
    video_id TEXT,
    coletado_em TEXT,
    views INTEGER, curtidas INTEGER, comentarios INTEGER, compartilhamentos INTEGER,
    retencao_pct REAL,                        -- % médio do vídeo assistido (YouTube Analytics)
    duracao_media_s REAL,
    inscritos INTEGER                         -- inscritos ganhos com o vídeo
);
CREATE TABLE IF NOT EXISTS canais (           -- números de cada conta, a cada coleta
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nicho TEXT, plataforma TEXT, conta TEXT, coletado_em TEXT,
    seguidores INTEGER, views_total INTEGER, videos INTEGER
);
CREATE TABLE IF NOT EXISTS alertas (          -- avisos para você (regra mudou, vídeo derrubado...)
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT, nivel TEXT, texto TEXT, link TEXT, ref TEXT,
    criado_em TEXT, visto_em TEXT
);
"""

# Colunas adicionadas depois da primeira versão (migração automática)
MIGRACOES = {
    "cortes": {
        "formato": "TEXT DEFAULT 'curto'",          # curto | longo
        "partes": "TEXT",                           # JSON [{inicio, fim, titulo, episodio?}] — compilados têm várias
        "decidido_em": "TEXT",                      # quando foi aprovado ou rejeitado
        "publicado_em": "TEXT",                     # quando a publicação terminou
        "publicando_desde": "TEXT",                 # marca do envio em andamento (evita postar duas vezes)
        "proxima_tentativa": "TEXT",                # espera entre tentativas de envio
        "chave": "TEXT",                            # formato + tempos sugeridos pela IA (retomar sem repetir)
        "alternativas": "TEXT",                     # JSON {titulos, ganchos}: outras opções da IA
        "destaques": "TEXT",                        # JSON [{palavra, emoji}]: palavras-chave da legenda
        "textos_ia": "TEXT",                        # JSON com os textos originais da IA (aprendizado)
        "motivo_rejeicao": "TEXT",                  # comeco | final | contexto | tema | risco | video
        "miniaturas": "TEXT",                       # JSON [caminhos] das opções de miniatura (longos)
        "miniatura": "TEXT",                        # miniatura escolhida (arquivo); "" = sem miniatura
        "miniatura_texto": "TEXT",                  # JSON com as 3 linhas da miniatura (longos e compilados)
        "titulos_alt": "TEXT",                      # JSON com 3 títulos alternativos (ângulos diferentes)
        "notas": "TEXT",                            # JSON com a rubrica da IA (gancho, autonomia, valor, fechamento)
        "comentario": "TEXT",                       # JSON {pergunta, opcoes} do comentário fixado
        "produto": "TEXT",                          # JSON do produto citado (Garimpo); "{}" = já checado, nenhum
        "quem_fala": "TEXT",                        # nome na tarja dos longos e compilados ("" = sem tarja)
        "quem_fala_s": "REAL",                      # tempo no episódio da 1ª frase dessa pessoa no corte (longo)
        "cartoes": "TEXT",                          # JSON [{texto, o}]: cartões de número dos curtos (já conferidos)
    },
    "episodios": {
        "prioridade": "INTEGER DEFAULT 0",          # 1 = pedido por você: vai na frente da fila
        "libera_em": "TEXT",                        # fim da carência (status aguardando)
        "iniciado_em": "TEXT",
        "processado_s": "REAL",                     # quanto tempo levou (previsão das rodadas)
        "comentarios": "INTEGER",                   # comentários no YouTube (entram na nota)
    },
    "podcasts": {
        "permissao_yaml": "TEXT",                   # permissão do config.yaml na última sincronização
        "prova": "TEXT",                            # prova da liberação (link do print, e-mail, DM)
        "prova_em": "TEXT",
        "pausa_motivo": "TEXT",                     # por que o vigia pausou (status pausado)
        "vigia_em": "TEXT",                         # última leitura da regra pela vigia
    },
}

INDICES = """
CREATE INDEX IF NOT EXISTS idx_cortes_status ON cortes(status);
CREATE INDEX IF NOT EXISTS idx_cortes_episodio ON cortes(episodio_id);
CREATE INDEX IF NOT EXISTS idx_dark_status ON videos_dark(status);
CREATE INDEX IF NOT EXISTS idx_episodios_status ON episodios(status);
CREATE INDEX IF NOT EXISTS idx_metricas_corte ON metricas(corte_id, plataforma, coletado_em);
"""


@contextmanager
def conn():
    c = sqlite3.connect(DB_PATH, timeout=30)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init():
    with conn() as c:
        c.execute("PRAGMA journal_mode=WAL")  # leitura não espera escrita (tela + rodada ao mesmo tempo)
        c.executescript(SCHEMA)
        for tabela, cols in MIGRACOES.items():
            existentes = {r[1] for r in c.execute(f"PRAGMA table_info({tabela})")}
            for col, tipo in cols.items():
                if col not in existentes:
                    try:
                        c.execute(f"ALTER TABLE {tabela} ADD COLUMN {col} {tipo}")
                    except sqlite3.OperationalError as ex:  # outro processo migrou ao mesmo tempo
                        if "duplicate column" not in str(ex):
                            raise
        c.executescript(INDICES)
        # vídeos feitos antes desta versão: o gancho do banco é o que está no vídeo
        for r in c.execute("SELECT id, gancho, analise FROM cortes WHERE analise IS NOT NULL").fetchall():
            a = _json(r["analise"], {})
            if isinstance(a, dict) and "gancho_renderizado" not in a:
                a["gancho_renderizado"] = r["gancho"] or ""
                c.execute("UPDATE cortes SET analise = ? WHERE id = ?", (json.dumps(a, ensure_ascii=False), r["id"]))


def _json(texto, padrao):
    try:
        return json.loads(texto) if texto else padrao
    except ValueError:
        return padrao


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def q(sql: str, *args) -> list[dict]:
    with conn() as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


def one(sql: str, *args) -> dict | None:
    rows = q(sql, *args)
    return rows[0] if rows else None


def run(sql: str, *args) -> int:
    """Executa e devolve o id da linha inserida."""
    with conn() as c:
        cur = c.execute(sql, args)
        return cur.lastrowid


def execute(sql: str, *args) -> int:
    """Executa e devolve quantas linhas mudaram (0 = nada mudou)."""
    with conn() as c:
        return c.execute(sql, args).rowcount


def _valor(v):
    return json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v


def update(table: str, key, **fields) -> int:
    if not fields:
        return 0
    cols = ", ".join(f"{k} = ?" for k in fields)
    with conn() as c:
        return c.execute(f"UPDATE {table} SET {cols} WHERE id = ?", (*map(_valor, fields.values()), key)).rowcount


def update_se(table: str, key, status_atual: tuple[str, ...], **fields) -> bool:
    """Atualiza só se o status ainda for um dos esperados. Evita duas ações no mesmo item."""
    if not fields:
        return False
    cols = ", ".join(f"{k} = ?" for k in fields)
    marcas = ", ".join("?" for _ in status_atual)
    with conn() as c:
        cur = c.execute(f"UPDATE {table} SET {cols} WHERE id = ? AND status IN ({marcas})",
                        (*map(_valor, fields.values()), key, *status_atual))
        return cur.rowcount > 0


init()
