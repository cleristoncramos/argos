"""Texto da explicação assistida mais legível, só na exibição (pedido do autor, 03/12/2026)."""
import pandas as pd

from app.ui import llm_template as ui

GOOGL = ("Esta análise aborda o comportamento das oscilações da Alphabet (GOOGL) entre 03/01/2022 e 03/12/2026 "
         "com base em indicadores técnicos. No recorte de 03/01/2022 a 03/12/2026, o indicador de força das "
         "oscilações encerrou em 49,0 pontos, enquanto a diferença entre as linhas ficou em 1,244%.")


def test_caso_da_tela_googl():
    texto = ui.periodo_uma_vez(ui.percentuais_com_duas_casas(GOOGL))
    assert "entre 03/01/2022 e 03/12/2026 (4 anos e 11 meses) com base" in texto
    assert texto.count("03/01/2022") == 1 and "No recorte, o indicador" in texto
    assert "ficou em 1,24%." in texto and "49,0 pontos" in texto


def test_percentuais_com_duas_casas():
    q = ui.percentuais_com_duas_casas
    assert q("1,244% e 1,245% e -0,195% e 1.234,5678 %") == "1,24% e 1,25% e -0,20% e 1.234,57 %"
    assert q("5,76% e 82,9% e 12,345 pontos e 0,004%") == "5,76% e 82,9% e 12,345 pontos e 0,004%"


def test_periodo_repetido_sai_so_nas_formas_de_recorte():
    p = ui.periodo_uma_vez
    texto = p("De 02/01/2012 a 30/12/2021 subiu. No período analisado, entre 02/01/2012 e 30/12/2021, caiu. "
              "Durante o recorte selecionado, desde 02/01/2012 até 30/12/2021, oscilou. "
              "O período foi de 02/01/2012 a 30/12/2021.")
    assert texto == ("De 02/01/2012 a 30/12/2021 (9 anos e 11 meses) subiu. No período analisado, caiu. "
                     "Durante o recorte selecionado, oscilou. O período foi de 02/01/2012 a 30/12/2021.")
    # outro período, data inválida, ordem invertida ou nenhum período: nada muda
    outro = "entre 01/01/2020 e 01/01/2021 (1 ano). No recorte de 05/05/2020 a 06/06/2020, ok."
    assert p("No recorte de 05/05/2020 a 06/06/2020, ok.") == "No recorte de 05/05/2020 a 06/06/2020 (1 mês), ok."
    assert p("entre 01/01/2020 e 01/01/2021. No recorte de 05/05/2020 a 06/06/2020, ok.") == outro
    for texto in ("de 31/02/2020 a 01/03/2020", "de 01/03/2021 a 01/03/2020", "sem datas", "variou de -8,82% a 35,2%"):
        assert p(texto) == texto


def test_duracao():
    d = lambda a, b: ui.duracao(pd.Timestamp(a), pd.Timestamp(b))  # noqa: E731
    assert d("2022-01-03", "2026-12-03") == "4 anos e 11 meses"
    assert d("2022-01-03", "2025-01-03") == "3 anos"
    assert d("2022-01-03", "2023-02-02") == "1 ano"
    assert d("2022-01-03", "2022-03-03") == "2 meses"
    assert d("2022-01-03", "2022-01-04") == "1 dia" and d("2022-01-03", "2022-01-20") == "17 dias"


def test_mostrar_usa_o_texto_organizado(monkeypatch):
    escritos = []
    monkeypatch.setattr(ui.st, "markdown", lambda t, **k: escritos.append(t))
    monkeypatch.setattr(ui.st, "caption", lambda t, **k: escritos.append(t))
    monkeypatch.setattr(ui.tela, "paragrafo_da_tela", lambda dados: GOOGL)
    ui._mostrar({"nota_educativa": "Nota."})
    assert "(4 anos e 11 meses)" in escritos[0] and "1,24%" in escritos[0] and "1,244%" not in escritos[0]
