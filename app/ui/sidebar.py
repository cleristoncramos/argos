from datetime import timedelta

import streamlit as st
import streamlit.components.v1 as components

from core.clock import today_brasilia
from core.config import config
from app.ui.data_cache import asset_date_range, download_active_data
from core.asset_range import adjusted_note, clamp_period, range_caption
from core.demo_mode import is_demo_mode
from core.date_validation import validate_date_range
from core.periods import (
    DEFAULT_PERIOD,
    FULL_PERIOD,
    PERIOD_OPTIONS,
    period_start_date,
)
from core.ticker_input import validate_ticker
from app.ui.catalog_state import active_catalog, find_asset, group_label
from app.ui.state import AUTOLOAD_KEY, consume_reload


GROUP_MAPPING = {
    "crypto": "₿ Criptomoedas",
    "br_stocks": "🇧🇷 Ações Brasil",
    "us_stocks": "🇺🇸 Ações EUA",
    "europe_stocks": "🇪🇺 Ações Europa",
    "asia_stocks": "🌏 Ações Ásia",
    "equity_etfs": "📈 ETFs de Ações",
    "fixed_income_etfs": "💵 ETFs de Renda Fixa",
    "reits": "🏢 REITs / Mercado Imobiliário",
    "brazil_fiis": "🏠 FIIs Brasil",
    "fiis": "🏠 FIIs Brasil",
    "indexes": "📊 Índices de Mercado",
    "indices": "📊 Índices de Mercado",
    "forex": "💱 Forex (Moedas)",
    "commodities": "🛢️ Commodities",
    "rates": "💵 Taxas de Juros / Treasuries",
    "treasury": "💵 Taxas de Juros / Treasuries",
}


# ==========================================================
# CSS global do sidebar (Compactação + Correção de Overflow)
# ==========================================================
def inject_compact_sidebar_css() -> None:
    """Aplica compactação global aos widgets do sidebar."""
    st.markdown(
        """
        <style>
        /* 1. Selectbox Fechado: Mantém a caixa principal compacta */
        section[data-testid="stSidebar"] [data-baseweb="select"] > div {
            min-height: 34px !important;
            height: 34px !important;
            padding-top: 0 !important;
            padding-bottom: 0 !important;
        }

        /* 2. Textos do Dropdown Aberto: Compactados para 24px */
        div[role="option"][data-rac] {
            height: 24px !important;
            min-height: 24px !important;
            max-height: 24px !important;
            padding: 2px 8px !important;
            margin: 0px !important;
            box-sizing: border-box !important;
            display: flex !important;
            align-items: center !important;
            line-height: 1.2 !important;
        }

        div[role="option"][data-rac] div[data-item-hl] {
            height: auto !important;
            min-height: 0 !important;
            padding: 0 !important;
            margin: 0 !important;
            line-height: 1.2 !important;
            font-size: 0.80rem !important;
        }

        /* 3. A MÁGICA: Força o Popover a ser menor para acionar o scroll */
        div[data-baseweb="popover"] div[role="listbox"] {
            max-height: 240px !important;
            overflow-y: auto !important;
        }

        /* 4. Labels e Espaçamento: Mais discretos */
        section[data-testid="stSidebar"] label {
            margin-bottom: 1px !important;
        }

        section[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] {
            gap: 0.25rem !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ==========================================================
# Script de compactação da lista virtualizada (React Aria)
# ==========================================================
def inject_compact_dropdown_script() -> None:
    """
    Corrige apenas o posicionamento (top/height) de cada opção já montada,
    SEM alterar a altura do container de rolagem interno ("sizer").

    IMPORTANTE: versões anteriores deste script sobrescreviam a altura do
    sizer para (totalCount * ROW_HEIGHT). Isso quebrava a rolagem: o
    virtualizador (react-window/BaseWeb) calcula internamente, em JS,
    quando montar cada item com base na altura ORIGINAL das linhas
    (maior que os 24px usados na compactação). Ao forçar uma área de
    rolagem física menor que a esperada pelo virtualizador, a última
    opção (ex: "Taxas de Juros / Treasuries", item 13 de 13) nunca
    chegava a ser montada -- não importa o quanto o usuário rolasse.

    Por isso NÃO tocamos mais na altura do sizer: deixamos o
    virtualizador gerenciar sua própria área de rolagem (pode sobrar um
    espaço em branco no fim da lista -- efeito colateral cosmético menor,
    aceitável em troca de a rolagem voltar a funcionar de verdade).
    """
    components.html(
        """
        <script>
        (function () {
            const parentWindow = window.parent;
            const doc = parentWindow.document;

            if (parentWindow.__compactListboxObserver) {
                parentWindow.__compactListboxObserver.disconnect();
            }

            const ROW_HEIGHT = 24;

            function compactarListbox(listbox) {
                const scrollBody = listbox.querySelector(":scope > div");
                if (!scrollBody) {
                    return;
                }

                const wrappers = scrollBody.querySelectorAll(
                    ':scope > div[style*="position: absolute"]'
                );

                if (wrappers.length === 0) {
                    return;
                }

                let totalCount = null;

                wrappers.forEach((wrapper) => {
                    const opt = wrapper.querySelector('[role="option"]');
                    if (!opt) return;

                    const posText = opt.getAttribute("aria-posinset");
                    if (posText) {
                        const pos = parseInt(posText, 10);
                        if (!isNaN(pos)) {
                            wrapper.style.setProperty(
                                "top",
                                ((pos - 1) * ROW_HEIGHT) + "px",
                                "important"
                            );
                        }
                    }

                    wrapper.style.setProperty(
                        "height",
                        ROW_HEIGHT + "px",
                        "important"
                    );

                    const setsize = opt.getAttribute("aria-setsize");
                    if (setsize) {
                        totalCount = parseInt(setsize, 10);
                    }
                });

                // Diagnóstico: avisa no console se ainda faltar montar
                // alguma linha.
                if (totalCount && wrappers.length < totalCount) {
                    console.warn(
                        "[compactarListbox] Só " + wrappers.length +
                        " de " + totalCount + " opções foram montadas no DOM."
                    );
                }

                // NÃO sobrescrevemos mais scrollBody.style.height aqui.
            }

            const observer = new MutationObserver(() => {
                doc.querySelectorAll('div[role="listbox"]').forEach(
                    compactarListbox
                );
            });

            parentWindow.__compactListboxObserver = observer;
            observer.observe(doc.body, { childList: true, subtree: true });
        })();
        </script>
        """,
        height=0,
    )


# ==========================================================
# Digitação livre de ticker (usuários avançados)
# ==========================================================
def _fetch_recent(ticker: str):
    """
    Baixa ~15 dias do ticker só para verificar se ele existe e tem dados.
    Sem cache próprio: app/ui/data_cache já faz cache dos downloads.
    """
    end = today_brasilia()
    start = end - timedelta(days=15)
    return download_active_data(
        symbol=ticker,
        start_date=start.strftime("%Y-%m-%d"),
        end_date=end.strftime("%Y-%m-%d"),
        interval="1d",
    )
fetch_recent = _fetch_recent  # versão pública, usada pela página de comparação


def _render_ticker_input(button_key: str) -> str:
    """Campo de digitação livre. Devolve o ticker validado ou '' se inválido."""
    raw = st.text_input(
        "Ticker (código do Yahoo Finance)",
        key=f"{button_key}_ticker_input",
        placeholder="Ex.: PETR4.SA, AAPL, BTC-USD",
        help=(
            "Para usuários avançados. Ações brasileiras terminam em .SA, "
            "criptomoedas em -USD e câmbio em =X. Pressione Enter para validar."
        ),
    )

    if not raw.strip():
        st.caption("Digite o código do ativo e pressione Enter.")
        return ""

    with st.spinner("Verificando ticker..."):
        result = validate_ticker(raw, _fetch_recent)

    if not result.ok:
        st.error(result.message)
        return ""

    asset = find_asset(result.ticker)
    if asset:
        st.success(f"{result.ticker} — {asset.get('name')}")
    else:
        st.success(f"{result.message} (fora do catálogo do Argos)")
    return result.ticker


# ==========================================================
# Controles
# ==========================================================
def render_asset_controls(
    title: str,
    button_label: str,
    button_key: str,
) -> dict:
    """Renderiza os controles compactos da barra lateral."""
    inject_compact_sidebar_css()
    inject_compact_dropdown_script()

    with st.sidebar:
        st.header(title)

        # No modo demo, o catálogo mostra só os ativos dos dados salvos; na instalação
        # local com edição ligada, inclui os ativos acrescentados em Configurações.
        catalog = active_catalog()

        groups = []
        for asset in catalog:
            group = asset.get(
                "group",
                asset.get("class", "Outros"),
            )
            if group not in groups:
                groups.append(group)

        if not groups:
            st.error("Nenhum grupo de ativos foi encontrado.")
            return {
                "symbol": None,
                "period": None,
                "start_date": None,
                "end_date": None,
                "frequency": None,
                "submitted": False,
            }

        if is_demo_mode():
            # Sem digitação livre: tickers fora dos dados salvos não existem aqui.
            input_mode = "Catálogo"
        else:
            input_mode = st.radio(
                "Como escolher o ativo",
                options=["Catálogo", "Digitar ticker"],
                horizontal=True,
                key=f"{button_key}_input_mode",
                help=(
                    "O catálogo é o caminho guiado. Digitar ticker é opcional, "
                    "para usuários avançados."
                ),
            )

        symbol = ""

        if input_mode == "Catálogo":
            PLACEHOLDER_GROUP = "Selecione um grupo"
            options_group = [PLACEHOLDER_GROUP] + groups

            current_group = st.session_state.get(
                "asset_group",
                PLACEHOLDER_GROUP,
            )

            selected_group = st.selectbox(
                "Grupo de ativos",
                options=options_group,
                index=(
                    options_group.index(current_group)
                    if current_group in options_group
                    else 0
                ),
                format_func=lambda value: (
                    value if value == PLACEHOLDER_GROUP else group_label(value)
                ),
                key=f"{button_key}_group_select",
                width="stretch",
            )

            st.session_state["asset_group"] = selected_group

            PLACEHOLDER_ASSET = {
                "ticker": "",
                "name": "Selecione um ativo",
                "group": "",
            }

            if selected_group == PLACEHOLDER_GROUP:
                filtered_assets = [PLACEHOLDER_ASSET]
            else:
                filtered_assets = [PLACEHOLDER_ASSET] + [
                    asset
                    for asset in catalog
                    if asset.get(
                        "group",
                        asset.get("class", "Outros"),
                    ) == selected_group
                ]

            current_symbol = st.session_state.get("asset_symbol", "")

            asset_index = 0
            for index, asset in enumerate(filtered_assets):
                if asset.get("ticker") == current_symbol:
                    asset_index = index
                    break

            selected_asset = st.selectbox(
                "Símbolo/Nome do Ativo",
                options=filtered_assets,
                format_func=lambda asset: (
                    asset["name"] if asset.get("ticker") == ""
                    else f"{asset['ticker']} — {asset.get('description', asset.get('descricao', asset.get('name')))}"
                    if asset.get("group", asset.get("class", "")) == "forex"
                    else f"{asset['ticker']} — {asset.get('name')}"
                ),
                index=asset_index,
                key=f"{button_key}_asset_select",
                width="stretch",
            )

            symbol = selected_asset["ticker"] if selected_asset else ""
        else:
            symbol = _render_ticker_input(button_key)

        # Período disponível do ativo, já na escolha (reunião de 10/11/2026, DL2-B).
        rng = asset_date_range(symbol) if symbol else None
        if rng is not None:
            st.caption(range_caption(rng))

        st.divider()

        current_period = st.session_state.get(
            "asset_period",
            DEFAULT_PERIOD,
        )

        selected_period = st.selectbox(
            "Período",
            options=PERIOD_OPTIONS,
            index=(
                PERIOD_OPTIONS.index(current_period)
                if current_period in PERIOD_OPTIONS
                else PERIOD_OPTIONS.index(DEFAULT_PERIOD)
            ),
            key=f"{button_key}_period_select",
            width="stretch",
        )

        today = today_brasilia()

        if selected_period == "Personalizado":
            # Com o período do ativo conhecido, as datas ficam limitadas a ele.
            min_date = rng.first if rng is not None else None
            default_start = st.session_state.get(
                "asset_start_date",
                period_start_date(DEFAULT_PERIOD, today),
            )
            default_end = st.session_state.get("asset_end_date", today)
            if min_date is not None:
                default_start = min(max(default_start, min_date), today)
                default_end = min(max(default_end, min_date), today)
            # Sem min_value/max_value: a recusa do próprio campo aparece em inglês. Os limites são
            # conferidos por validate_date_range, com mensagem em português e botão desabilitado (S05).
            start_date = st.date_input(
                "Data inicial",
                value=default_start,
                format="DD/MM/YYYY",
                key=f"{button_key}_start_date",
            )

            end_date = st.date_input(
                "Data final",
                value=default_end,
                format="DD/MM/YYYY",
                key=f"{button_key}_end_date",
            )
        else:
            end_date = today
            requested_start = period_start_date(selected_period, today)
            start_date, end_date, adjusted = clamp_period(requested_start, end_date, rng)
            # Na série completa o início é o primeiro dado do ativo: não há o que avisar.
            if adjusted and selected_period != FULL_PERIOD:
                st.warning(adjusted_note(rng, requested_start))

        # Valida o intervalo digitado; períodos predefinidos já são válidos
        dates_valid = True
        if selected_period == "Personalizado":
            date_check = validate_date_range(start_date, end_date, today, earliest=min_date)
            if not date_check.ok:
                dates_valid = False
                st.error(date_check.message)

        frequency_options = getattr(
            config,
            "FREQUENCIES",
            ["Diário", "Semanal", "Mensal", "Semestral", "Anual"],
        )

        current_frequency = st.session_state.get(
            "asset_frequency",
            "Diário",
        )

        frequency = st.selectbox(
            "Frequência",
            options=frequency_options,
            index=(
                frequency_options.index(current_frequency)
                if current_frequency in frequency_options
                else 0
            ),
            key=f"{button_key}_frequency_select",
            width="stretch",
        )

        # Botão desabilitado sem ativo válido ou com intervalo de datas inválido
        is_disabled = (symbol == "") or not dates_valid

        submitted = st.button(
            button_label,
            key=button_key,
            type="primary",
            width="stretch",
            disabled=is_disabled,
        )

        # Vindo do mosaico da página inicial, a análise carrega sem precisar do clique.
        # Depois de salvar novos padrões em Configurações, a análise já carregada é refeita.
        autoload = st.session_state.pop(AUTOLOAD_KEY, False) | consume_reload(button_key)
        if autoload and not is_disabled:
            submitted = True

        if submitted:
            st.session_state["asset_symbol"] = symbol
            st.session_state["asset_period"] = selected_period
            st.session_state["asset_start_date"] = start_date
            st.session_state["asset_end_date"] = end_date
            st.session_state["asset_frequency"] = frequency

        return {
            "symbol": symbol,
            "period": selected_period,
            "start_date": start_date,
            "end_date": end_date,
            "frequency": frequency,
            "dates_valid": dates_valid,
            "submitted": submitted,
        }