"""Banco SQLite: ofertas, snapshots diários e notas."""
from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from pathlib import Path

from .modelos import RAIZ, Oferta

CAMINHO = RAIZ / "data" / "garimpo.db"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS ofertas (
  id INTEGER PRIMARY KEY,
  fonte TEXT NOT NULL, id_externo TEXT NOT NULL,
  nicho TEXT NOT NULL, titulo TEXT, url TEXT, imagem TEXT, categoria TEXT,
  status TEXT NOT NULL DEFAULT 'observacao',   -- observacao | A | B | C | descartado | escolhido
  motivo_descarte TEXT,
  primeira_vez TEXT, ultima_vez TEXT, extra TEXT,
  UNIQUE (fonte, id_externo, nicho)
);
CREATE TABLE IF NOT EXISTS snapshots (
  oferta_id INTEGER NOT NULL REFERENCES ofertas(id),
  data TEXT NOT NULL, preco REAL, vendidos INTEGER, nota REAL,
  n_avaliacoes INTEGER, posicao_rank INTEGER, comissao REAL,
  PRIMARY KEY (oferta_id, data)
);
CREATE TABLE IF NOT EXISTS notas (
  oferta_id INTEGER NOT NULL REFERENCES ofertas(id),
  data TEXT NOT NULL, nota REAL, classe TEXT, detalhe TEXT,
  PRIMARY KEY (oferta_id, data)
);
CREATE TABLE IF NOT EXISTS videos (
  oferta_id INTEGER NOT NULL REFERENCES ofertas(id),
  data TEXT NOT NULL, consulta TEXT, n_mes INTEGER, views_mes INTEGER,
  shorts_mes INTEGER, n_semana INTEGER, top TEXT,
  PRIMARY KEY (oferta_id, data)
);
CREATE TABLE IF NOT EXISTS detalhes (
  oferta_id INTEGER NOT NULL REFERENCES ofertas(id),
  data TEXT NOT NULL, selo TEXT, compras_mes INTEGER, topicos TEXT, fotos TEXT, videos TEXT, reviews TEXT,
  PRIMARY KEY (oferta_id, data)
);
CREATE TABLE IF NOT EXISTS analises (
  oferta_id INTEGER NOT NULL REFERENCES ofertas(id),
  data TEXT NOT NULL, modelo TEXT, resultado TEXT,
  PRIMARY KEY (oferta_id, data)
);
CREATE TABLE IF NOT EXISTS posts (
  id INTEGER PRIMARY KEY,
  oferta_id INTEGER NOT NULL REFERENCES ofertas(id),
  data TEXT NOT NULL,                      -- dia em que foi postado
  plataforma TEXT NOT NULL,                -- instagram | tiktok | shorts
  formato TEXT NOT NULL DEFAULT 'carrossel',  -- carrossel | video
  gancho INTEGER,                          -- 0, 1, 2 (qual dos 3 ganchos)
  url TEXT,
  views INTEGER, retencao REAL, comentarios INTEGER, cliques INTEGER, vendas INTEGER,
  numeros_em TEXT                          -- quando os números foram preenchidos
);
CREATE TABLE IF NOT EXISTS execucoes (
  id INTEGER PRIMARY KEY, fonte TEXT, nicho TEXT, inicio TEXT, fim TEXT,
  itens INTEGER, erros TEXT
);
"""


def conectar(caminho: Path | str = CAMINHO) -> sqlite3.Connection:
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(caminho)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    return con


def salvar_oferta(con, nicho: str, o: Oferta, hoje: str | None = None) -> int:
    hoje = hoje or date.today().isoformat()
    con.execute(
        """INSERT INTO ofertas (fonte, id_externo, nicho, titulo, url, imagem, categoria,
                                primeira_vez, ultima_vez, extra)
           VALUES (?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT (fonte, id_externo, nicho) DO UPDATE SET
             titulo=excluded.titulo, url=excluded.url, imagem=excluded.imagem,
             categoria=excluded.categoria, ultima_vez=excluded.ultima_vez, extra=excluded.extra""",
        (o.fonte, o.id_externo, nicho, o.titulo, o.url, o.imagem, o.categoria,
         hoje, hoje, json.dumps(o.extra, ensure_ascii=False)))
    oid = con.execute("SELECT id FROM ofertas WHERE fonte=? AND id_externo=? AND nicho=?",
                      (o.fonte, o.id_externo, nicho)).fetchone()[0]
    con.execute(
        """INSERT OR REPLACE INTO snapshots
           (oferta_id, data, preco, vendidos, nota, n_avaliacoes, posicao_rank, comissao)
           VALUES (?,?,?,?,?,?,?,?)""",
        (oid, hoje, o.preco, o.vendidos, o.nota, o.n_avaliacoes, o.posicao_rank, o.comissao))
    return oid


def registrar_execucao(con, fonte, nicho, inicio, itens, erros):
    con.execute("INSERT INTO execucoes (fonte, nicho, inicio, fim, itens, erros) VALUES (?,?,?,?,?,?)",
                (fonte, nicho, inicio, datetime.now().isoformat(timespec="seconds"), itens,
                 json.dumps(erros, ensure_ascii=False) if erros else None))
