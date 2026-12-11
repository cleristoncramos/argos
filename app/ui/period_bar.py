"""
Faixa de período no topo das páginas de análise (pedido do autor, 10/12/2026): atalhos em pílulas e as
datas "De" e "Até" lado a lado com a frequência, logo abaixo do título. Substitui as listas "Período" e
"Frequência" da barra lateral, que ficou só com o ativo e o botão de carregar. Regras em core/period_bar.py.

As datas seguem o atalho marcado a cada execução (trocar de ativo refaz a série completa, por exemplo);
digitar uma data desmarca o atalho, a não ser que as datas coincidam com outro.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

import streamlit as st

from core.asset_range import AssetRange, adjusted_note
from core.clock import today_brasilia
from core.config import config
from core.date_validation import validate_date_range
from core.periods import period_start_date
from core.period_bar import FIELD_MAX, FIELD_MIN, SHORTCUTS, bar_caption, matching_shortcut, period_label, shortcut_dates

PILLS, START, END, FREQUENCY = "_period_pills", "_start_date", "_end_date", "_frequency_select"

CSS = (
    "<style>"
    "div[class*='st-key-'][class*='_faixa_periodo']{background:#FAF9F6;padding:10px 16px 6px!important;"
    "gap:.35rem!important;}"
    # Uma linha quando cabe. Sem espaço, o bloco "De | Até | Frequência" desce inteiro para baixo dos atalhos,
    # em vez de cobri-los ou de se partir ao meio. O bloco externo é o que contém outro bloco de colunas.
    # As larguras mínimas usam min(…, 100%) para não passar da tela do celular, e as pílulas quebram
    # linha em vez de rolar de lado (a rolagem escondia "1 ano" à esquerda).
    "div[class*='_faixa_periodo'] [data-testid='stHorizontalBlock']:has([data-testid='stHorizontalBlock'])"
    "{flex-wrap:wrap;row-gap:.5rem;}"
    "div[class*='_faixa_periodo'] [data-testid='stHorizontalBlock']:has([data-testid='stHorizontalBlock'])"
    ">[data-testid='stColumn']:first-child{min-width:min(400px,100%);}"
    "div[class*='_faixa_periodo'] [data-testid='stHorizontalBlock']:has([data-testid='stHorizontalBlock'])"
    ">[data-testid='stColumn']:last-child{min-width:min(390px,100%);}"
    "div[class*='_faixa_periodo'] [data-testid='stButtonGroup']>div"
    "{flex-wrap:wrap;overflow-x:visible;row-gap:.4rem;}"
    "</style>"
)


def _on_date_change(key: str, today: date, rng: Optional[AssetRange]) -> None:
    """Data digitada: fica marcado o atalho que bate com as duas datas, ou nenhum (personalizado)."""
    state = st.session_state
    start, end = state.get(key + START), state.get(key + END)
    state[key + PILLS] = matching_shortcut(start, end, today, rng) if start and end else None


def render_period_bar(
    key: str,
    period: str,
    start: date,
    end: date,
    rng: Optional[AssetRange],
    frequency: str,
    frequency_key: Optional[str] = None,
) -> dict:
    """
    Desenha a faixa onde estiver o cursor (o chamador escolhe o contêiner, logo abaixo do cabeçalho).
    `period`, `start`, `end` e `frequency` são os valores guardados da página; devolve os escolhidos agora.
    A frequência acompanha o período no topo da página desde 10/12/2026 (pedido do autor).
    """
    state = st.session_state
    today = today_brasilia()
    if key + PILLS not in state:
        state[key + PILLS] = period if period in SHORTCUTS else None
    shortcut = state[key + PILLS]
    adjusted = False
    if shortcut:
        start, end, adjusted = shortcut_dates(shortcut, today, rng)
        state[key + START], state[key + END] = start, end
    else:
        state.setdefault(key + START, start)
        state.setdefault(key + END, end)

    with st.container(border=True, key=f"{key}_faixa_periodo"):
        st.markdown(CSS, unsafe_allow_html=True)
        # Uma linha só (pedido do autor, 10/12/2026): atalhos, "De", "Até" e frequência lado a lado.
        col_pills, col_campos = st.columns([1.3, 1], vertical_alignment="bottom")
        with col_pills:
            st.pills("Período", SHORTCUTS, key=key + PILLS, selection_mode="single")
        with col_campos:
            col_de, col_ate, col_freq = st.columns(3)
        args = (key, today, rng)
        # Limites largos de propósito. Sem eles, o Streamlit só aceita datas até 10 anos antes ou depois do
        # valor atual do campo e recusa o resto em inglês (achado ao reaplicar o S04, 10/12/2026). Os limites
        # reais (data final no futuro, início antes do primeiro dado) são conferidos por validate_date_range,
        # com mensagem em português (roteiro de 03/12/2026, S05).
        limits = {"min_value": FIELD_MIN, "max_value": FIELD_MAX}
        with col_de:
            start = st.date_input(
                "De", key=key + START, format="DD/MM/YYYY", on_change=_on_date_change, args=args, **limits
            )
        with col_ate:
            end = st.date_input(
                "Até", key=key + END, format="DD/MM/YYYY", on_change=_on_date_change, args=args, **limits
            )
        with col_freq:
            options = list(config.FREQUENCIES)
            chosen_frequency = st.selectbox(
                "Frequência",
                options=options,
                index=options.index(frequency) if frequency in options else 0,
                key=frequency_key or key + FREQUENCY,
            )
        caption = bar_caption(shortcut, rng)
        if caption:
            st.caption(caption)
        if adjusted:
            st.warning(adjusted_note(rng, period_start_date(shortcut, today)))
        dates_valid = True
        if not shortcut:
            check = validate_date_range(start, end, today, earliest=rng.first if rng is not None else None)
            if not check.ok:
                dates_valid = False
                st.error(check.message)
    return {
        "period": period_label(shortcut),
        "start_date": start,
        "end_date": end,
        "frequency": chosen_frequency,
        "dates_valid": dates_valid,
    }
