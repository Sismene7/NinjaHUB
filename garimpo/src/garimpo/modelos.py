"""Formatos comuns a todos os coletores e a configuração de nicho."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
PASTA_NICHOS = RAIZ / "nichos"


@dataclass
class Oferta:
    """Um anúncio numa loja, já normalizado."""
    fonte: str
    id_externo: str
    titulo: str
    url: str
    preco: float
    categoria: str = ""
    imagem: str = ""
    vendidos: int | None = None        # nem toda fonte informa
    nota: float | None = None          # média de estrelas
    n_avaliacoes: int | None = None
    posicao_rank: int | None = None    # posição em "mais vendidos"
    comissao: float | None = None      # fração (0.12 = 12%)
    extra: dict = field(default_factory=dict)


@dataclass
class Consulta:
    palavras: list[str]
    categorias: list[str]
    limite: int = 50


PESOS_PADRAO = {"vendas": 25, "tracao": 25, "satisfacao": 15, "comissao": 15,
                "video": 10, "multiloja": 5, "saturacao": -10}
FILTROS_PADRAO = {"preco_min": 0, "preco_max": 10_000, "vendidos_min": 0, "nota_min": 0,
                  "avaliacoes_min": 0, "compras_mes_min": 0, "comissao_min": 0, "bloquear": []}


@dataclass
class Nicho:
    nome: str
    palavras: list[str]
    categorias: dict[str, list[str]]
    fontes: list[str]
    filtros: dict
    pesos: dict
    comissao_padrao: dict[str, float]
    cta_palavra: str = "QUERO"

    @classmethod
    def carregar(cls, nome_ou_caminho: str) -> "Nicho":
        p = Path(nome_ou_caminho)
        if not p.exists():
            p = PASTA_NICHOS / f"{nome_ou_caminho}.yaml"
        d = yaml.safe_load(p.read_text(encoding="utf-8"))
        return cls(
            nome=d["nome"],
            palavras=d.get("palavras", []),
            categorias=d.get("categorias", {}),
            fontes=d.get("fontes", ["mercadolivre"]),
            filtros={**FILTROS_PADRAO, **d.get("filtros", {})},
            pesos={**PESOS_PADRAO, **d.get("pesos", {})},
            comissao_padrao=d.get("comissao_padrao", {}),
            cta_palavra=d.get("cta_palavra", "QUERO"),
        )

    def consulta(self, fonte: str) -> Consulta:
        return Consulta(self.palavras, self.categorias.get(fonte, []))


_QTD = [r"(\d{1,3})\s*(?:unidades?|unid\b|un\b|pe[çc]as|p[çc]s\b|potes|itens|copos|pratos|facas|talheres)",
        r"(?:kit|jogo|conjunto)\s*(?:com|de|c/)?\s*(\d{1,3})\b",
        r"\b(\d{1,3})\s*(?:em\s*1)\b"]


def quantidade_kit(titulo: str) -> int | None:
    """Quantas peças vêm no produto, lida do título ("4 unidades", "Kit 10 Potes", "24 Peças"). None = 1 só
    ou não dá para saber. "3 em 1" não conta (é função, não quantidade)."""
    t = titulo.lower()
    for i, padrao in enumerate(_QTD):
        m = re.search(padrao, t)
        if m:
            if i == 2:
                return None
            n = int(m.group(1))
            return n if 2 <= n <= 200 else None
    return 2 if re.search(r"\bpar\b|\bdupla\b", t) else None
