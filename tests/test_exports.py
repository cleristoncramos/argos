import io

import pandas as pd

from core.exports import UTF8_BOM, csv_filename, dataframe_to_csv_bytes


def _sample():
    return pd.DataFrame(
        {
            "Date": pd.to_datetime(["2024-01-31", "2024-02-29"]),
            "Ativo": ["Ação", "Café"],
            "Value": [10.5, 11.25],
        }
    )


def test_csv_roundtrip_has_no_index_column():
    data = dataframe_to_csv_bytes(_sample())

    restored = pd.read_csv(io.BytesIO(data), sep=";", decimal=",", encoding="utf-8-sig", parse_dates=["Date"])

    assert list(restored.columns) == ["Date", "Ativo", "Value"]
    assert restored["Value"].tolist() == [10.5, 11.25]
    assert restored["Date"].iloc[0] == pd.Timestamp("2024-01-31")


def test_csv_is_utf8_and_keeps_accents():
    data = dataframe_to_csv_bytes(_sample())

    assert isinstance(data, bytes)
    assert data.startswith(UTF8_BOM)
    assert "Ação" in data.decode("utf-8-sig")


def test_csv_international_format_still_available():
    df = _sample()

    data = dataframe_to_csv_bytes(df, sep=",", decimal=".", bom=False)
    assert data == df.to_csv(index=False).encode("utf-8")


def test_csv_default_is_excel_brazil_format():
    """Roteiro S18 (03/12/2026): o padrão abre com as colunas separadas no Excel em português."""
    data = dataframe_to_csv_bytes(_sample())

    assert data.startswith(UTF8_BOM)
    lines = data.decode("utf-8-sig").splitlines()
    assert lines[0] == "Date;Ativo;Value"
    assert lines[1] == "2024-01-31;Ação;10,5"


def test_csv_none_and_empty_frame():
    assert dataframe_to_csv_bytes(None) == b""

    empty = pd.DataFrame(columns=["Date", "Value"])
    assert dataframe_to_csv_bytes(empty).decode("utf-8-sig").strip() == "Date;Value"


def test_filename_for_plain_ticker():
    assert csv_filename("PETR4.SA", "dados_tratados") == "PETR4.SA_dados_tratados.csv"
    assert csv_filename("BRK-B", "risco_retorno") == "BRK-B_risco_retorno.csv"


def test_filename_cleans_index_and_forex_symbols():
    assert csv_filename("^BVSP", "indicadores") == "BVSP_indicadores.csv"
    assert csv_filename("USDBRL=X", "dados") == "USDBRL_X_dados.csv"


def test_filename_removes_accents_and_spaces():
    assert csv_filename("Comparação de ativos") == "Comparacao_de_ativos.csv"


def test_filename_without_usable_parts():
    assert csv_filename() == "dados.csv"
    assert csv_filename("", "  ", "^") == "dados.csv"


def test_filename_single_part_keeps_underscores():
    assert (
        csv_filename("comparacao_ativos_base_100")
        == "comparacao_ativos_base_100.csv"
    )

def test_taxa_e_fator_usados_vao_na_exportacao():
    """Decisão de 29/11/2026: padrão 0%, com outra taxa possível; o valor usado vai no arquivo."""
    import pandas as pd
    from core.exports import (FACTOR_COLUMN, RISK_FREE_COLUMN, dataframe_to_csv_bytes, risk_metrics_frame,
                              with_sharpe_parameters)
    resumo = pd.DataFrame({"Ativo": ["PETR4.SA", "VALE3.SA"], "Sharpe": [0.4, 0.7]})
    tabela = with_sharpe_parameters(resumo, 10.5, 252)
    assert list(tabela[RISK_FREE_COLUMN]) == [10.5, 10.5] and list(tabela[FACTOR_COLUMN]) == [252.0, 252.0]
    assert RISK_FREE_COLUMN not in resumo.columns                     # não altera a tabela original
    metricas = {"Retorno total": 0.12, "Sharpe": 0.5}
    frame = risk_metrics_frame(metricas, 0.0, 12, context=[("Ativo", "PETR4.SA"), ("Frequência", "Mensal")])
    assert list(frame["Item"]) == ["Ativo", "Frequência", "Retorno total", "Sharpe", RISK_FREE_COLUMN, FACTOR_COLUMN]
    assert list(frame["Valor"])[-2:] == [0.0, 12.0]
    texto = dataframe_to_csv_bytes(frame).decode("utf-8-sig")
    assert "Taxa livre de risco anual usada no Sharpe (%);0,0" in texto
    assert list(risk_metrics_frame({}, 5, 52)["Item"]) == [RISK_FREE_COLUMN, FACTOR_COLUMN]


def test_csv_mixed_column_uses_decimal_comma():
    """Coluna com texto e números (como "Valor" das métricas): os números também saem com vírgula."""
    import numpy as np

    frame = pd.DataFrame({"Item": ["Ativo", "Sharpe", "Obs", "Flag", "Vazio"],
                          "Valor": ["PETR4.SA", np.float64(-0.125), 252, True, None]})
    lines = dataframe_to_csv_bytes(frame).decode("utf-8-sig").splitlines()
    assert lines[1:] == ["Ativo;PETR4.SA", "Sharpe;-0,125", "Obs;252", "Flag;True", "Vazio;"]
    assert frame["Valor"].iloc[1] == -0.125                           # não altera a tabela original
    texto = dataframe_to_csv_bytes(frame, sep=",", decimal=".", bom=False).decode("utf-8")
    assert "Sharpe,-0.125" in texto and "Ativo,PETR4.SA" in texto
