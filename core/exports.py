"""Geração de arquivos para download (CSV). Sem dependência de UI."""

import numbers
import re
import unicodedata

import pandas as pd

UTF8_BOM = b"\xef\xbb\xbf"
_INVALID_FILENAME_CHARS = re.compile(r"[^A-Za-z0-9._-]+")


def dataframe_to_csv_bytes(
    df: pd.DataFrame | None,
    *,
    sep: str = ";",
    decimal: str = ",",
    bom: bool = True,
) -> bytes:
    """
    Converte um DataFrame em CSV (UTF-8, sem a coluna de índice).

    Os padrões geram o formato do Excel em português (ponto e vírgula como
    separador, vírgula decimal e BOM UTF-8 para os acentos), adotado em
    03/12/2026 (roteiro de conferência, S18): antes, o arquivo abria com tudo
    na coluna A. `sep=","`, `decimal="."` e `bom=False` dão o CSV
    internacional, para pandas, R ou planilhas em inglês.
    Devolve bytes vazios quando `df` é None.
    """
    if df is None:
        return b""

    if decimal != ".":
        df = _object_floats_with_decimal(df, decimal)
    encoded = df.to_csv(index=False, sep=sep, decimal=decimal).encode("utf-8")
    return UTF8_BOM + encoded if bom else encoded


def _object_floats_with_decimal(df: pd.DataFrame, decimal: str) -> pd.DataFrame:
    """
    O `decimal` do pandas só vale para colunas numéricas. Em colunas mistas (texto e número, como
    "Valor" em `risk_metrics_frame`), os números saíam com ponto; aqui viram texto com o separador pedido.
    """
    object_cols = [col for col in df.columns if df[col].dtype == object]
    if not object_cols:
        return df

    def convert(value):
        if isinstance(value, numbers.Real) and not isinstance(value, (bool, numbers.Integral)):
            return repr(float(value)).replace(".", decimal)
        return value

    result = df.copy()
    for col in object_cols:
        result[col] = result[col].map(convert)
    return result


def csv_filename(*parts: str) -> str:
    """
    Monta um nome de arquivo .csv seguro a partir de partes de texto.

    Remove acentos e o prefixo "^" de índices, troca caracteres inválidos por
    "_" e junta as partes com "_". Sem nenhuma parte útil, devolve "dados.csv".
    Exemplos: ("^BVSP", "risco") -> "BVSP_risco.csv";
    ("USDBRL=X", "dados") -> "USDBRL_X_dados.csv".
    """
    cleaned = []
    for part in parts:
        text = unicodedata.normalize("NFKD", str(part).strip().lstrip("^"))
        text = text.encode("ascii", "ignore").decode("ascii")
        text = _INVALID_FILENAME_CHARS.sub("_", text).strip("_")
        if text:
            cleaned.append(text)

    return ("_".join(cleaned) or "dados") + ".csv"


# Parâmetros do Sharpe registrados junto das métricas exportadas (decisão do orientador, 29/11/2026):
# o padrão é 0%, mas o usuário pode informar outra taxa, e o valor efetivamente usado vai no arquivo.
RISK_FREE_COLUMN = "Taxa livre de risco anual usada no Sharpe (%)"
FACTOR_COLUMN = "Fator de anualização"


def with_sharpe_parameters(df: pd.DataFrame, risk_free_pct: float, annualization_factor: float) -> pd.DataFrame:
    """Cópia da tabela de métricas com a taxa livre de risco e o fator usados, em cada linha."""
    result = df.copy()
    result[RISK_FREE_COLUMN] = float(risk_free_pct)
    result[FACTOR_COLUMN] = float(annualization_factor)
    return result


def risk_metrics_frame(metrics, risk_free_pct: float, annualization_factor: float, context=()) -> pd.DataFrame:
    """
    Métricas de risco e retorno de um ativo em duas colunas (Item, Valor), em decimal como no cálculo,
    seguidas da taxa livre de risco e do fator usados. `context`: pares (rótulo, valor) que vão antes,
    como ativo, período e frequência.
    """
    rows = [(str(label), value) for label, value in context]
    rows += [(str(name), value) for name, value in metrics.items()]
    rows += [(RISK_FREE_COLUMN, float(risk_free_pct)), (FACTOR_COLUMN, float(annualization_factor))]
    return pd.DataFrame(rows, columns=["Item", "Valor"])
