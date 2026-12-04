"""Rodapé fixo da barra lateral com Configurações e "Sobre o Projeto" (pedido do autor, 03/12/2026)."""
from app.ui import sidebar_footer as rodape
from app.ui.pages import FOOTER_PAGES


def test_slug_das_paginas():
    assert rodape.page_slug("views/configuracoes.py") == "configuracoes"
    assert [rodape.page_slug(p.path) for p in FOOTER_PAGES] == ["configuracoes", "sobre_projeto"]


def test_css_esconde_as_duas_paginas_do_menu_e_prende_o_rodape():
    css = rodape.footer_css()
    for slug in ("configuracoes", "sobre_projeto"):
        assert f'[data-testid="stSidebarNav"] li:has(a[href$="/{slug}"])' in css
    assert "{display:none!important;}" in css
    assert "order:9999;margin-top:auto;position:sticky;bottom:0" in css
    assert "padding-bottom:0!important" in css          # o rodapé reserva o espaço do indicador de RAM


def test_casinha_rola_junto_com_o_menu():
    """Correção de 03/12/2026: com position:fixed, a casinha ficava parada e cobria o menu ao rolar."""
    from pathlib import Path
    main = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text(encoding="utf-8")
    bloco = main[main.index(".fixed-home-btn {"):]
    assert "position: absolute !important;" in bloco[:200] and "position: fixed" not in bloco[:200]
    assert "st.sidebar.markdown(" in main
    assert '[data-testid="stElementContainer"]:has(.fixed-home-btn)' in main
