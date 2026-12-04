"""
Rodapé fixo da barra lateral (pedido do autor, 03/12/2026): "Configurações" e "Sobre o Projeto" saíram do
menu principal, que ficou só com as análises, e passaram para o pé da barra lateral, sempre visíveis, como
as configurações de VS Code, Slack e Notion.

As duas páginas continuam registradas em `st.navigation` (main.py): os links do rodapé são `st.page_link`,
que trocam de página sem recarregar e sem perder os parâmetros escolhidos. O CSS abaixo só as esconde da
lista do menu.
"""

from __future__ import annotations

from pathlib import PurePosixPath

import streamlit as st

from app.ui.memory_monitor import render_memory_alert
from app.ui.pages import FOOTER_ICONS, FOOTER_PAGES

CHAVE = "argos_rodape"
SIDEBAR_BG = "#ECE9E2"   # fim do degradê da barra lateral (app/ui/design.py)


def page_slug(path: str) -> str:
    """Trecho final da URL de uma página: "views/configuracoes.py" → "configuracoes"."""
    return PurePosixPath(path).stem


def footer_css() -> str:
    escondidas = ",".join(
        f'[data-testid="stSidebarNav"] li:has(a[href$="/{page_slug(spec.path)}"])' for spec in FOOTER_PAGES
    )
    return (
        "<style>"
        f"{escondidas}{{display:none!important;}}"
        # A barra lateral é uma coluna flexível: o rodapé vai para o fim (order), encosta embaixo quando há
        # pouco conteúdo (margin-top:auto) e fica preso no pé enquanto os parâmetros rolam (sticky).
        # A área dos parâmetros ocupa todo o espaço que sobra abaixo do menu, sem passar da altura da tela.
        '[data-testid="stSidebarContent"]{display:flex;flex-direction:column;}'
        '[data-testid="stSidebarUserContent"]{flex:1 0 auto;display:flex;flex-direction:column;}'
        # Sem folga embaixo da barra lateral: o rodapé fica encostado no pé da tela.
        '[data-testid="stSidebarContent"] [data-testid="stSidebarUserContent"]{padding-bottom:0!important;}'
        f'[data-testid="stSidebarUserContent"] > div:has(.st-key-{CHAVE}){{flex:1 0 auto;display:flex;flex-direction:column;}}'
        f'[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"]:has(> div > .st-key-{CHAVE})'
        "{flex:1 0 auto;}"
        f'[data-testid="stSidebarUserContent"] div:has(> .st-key-{CHAVE})'
        f"{{order:9999;margin-top:auto;position:sticky;bottom:0;z-index:5;background:{SIDEBAR_BG};}}"
        f".st-key-{CHAVE}{{border-top:1px solid #D9D5CC;padding:8px 0 12px;gap:2px!important;}}"
        f".st-key-{CHAVE} [data-testid='stPageLink'] a{{padding:4px 8px;border-radius:6px;}}"
        f".st-key-{CHAVE} [data-testid='stPageLink'] a:hover{{background:rgba(17,17,17,.05);}}"
        f".st-key-{CHAVE} [data-testid='stPageLink'] p{{font-size:.88rem;color:#475569;}}"
        f".st-key-{CHAVE} [data-testid='stPageLink'] [data-testid='stIconMaterial']{{color:#64748B;}}"
        "</style>"
    )


def render_sidebar_footer(pages: list) -> None:
    """Links para Configurações e "Sobre o Projeto" no pé da barra lateral (as páginas de `FOOTER_PAGES`)."""
    with st.sidebar.container(key=CHAVE):
        st.markdown(footer_css(), unsafe_allow_html=True)
        for spec, page in zip(FOOTER_PAGES, pages):
            st.page_link(page, label=spec.title, icon=FOOTER_ICONS[spec.path])
        # Uso de RAM: só aparece aqui perto do limite; o acompanhamento fica em Configurações › Ambiente.
        render_memory_alert()
