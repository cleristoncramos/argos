"""
Selo de protótipo evolutivo na barra lateral de todas as páginas (ata de 30/09/2026;
decisão do orientador de 29/11/2026: implementar antes do congelamento, por transparência).
Desde 03/12/2026 fica ao lado do logo ARGOS, no topo da barra lateral, sem linha própria.
"""

from html import escape

import streamlit as st

from core.disclaimers import PROTOTYPE_BADGE, PROTOTYPE_NOTICE

# Ao lado do logo ARGOS (pedido do autor, 03/12/2026): o selo deixa de ocupar uma linha entre o menu e os
# parâmetros e vira uma etiqueta pequena colada ao nome, no topo da barra lateral, em todas as páginas.
# Mesma técnica da casinha (main.py): o contêiner do Streamlit em volta perde o position:relative e não ocupa
# espaço; o selo fica em position:absolute em relação à área que rola da barra lateral (stSidebarContent),
# rolando junto com o logo.
# Em duas linhas, para caber entre o nome ARGOS e o botão de recolher a barra (que aparece no canto direito).
TOP, LEFT = 9, 150   # px, a partir do canto da área que rola; centrado na altura do logo
BADGE_CSS = (
    "<style>"
    '[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.argos-prototype)'
    "{position:static!important;height:0!important;min-height:0!important;margin:0 0 -1rem!important;}"
    f".argos-prototype{{position:absolute;top:{TOP}px;left:{LEFT}px;z-index:999998;display:inline-flex;"
    "flex-direction:column;align-items:flex-start;padding:2px 6px;border:1px solid rgba(42,42,42,.55);border-left:2px solid #c8102e;"
    "background:rgba(255,255,255,.7);color:#4a4a4a;cursor:help;white-space:nowrap;"
    "font:700 .52rem/1.25 'JetBrains Mono',ui-monospace,Consolas,monospace;letter-spacing:.08em;"
    "text-transform:uppercase}}"
    "</style>"
)


def badge_html() -> str:
    """
    Só o selo, discreto (pedido do autor, 29/11/2026). A frase completa aparece ao passar o mouse
    (title), é lida pelos leitores de tela (aria-label) e está no quadro final do Sobre o Projeto.
    """
    nota = escape(PROTOTYPE_NOTICE)
    # "Protótipo" / "em evolução": duas linhas curtas ao lado do logo
    linhas = "<br>".join(escape(parte) for parte in PROTOTYPE_BADGE.split(" ", 1))
    return (
        f'{BADGE_CSS}<div class="argos-prototype" role="note" title="{nota}" '
        f'aria-label="{escape(PROTOTYPE_BADGE)}. {nota}">{linhas}</div>'
    )


def render_prototype_badge() -> None:
    st.sidebar.markdown(badge_html(), unsafe_allow_html=True)
