"""Conteúdo da página Sobre o Projeto (app/ui/about.py)."""

import re
from pathlib import Path

from app.ui import about
from app.ui.landing import ACADEMIC_INFO, catalog_stats
from app.ui.pages import ABOUT_PAGE, ANALYSIS_PAGES
from core.assets import ASSET_GROUPS, ASSETS


def _page_html() -> str:
    stats = catalog_stats(ASSETS)
    return "".join((
        about.build_hero_html(stats),
        about.build_context_html(),
        about.build_research_html(),
        about.build_modules_html(),
        about.build_methodology_html(),
        about.build_data_html(stats, about.group_counts(ASSETS, ASSET_GROUPS)),
        about.build_quality_html(),
        about.build_language_html(),
        about.build_team_html(),
        about.build_disclaimer_html(),
    ))


def test_page_no_longer_has_the_welcome_banner_or_inaccurate_claims():
    html = _page_html()
    assert "Bem-vindo" not in html
    assert "menu lateral esquerdo" not in html
    assert "tempo real" not in html.replace("Dados em tempo real: as séries são históricas", "")


def test_research_section_is_a_short_overview():
    html = about.build_research_html()
    assert about.RESEARCH_AIM in html
    assert html.count('class="ab-card"') == len(about.RESEARCH_GOALS)
    for title, _ in about.RESEARCH_GOALS:
        assert title in html
    assert "aprendizado de máquina" in html
    # Sem pergunta fechada nem situação de cada objetivo.
    assert "Pergunta de pesquisa" not in html
    assert "Situação" not in html


def test_modules_follow_the_menu_order():
    html = about.build_modules_html()
    positions = [html.index(spec.title) for spec in ANALYSIS_PAGES]
    assert positions == sorted(positions)
    assert set(about.MODULE_DETAILS) == {spec.path for spec in ANALYSIS_PAGES}
    # A própria página Sobre o Projeto não tem cartão na seção de módulos.
    assert ABOUT_PAGE.title not in html


def test_catalog_numbers_come_from_the_catalog():
    groups = about.group_counts(ASSETS, ASSET_GROUPS)
    assert len(groups) == len(ASSET_GROUPS)
    assert sum(count for _, _, count in groups) == len(ASSETS)
    html = about.build_data_html(catalog_stats(ASSETS), groups)
    assert html.count('class="ab-group"') == len(ASSET_GROUPS)


def test_team_section_uses_the_academic_record():
    html = about.build_team_html()
    for key in ("institution", "center", "course", "author", "advisor"):
        assert ACADEMIC_INFO[key] in html


def test_about_css_has_no_rounded_corners():
    radii = re.findall(r"border-radius\s*:\s*([^;}\s]+)", about.ABOUT_CSS)
    assert all(value in ("0", "0!important") for value in radii), radii


def test_origem_do_nome_argos():
    from app.ui.about import NAME_ANALOGIES, NAME_ORIGIN, build_name_html
    from core.disclaimers import contains_forbidden_phrase
    for termo in ("Jasão", "velocino de ouro", "Argo", "argonautas", "Atena", "Cólquida"):
        assert termo in NAME_ORIGIN, termo
    assert [t for t, _ in NAME_ANALOGIES] == ["O navio", "A tripulação", "O mar", "O velocino"]
    html = build_name_html()
    assert "Por que Argos" in html and "A viagem do Argo" in html and "ab-cards-2" in html
    # A analogia segue as regras da plataforma: sem promessa de lucro e sem previsão.
    velocino = dict(NAME_ANALOGIES)["O velocino"]
    assert "não é um lucro" in velocino and "nenhum dado histórico oferece garantia" in velocino
    assert "não prevê" in dict(NAME_ANALOGIES)["O navio"]
    for texto in (NAME_ORIGIN, *dict(NAME_ANALOGIES).values()):
        assert contains_forbidden_phrase(texto) is None


def test_aba_por_que_argos_no_modal_academico():
    from app.ui.about import (
        NAME_ANALOGIES,
        NAME_ANALOGIES_SHORT,
        NAME_ORIGIN,
        NAME_ORIGIN_SHORT,
        build_name_modal_html,
    )
    from app.ui.landing import ACADEMIC_MODAL_CSS
    from core.disclaimers import contains_forbidden_phrase

    html = build_name_modal_html()
    assert "A viagem do Argo" in html and "Jasão" in html and "O que o mito tem a ver com o sistema" in html
    assert html.count('class="ac-nm-card"') == 4 and "04</span>" in html and "ab-" not in html
    assert ".ac-nm-grid" in ACADEMIC_MODAL_CSS and ".ac-nm-story" in ACADEMIC_MODAL_CSS
    # Versão curta: os mesmos quatro itens da página Sobre o Projeto, uma frase cada.
    assert [t for t, _ in NAME_ANALOGIES_SHORT] == [t for t, _ in NAME_ANALOGIES]
    assert len(NAME_ORIGIN_SHORT) < len(NAME_ORIGIN) / 2
    for title, text in NAME_ANALOGIES_SHORT:
        assert len(text.split()) <= 20 and text.count(".") == 1, title
    assert "não é o lucro" in dict(NAME_ANALOGIES_SHORT)["O velocino"]
    assert "sem prever" in dict(NAME_ANALOGIES_SHORT)["O navio"]
    for text in (NAME_ORIGIN_SHORT, *dict(NAME_ANALOGIES_SHORT).values()):
        assert contains_forbidden_phrase(text) is None


def test_selo_de_prototipo_evolutivo():
    """Ata de 30/09 e decisão do orientador de 29/11/2026: selo na interface e texto no Sobre o Projeto."""
    from app.ui.prototype_badge import badge_html
    from core.disclaimers import PROTOTYPE_BADGE, PROTOTYPE_NOTICE, contains_forbidden_phrase
    assert PROTOTYPE_BADGE == "Protótipo em evolução" and "protótipo evolutivo" in PROTOTYPE_NOTICE
    assert contains_forbidden_phrase(PROTOTYPE_NOTICE) is None
    html = badge_html()
    assert 'class="argos-prototype"' in html and "Protótipo em evolução" in html and 'role="note"' in html
    # Discreto: a frase completa fica só na dica do mouse e no rótulo para leitores de tela.
    assert html.count(PROTOTYPE_NOTICE) == 2 and f'title="{PROTOTYPE_NOTICE}"' in html
    assert "<p" not in html
    assert "<b>Protótipo em evolução.</b>" in about.build_disclaimer_html()
    main = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text(encoding="utf-8")
    assert "render_prototype_badge()" in main


def test_selo_fica_ao_lado_do_logo_sem_linha_propria():
    """Pedido do autor (03/12/2026): o selo sai do meio da barra lateral e vai para o lado do logo ARGOS."""
    from app.ui import prototype_badge as selo
    html = selo.badge_html()
    assert ">Protótipo<br>em evolução</div>" in html                     # duas linhas curtas
    assert f"position:absolute;top:{selo.TOP}px;left:{selo.LEFT}px" in selo.BADGE_CSS
    # o contêiner do Streamlit não ocupa espaço: nada entre o menu e os parâmetros
    assert ':has(.argos-prototype){position:static!important;height:0!important' in selo.BADGE_CSS


def test_secao_da_camada_de_linguagem():
    """Atualizada em 02/12/2026: modo experimental restrito, validação da rodada 2 e limites."""
    from core.disclaimers import contains_forbidden_phrase
    html = about.build_language_html()
    assert "07 · Explicação assistida" in html and "A camada de linguagem" in html
    assert html.count("<tr>") == len(about.LANGUAGE_HOW) and html.count('class="ab-card"') == len(about.LANGUAGE_STEPS)
    assert "20 de 20" in html and "modo experimental restrito" in html and "17 verificações" in html
    # Resumida em 03/12/2026: sem o histórico das rodadas nem as decisões e liberações do orientador.
    for termo in ("orientador", "liberou", "Rodada", "Fase 1", "decisoes_orientador", "DL3"):
        assert termo not in html, termo
    assert "08 · Equipe" in about.build_team_html()
    textos = [about.LANGUAGE_LEAD, *dict(about.LANGUAGE_HOW).values(), *dict(about.LANGUAGE_STEPS).values(),
              *about.LANGUAGE_LIMITS, dict(about.QUALITY)["Explicação assistida"]]
    for texto in textos:
        assert contains_forbidden_phrase(texto) is None, texto
    assert "desligado por padrão" not in about.build_quality_html()
