"""Ícones da tela: traços simples em SVG (24×24), desenhados aqui para funcionar sem internet.

Nos templates: {{ icone('cortar') }}. A cor vem do texto em volta (currentColor).
"""
from markupsafe import Markup

ICONES = {
    # abas
    "revisar": '<rect x="3" y="4.5" width="18" height="15" rx="3.5"/><path d="M10.2 9.3v5.4l4.6-2.7z" fill="currentColor"/>',
    "cortar": '<circle cx="6.5" cy="7" r="2.6"/><circle cx="6.5" cy="17" r="2.6"/><path d="M8.7 8.4 20 16.6M8.7 15.6 20 7.4"/>',
    "postar": '<path d="M12 15.5V4.5M7.5 9 12 4.5 16.5 9"/><path d="M4.5 14.5v3a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-3"/>',
    "resultados": '<path d="M3.5 20h17"/><rect x="5.5" y="11" width="3" height="6.5" rx="1"/>'
                  '<rect x="10.5" y="5.5" width="3" height="12" rx="1"/><rect x="15.5" y="13.5" width="3" height="4" rx="1"/>',
    "ajustes": '<path d="M4 7h9M17 7h3M4 12h3M11 12h9M4 17h11M19 17h1"/>'
               '<circle cx="15" cy="7" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="17" r="2"/>',
    # ações
    "sacola": '<path d="M5.5 8.5h13l-1 11h-11z"/><path d="M9 8.5V7a3 3 0 0 1 6 0v1.5"/>',
    "check": '<path d="M5 12.5 9.5 17 19 7.5"/>',
    "x": '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    "baixar": '<path d="M12 4.5v10M7.5 10l4.5 4.5 4.5-4.5M5 19.5h14"/>',
    "copiar": '<rect x="8.5" y="8.5" width="11" height="11" rx="2.5"/><path d="M15.5 8.5v-2a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h2"/>',
    "externo": '<path d="M13.5 4.5h6v6M19.5 4.5l-8 8M17.5 13.5v4a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2h4"/>',
    "relogio": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "refazer": '<path d="M19.5 12a7.5 7.5 0 1 1-2.2-5.3M19.5 4.5v4.5H15"/>',
    "pausa": '<path d="M9 6v12M15 6v12"/>',
    "play": '<path d="M8 5.5v13l10.5-6.5z" fill="currentColor"/>',
    "parar": '<rect x="6.5" y="6.5" width="11" height="11" rx="2"/>',
    "link": '<path d="M10 14a4 4 0 0 0 5.66 0l3-3a4 4 0 0 0-5.66-5.66l-1 1"/><path d="M14 10a4 4 0 0 0-5.66 0l-3 3a4 4 0 0 0 5.66 5.66l1-1"/>',
    "busca": '<circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.2-4.2"/>',
    "lixo": '<path d="M4.5 7h15M10 11v6M14 11v6M6.5 7l.8 11.2a2 2 0 0 0 2 1.8h5.4a2 2 0 0 0 2-1.8L17.5 7M9.5 7V4.5h5V7"/>',
    "seta-baixo": '<path d="M6.5 9.5 12 15l5.5-5.5"/>',
    "seta-dir": '<path d="M5 12h14M13.5 6.5 19 12l-5.5 5.5"/>',
    "seta-cima": '<path d="M12 19V5M6.5 10.5 12 5l5.5 5.5"/>',
    "seta-esq": '<path d="M19 12H5M10.5 6.5 5 12l5.5 5.5"/>',
    "mais": '<circle cx="5.5" cy="12" r="1.3" fill="currentColor"/><circle cx="12" cy="12" r="1.3" fill="currentColor"/>'
            '<circle cx="18.5" cy="12" r="1.3" fill="currentColor"/>',
    "ajuda": '<circle cx="12" cy="12" r="8.5"/><path d="M9.6 9.6a2.5 2.5 0 1 1 3.4 2.3c-.6.3-1 .8-1 1.4v.6"/>'
             '<circle cx="12" cy="16.8" r=".6" fill="currentColor"/>',
    "calendario": '<rect x="3.5" y="5" width="17" height="15" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "alerta": '<path d="M12 4 2.8 19.5h18.4z"/><path d="M12 10v4.2"/><circle cx="12" cy="17" r=".6" fill="currentColor"/>',
    "ia": '<path d="M12 3.5l1.7 4.8 4.8 1.7-4.8 1.7L12 16.5l-1.7-4.8L5.5 10l4.8-1.7z"/><path d="M18.5 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z"/>',
    "pessoa": '<circle cx="12" cy="8" r="3.5"/><path d="M5 20a7 7 0 0 1 14 0"/>',
    "texto": '<path d="M5 6.5h14M5 11h14M5 15.5h9"/>',
    "imagem": '<rect x="3.5" y="5" width="17" height="14" rx="2.5"/><circle cx="9" cy="10" r="1.6"/><path d="M20.5 15.5l-5-5-9 8.5"/>',
    "lua": '<path d="M19.5 14.5A7.5 7.5 0 0 1 9.5 4.5a7.5 7.5 0 1 0 10 10z"/>',
    "sol": '<circle cx="12" cy="12" r="3.8"/><path d="M12 2.8v2M12 19.2v2M2.8 12h2M19.2 12h2M5.5 5.5l1.4 1.4M17.1 17.1l1.4 1.4M5.5 18.5l1.4-1.4M17.1 6.9l1.4-1.4"/>',
    "auto": '<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5v17" /><path d="M12 3.5a8.5 8.5 0 0 1 0 17z" fill="currentColor"/>',
    "pasta": '<path d="M3.5 7.5a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/>',
    "vertical": '<rect x="7" y="3.5" width="10" height="17" rx="2.5"/>',
    "horizontal": '<rect x="3.5" y="7" width="17" height="10" rx="2.5"/>',
    "teclado": '<rect x="2.5" y="6" width="19" height="12" rx="2.5"/><path d="M6.5 10h1M10.5 10h1M14.5 10h1M6.5 14h11"/>',
    "foco": '<path d="M4 9V5.5A1.5 1.5 0 0 1 5.5 4H9M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9M20 15v3.5a1.5 1.5 0 0 1-1.5 1.5H15M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15"/>',
    "festa": '<path d="M4.5 19.5 9 8l7 7z"/><path d="M13 5.5c.8-1 2-1.2 2.5-.5M17.5 9.5c1-.5 2.2-.3 2.5.5M15 3v1.5M20.5 6.5H19M18.5 12.5l1 1"/>',
}


def icone(nome: str, classe: str = "") -> Markup:
    caminho = ICONES.get(nome, ICONES["mais"])
    cls = f"ic {classe}".strip()
    return Markup(f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{caminho}</svg>')
