"""Paleta e helpers de cor padronizados para retornos positivos/negativos."""

import re

import pandas as pd

POSITIVE_FG, POSITIVE_BG = "#166534", "#dcfce7"
NEGATIVE_FG, NEGATIVE_BG = "#991b1b", "#fee2e2"
NEUTRAL_FG, NEUTRAL_BG = "#475569", "#f1f5f9"

_TONES = {
    "positive": (POSITIVE_FG, POSITIVE_BG),
    "negative": (NEGATIVE_FG, NEGATIVE_BG),
    "neutral": (NEUTRAL_FG, NEUTRAL_BG),
}


def tone_of(value) -> str:
    """'positive', 'negative' ou 'neutral' (zero, nulo ou NaN)."""
    if value is None or pd.isna(value):
        return "neutral"
    if value > 0:
        return "positive"
    if value < 0:
        return "negative"
    return "neutral"


def tone_style(tone: str) -> tuple[str, str]:
    """(cor do texto, cor de fundo) para um tom."""
    return _TONES.get(tone, _TONES["neutral"])


def tone_icon(value) -> str:
    return {"positive": "▲", "negative": "▼"}.get(tone_of(value), "−")

# Valores negativos em vermelho nos textos da explicação assistida (pedido do autor, 03/12/2026). Só a
# exibição muda: o texto já passou nas verificações. O sinal (hífen ou "−") precisa vir colado ao número e
# não pode seguir letra, algarismo ou pontuação de número, para não pegar datas (2021-10-11), intervalos
# (2019-2021) nem palavras com hífen. Aceita "R$" logo após o sinal e "%" ou "p.p." depois do número.
_NEGATIVO = re.compile(
    r"(?<![\w.,/\-−])[-−](?:R\$\s?)?\d+(?:\.\d+)*(?:,\d+)?(?:\s?%|\s?p\.p\.)?(?![\w\-%])"
)


def negatives_in_red(html_text: str) -> str:
    """Envolve cada valor negativo do texto (já escapado para HTML) num span vermelho."""
    return _NEGATIVO.sub(
        lambda m: f'<span class="argos-negativo" style="color:{NEGATIVE_FG}">{m.group(0)}</span>',
        str(html_text),
    )
