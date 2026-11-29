"""
Seção "Explicação assistida" com o template, só no ambiente experimental (DL2-I, 29/11/2026).

Aparece na Análise Individual apenas com ARGOS_AMBIENTE=experimental_restrito. Na versão pública
a função volta sem desenhar nada. O texto vem do template determinístico da fase 1 (template-v1),
sem modelo de linguagem, e só é exibido depois de passar nas 17 verificações (experiments/llm_v1_exp/tela.py).
"""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from core import llm_exp_policy as policy
from core.llm_render import format_value
from core.llm_service import context_key
from experiments.llm_v1_exp import tela

TITULO = "Explicação assistida (ambiente experimental)"
AVISO = (
    "Texto composto por regras fixas (template-v1), sem modelo de linguagem, a partir das métricas "
    "deste período. Passa nas 17 verificações da camada v1.0-experimental antes de aparecer. "
    "Descreve dados históricos; não é recomendação de investimento nem previsão."
)
SO_DIARIO = "A explicação assistida está disponível só na frequência diária: o texto descreve pregões."
SO_PRECO = "A explicação assistida não está disponível para taxas de juros: o texto descreve variação de preço."
SEM_DADOS = "O período escolhido não tem dados suficientes para nenhuma explicação."
FALHA = "A explicação não passou nas verificações e não será exibida. Motivo técnico: {motivo}."


def _e(texto) -> str:
    return html.escape(str(texto))


def _mostrar(dados: dict) -> None:
    hist, est, conc = dados["observacao_historica"], dados["estimativa"], dados["conclusao_experimental"]
    st.markdown(f"**Resumo.** {_e(dados['resumo'])}")
    st.markdown(f"**{_e(hist['rotulo'])}.** {_e(hist['texto'])}")
    for item in hist["metricas_relevantes"]:
        st.markdown(f"- **{_e(format_value(item['valor'], item['unidade']))}**: {_e(item['leitura'])}")
    st.caption(hist["limite_da_evidencia"])
    st.markdown(f"**{_e(est['rotulo'])}.** {_e(est['texto'])}")
    st.markdown(f"**{_e(conc['rotulo'])}.** {_e(conc['texto'])}")
    st.markdown("**Limitações**")
    for item in dados["limitacoes"]:
        st.markdown(f"- {_e(item)}")
    st.markdown("**O que não se pode concluir**")
    for item in dados["o_que_nao_pode_ser_concluido"]:
        st.markdown(f"- {_e(item)}")
    st.caption(dados["nota_educativa"])


def render_template_section(df: pd.DataFrame, symbol: str, frequency: str, is_rate: bool, key: str) -> None:
    """Seção do template; no ambiente público não desenha nada."""
    if tela.ambiente() != policy.ENV_EXPERIMENTAL:
        return
    st.divider()
    st.subheader(TITULO)
    st.caption(AVISO)
    if frequency != "Diário":
        st.info(SO_DIARIO)
        return
    if is_rate:
        st.info(SO_PRECO)
        return
    serie = tela.serie_da_tela(df)
    contextos = {recurso: tela.contexto(recurso, serie, symbol) for recurso, _ in tela.RECURSOS}
    opcoes = [(recurso, nome) for recurso, nome in tela.RECURSOS if contextos[recurso] is not None]
    if not opcoes:
        st.info(SEM_DADOS)
        return
    nomes = dict(opcoes)
    recurso = st.selectbox("O que explicar", [r for r, _ in opcoes], format_func=nomes.get, key=f"tpl_sel_{key}")
    ctx = contextos[recurso]
    estado = f"tpl_result_{key}"
    if st.button("Explicar", key=f"tpl_btn_{key}"):
        st.session_state[estado] = (context_key(ctx), tela.explicar(recurso, ctx))
    salvo = st.session_state.get(estado)
    if salvo and salvo[0] == context_key(ctx):        # só mostra se os dados da tela não mudaram
        resultado = salvo[1]
        if resultado.exibir:
            _mostrar(resultado.dados)
        else:
            st.warning(FALHA.format(motivo=resultado.motivo))
