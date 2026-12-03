"""
Sazonalidade por anos, meses e janela de retorno (Plano 2, Bloco 2).

Funções puras, sem Streamlit. Unidade: PERCENTUAL (mesma do `analyzer`):
5.0 significa 5%. Os nomes de mês seguem `core.analyzer.ORDERED_MONTHS`.

Regras de método:
- O fechamento de um mês é o último valor observado naquele mês.
- A janela de retorno vai do fechamento do mês de entrada ao fechamento do
  mês de saída: P(saída) / P(entrada) - 1. Janelas longas são compostas, não
  somadas. "Setembro -> outubro" é, portanto, o retorno de outubro.
- Dados ausentes não são interpolados: o ano sai da média e do N.
- O mês em andamento (o mês de `as_of`) nunca entra como mês completo.
"""

from typing import Dict, Iterable, Optional, Tuple, Union

import numpy as np
import pandas as pd

from core.analyzer import ORDERED_MONTHS, create_monthly_return_matrix

MonthRef = Union[int, str]

# Texto metodológico obrigatório (Plano 2, Bloco 2). Linguagem descritiva:
# sem recomendação, sem previsão.
SEASONALITY_METHOD_TEXT = (
    "A média histórica representa o comportamento agregado dos anos disponíveis. "
    "Um ano específico pode divergir significativamente dessa média. "
    "A sazonalidade deve ser interpretada como evidência histórica descritiva, "
    "não como padrão determinístico."
)

SEASONALITY_WINDOW_NOTE = (
    "A janela vai do fechamento do mês de entrada ao fechamento do mês de saída. "
    "Por exemplo, de setembro a outubro corresponde ao retorno de outubro. "
    "Janelas com mais de um mês são compostas, não somadas. "
    "Anos sem os dois fechamentos ficam de fora, e o mês em andamento não é "
    "tratado como mês completo."
)


def _to_month_number(month: MonthRef) -> int:
    """Converte 1..12 ou o nome abreviado ("Set") em número do mês."""
    if isinstance(month, str):
        if month not in ORDERED_MONTHS:
            raise ValueError(f"Mês desconhecido: {month!r}.")
        return ORDERED_MONTHS.index(month) + 1
    if isinstance(month, (int, np.integer)) and 1 <= int(month) <= 12:
        return int(month)
    raise ValueError(f"Mês desconhecido: {month!r}.")


def _as_of_period(as_of: Optional[pd.Timestamp]) -> pd.Period:
    reference = pd.Timestamp.today() if as_of is None else pd.Timestamp(as_of)
    return reference.to_period("M")


def seasonal_source(
    daily: Optional[pd.DataFrame],
    fallback: Optional[pd.DataFrame] = None,
    price_col: str = "Close",
    date_col: str = "Date",
) -> pd.DataFrame:
    """
    Série que alimenta a sazonalidade: fechamentos diários em (`Date`, `Value`).

    O fechamento do mês é o último pregão do mês, qualquer que seja a
    frequência escolhida na tela. Com a série semanal, a semana que cruza a
    virada do mês ficava no mês seguinte e mudava esse fechamento (roteiro de
    03/12/2026, S03 e S28). Sem a série diária (`daily` vazio ou sem a coluna
    de preço), devolve `fallback` como está.
    """
    if daily is None or daily.empty or price_col not in daily.columns or date_col not in daily.columns:
        return fallback if fallback is not None else pd.DataFrame(columns=[date_col, "Value"])

    data = daily[[date_col, price_col]].rename(columns={price_col: "Value"}).copy()
    data[date_col] = pd.to_datetime(data[date_col], errors="coerce")
    data["Value"] = pd.to_numeric(data["Value"], errors="coerce")
    data = data.dropna().sort_values(date_col)
    return data.drop_duplicates(subset=date_col, keep="last").reset_index(drop=True)


def monthly_closes(
    df: pd.DataFrame,
    value_col: str = "Value",
    date_col: str = "Date",
    as_of: Optional[pd.Timestamp] = None,
) -> pd.Series:
    """
    Último valor de cada mês, indexado por período mensal contínuo.

    Meses sem dados ficam NaN (sem preenchimento). O mês em andamento
    (o de `as_of`; por padrão, o de hoje) também fica NaN.
    """
    for column in (date_col, value_col):
        if column not in df.columns:
            raise ValueError(f"A coluna '{column}' não existe no DataFrame.")

    data = df[[date_col, value_col]].copy()
    data[date_col] = pd.to_datetime(data[date_col], errors="coerce")
    data[value_col] = pd.to_numeric(data[value_col], errors="coerce")
    data = data.dropna().sort_values(date_col)

    if data.empty:
        return pd.Series(dtype=float)

    closes = data.groupby(data[date_col].dt.to_period("M"))[value_col].last()
    closes = closes.reindex(
        pd.period_range(closes.index.min(), closes.index.max(), freq="M")
    )

    in_progress = _as_of_period(as_of)
    if in_progress in closes.index:
        closes.loc[in_progress] = np.nan

    return closes


def exclude_month_in_progress(
    matrix: pd.DataFrame,
    as_of: Optional[pd.Timestamp] = None,
) -> pd.DataFrame:
    """Cópia da matriz ano x mês com a célula do mês em andamento vazia."""
    result = matrix.copy()
    period = _as_of_period(as_of)
    month_name = ORDERED_MONTHS[period.month - 1]

    if period.year in result.index and month_name in result.columns:
        result.loc[period.year, month_name] = np.nan

    return result


def filter_monthly_matrix(
    matrix: pd.DataFrame,
    years: Optional[Iterable[int]] = None,
    months: Optional[Iterable[str]] = None,
) -> pd.DataFrame:
    """
    Submatriz com os anos e meses escolhidos. `None` significa todos.
    Anos ou meses que não existem na matriz são ignorados.
    """
    result = matrix

    if years is not None:
        wanted_years = set(int(year) for year in years)
        result = result.loc[[y for y in result.index if int(y) in wanted_years]]

    if months is not None:
        wanted = set(months)
        for name in wanted:
            _to_month_number(name)  # valida o nome
        result = result[[m for m in result.columns if m in wanted]]

    return result


def _positive_share(values: pd.DataFrame) -> pd.Series:
    """% de anos com retorno estritamente positivo, sobre os anos com dado."""
    counts = values.notna().sum(axis=0)
    positives = (values > 0).sum(axis=0)
    share = positives / counts.replace(0, np.nan) * 100
    return share


def seasonal_summary(
    matrix: pd.DataFrame,
    years: Optional[Iterable[int]] = None,
) -> pd.DataFrame:
    """
    Resumo por mês do calendário: todos os anos (geral) x anos do recorte.

    Colunas (percentuais, exceto N): Média geral, Mediana geral,
    Anos positivos geral (%), N geral, Média do recorte, Mediana do recorte,
    Anos positivos recorte (%), N do recorte, Diferença (p.p.).
    A diferença é Média do recorte - Média geral, em pontos percentuais.
    Com `years=None`, o recorte coincide com o conjunto geral.
    """
    if matrix.empty:
        return pd.DataFrame()

    subset = filter_monthly_matrix(matrix, years=years)

    summary = pd.DataFrame(
        {
            "Média geral": matrix.mean(axis=0),
            "Mediana geral": matrix.median(axis=0),
            "Anos positivos geral (%)": _positive_share(matrix),
            "N geral": matrix.notna().sum(axis=0),
            "Média do recorte": subset.mean(axis=0),
            "Mediana do recorte": subset.median(axis=0),
            "Anos positivos recorte (%)": _positive_share(subset),
            "N do recorte": subset.notna().sum(axis=0),
        }
    )
    summary["Diferença (p.p.)"] = (
        summary["Média do recorte"] - summary["Média geral"]
    )
    summary.index.name = "Mês"

    return summary


def window_returns(
    df: pd.DataFrame,
    entry_month: MonthRef,
    exit_month: MonthRef,
    years: Optional[Iterable[int]] = None,
    value_col: str = "Value",
    date_col: str = "Date",
    as_of: Optional[pd.Timestamp] = None,
) -> pd.DataFrame:
    """
    Retorno da janela fechamento(entrada) -> fechamento(saída), por ano.

    O rótulo "Ano" é o ano da entrada. Se o mês de saída vem antes do mês de
    entrada no calendário (ex.: novembro -> fevereiro), a saída pertence ao
    ano seguinte. Anos com qualquer fechamento ausente (ou do mês em
    andamento) ficam de fora. Retorno em percentual.
    """
    m_in = _to_month_number(entry_month)
    m_out = _to_month_number(exit_month)

    if m_in == m_out:
        raise ValueError("Os meses de entrada e de saída devem ser diferentes.")

    closes = monthly_closes(df, value_col, date_col, as_of)
    columns = ["Ano", "Fechamento de entrada", "Fechamento de saída", "Retorno (%)"]

    if closes.empty:
        return pd.DataFrame(columns=columns)

    wanted = None if years is None else set(int(y) for y in years)
    wrap = m_out < m_in
    rows = []

    for year in sorted(set(closes.index.year)):
        if wanted is not None and year not in wanted:
            continue

        entry = pd.Period(year=year, month=m_in, freq="M")
        exit_ = pd.Period(year=year + (1 if wrap else 0), month=m_out, freq="M")

        if entry not in closes.index or exit_ not in closes.index:
            continue

        p_in, p_out = closes.loc[entry], closes.loc[exit_]

        if pd.isna(p_in) or pd.isna(p_out) or p_in <= 0:
            continue

        rows.append(
            {
                "Ano": year,
                "Fechamento de entrada": p_in,
                "Fechamento de saída": p_out,
                "Retorno (%)": (p_out / p_in - 1) * 100,
            }
        )

    return pd.DataFrame(rows, columns=columns)


def window_summary(window: pd.DataFrame) -> dict:
    """Média, mediana, % de anos positivos e N dos retornos da janela."""
    values = window["Retorno (%)"].dropna() if not window.empty else pd.Series(dtype=float)

    if values.empty:
        return {"N": 0, "Média": np.nan, "Mediana": np.nan, "Anos positivos (%)": np.nan}

    return {
        "N": int(len(values)),
        "Média": float(values.mean()),
        "Mediana": float(values.median()),
        "Anos positivos (%)": float((values > 0).sum() / len(values) * 100),
    }


def compare_monthly_averages(
    asset_data: Dict[str, pd.DataFrame],
    value_col: str = "Value",
    date_col: str = "Date",
    as_of: Optional[pd.Timestamp] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Média do retorno mensal por mês do calendário, lado a lado, por ativo.

    Usa todos os anos disponíveis de cada ativo (sem recorte por anos) e
    deixa de fora o mês em andamento. Devolve duas tabelas indexadas pelos
    12 meses (ordem do calendário) com um ativo por coluna:
    (médias em %, N de anos com dado). Ativos com históricos de tamanhos
    diferentes têm N diferentes; mês sem dado fica com média NaN e N = 0.
    """
    means, counts = {}, {}

    for symbol, frame in asset_data.items():
        matrix = create_monthly_return_matrix(frame, value_col, date_col)

        if matrix.empty:
            continue

        matrix = exclude_month_in_progress(matrix, as_of=as_of)
        means[symbol] = matrix.mean(axis=0)
        counts[symbol] = matrix.notna().sum(axis=0)

    if not means:
        return pd.DataFrame(), pd.DataFrame()

    mean_table = pd.DataFrame(means).reindex(ORDERED_MONTHS)
    count_table = pd.DataFrame(counts).reindex(ORDERED_MONTHS).fillna(0).astype(int)
    mean_table.index.name = count_table.index.name = "Mês"

    return mean_table, count_table

def pattern_breaks(window: pd.DataFrame, recent: int = 2) -> dict:
    """
    Anos em que a janela fugiu do sentido da maioria (DL2-G, reunião de 10/11/2026).

    O "padrão" é só o sentido mais frequente da variação (alta ou queda) nos anos
    disponíveis; variação zero não conta para nenhum lado. Devolve o sentido da
    maioria (None se houver empate ou menos de 2 anos), quantos anos o seguiram,
    os anos que fugiram dele e, entre os `recent` últimos anos, os que fugiram.
    """
    empty = {"direction": None, "following": 0, "n": 0, "breaks": [], "recent_breaks": [], "recent_years": []}
    if window.empty:
        return empty

    data = window.dropna(subset=["Retorno (%)"]).sort_values("Ano")
    years = [int(y) for y in data["Ano"]]
    values = list(data["Retorno (%)"])
    ups = sum(v > 0 for v in values)
    downs = sum(v < 0 for v in values)
    result = dict(empty, n=len(values), recent_years=years[-recent:])

    if len(values) < 2 or ups == downs:
        return result

    direction = "alta" if ups > downs else "queda"
    follows = (lambda v: v > 0) if direction == "alta" else (lambda v: v < 0)
    breaks = [y for y, v in zip(years, values) if not follows(v)]
    result.update(
        direction=direction,
        following=max(ups, downs),
        breaks=breaks,
        recent_breaks=[y for y in breaks if y in years[-recent:]],
    )
    return result
