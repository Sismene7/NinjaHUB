"""Análise do produto pela IA: dores, objeções e ganchos a partir das avaliações reais.

Usa o Claude Code sem interface (`claude -p`, o login do seu plano), como o AutoClips.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess

MODELO = os.environ.get("GARIMPO_MODELO", "sonnet")

SYSTEM = """Você analisa produtos para vídeos curtos de venda (TikTok/Reels/Shorts) no Brasil.
Use só o que está nos dados (título, tópicos, números e avaliações reais). Não invente números, prêmios ou
efeitos. Português do Brasil, frases curtas e concretas.
Ganchos: exatamente 3, de até 12 palavras, com ÂNGULOS DIFERENTES e nesta ordem:
(1) dor ou erro comum do dia a dia que o produto resolve ("Para de guardar … assim");
(2) preço ou benefício concreto (use o preço por unidade quando os dados trouxerem);
(3) prova social em forma de curiosidade, com um número real dos dados (compras no mês, avaliações ou
posição em mais vendidos). Ex.: "Por que mais de mil pessoas compraram esse kit no mês passado?".
Os ganchos são FALADOS por uma voz: escreva como se fala, sem símbolos ("quarto mais vendido" e não "#4";
"quase seis mil avaliações" e não "5907 avaliações"; "dezesseis e sessenta cada" e não "R$ 16,60").
Nunca "olá pessoal". Nunca fale como quem comprou ou testou o produto (nada de "eu testei", "comprei").
Nada de urgência inventada ("antes que acabe", "só hoje") nem de promessa de saúde, cura, emagrecimento ou
ganho de dinheiro."""

SCHEMA = {
    "type": "object",
    "properties": {
        "resumo": {"type": "string", "description": "o que é e para quem, em 1 frase"},
        "dores": {"type": "array", "items": {"type": "string"}, "description": "problemas que o produto resolve"},
        "beneficios": {"type": "array", "items": {"type": "string"}},
        "objecoes": {"type": "array", "items": {"type": "object", "properties": {
            "duvida": {"type": "string"}, "resposta": {"type": "string"}},
            "required": ["duvida", "resposta"]}, "description": "dúvidas/reclamações reais e como responder com prova"},
        "ganchos": {"type": "array", "items": {"type": "string"}, "minItems": 3, "maxItems": 3,
                    "description": "3 ganchos de 0 a 2 s: [dor/erro comum, preço ou benefício, prova social com número real]"},
        "demonstracao": {"type": "string", "description": "o que mostrar na tela para provar o benefício"},
        "encaixe_nicho": {"type": "integer", "minimum": 0, "maximum": 10},
        "facil_de_mostrar": {"type": "integer", "minimum": 0, "maximum": 10},
        "achadinho": {"type": "boolean", "description": "produto útil/curioso que viraliza, não eletrodoméstico de marca comum"},
        "riscos": {"type": "array", "items": {"type": "string"}, "description": "restrição de anúncio, promessa, marca, fragilidade"},
    },
    "required": ["resumo", "dores", "beneficios", "objecoes", "ganchos", "demonstracao",
                 "encaixe_nicho", "facil_de_mostrar", "achadinho", "riscos"],
}


def texto_fatos(fatos: dict | None) -> str:
    """Números reais do produto, prontos para a IA usar (só o que existe)."""
    f = fatos or {}
    linhas = []
    if f.get("compras_mes"):
        linhas.append(f"Compras no mês passado (selo da Amazon): mais de {f['compras_mes']}")
    if f.get("nota"):
        linhas.append(f"Nota média: {f['nota']:.1f} de 5" + (f", com {f['n_avaliacoes']} avaliações" if f.get("n_avaliacoes") else ""))
    if f.get("posicao_rank"):
        linhas.append(f"Posição em Mais vendidos da categoria: #{f['posicao_rank']}")
    if f.get("qtd") and f.get("preco_unitario"):
        linhas.append(f"Vêm {f['qtd']} peças: sai R$ {f['preco_unitario']:.2f} cada")
    return "\n".join(linhas) or "-"


def montar_contexto(titulo: str, preco: float, nicho: str, detalhe: dict, fatos: dict | None = None) -> str:
    revs = "\n".join(f"- {r['estrelas'] or '?'}★ {r['titulo']}: {r['texto'][:600]}" for r in detalhe["reviews"][:12])
    tops = "\n".join(f"- {t}" for t in detalhe["topicos"][:8])
    return (f"Nicho do canal: {nicho}\nProduto: {titulo}\nPreço: R$ {preco:.2f}\n"
            f"Vendas: {detalhe.get('selo') or 'não informado'}\nNúmeros reais:\n{texto_fatos(fatos)}\n\n"
            f"Sobre o item:\n{tops or '-'}\n\n"
            f"Avaliações reais:\n{revs or '- (sem avaliações em destaque)'}")


def analisar(titulo: str, preco: float, nicho: str, detalhe: dict, fatos: dict | None = None) -> dict:
    exe = shutil.which("claude")
    if not exe:
        raise RuntimeError("Claude Code (comando `claude`) não encontrado.")
    cmd = [exe, "-p", "--output-format", "json", "--no-session-persistence", "--tools", "",
           "--model", MODELO, "--system-prompt", SYSTEM, "--json-schema", json.dumps(SCHEMA)]
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    pedido = "Analise o produto e responda no formato pedido. Gere exatamente 3 ganchos."
    r = subprocess.run(cmd, input=f"{montar_contexto(titulo, preco, nicho, detalhe, fatos)}\n\n{pedido}",
                       capture_output=True, text=True, timeout=600, env=env)
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"Claude Code não respondeu como esperado: {(r.stderr or r.stdout)[:300]}")
    if d.get("is_error") or not d.get("structured_output"):
        raise RuntimeError(f"Claude Code falhou: {str(d.get('result'))[:300]}")
    return d["structured_output"]


SCHEMA_FALA = {
    "type": "object",
    "properties": {"falas": {"type": "array", "minItems": 4, "maxItems": 4, "items": {"type": "string"}}},
    "required": ["falas"],
}

SYSTEM_FALA = """Você escreve a LOCUÇÃO de um vídeo vertical de venda de 20 a 25 segundos (TikTok/Reels/Shorts), em português do Brasil.
Tom: uma amiga mostrando um achado, falado e direto, com "pra", "tá", "olha" quando soar bem. Frases de até 12 palavras.

PROIBIDO:
- frase de relatório: "as avaliações citam", "os compradores relatam", "de acordo com", "a descrição informa", "o produto conta com", "possui", "adquira já", "não perca";
- urgência inventada: "antes que suba", "antes que acabe", "só hoje", "últimas unidades", "corre";
- falar como quem comprou ou testou: "eu testei", "comprei", "aqui em casa";
- qualquer número, efeito ou promessa que não esteja nos dados; hashtag, emoji, "olá pessoal", despedida.

Use os NÚMEROS REAIS dados, escritos do jeito que se fala: "quase seis mil avaliações", "nota quatro vírgula oito", "mais de mil pessoas compraram no mês passado". Arredonde só para o lado honesto ("quase", "mais de").

Entregue exatamente 4 falas, nesta ordem:
(1) o gancho dado, sem mudar o sentido (só troque símbolos como "#" e "R$" pelo jeito falado);
(2) demonstração: UMA frase mostrando o que o produto faz e um benefício concreto ("olha esse aqui…");
(3) a DÚVIDA dada, em pergunta curta, e a resposta com prova: a nota e o número de avaliações (se houver) e o que as pessoas elogiam. Responda com o que os dados sustentam, em frase clara; se houver ressalva real, diga em poucas palavras;
(4) o preço falado natural, sem "reais e centavos" (ex.: "sessenta e seis e quarenta"); se houver preço por unidade, diga quanto sai cada (exato ou "menos de" arredondando para cima); se houver compras no mês e ainda não foi dito, diga; termine com a chamada final dada.
Total entre 58 e 72 palavras."""


def roteiro_falado(titulo: str, preco: float, analise: dict, gancho: str, cta: str,
                   fatos: dict | None = None, indice: int = 0) -> list[str]:
    """`indice` (0, 1, 2) escolhe uma dúvida diferente para cada vídeo."""
    exe = shutil.which("claude")
    if not exe:
        raise RuntimeError("Claude Code (comando `claude`) não encontrado.")
    obj = analise.get("objecoes") or []
    duvida = obj[indice % len(obj)] if obj else {"duvida": "Vale a pena?", "resposta": "; ".join(analise.get("beneficios") or [])}
    dados = (f"Produto: {titulo}\nPreço: R$ {preco:.2f}\nResumo: {analise.get('resumo', '')}\n"
             f"Benefícios: {'; '.join(analise.get('beneficios') or [])}\nDores: {'; '.join(analise.get('dores') or [])}\n"
             f"NÚMEROS REAIS:\n{texto_fatos(fatos)}\n"
             f"DÚVIDA (fala 3): {duvida['duvida']} -> {duvida['resposta']}\n"
             f"GANCHO (fala 1, igual): {gancho}\nCHAMADA FINAL (termina a fala 4): {cta}")
    cmd = [exe, "-p", "--output-format", "json", "--no-session-persistence", "--tools", "",
           "--model", MODELO, "--system-prompt", SYSTEM_FALA, "--json-schema", json.dumps(SCHEMA_FALA)]
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    r = subprocess.run(cmd, input=dados, capture_output=True, text=True, timeout=600, env=env)
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"Claude Code não respondeu como esperado: {(r.stderr or r.stdout)[:300]}")
    if d.get("is_error") or not d.get("structured_output"):
        raise RuntimeError(f"Claude Code falhou: {str(d.get('result'))[:300]}")
    return d["structured_output"]["falas"]
