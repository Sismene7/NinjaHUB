"""Cada coletor tem `nome` e `buscar(consulta) -> Iterable[Oferta]`. Nova loja = novo arquivo aqui."""
from .amazon import Amazon
from .mercadolivre import MercadoLivre

COLETORES = {"amazon": Amazon, "mercadolivre": MercadoLivre}
