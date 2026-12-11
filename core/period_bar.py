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

# Limites dos campos "De" e "Até": largos para o Streamlit nunca recusar uma data realista por conta própria.
FIELD_MIN = date(1900, 1, 1)
FIELD_MAX = date(2100, 12, 31)

SHORTCUTS = [p for p in PERIOD_OPTIONS if p != CUSTOM_PERIOD]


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


def bar_caption(shortcut: Optional[str], rng: Optional[AssetRange]) -> str:
    """
    Linha sob as datas, enxuta a pedido do autor (10/12/2026): as datas "De" e "Até" já mostram o período
    escolhido, então a linha só diz o histórico disponível do ativo. Sem ativo conhecido (comparação, ou
    ativo ainda não escolhido), só explica a série completa, cujo campo "De" mostra a data técnica de
    01/01/1950. Nos demais casos devolve texto vazio (a linha não aparece).
    """
    if rng is not None:
        return f"📅 Dados disponíveis de {rng.first:%d/%m/%Y} a {rng.last:%d/%m/%Y}."
    if shortcut == FULL_PERIOD:
        return "Série completa: cada ativo começa na sua primeira data disponível."
    return ""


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


def follows_last_analysis(shared: Optional[tuple], last: Optional[tuple], current: tuple) -> bool:
    """
    A página deve abrir já carregada com a análise feita em outra página? (pedido do autor, 10/12/2026:
    quem carregou a Análise Individual e abre Indicadores Técnicos vê a análise pronta, sem clicar.)

    `shared` é (ativo, início, fim, frequência) da última análise carregada em qualquer página de um ativo;
    `last` é o que esta página carregou por último; `current` é o que a página mostra agora. Carrega quando
    a página mostra exatamente os parâmetros compartilhados e ainda não os carregou.
    """
    return shared is not None and tuple(current) == tuple(shared) and (last is None or tuple(last) != tuple(shared))


def symbols_with(symbol: str, symbols: list[str], limit: int) -> list[str]:
    """
    Seleção da Comparação com o ativo da última análise (pedido do autor, 10/12/2026): ele entra em
    primeiro lugar, sem repetir; passando do limite, sai o último da seleção anterior.
    """
    if symbol in symbols:
        return list(symbols)
    return [symbol, *symbols][:limit]
