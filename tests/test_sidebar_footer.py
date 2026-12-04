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
