"""
Faixa de período no topo das páginas de análise (pedido do autor, 10/12/2026, depois da apresentação a
colegas da universidade): atalhos em pílulas e as datas "De" e "Até" sempre visíveis, juntos, em vez da
lista "Período" da barra lateral com as datas escondidas em "Personalizado".

Regras, sem Streamlit:
- um atalho preenche as datas (o mesmo dia de hoje, N anos atrás, ou o primeiro dado na série completa),
  limitadas ao histórico do ativo quando ele é conhecido;
- datas digitadas que coincidem com um atalho o deixam marcado; as outras são o período personalizado.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from core.asset_range import AssetRange, clamp_period
from core.periods import CUSTOM_PERIOD, FULL_PERIOD, PERIOD_OPTIONS, period_start_date

SHORTCUTS = [p for p in PERIOD_OPTIONS if p != CUSTOM_PERIOD]
HINT = "Escolha um atalho ou digite as datas."


def shortcut_dates(label: str, today: date, rng: Optional[AssetRange]) -> tuple[date, date, bool]:
    """(início, fim, ajustado) de um atalho; `ajustado` diz que o histórico começa depois do pedido."""
    requested = period_start_date(label, today)
    start, end, adjusted = clamp_period(requested, today, rng)
    # Na série completa o início é, por definição, o primeiro dado: não há o que avisar.
    return start, end, adjusted and label != FULL_PERIOD


def matching_shortcut(start: date, end: date, today: date, rng: Optional[AssetRange]) -> Optional[str]:
    """Atalho cujas datas são exatamente estas, ou None (período personalizado)."""
    for label in SHORTCUTS:
        if shortcut_dates(label, today, rng)[:2] == (start, end):
            return label
    return None


def period_label(shortcut: Optional[str]) -> str:
    """Rótulo guardado no estado: o atalho, ou "Personalizado" sem atalho marcado."""
    return shortcut if shortcut in SHORTCUTS else CUSTOM_PERIOD


def bar_caption(start: date, end: date, shortcut: Optional[str], rng: Optional[AssetRange]) -> str:
    """Linha sob as datas: o histórico disponível (quando conhecido) e o que está escolhido."""
    escolhido = shortcut.lower() if shortcut else "período personalizado"
    partes = []
    if rng is not None:
        partes.append(f"📅 Dados disponíveis de {rng.first:%d/%m/%Y} a {rng.last:%d/%m/%Y}")
    if shortcut == FULL_PERIOD and rng is None:
        # Sem o histórico conhecido (comparação, ou ativo ainda não escolhido), a série começa no primeiro
        # dado de cada ativo, e não na data técnica de 01/01/1950 que o campo "De" mostra.
        partes.append(f"escolhido: série completa, da primeira data disponível de cada ativo a {end:%d/%m/%Y}")
    else:
        partes.append(f"escolhido: {escolhido}, de {start:%d/%m/%Y} a {end:%d/%m/%Y}")
    texto = " · ".join(partes)
    return f"{texto[0].upper()}{texto[1:]}. {HINT}"


def needs_reload(loaded: bool, last: Optional[tuple], current: tuple) -> bool:
    """
    A análise já carregada deve ser refeita sem clicar no botão? (pedido do autor, 10/12/2026: os gráficos
    não mudavam ao trocar o período ou a frequência na faixa do topo.)

    `last` e `current` são (ativo ou ativos, início, fim, frequência). Só refaz quando a análise está
    carregada e o ativo é o mesmo: trocar o ativo na barra lateral continua pedindo o botão.
    """
    if not loaded or last is None or last[0] != current[0]:
        return False
    return tuple(last[1:]) != tuple(current[1:])
