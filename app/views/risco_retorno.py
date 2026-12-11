import os
import sys


PROJECT_ROOT = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "../..",
    )
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(
        0,
        PROJECT_ROOT,
    )


import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.ui.brand import page_icon
from app.ui.catalog_state import analysis_defaults
from app.ui.page_header import render_page_header
from app.ui.charts import apply_custom_layout
from app.ui.chart_guide import render_chart_guide
from app.ui.data_info import (
    render_availability_messages,
    render_catalog_notice,
    render_analysis_summary,
)
from app.ui.disclaimers import (
    render_footer_disclaimer,
    render_methodology_limitations,
    render_profile_limitation_notice,
)
from app.ui.education import render_what_it_means
from app.ui.llm_explain import asset_name, render_explain_section
from app.ui.llm_template import render_chart_explanation
from app.ui.metric_card import render_metric_card
from app.ui.sidebar import render_asset_controls
from app.ui.state import initialize_asset_state
from app.ui.drawdown_highlight import (
    DRAWDOWN_CSS,
    DRAWDOWN_NOTES,
    HIGHLIGHT_HELP,
    NO_DRAWDOWN,
    PILLS_KEY,
    add_episode_highlight,
    build_facts_html,
    drawdown_prompt,
    span_label,
)
from app.ui.tables import (
    date_cell,
    number_cell,
    percent_cell,
    render_table,
)
from core.clock import now_brasilia
from core.formatters import format_number_br
from core.currency import currency_info
from core.analysis_feasibility import diagnose_series, infeasibility_markdown, unknown_infeasibility
from core.analyzer import calculate_returns
from core.assets import ASSETS
from core.config import ANNUALIZATION_FACTORS
from core.data_availability import assess_availability
from core.data_quality import assess_data_quality
from app.ui.data_cache import download_active_data
from core.data_processor import (
    aggregate_by_frequency,
    prepare_dataframe,
    select_primary_variable,
)
from core.exports import csv_filename, dataframe_to_csv_bytes, risk_metrics_frame
from core.llm_builders import risk_context
from core.drawdown_episodes import DEFAULT_TOP, episode_spans, largest_drawdowns
from core.risk_metrics import (
    build_risk_summary,
    calculate_drawdown,
    get_max_drawdown_date,
)
from core.visualizations import (
    create_cumulative_return_chart,
    create_drawdown_chart,
    format_context,
)


RISK_FREE_RATE_STATE_KEY = "risk_return_risk_free_rate_pct"
RISK_FREE_RATE_WIDGET_KEY = "risk_return_risk_free_rate_pct_widget"


# ==========================================================
# Configuração padrão da modebar do Plotly (zoom, pan, download, etc.)
# ==========================================================
PLOTLY_CONFIG = {
    "displayModeBar": True,
    "displaylogo": False,
}


# ==========================================================
# Funções de Formatação
# ==========================================================
def format_percentage(value) -> str:
    """Formata em porcentagem no padrão brasileiro."""
    if value is None or pd.isna(value):
        return "N/A"
    return (
        f"{value * 100:,.2f}%"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def format_colored_pct(value, neutral_if_nan=False) -> str:
    """Formata porcentagem com cor dinâmica injetada via HTML."""
    if value is None or pd.isna(value):
        return "N/A"
    color = "#166534" if value > 0 else "#991b1b" if value < 0 else "#0f172a"
    sign = "+" if value > 0 else ""
    formatted_str = f"{sign}{value * 100:,.2f}%".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"<span style='color: {color};'>{formatted_str}</span>"


def sync_risk_free_rate() -> None:
    """Copia o valor do widget para o estado persistente da página."""
    st.session_state[RISK_FREE_RATE_STATE_KEY] = float(
        st.session_state[RISK_FREE_RATE_WIDGET_KEY]
    )


# ==========================================================
# Configuração da página
# ==========================================================
st.set_page_config(
    page_title="Argos",
    page_icon=page_icon(),
    layout="wide",
)

initialize_asset_state()

if RISK_FREE_RATE_STATE_KEY not in st.session_state:
    # Valor inicial: a taxa padrão escolhida em Configurações (0% se nenhuma).
    st.session_state[RISK_FREE_RATE_STATE_KEY] = float(analysis_defaults().risk_free_pct)

if RISK_FREE_RATE_WIDGET_KEY not in st.session_state:
    st.session_state[RISK_FREE_RATE_WIDGET_KEY] = float(
        st.session_state[RISK_FREE_RATE_STATE_KEY]
    )

render_page_header(
    "views/risco_retorno.py",
    "Retorno acumulado, volatilidade anualizada, drawdown máximo, percentual de períodos positivos e Índice de Sharpe do período analisado.",
)

# =====================
# Controles compartilhados
# =====================
asset_params = render_asset_controls(
    title="Parâmetros",
    button_label="📊 Analisar risco e retorno",
    button_key="risk_return_load_button",
)

symbol = asset_params["symbol"]
start_date = asset_params["start_date"]
end_date = asset_params["end_date"]
frequency = asset_params["frequency"]
load_analysis = asset_params["submitted"]


# =====================
# Controle específico
# =====================
with st.sidebar:
    st.divider()

    risk_free_rate_pct = st.number_input(
        "Taxa livre de risco anual (%)",
        min_value=0.0,
        max_value=100.0,
        step=0.25,
        key=RISK_FREE_RATE_WIDGET_KEY,
        on_change=sync_risk_free_rate,
        help=(
            "Exemplo: 10,00 representa taxa livre de risco de 10% ao ano."
        ),
    )


# O valor vem do estado persistente, e não diretamente da chave do widget.
risk_free_rate_pct = float(
    st.session_state[RISK_FREE_RATE_STATE_KEY]
)

annual_risk_free_rate = risk_free_rate_pct / 100


# =====================
# Processamento
# =====================
if load_analysis:
    if not symbol:
        st.sidebar.error(
            "Informe um símbolo de ativo antes de calcular risco e retorno."
        )
        st.stop()

    risk_free_rate_pct = float(
        st.session_state[RISK_FREE_RATE_STATE_KEY]
    )

    annual_risk_free_rate = risk_free_rate_pct / 100

    with st.spinner("Carregando dados e calculando métricas..."):
        df_raw = download_active_data(
            symbol=symbol,
            start_date=start_date.strftime("%Y-%m-%d"),
            end_date=end_date.strftime("%Y-%m-%d"),
            interval="1d",
        )

        if df_raw is None or df_raw.empty:
            st.session_state["risk_return_loaded"] = False
            st.session_state["risk_return_query"] = None
            st.session_state.pop("risk_return_metrics", None)
            st.session_state.pop("risk_return_df", None)

            st.error(
                f"Não foi possível carregar dados para '{symbol}'. "
                "Confira o código do ativo (ações brasileiras terminam em .SA) "
                "e o período, ou tente novamente em instantes."
            )
            st.stop()

        df_prepared = prepare_dataframe(df_raw)

        df_aggregated = aggregate_by_frequency(
            df_prepared,
            frequency,
        )

        df_primary = select_primary_variable(
            df_aggregated,
            "Close",
        )

        # Disponibilidade: período solicitado x período efetivamente disponível
        availability = assess_availability(
            dates=df_prepared["Date"],
            requested_start=start_date,
            requested_end=end_date,
            period_observations=len(df_primary),
            frequency=frequency,
        )

        if availability.insufficient:
            st.session_state["risk_return_loaded"] = False
            st.session_state["risk_return_query"] = None
            st.session_state.pop("risk_return_metrics", None)
            st.session_state.pop("risk_return_df", None)
            render_availability_messages(availability)
            st.stop()

        annualization_factor = ANNUALIZATION_FACTORS.get(
            frequency,
            252,
        )

        try:
            df_returns = calculate_returns(
                df_primary,
                "Value",
            )

            df_risk = calculate_drawdown(
                df_returns,
                "Value",
            )

            metrics = build_risk_summary(
                df=df_risk,
                value_col="Value",
                annualization_factor=float(annualization_factor),
                annual_risk_free_rate=annual_risk_free_rate,
            )
        except ValueError as error:
            st.session_state["risk_return_loaded"] = False
            st.session_state["risk_return_query"] = None
            st.session_state.pop("risk_return_metrics", None)
            st.session_state.pop("risk_return_df", None)

            # Explica a causa real, com as datas e os valores envolvidos.
            diagnosis = diagnose_series(df_primary["Date"], df_primary["Value"]) or unknown_infeasibility(error)
            st.error(infeasibility_markdown(diagnosis, symbol.upper(), "as métricas de risco e retorno"))
            st.stop()

    st.session_state["risk_return_loaded"] = True
    st.session_state["risk_return_query"] = {
        "symbol": symbol,
        "start_date": start_date,
        "end_date": end_date,
        "frequency": frequency,
        "risk_free_rate_pct": risk_free_rate_pct,
    }
    st.session_state["risk_return_metrics"] = metrics
    st.session_state["risk_return_df"] = df_risk
    st.session_state["risk_return_availability"] = availability
    st.session_state["risk_return_fetched_at"] = now_brasilia()
    st.session_state["risk_return_quality"] = assess_data_quality(df_prepared, symbol, start_date)


# =====================
# Consulta confirmada
# =====================
query = st.session_state.get("risk_return_query")

if (
    not st.session_state.get("risk_return_loaded")
    or query is None
    or "risk_return_metrics" not in st.session_state
    or "risk_return_df" not in st.session_state
):
    st.info(
        "Escolha o ativo e os parâmetros na barra lateral, o período e a frequência no topo da página "
        "e clique em "
        "**Analisar risco e retorno**."
    )
    st.stop()


df_risk = st.session_state["risk_return_df"]
metrics = st.session_state["risk_return_metrics"]

symbol = query["symbol"]
start_date = query["start_date"]
end_date = query["end_date"]
frequency = query["frequency"]

# Use a taxa confirmada junto com os dados e as métricas apresentados.
risk_free_rate_pct = float(query["risk_free_rate_pct"])
annual_risk_free_rate = risk_free_rate_pct / 100

annualization_factor = ANNUALIZATION_FACTORS.get(
    frequency,
    252,
)

context = format_context(
    symbol=symbol.upper(),
    start_date=start_date,
    end_date=end_date,
    frequency=frequency,
)


# =====================
# Card visual do ativo (logo em destaque) lado a lado com o
# expander de detalhes do processamento, na mesma fileira.
# =====================
current_asset = next((a for a in ASSETS if a["ticker"] == symbol), None)

render_analysis_summary(
    current_asset,
    st.session_state.get("risk_return_availability"),
    st.session_state.get("risk_return_fetched_at"),
    [
        ("Ativo", symbol.upper()),
        ("Frequência", frequency),
        ("Observações processadas", f"{len(df_risk)} períodos"),
        ("Fator de anualização", str(annualization_factor)),
        ("Taxa livre de risco anual", f"{risk_free_rate_pct:.2f}%".replace(".", ",")),
    ],
    details_label="Detalhes do processamento",
    quality_alerts=st.session_state.get("risk_return_quality"),
)

st.markdown("<div style='margin-top: 0.5rem;'></div>", unsafe_allow_html=True)


# =====================
# Aviso de limitação de perfil (não personalizado ao usuário)
# =====================
render_profile_limitation_notice()

st.markdown("<br>", unsafe_allow_html=True)


# =====================
# Métricas principais
# =====================
st.header("Métricas Principais")

# Pré-cálculo dos Melhores/Piores períodos
best_period_val = df_risk["Simple_Return"].max()
worst_period_val = df_risk["Simple_Return"].min()
sharpe_value = metrics["Sharpe"]
str_sharpe = "N/A" if pd.isna(sharpe_value) else format_number_br(sharpe_value)

# Data do pior drawdown (fundo da queda), calculada em core/risk_metrics.py
worst_drawdown_date = get_max_drawdown_date(df_risk)
worst_drawdown_date_str = (
    pd.to_datetime(worst_drawdown_date).strftime("%d/%m/%Y")
    if worst_drawdown_date is not None
    else "N/A"
)

# Primeira linha de cards
col1, col2, col3, col4 = st.columns(4)

with col1:
    render_metric_card(
        "Retorno Acumulado",
        format_colored_pct(metrics["Retorno total"]),
        metric_key="retorno_total",
    )
with col2:
    render_metric_card(
        "Retorno Médio / Período",
        format_colored_pct(metrics["Retorno médio"]),
        metric_key="retorno_medio",
    )
with col3:
    render_metric_card(
        "Volatilidade Anualizada",
        f"<span style='color: #475569;'>{format_percentage(metrics['Volatilidade'])}</span>",
        metric_key="volatilidade",
    )
with col4:
    render_metric_card(
        "Índice de Sharpe",
        f"<span style='color: #0f172a;'>{str_sharpe}</span>",
        metric_key="sharpe",
    )

st.markdown("<div style='margin-top: 1rem;'></div>", unsafe_allow_html=True)

# Segunda linha de cards
col5, col6, col7, col8 = st.columns(4)

with col5:
    render_metric_card(
        "Melhor Período",
        format_colored_pct(best_period_val),
        tooltip="O maior ganho registrado em um único período dentro do intervalo analisado.",
    )
with col6:
    render_metric_card(
        "Pior Período",
        format_colored_pct(worst_period_val),
        tooltip="A maior perda registrada em um único período dentro do intervalo analisado.",
    )
with col7:
    render_metric_card(
        "Períodos Positivos",
        f"<span style='color: #166534;'>{format_percentage(metrics['Percentual positivo'])}</span>",
        metric_key="win_rate",
    )
with col8:
    render_metric_card(
        "Drawdown Máximo",
        format_colored_pct(metrics["Drawdown máximo"]),
        metric_key="drawdown_maximo",
    )

st.caption(f"📅 Data do pior drawdown no período: **{worst_drawdown_date_str}**")

render_what_it_means("drawdown")
render_what_it_means("sharpe")

render_explain_section(
    lambda: risk_context(
        df_risk,
        symbol.upper(),
        frequency,
        float(annualization_factor),
        risk_free_rate_pct,
        summary=metrics,
        name=asset_name(symbol),
    ),
    key="risco_retorno",
)

st.markdown("<br>", unsafe_allow_html=True)


# =====================
# Retorno acumulado
# =====================
st.header("Retorno Acumulado")

cumulative_return_figure = create_cumulative_return_chart(
    df=df_risk,
    symbol=symbol.upper(),
    context=context,
    return_col="Simple_Return",
)

cumulative_return_figure = apply_custom_layout(cumulative_return_figure, hide_x_title=True)

# Marcadores de topo e fundo sobre a própria curva: usam os pontos já plotados
# (em %), para ficarem na extremidade da linha, e não na base zero.
cumulative_line = cumulative_return_figure.data[0]
cumulative_values = np.asarray(cumulative_line.y, dtype=float)
if cumulative_values.size and not np.isnan(cumulative_values).all():
    max_pos = int(np.nanargmax(cumulative_values))
    min_pos = int(np.nanargmin(cumulative_values))
    max_date, max_val = cumulative_line.x[max_pos], cumulative_values[max_pos]
    min_date, min_val = cumulative_line.x[min_pos], cumulative_values[min_pos]

    cumulative_return_figure.add_trace(go.Scatter(
        x=[max_date], y=[max_val],
        mode="markers+text",
        marker=dict(color="#166534", size=12, symbol="triangle-up"),
        text=[f"Máx: {format_number_br(max_val)}%"],
        textposition="top center",
        textfont=dict(color="#166534", size=11, family="Inter, Arial, sans-serif"),
        hoverinfo="skip"
    ))

    cumulative_return_figure.add_trace(go.Scatter(
        x=[min_date], y=[min_val],
        mode="markers+text",
        marker=dict(color="#991b1b", size=12, symbol="triangle-down"),
        text=[f"Mín: {format_number_br(min_val)}%"],
        textposition="bottom center",
        textfont=dict(color="#991b1b", size=11, family="Inter, Arial, sans-serif"),
        hoverinfo="skip"
    ))

with st.container(border=True):
    st.plotly_chart(
        cumulative_return_figure,
        use_container_width=True,
        config=PLOTLY_CONFIG,
    )
    render_chart_guide("retorno_acumulado")

st.caption(
    "Os marcadores indicam o maior e o menor valor acumulado dentro do "
    "período analisado -- não representam, isoladamente, pontos de "
    "entrada ou saída recomendados."
)


# =====================
# Drawdown
# =====================
st.header("Drawdown")

drawdown_figure = create_drawdown_chart(
    df=df_risk,
    symbol=symbol.upper(),
    context=context,
    drawdown_col="Drawdown",
)

drawdown_figure = apply_custom_layout(drawdown_figure, hide_x_title=True)

# Marcador do drawdown máximo sobre a própria curva: usa os pontos já plotados
# (em %), para ficar no fundo da queda, e não na base zero.
drawdown_line = drawdown_figure.data[0]
drawdown_values = np.asarray(drawdown_line.y, dtype=float)
if worst_drawdown_date is not None and drawdown_values.size and not np.isnan(drawdown_values).all():
    min_dd_pos = int(np.nanargmin(drawdown_values))
    min_dd_date, min_dd_val = drawdown_line.x[min_dd_pos], drawdown_values[min_dd_pos]

    drawdown_figure.add_trace(go.Scatter(
        x=[min_dd_date], y=[min_dd_val],
        mode="markers+text",
        marker=dict(color="#991b1b", size=10, symbol="x"),
        text=[f"Pior Queda: {format_number_br(min_dd_val)}%"],
        textposition="bottom center",
        textfont=dict(color="#991b1b", size=11, family="Inter, Arial, sans-serif"),
        hoverinfo="skip"
    ))

# Maiores quedas e recuperação (A7): calculadas antes do gráfico, porque a escolhida
# nos botões abaixo dele é destacada no próprio gráfico (a tabela saiu em 19/11/2026).
top_drawdowns = largest_drawdowns(df_risk, top=DEFAULT_TOP, value_col="Value")
spans = {span["position"]: span for span in episode_spans(top_drawdowns)}
# A chave muda com a consulta: uma nova análise começa sem destaque.
highlight_key = f"risk_return_dd_highlight_{symbol}_{start_date}_{end_date}_{frequency}"
highlighted = spans.get(st.session_state.get(highlight_key))
if highlighted:
    add_episode_highlight(drawdown_figure, highlighted)

with st.container(border=True):
    # Ícone da explicação assistida (só no ambiente experimental): quedas (drawdown) no período.
    render_chart_explanation(df_risk, symbol.upper(), frequency, currency_info(symbol).kind == "rate",
                             "drawdown", key="ai_drawdown")
    st.plotly_chart(
        drawdown_figure,
        use_container_width=True,
        config=PLOTLY_CONFIG,
    )
    if spans:
        st.markdown(DRAWDOWN_CSS, unsafe_allow_html=True)
        with st.container(key=PILLS_KEY):
            st.pills(
                drawdown_prompt(frequency, len(spans)),
                options=list(spans),
                format_func=lambda position: span_label(spans[position]),
                selection_mode="single",
                key=highlight_key,
                help=HIGHLIGHT_HELP,
            )
        if highlighted:
            st.markdown(build_facts_html(highlighted), unsafe_allow_html=True)
            st.caption(DRAWDOWN_NOTES)
    else:
        st.caption(NO_DRAWDOWN)
    render_chart_guide("drawdown")


# =====================
# Distribuição
# =====================
st.header("Distribuição de Retornos")

rets = df_risk["Simple_Return"].dropna() * 100
if not rets.empty:

    bins = [-np.inf, -30, -25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30, np.inf]
    x_labels = [
        "Abaixo de<br>-30%", "-30 a<br>-25%", "-25 a<br>-20%", "-20 a<br>-15%",
        "-15 a<br>-10%", "-10 a<br>-5%", "-5 a<br>0%", "0 a<br>5%",
        "5 a<br>10%", "10 a<br>15%", "15 a<br>20%", "20 a<br>25%",
        "25 a<br>30%", "Acima de<br>30%"
    ]

    categorized = pd.cut(rets, bins=bins, labels=x_labels, right=True)
    counts = categorized.value_counts(sort=False)

    histogram_figure = go.Figure(
        go.Bar(
            x=counts.index.astype(str),
            y=counts.values,
            text=counts.values,
            textposition="outside",
            marker_color="#3B82F6",
            marker_line_color="#FFFFFF",
            marker_line_width=1,
            hovertemplate="<b>Intervalo:</b> %{x}<br><b>Frequência:</b> %{y} ocorrências<extra></extra>"
        )
    )

    histogram_figure = apply_custom_layout(histogram_figure, hide_x_title=True)
    histogram_figure.update_yaxes(showticklabels=False, showgrid=False, zeroline=False, title_text="")

    with st.container(border=True):
        st.plotly_chart(
            histogram_figure,
            use_container_width=True,
            config=PLOTLY_CONFIG,
        )
        render_chart_guide("distribuicao_retornos")

    st.caption(
        "A distribuição mostra a frequência histórica de retornos em cada "
        "faixa percentual -- um retrato estatístico do passado, não uma "
        "projeção de resultados futuros."
    )


# =====================
# Dados e download
# =====================
st.header("Dados de Risco e Retorno")

display_columns = [
    "Date",
    "Value",
    "Simple_Return",
    "Log_Return",
    "Running_Peak",
    "Drawdown",
]

render_table(
    df_risk,
    display_columns,
    {
        "Date": date_cell,
        "Value": number_cell,
        "Running_Peak": number_cell,
        "Simple_Return": percent_cell(),
        "Log_Return": percent_cell(),
        "Drawdown": percent_cell(),
    },
    max_height=350,
)

st.download_button(
    label="⬇️ Baixar dados de risco e retorno em CSV",
    data=dataframe_to_csv_bytes(df_risk),
    file_name=csv_filename(symbol.upper(), "risco_retorno"),
    mime="text/csv",
)
# Métricas com a taxa livre de risco e o fator efetivamente usados (decisão de 29/11/2026).
st.download_button(
    label="⬇️ Baixar métricas e parâmetros em CSV",
    data=dataframe_to_csv_bytes(risk_metrics_frame(
        metrics, risk_free_rate_pct, annualization_factor,
        context=[("Ativo", symbol.upper()), ("Frequência", frequency),
                 ("Início", str(df_risk["Date"].min())[:10]), ("Fim", str(df_risk["Date"].max())[:10])],
    )),
    file_name=csv_filename(symbol.upper(), "risco_retorno_metricas"),
    mime="text/csv",
)


# =====================
# Limitações metodológicas e catálogo
# =====================
render_methodology_limitations([
    "O Índice de Sharpe depende diretamente da taxa livre de risco e do fator de anualização escolhidos; alterar esses parâmetros altera o resultado.",
    f"Nesta análise, o fator de anualização utilizado foi **{annualization_factor}**, correspondente à frequência **{frequency}**, e a taxa livre de risco anual informada foi **{format_number_br(risk_free_rate_pct)}%**.",
    "O drawdown máximo reflete um único evento histórico dentro do período selecionado e não indica a frequência com que perdas dessa magnitude costumam ocorrer.",
    "Todas as métricas desta página dependem do período e da frequência escolhidos -- resultados podem variar significativamente ao alterar esses parâmetros.",
    "Nenhuma métrica apresentada nesta página deve ser interpretada isoladamente como indicação de compra, venda ou adequação do ativo ao perfil do usuário.",
])

render_catalog_notice()


# =====================
# Rodapé
# =====================
render_footer_disclaimer()
