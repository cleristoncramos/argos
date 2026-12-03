"""
Carregamento com a marca (pedido do autor, 03/12/2026): no lugar do círculo padrão do st.spinner, o
símbolo Argo Navis, o mesmo da aba do navegador, gira em torno do eixo vertical enquanto a estrela-guia
pulsa. Quem pede movimento reduzido no sistema vê o símbolo parado, só com a estrela pulsando de leve.
"""

from __future__ import annotations

from contextlib import contextmanager
from html import escape
from typing import Iterator

import streamlit as st

from app.ui.brand import symbol_svg

CLASSE = "argos-carregando"
CSS = (
    "<style>"
    f".{CLASSE}{{display:inline-flex;align-items:center;gap:10px;padding:6px 14px 6px 8px;"
    "border-radius:999px;background:rgba(255,255,255,.92);color:#475569;font-size:.88rem;}"
    f".{CLASSE} .argos-giro{{display:inline-flex;width:26px;height:26px;"
    "animation:argos-giro 1.6s cubic-bezier(.45,.05,.55,.95) infinite;}"
    f".{CLASSE} .argos-giro path{{transform-origin:60px 16px;animation:argos-estrela 1.6s ease-in-out infinite;}}"
    "@keyframes argos-giro{from{transform:perspective(120px) rotateY(0)}"
    "to{transform:perspective(120px) rotateY(360deg)}}"
    "@keyframes argos-estrela{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.55;transform:scale(.8)}}"
    "@media (prefers-reduced-motion: reduce){"
    f".{CLASSE} .argos-giro{{animation:none;}}"
    f".{CLASSE} .argos-giro path{{animation-duration:3s;}}}}"
    "</style>"
)


def loading_html(texto: str) -> str:
    """Símbolo animado e texto; role="status" avisa leitores de tela sem roubar o foco."""
    simbolo = symbol_svg(None, detail="icon", title=None)
    return (
        CSS + f'<div class="{CLASSE}" role="status" aria-live="polite">'
        f'<span class="argos-giro">{simbolo}</span><span>{escape(texto)}</span></div>'
    )


@contextmanager
def argos_loading(texto: str) -> Iterator[None]:
    """Mostra o símbolo girando enquanto o bloco roda e o retira ao terminar (com ou sem erro)."""
    area = st.empty()
    area.markdown(loading_html(texto), unsafe_allow_html=True)
    try:
        yield
    finally:
        area.empty()
