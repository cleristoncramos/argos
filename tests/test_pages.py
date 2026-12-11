"""Ordem das páginas: menu principal, "Primeiros passos" e Get Started alinhados."""

import ast
from pathlib import Path

from app.ui.pages import ANALYSIS_PAGES, FOOTER_ICONS, FOOTER_PAGES, HOME_PAGE, MENU_PAGES, START_PAGE

APP = Path(__file__).resolve().parents[1] / "app"


def test_menu_has_only_the_analyses_and_footer_has_settings_and_about():
    assert [p.title for p in MENU_PAGES] == [
        "Análise Individual",
        "Comparação de Ativos",
        "Indicadores Técnicos",
        "Risco e Retorno",
        "Simulação de Aportes",
        "Panorama do Catálogo",
    ]
    assert MENU_PAGES == ANALYSIS_PAGES
    # Desde 03/12/2026, Configurações e "Sobre o Projeto" ficam no rodapé fixo da barra lateral.
    assert [p.title for p in FOOTER_PAGES] == ["Configurações", "Sobre o Projeto"]
    assert set(FOOTER_ICONS) == {p.path for p in FOOTER_PAGES}


def test_get_started_opens_the_first_menu_page():
    assert START_PAGE is MENU_PAGES[0]
    assert START_PAGE.path == "views/analise_individual.py"


def test_every_page_file_exists_and_has_a_description():
    pages = (*MENU_PAGES, *FOOTER_PAGES)
    for spec in (HOME_PAGE, *pages):
        assert (APP / spec.path).exists(), spec.path
    assert all(spec.description for spec in pages)
    assert len({spec.path for spec in pages}) == len(pages)


def test_menu_and_home_are_built_from_the_same_list():
    main = (APP / "main.py").read_text(encoding="utf-8")
    home = (APP / "views" / "home.py").read_text(encoding="utf-8")
    assert "for spec in MENU_PAGES" in main and "for spec in FOOTER_PAGES" in main
    assert '"Menu Principal": [home_page, *menu_pages, *footer_pages]' in main
    assert "render_sidebar_footer(footer_pages)" in main
    assert "zip(columns, ANALYSIS_PAGES)" in home and "st.switch_page(START_PAGE.path)" in home
    # Nenhuma das duas telas mantém uma lista própria de páginas
    for title in ("Sobre o Projeto", "Simulação de Aportes"):
        assert f'title="{title}"' not in main
        assert f'"{title}"' not in home


def test_every_date_field_uses_the_brazilian_format():
    # Todo campo de data é digitado como dd/mm/aaaa.
    calls = 0
    for path in APP.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "date_input":
                calls += 1
                formats = [k.value.value for k in node.keywords if k.arg == "format"]
                assert formats == ["DD/MM/YYYY"], f"{path.name}:{node.lineno}"
    assert calls == 4   # faixa de período no topo (De e Até, 10/12/2026), eventos e simulação
