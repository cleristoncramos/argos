"""Faixa de período no topo das páginas (10/12/2026): atalhos, datas e o texto sob elas."""

from datetime import date

from core.asset_range import AssetRange
from core.period_bar import SHORTCUTS, bar_caption, matching_shortcut, period_label, shortcut_dates
from core.periods import CUSTOM_PERIOD, FULL_PERIOD

HOJE = date(2026, 12, 10)
RNG = AssetRange(date(2014, 9, 17), date(2026, 12, 9))
NOVO = AssetRange(date(2024, 6, 3), date(2026, 12, 9))


def test_atalhos_sao_os_periodos_sem_o_personalizado():
    assert SHORTCUTS == ["1 ano", "3 anos", "5 anos", "10 anos", FULL_PERIOD]
    assert CUSTOM_PERIOD not in SHORTCUTS


def test_atalho_preenche_as_datas_e_respeita_o_historico():
    assert shortcut_dates("1 ano", HOJE, None) == (date(2025, 12, 10), HOJE, False)
    inicio, fim, ajustado = shortcut_dates(FULL_PERIOD, HOJE, RNG)
    assert inicio == RNG.first and not ajustado
    inicio, _, ajustado = shortcut_dates("5 anos", HOJE, NOVO)
    assert inicio == NOVO.first and ajustado


def test_datas_digitadas_marcam_o_atalho_que_coincide_ou_nenhum():
    inicio, fim, _ = shortcut_dates("3 anos", HOJE, RNG)
    assert matching_shortcut(inicio, fim, HOJE, RNG) == "3 anos"
    assert matching_shortcut(date(2020, 1, 2), fim, HOJE, RNG) is None
    assert period_label("3 anos") == "3 anos"
    assert period_label(None) == CUSTOM_PERIOD


def test_texto_sob_as_datas_so_mostra_o_historico_disponivel():
    """Enxuto (10/12/2026): o período escolhido já aparece nas datas "De" e "Até"."""
    assert bar_caption("3 anos", RNG) == "📅 Dados disponíveis de 17/09/2014 a 09/12/2026."
    assert bar_caption(None, RNG) == bar_caption(FULL_PERIOD, RNG)
    assert bar_caption(FULL_PERIOD, None) == "Série completa: cada ativo começa na sua primeira data disponível."
    assert bar_caption("1 ano", None) == "" and bar_caption(None, None) == ""


def test_frequencia_acompanha_o_periodo_no_topo_e_sai_da_barra_lateral():
    """Pedido do autor (10/12/2026): a frequência fica na faixa do topo, ao lado das datas."""
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[1]
    faixa = (raiz / "app/ui/period_bar.py").read_text(encoding="utf-8")
    barra = (raiz / "app/ui/sidebar.py").read_text(encoding="utf-8")
    comparacao = (raiz / "app/views/comparacao_ativos.py").read_text(encoding="utf-8")
    assert '"Frequência"' in faixa and "config.FREQUENCIES" in faixa
    assert '"Frequência"' not in barra and '"Frequência"' not in comparacao


def test_trocar_periodo_ou_frequencia_refaz_a_analise_carregada():
    """Pedido do autor (10/12/2026): a faixa do topo muda os gráficos sem precisar do botão."""
    from core.period_bar import needs_reload

    antes = ("PETR4.SA", date(2000, 1, 3), HOJE, "Diário")
    assert needs_reload(True, antes, ("PETR4.SA", date(2023, 12, 10), HOJE, "Diário"))
    assert needs_reload(True, antes, ("PETR4.SA", date(2000, 1, 3), HOJE, "Mensal"))
    assert not needs_reload(True, antes, antes)
    # Sem análise carregada, sem registro anterior ou com outro ativo, continua valendo o botão.
    assert not needs_reload(False, antes, ("PETR4.SA", date(2023, 12, 10), HOJE, "Diário"))
    assert not needs_reload(True, None, antes)
    assert not needs_reload(True, antes, ("VALE3.SA", date(2000, 1, 3), HOJE, "Mensal"))


def test_pagina_abre_com_a_analise_feita_em_outra_pagina():
    """Pedido do autor (10/12/2026): os parâmetros já carregados valem para as demais páginas, sem clique."""
    from core.period_bar import follows_last_analysis

    feita = ("PETR4.SA", date(2000, 1, 3), HOJE, "Diário")
    assert follows_last_analysis(feita, None, feita)
    assert follows_last_analysis(feita, ("PETR4.SA", date(2023, 12, 10), HOJE, "Diário"), feita)
    # Já carregada com esses parâmetros, sem análise anterior, ou mostrando outros parâmetros: nada a fazer.
    assert not follows_last_analysis(feita, feita, feita)
    assert not follows_last_analysis(None, None, feita)
    assert not follows_last_analysis(feita, None, ("VALE3.SA", date(2000, 1, 3), HOJE, "Diário"))


def test_ativo_da_ultima_analise_entra_na_selecao_da_comparacao():
    from core.period_bar import symbols_with

    assert symbols_with("PETR4.SA", [], 5) == ["PETR4.SA"]
    assert symbols_with("PETR4.SA", ["VALE3.SA"], 5) == ["PETR4.SA", "VALE3.SA"]
    assert symbols_with("VALE3.SA", ["PETR4.SA", "VALE3.SA"], 5) == ["PETR4.SA", "VALE3.SA"]
    assert symbols_with("A", ["B", "C", "D", "E", "F"], 5) == ["A", "B", "C", "D", "E"]
