"""
Testes com valores de referência independentes (decisão do orientador, 29/11/2026).

Os cálculos do core/ são conferidos de duas formas, sem usar o próprio código conferido:
1. **casos calculados à mão**, com a conta escrita no comentário e o valor exato esperado;
2. **implementações de referência em Python puro** (math e statistics, sem pandas), escritas a partir
   da definição clássica de cada indicador e comparadas com o core/ numa série de 120 preços.

Indicadores: SMA, EMA, RSI de Wilder, MACD, Bandas de Bollinger (desvio amostral), retorno total,
retornos simples, volatilidade anualizada (√252), drawdown e Índice de Sharpe (taxa livre de risco 0%,
convenção do projeto, e com taxa positiva).
"""

import math
import statistics

import pandas as pd
import pytest

from core.indicators import (
    add_bollinger_bands,
    add_exponential_moving_averages,
    add_macd,
    add_moving_averages,
    add_rsi,
)
from core.risk_metrics import (
    build_risk_summary,
    calculate_drawdown,
    calculate_sharpe_ratio,
    calculate_volatility,
    get_max_drawdown,
)

TOL = 1e-9


def _serie():
    """120 preços determinísticos, com altas, quedas e lateralidade (sem aleatoriedade)."""
    precos, p = [], 100.0
    for t in range(120):
        p *= 1 + 0.012 * math.sin(t / 5) + 0.004 * math.cos(t / 2) - 0.0005
        precos.append(round(p, 4))
    return precos


def _df(valores):
    return pd.DataFrame({"Value": [float(v) for v in valores]})


# ---------------------------------------------------------------- implementações de referência (Python puro)

def ref_sma(x, n):
    return [None if i + 1 < n else sum(x[i + 1 - n:i + 1]) / n for i in range(len(x))]


def ref_ema(x, n):
    """EMA recursiva: alfa = 2/(n+1), começando no primeiro valor (equivale a adjust=False)."""
    alfa, out = 2 / (n + 1), []
    for i, v in enumerate(x):
        out.append(v if i == 0 else alfa * v + (1 - alfa) * out[-1])
    return out


def ref_wilder_rsi(x, n, semente="primeira"):
    """
    RSI de Wilder: médias de ganhos e perdas com suavização 1/n.
    semente="primeira": a média começa na primeira variação (convenção do Argos, documentada);
    semente="media_simples": a média começa na média simples das n primeiras variações (Wilder, 1978).
    """
    deltas = [x[i] - x[i - 1] for i in range(1, len(x))]
    ganhos = [max(d, 0.0) for d in deltas]
    perdas = [max(-d, 0.0) for d in deltas]
    out = [None] * len(x)
    if semente == "primeira":
        g, p = ganhos[0], perdas[0]
        inicio = 1
    else:
        g, p = sum(ganhos[:n]) / n, sum(perdas[:n]) / n
        inicio = n
        out[n] = 100.0 if p == 0 else 100 - 100 / (1 + g / p)
    for k in range(inicio, len(deltas)):
        g = (g * (n - 1) + ganhos[k]) / n
        p = (p * (n - 1) + perdas[k]) / n
        if semente == "primeira" and k + 1 < n:
            continue
        out[k + 1] = 100.0 if p == 0 else 100 - 100 / (1 + g / p)
    return out


def ref_retornos(x):
    return [x[i] / x[i - 1] - 1 for i in range(1, len(x))]


def ref_drawdown(x):
    pico, out = -math.inf, []
    for v in x:
        pico = max(pico, v)
        out.append(v / pico - 1)
    return out


def ref_sharpe(retornos, taxa_anual, fator):
    taxa_periodo = (1 + taxa_anual) ** (1 / fator) - 1
    excesso = [r - taxa_periodo for r in retornos]
    return statistics.mean(excesso) / statistics.stdev(excesso) * math.sqrt(fator)


def _comparar(obtido, esperado, tol=TOL):
    assert len(obtido) == len(esperado)
    for i, (o, e) in enumerate(zip(obtido, esperado)):
        if e is None:
            assert pd.isna(o), i
        else:
            assert o == pytest.approx(e, abs=tol), i


# ---------------------------------------------------------------- casos calculados à mão

def test_sma_ema_a_mao():
    df = _df([1, 2, 3, 4, 5])
    sma = add_moving_averages(df, short_window=3, long_window=5)
    # SMA_3: (1+2+3)/3 = 2; (2+3+4)/3 = 3; (3+4+5)/3 = 4.   SMA_5: (1+2+3+4+5)/5 = 3.
    _comparar(list(sma["SMA_3"]), [None, None, 2.0, 3.0, 4.0])
    _comparar(list(sma["SMA_5"]), [None, None, None, None, 3.0])
    ema = add_exponential_moving_averages(df, short_window=3, long_window=5)
    # EMA_3, alfa = 2/(3+1) = 0,5: 1; 0,5·2 + 0,5·1 = 1,5; 0,5·3 + 0,5·1,5 = 2,25; 3,125; 4,0625.
    _comparar(list(ema["EMA_3"]), [1.0, 1.5, 2.25, 3.125, 4.0625])


def test_rsi_wilder_a_mao():
    # Preços 1, 2, 1, 3, janela 2 (alfa = 1/2). Variações +1, −1, +2.
    # Ganhos 1, 0, 2 → médias 1; 0,5; 1,25.   Perdas 0, 1, 0 → médias 0; 0,5; 0,25.
    # RSI a partir da 2ª variação: 100 − 100/(1 + 0,5/0,5) = 50; 100 − 100/(1 + 1,25/0,25) = 83,333…
    rsi = add_rsi(_df([1, 2, 1, 3]), window=2)["RSI_2"]
    _comparar(list(rsi), [None, None, 50.0, 100 - 100 / 6])
    # Só altas: RSI 100.   Só quedas: RSI 0.   Série plana: indefinido (NaN), convenção do projeto.
    assert add_rsi(_df(range(1, 20)), window=14)["RSI_14"].iloc[-1] == pytest.approx(100.0)
    assert add_rsi(_df(range(20, 1, -1)), window=14)["RSI_14"].iloc[-1] == pytest.approx(0.0)
    assert pd.isna(add_rsi(_df([5.0] * 20), window=14)["RSI_14"].iloc[-1])


def test_bollinger_desvio_amostral_a_mao():
    # Janela 3 sobre 2, 4, 6: média 4; desvio amostral √(((−2)² + 0² + 2²)/2) = 2; bandas 4 ± 2·2.
    bb = add_bollinger_bands(_df([2, 4, 6]), window=3, num_std=2)
    assert bb["BB_Middle"].iloc[-1] == pytest.approx(4.0)
    assert bb["BB_Upper"].iloc[-1] == pytest.approx(8.0) and bb["BB_Lower"].iloc[-1] == pytest.approx(0.0)
    # Com o desvio populacional (ddof=0), seria √(8/3): a convenção amostral é a confirmada.
    assert add_bollinger_bands(_df([2, 4, 6]), window=3, ddof=0)["BB_Upper"].iloc[-1] == pytest.approx(4 + 2 * math.sqrt(8 / 3))


def test_retorno_drawdown_volatilidade_a_mao():
    df = _df([100, 120, 90, 130, 65])
    # Picos 100, 120, 120, 130, 130 → drawdown 0, 0, 90/120 − 1 = −25%, 0, 65/130 − 1 = −50%.
    dd = calculate_drawdown(df)
    _comparar(list(dd["Drawdown"]), [0.0, 0.0, -0.25, 0.0, -0.5])
    assert get_max_drawdown(dd) == pytest.approx(-0.5)
    resumo = build_risk_summary(df)
    # Retorno total: 65/100 − 1 = −35%.  Retornos: +20%, −25%, +44,44…%, −50%.
    assert resumo["Retorno total"] == pytest.approx(-0.35)
    retornos = [0.2, -0.25, 130 / 90 - 1, -0.5]
    assert resumo["Retorno médio"] == pytest.approx(sum(retornos) / 4)
    # Volatilidade anualizada: desvio amostral dos retornos × √252.
    assert resumo["Volatilidade"] == pytest.approx(statistics.stdev(retornos) * math.sqrt(252))


def test_sharpe_a_mao():
    retornos = pd.Series([0.01, 0.03, -0.02, 0.02])
    # Taxa 0% (convenção do projeto): média 0,01; desvios 0; 0,02; −0,03; 0,01 → variância amostral
    # 0,0014/3; desvio 0,0216025…; Sharpe = 0,01/0,0216025 × √252 = 7,348…
    esperado = 0.01 / math.sqrt(0.0014 / 3) * math.sqrt(252)
    assert calculate_sharpe_ratio(retornos) == pytest.approx(esperado)
    assert esperado == pytest.approx(7.3484692, abs=1e-6)
    # Taxa de 10% ao ano, mensal (fator 12): taxa do período (1,10)^(1/12) − 1, descontada de cada retorno.
    rf = 1.10 ** (1 / 12) - 1
    exc = [r - rf for r in retornos]
    assert calculate_sharpe_ratio(retornos, 0.10, 12) == pytest.approx(
        statistics.mean(exc) / statistics.stdev(exc) * math.sqrt(12))


# ---------------------------------------------------------------- comparação com as referências independentes

def test_sma_ema_macd_iguais_as_referencias():
    x = _serie()
    df = _df(x)
    sma = add_moving_averages(df, short_window=20, long_window=50)
    _comparar(list(sma["SMA_20"]), ref_sma(x, 20))
    _comparar(list(sma["SMA_50"]), ref_sma(x, 50))
    ema = add_exponential_moving_averages(df, short_window=12, long_window=26)
    _comparar(list(ema["EMA_12"]), ref_ema(x, 12))
    _comparar(list(ema["EMA_26"]), ref_ema(x, 26))
    macd = add_macd(df)
    linha = [a - b for a, b in zip(ref_ema(x, 12), ref_ema(x, 26))]
    sinal = ref_ema(linha, 9)
    _comparar(list(macd["MACD"]), linha)
    _comparar(list(macd["MACD_Signal"]), sinal)
    _comparar(list(macd["MACD_Histogram"]), [a - b for a, b in zip(linha, sinal)])


def test_rsi_igual_a_referencia_e_converge_para_o_wilder_classico():
    x = _serie()
    rsi = list(add_rsi(_df(x), window=14)["RSI_14"])
    # Igual à referência com a mesma semente (primeira variação), convenção documentada no core/.
    _comparar(rsi, ref_wilder_rsi(x, 14, "primeira"), tol=1e-9)
    # Em relação ao Wilder clássico (semente pela média simples), a diferença existe no início e some
    # com a série: os primeiros valores podem diferir, como diz a documentação do indicador.
    classico = ref_wilder_rsi(x, 14, "media_simples")
    diferencas = [abs(a - b) for a, b in zip(rsi, classico) if a is not None and b is not None and not pd.isna(a)]
    # (no começo da série os preços só sobem, e as duas versões dão 100; por isso o máximo do trecho)
    assert max(diferencas[:40]) > 0.01 and max(diferencas[-20:]) < 0.01


def test_bollinger_igual_a_referencia():
    x = _serie()
    bb = add_bollinger_bands(_df(x), window=20, num_std=2)
    for i in range(19, len(x)):
        janela = x[i - 19:i + 1]
        media, desvio = statistics.mean(janela), statistics.stdev(janela)
        assert bb["BB_Middle"].iloc[i] == pytest.approx(media, abs=TOL)
        assert bb["BB_Upper"].iloc[i] == pytest.approx(media + 2 * desvio, abs=1e-8)
        assert bb["BB_Lower"].iloc[i] == pytest.approx(media - 2 * desvio, abs=1e-8)


def test_retorno_volatilidade_drawdown_sharpe_iguais_as_referencias():
    x = _serie()
    df = _df(x)
    retornos = ref_retornos(x)
    resumo = build_risk_summary(df)
    assert resumo["Retorno total"] == pytest.approx(x[-1] / x[0] - 1, abs=TOL)
    assert resumo["Retorno médio"] == pytest.approx(statistics.mean(retornos), abs=TOL)
    assert resumo["Volatilidade"] == pytest.approx(statistics.stdev(retornos) * math.sqrt(252), abs=TOL)
    assert calculate_volatility(pd.Series(retornos), 52) == pytest.approx(statistics.stdev(retornos) * math.sqrt(52))
    _comparar(list(calculate_drawdown(df)["Drawdown"]), ref_drawdown(x))
    assert resumo["Drawdown máximo"] == pytest.approx(min(ref_drawdown(x)), abs=TOL)
    assert resumo["Sharpe"] == pytest.approx(ref_sharpe(retornos, 0.0, 252), abs=1e-9)
    assert build_risk_summary(df, annual_risk_free_rate=0.12)["Sharpe"] == pytest.approx(
        ref_sharpe(retornos, 0.12, 252), abs=1e-9)
