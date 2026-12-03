"""
Ajustes cosméticos do roteiro de conferência no navegador (03/12/2026).

S05 e S11/S12 têm testes próprios em test_date_validation.py e test_data_quality.py.
Aqui ficam os ajustes de apresentação das páginas (S06, S08, S09, S30).
"""

from pathlib import Path

import plotly.graph_objects as go

from app.ui.charts import apply_custom_layout

ROOT = Path(__file__).resolve().parents[1]


def _page(name: str) -> str:
    return (ROOT / "app/views" / name).read_text(encoding="utf-8")


def test_chart_layout_uses_brazilian_separators():
    assert apply_custom_layout(go.Figure()).layout.separators == ",."


def test_heatmap_years_are_categories():
    page = _page("analise_individual.py")
    assert "y=[str(year) for year in df_matrix.index]" in page
    assert 'fig_heatmap.update_yaxes(autorange="reversed", type="category")' in page


def test_percent_change_chart_and_table_in_portuguese():
    page = _page("analise_individual.py")
    assert 'labels={"Date": "Data", "Pct_Change": "Variação (%)"}' in page
    assert '"Pct_Change": "Variação (%)",' in page and "header_labels=PROCESSED_HEADER_LABELS" in page


def test_no_dot_decimal_in_risk_texts():
    risk = _page("risco_retorno.py")
    for old in ('{min_dd_val:.2f}%', '{max_val:.2f}%', '{min_val:.2f}%', '{sharpe_value:.2f}', '**{risk_free_rate_pct:.2f}%**'):
        assert old not in risk
    assert 'f"Pior Queda: {format_number_br(min_dd_val)}%"' in risk

    comparison = _page("comparacao_ativos.py")
    assert "{risk_free_rate_pct:.2f}" not in comparison
    assert comparison.count("{format_number_br(risk_free_rate_pct)}%") == 3


def test_comparison_metrics_table_and_legend_fit():
    comparison = _page("comparacao_ativos.py")
    assert "min_width=0,\n        wrap_header=True," in comparison
    assert '"yanchor": "top",\n                "y": -0.15,' in comparison


def test_comparison_asset_table_fits_page_width():
    """Conferência no Streamlit Cloud (03/12/2026): a tabela de ativos do expansor rolava na horizontal."""
    from app.ui.tables import wrapped_text_cell

    assert wrapped_text_cell("Petrobras PN (PETR4.SA)") == ("Petrobras PN (PETR4.SA)", "text-align:left;white-space:normal;")
    assert wrapped_text_cell(None)[0] == "—"
    comparison = _page("comparacao_ativos.py")
    assert "min_width=900" not in comparison
    assert comparison.count('wrapped_text_cell,\n') == 6  # import + 5 colunas
