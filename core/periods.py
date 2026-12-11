"""Cálculo de períodos de análise (atalhos de 1, 3, 5, 10 anos e a série completa)."""

from datetime import date

CUSTOM_PERIOD = "Personalizado"
# Série completa (pedido do autor, 10/12/2026, depois da apresentação a colegas da universidade): o período
# padrão passa a ser todo o histórico disponível do ativo, da primeira à última data, e quem quiser reduz.
# Antes, o padrão era "5 anos" (e o clique no mosaico da página inicial, pedido do orientador de 16/11/2026).
FULL_PERIOD = "Série completa"
# Início pedido para a série completa: o mesmo limite da busca do período disponível (core/asset_range.py).
# O menu lateral troca esta data pelo primeiro dado do ativo, quando ele é conhecido.
SERIES_START = date(1950, 1, 1)
PERIOD_OPTIONS = ["1 ano", "3 anos", "5 anos", "10 anos", FULL_PERIOD, CUSTOM_PERIOD]
DEFAULT_PERIOD = FULL_PERIOD


def is_full_series(start: date) -> bool:
    """Início pedido que significa "desde o primeiro dado" (série completa)."""
    return start <= SERIES_START


def period_start_date(period_label: str, today: date) -> date:
    """
    Data inicial de um atalho de período: o mesmo dia de hoje, N anos atrás
    (03/12/2026 com "5 anos" começa em 03/12/2021). Em 29/02, sem o dia no
    ano de destino, usa 28/02.

    Até 03/12/2026 a regra era o primeiro dia do mês seguinte, N anos atrás,
    o que deixava quase um mês de fora ("5 anos" virava 4 anos e 11 meses);
    a correção foi pedido do autor.

    Levanta ValueError para "Personalizado" ou rótulos inválidos.
    """
    if period_label == CUSTOM_PERIOD:
        raise ValueError("O período personalizado não tem data inicial calculável.")
    if period_label == FULL_PERIOD:
        return SERIES_START

    try:
        years = int(period_label.split()[0])
    except (ValueError, IndexError, AttributeError):
        raise ValueError(f"Rótulo de período inválido: {period_label!r}.")

    try:
        return today.replace(year=today.year - years)
    except ValueError:  # 29/02 num ano que não é bissexto
        return today.replace(year=today.year - years, day=28)
