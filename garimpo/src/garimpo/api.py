"""Funções públicas para outros programas (ex.: AutoClips).

`sugerir(nicho, texto)`: produto validado do nicho que é CITADO no texto (fala de um corte).
Devolve None quando nada é citado: melhor nenhum produto do que um produto sem ligação com a fala.
"""
from __future__ import annotations

import re

from rapidfuzz import fuzz

from . import db
from .config import link_afiliado
from .coletores.videos import _norm
from .modelos import Nicho

PARADAS = {"o", "a", "os", "as", "um", "uma", "de", "do", "da", "e", "livro", "kit", "edicao"}


def nome_curto(titulo: str) -> str:
    """'Hábitos Atômicos: Um método fácil…' -> 'habitos atomicos'. Corta no primeiro ':', '|', '(' ou ' - '."""
    base = re.split(r"[:|(\[]| - | – ", titulo, maxsplit=1)[0]
    palavras = [w for w in re.sub(r"[^\w\s]", " ", _norm(base)).split() if w not in PARADAS]
    return " ".join(palavras[:5])


DICAS = re.compile(r"\b(livro|livros|li|ler|lendo|leia|leitura|autor|autora|escreveu|obra|recomendo|indico)\b")


def _citado(nome: str, texto: str) -> int:
    """Nota 0–100 de o nome aparecer no texto. Nome curto ou comum ("deixa pra la") só vale com
    uma palavra de contexto de livro (livro, li, ler, autor…) até ~100 letras de distância."""
    if len(nome) < 6 or len(nome.split()) < 2:
        return 0
    al = fuzz.partial_ratio_alignment(nome, texto)
    if not al:
        return 0
    especifico = len(nome.split()) >= 4 or len(nome) >= 22
    if not especifico:
        perto = texto[max(0, al.dest_start - 100): al.dest_end + 100]
        if not DICAS.search(perto):
            return 0
    return int(al.score)


def sugerir(nicho: str, texto: str, con=None, corte: int = 92) -> dict | None:
    con = con or db.conectar()
    nome_nicho = Nicho.carregar(nicho).nome
    t = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", _norm(texto)))
    melhor = None
    for r in con.execute(
            """SELECT o.id, o.titulo, o.url, o.fonte, o.imagem, o.status, n.nota, n.detalhe FROM ofertas o
               JOIN notas n ON n.oferta_id = o.id AND n.data = (SELECT MAX(data) FROM notas WHERE oferta_id = o.id)
               WHERE o.nicho = ? AND o.status IN ('escolhido','A','B','observacao')""", (nome_nicho,)):
        nome = nome_curto(r["titulo"])
        s = _citado(nome, t)
        if s >= corte and (not melhor or (s, r["nota"]) > (melhor["_s"], melhor["nota"])):
            melhor = {**dict(r), "_s": s, "nome": nome}
    if not melhor:
        return None
    return {"id": melhor["id"], "titulo": melhor["titulo"], "nome_citado": melhor["nome"],
            "link": link_afiliado(melhor["fonte"], melhor["url"]), "imagem": melhor["imagem"],
            "nota": melhor["nota"], "classe": melhor["status"], "confianca": melhor["_s"]}
