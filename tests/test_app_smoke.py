"""
Teste de fumaça: a página inicial e o estado inicial de cada página abrem sem
exceção (Streamlit AppTest, sem rede: as páginas de análise só consultam dados
depois do clique do usuário).

Motivo: em 25/10/2026, a inclusão da sétima página quebrou a grade de
"Primeiros passos" da página inicial (IndexError), e o erro só apareceu na
conferência da versão publicada.
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.ui.pages import ANALYSIS_PAGES, FOOTER_PAGES, MENU_PAGES

APP = Path(__file__).resolve().parents[1] / "app"


def test_home_opens_with_one_card_per_analysis_module():
    at = AppTest.from_file(str(APP / "main.py"), default_timeout=60)
    at.run()
    assert not at.exception, [e.message for e in at.exception]
    # "Configurações" e "Sobre o Projeto" ficam só no rodapé da barra lateral, sem cartão na página inicial.
    links = [link for link in at.get("page_link") if link not in at.sidebar.get("page_link")]
    assert len(links) == len(ANALYSIS_PAGES) == len(MENU_PAGES)
    rodape = at.sidebar.get("page_link")
    assert [link.proto.label for link in rodape] == [spec.title for spec in FOOTER_PAGES]
    assert all("sobre_projeto" not in link.proto.page for link in links)
    assert all("configuracoes" not in link.proto.page for link in links)


@pytest.mark.parametrize("spec", (*MENU_PAGES, *FOOTER_PAGES), ids=lambda spec: spec.title)
def test_every_page_opens_in_its_initial_state(spec):
    at = AppTest.from_file(str(APP / spec.path), default_timeout=60)
    at.run()
    assert not at.exception, [e.message for e in at.exception]


def test_comparacao_carrega_e_a_faixa_do_topo_refaz_a_comparacao(monkeypatch):
    """
    10/12/2026: a faixa de período no topo quebrou o botão "Comparar ativos" (NameError em `today`), e
    nenhum teste clicava nele. Agora a comparação roda com os dados da demonstração (sem rede), e trocar
    o atalho de período na faixa do topo refaz a comparação sem clicar no botão.
    """
    monkeypatch.setenv("ARGOS_DEMO_MODE", "on")
    at = AppTest.from_file(str(APP / "views" / "comparacao_ativos.py"), default_timeout=120)
    at.session_state["comparison_symbols_input"] = "PETR4.SA,VALE3.SA"
    at.session_state["comparison_symbols_widget"] = ["PETR4.SA", "VALE3.SA"]
    at.run()
    at.sidebar.button(key="comparison_load_button").click().run()
    assert not at.exception, [e.message for e in at.exception]
    assert at.session_state["comparison_loaded"]
    primeira = at.session_state["comparison_query"]

    at.session_state["comparison_bar_period_pills"] = "1 ano"
    at.run()
    assert not at.exception, [e.message for e in at.exception]
    assert at.session_state["comparison_loaded"]
    assert at.session_state["comparison_query"] != primeira


def test_analise_individual_a_faixa_do_topo_refaz_a_analise_carregada(monkeypatch):
    """Pedido do autor (10/12/2026): trocar período ou frequência no topo muda os gráficos sem o botão."""
    monkeypatch.setenv("ARGOS_DEMO_MODE", "on")
    at = AppTest.from_file(str(APP / "views" / "analise_individual.py"), default_timeout=120)
    at.session_state["asset_group"] = "br_stocks"
    at.session_state["asset_symbol"] = "PETR4.SA"
    at.run()
    at.sidebar.button(key="asset_load_button").click().run()
    assert not at.exception, [e.message for e in at.exception]
    primeira = at.session_state["asset_query"]
    assert at.session_state["asset_loaded"] and primeira is not None
    # O quadro dos dados não repete o "Período solicitado": as datas "De" e "Até" do topo já o mostram.
    textos = [m.value for m in at.markdown]
    assert any(t.startswith("**Período disponível**") for t in textos)
    assert not any("Período solicitado" in t for t in textos)

    at.session_state["asset_load_button_period_pills"] = "1 ano"
    at.run()
    segunda = at.session_state["asset_query"]
    assert not at.exception and at.session_state["asset_loaded"]
    assert segunda != primeira

    at.selectbox(key="asset_load_button_frequency_select").set_value("Mensal").run()
    assert not at.exception and at.session_state["asset_loaded"]
    assert at.session_state["asset_query"] != segunda
    assert at.session_state["asset_frequency"] == "Mensal"


def test_indicadores_abre_com_a_analise_feita_na_analise_individual(monkeypatch):
    """
    Pedido do autor (10/12/2026): quem carregou a Análise Individual e abre Indicadores Técnicos vê a análise
    pronta, com o mesmo ativo, período e frequência, sem clicar em "Gerar análise técnica".
    """
    monkeypatch.setenv("ARGOS_DEMO_MODE", "on")
    individual = AppTest.from_file(str(APP / "views" / "analise_individual.py"), default_timeout=120)
    individual.session_state["asset_group"] = "br_stocks"
    individual.session_state["asset_symbol"] = "PETR4.SA"
    individual.run()
    individual.session_state["asset_load_button_period_pills"] = "3 anos"
    individual.sidebar.button(key="asset_load_button").click().run()
    assert not individual.exception and individual.session_state["asset_loaded"]

    # O estado da sessão vale para todas as páginas; aqui ele é levado para a página de Indicadores.
    indicadores = AppTest.from_file(str(APP / "views" / "indicadores_tecnicos.py"), default_timeout=120)
    for chave in ("asset_group", "asset_symbol", "asset_period", "asset_start_date", "asset_end_date",
                  "asset_frequency", "asset_shared_params"):
        indicadores.session_state[chave] = individual.session_state[chave]
    indicadores.run()
    assert not indicadores.exception, [e.message for e in indicadores.exception]
    assert indicadores.session_state["indicators_loaded"]
    assert indicadores.session_state["indicators_load_button_last_params"] == individual.session_state[
        "asset_shared_params"
    ]


def _analise_individual_carregada(periodo: str) -> AppTest:
    individual = AppTest.from_file(str(APP / "views" / "analise_individual.py"), default_timeout=120)
    individual.session_state["asset_group"] = "br_stocks"
    individual.session_state["asset_symbol"] = "PETR4.SA"
    individual.run()
    individual.session_state["asset_load_button_period_pills"] = periodo
    individual.sidebar.button(key="asset_load_button").click().run()
    assert not individual.exception and individual.session_state["asset_loaded"]
    return individual


def test_comparacao_traz_ativo_periodo_e_frequencia_da_ultima_analise(monkeypatch):
    """
    Pedido do autor (10/12/2026): a Comparação abre com o ativo da última análise na seleção e com o mesmo
    período e frequência; com dois ativos ou mais, a comparação já aparece feita.
    """
    monkeypatch.setenv("ARGOS_DEMO_MODE", "on")
    individual = _analise_individual_carregada("3 anos")
    shared = individual.session_state["asset_shared_params"]

    comparacao = AppTest.from_file(str(APP / "views" / "comparacao_ativos.py"), default_timeout=120)
    for chave in ("asset_group", "asset_symbol", "asset_period", "asset_start_date", "asset_end_date",
                  "asset_frequency", "asset_shared_params"):
        comparacao.session_state[chave] = individual.session_state[chave]
    comparacao.session_state["comparison_symbols_input"] = "VALE3.SA"
    comparacao.session_state["comparison_symbols_widget"] = ["VALE3.SA"]
    comparacao.run()
    assert not comparacao.exception, [e.message for e in comparacao.exception]
    assert comparacao.session_state["comparison_symbols_widget"] == ["PETR4.SA", "VALE3.SA"]
    assert comparacao.session_state["comparison_bar_period_pills"] == "3 anos"
    assert comparacao.session_state["comparison_start_date"] == shared[1]
    assert comparacao.session_state["comparison_frequency"] == shared[3]
    assert comparacao.session_state["comparison_loaded"]

    # Mudanças feitas na própria Comparação não são desfeitas na execução seguinte.
    comparacao.session_state["comparison_bar_period_pills"] = "1 ano"
    comparacao.run()
    assert comparacao.session_state["comparison_bar_period_pills"] == "1 ano"
