"""Cálculo de períodos de análise (atalhos de 1, 3, 5, 10 anos)."""

from datetime import date

CUSTOM_PERIOD = "Personalizado"
PERIOD_OPTIONS = ["1 ano", "3 anos", "5 anos", "10 anos", CUSTOM_PERIOD]
DEFAULT_PERIOD = "5 anos"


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

    try:
        years = int(period_label.split()[0])
    except (ValueError, IndexError, AttributeError):
        raise ValueError(f"Rótulo de período inválido: {period_label!r}.")

    try:
        return today.replace(year=today.year - years)
    except ValueError:  # 29/02 num ano que não é bissexto
        return today.replace(year=today.year - years, day=28)
