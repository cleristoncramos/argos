"""
Fonte da sazonalidade: sempre os fechamentos diários (decisão de 03/12/2026).

O roteiro de conferência no navegador (S03 e S28) mostrou que, em frequência
semanal, o mapa "Variação Mensal Histórica" e as médias por mês mudavam: a
semana que cruza a virada do mês ficava no mês do último pregão e trocava o
"fechamento do mês". Estes testes fixam a correção.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pandas.testing as pdt

from core.analyzer import create_monthly_return_matrix
from core.data_processor import aggregate_by_frequency, select_primary_variable
from core.seasonality import compare_monthly_averages, seasonal_source
from core.trend import monthly_close_table

ROOT = Path(__file__).resolve().parents[1]


def _daily(days: int = 400, start: str = "2022-01-01") -> pd.DataFrame:
    dates = pd.date_range(start, periods=days, freq="D")
    rng = np.random.default_rng(7)
    close = 100 * np.cumprod(1 + rng.normal(0, 0.03, len(dates)))
    return pd.DataFrame(
        {"Date": dates, "Open": close, "High": close, "Low": close, "Close": close, "Volume": 1}
    )


def test_daily_series_becomes_date_value():
    daily = _daily(10)
    source = seasonal_source(daily)
    assert list(source.columns) == ["Date", "Value"]
    assert source["Value"].tolist() == daily["Close"].tolist()


def test_duplicates_and_bad_rows_are_cleaned():
    daily = pd.DataFrame(
        {
            "Date": ["2024-01-02", "2024-01-01", "2024-01-02", "nao e data"],
            "Close": [11.0, 10.0, 12.0, 5.0],
        }
    )
    source = seasonal_source(daily)
    assert source["Date"].dt.strftime("%Y-%m-%d").tolist() == ["2024-01-01", "2024-01-02"]
    assert source["Value"].tolist() == [10.0, 12.0]


def test_without_daily_uses_fallback_or_empty_frame():
    fallback = pd.DataFrame({"Date": pd.to_datetime(["2024-01-31"]), "Value": [1.0]})
    assert seasonal_source(None, fallback) is fallback
    assert seasonal_source(pd.DataFrame(), fallback) is fallback
    assert seasonal_source(pd.DataFrame({"Date": [], "Open": []}), fallback) is fallback
    empty = seasonal_source(None)
    assert empty.empty and list(empty.columns) == ["Date", "Value"]


def test_matrix_is_the_same_for_any_chosen_frequency():
    daily = _daily()
    reference = create_monthly_return_matrix(seasonal_source(daily), "Value")

    weekly = select_primary_variable(aggregate_by_frequency(daily, "Semanal"), "Close")
    weekly_matrix = create_monthly_return_matrix(weekly, "Value")
    # O defeito que motivou a correção: a série semanal muda o mapa.
    assert not weekly_matrix.equals(reference)

    for frequency in ("Diário", "Semanal", "Mensal"):
        _ = aggregate_by_frequency(daily, frequency)  # a escolha na tela não entra na fonte
        pdt.assert_frame_equal(create_monthly_return_matrix(seasonal_source(daily), "Value"), reference)


def test_comparison_averages_and_trend_use_daily_closes():
    daily = {"A": _daily(), "B": _daily(300, "2022-03-15")}
    source = {symbol: seasonal_source(frame) for symbol, frame in daily.items()}
    means, counts = compare_monthly_averages(source, as_of=pd.Timestamp("2030-01-01"))

    for symbol, frame in daily.items():
        matrix = create_monthly_return_matrix(seasonal_source(frame), "Value")
        pdt.assert_series_equal(means[symbol], matrix.mean(axis=0).reindex(means.index), check_names=False)
        assert counts[symbol].sum() == matrix.notna().sum().sum()

    closes = monthly_close_table(source, as_of=pd.Timestamp("2030-01-01"))
    last_jan = daily["A"][daily["A"]["Date"].dt.to_period("M") == pd.Period("2022-01")]["Close"].iloc[-1]
    assert closes.loc[pd.Period("2022-01"), "A"] == last_jan


def test_pages_feed_seasonality_with_daily_closes():
    individual = (ROOT / "app/views/analise_individual.py").read_text(encoding="utf-8")
    assert 'df_sazonal = seasonal_source(st.session_state.get("asset_daily"), df)' in individual
    assert 'create_monthly_return_matrix(df_sazonal, "Value")' in individual
    assert "window_returns(df_sazonal," in individual
    assert individual.count('render_chart_explanation(df_sazonal,') == 2

    comparison = (ROOT / "app/views/comparacao_ativos.py").read_text(encoding="utf-8")
    assert 'st.session_state["comparison_daily"]' in comparison
    assert "compare_monthly_averages(monthly_source)" in comparison
    assert "monthly_close_table(monthly_source)" in comparison
