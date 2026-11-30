"""
Selo de protótipo evolutivo na barra lateral de todas as páginas (ata de 30/09/2026;
decisão do orientador de 29/11/2026: implementar antes do congelamento, por transparência).
"""

from html import escape

import streamlit as st

from core.disclaimers import PROTOTYPE_BADGE, PROTOTYPE_NOTICE

BADGE_CSS = (
    "<style>"
    ".argos-prototype{display:inline-flex;align-items:center;gap:6px;margin:2px 0 6px;padding:4px 9px;"
    "border:1px solid #2a2a2a;border-left:3px solid #c8102e;background:#fff;color:#2a2a2a;cursor:help;"
    "font:700 .68rem/1.2 'JetBrains Mono',ui-monospace,Consolas,monospace;letter-spacing:.12em;"
    "text-transform:uppercase}"
    ".argos-prototype-note{margin:0 0 4px;color:#6a665e;font-size:.76rem;line-height:1.35}"
    "</style>"
)


def badge_html() -> str:
    """O selo e a frase curta que explica o que ele significa (a mesma do Sobre o Projeto)."""
    return (
        f'{BADGE_CSS}<div class="argos-prototype" role="note" title="{escape(PROTOTYPE_NOTICE)}">'
        f"{escape(PROTOTYPE_BADGE)}</div>"
        f'<p class="argos-prototype-note">{escape(PROTOTYPE_NOTICE)}</p>'
    )


def render_prototype_badge() -> None:
    st.sidebar.markdown(badge_html(), unsafe_allow_html=True)
