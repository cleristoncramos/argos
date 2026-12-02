"""
Seção "Explicação assistida" com o template, só no ambiente experimental (DL2-I, 29/11/2026).

Aparece na Análise Individual apenas com ARGOS_AMBIENTE=experimental_restrito. Na versão pública
a função volta sem desenhar nada. Acesso nominal (condição 3 do portão): o botão só aparece e só atua
para quem está na lista de acesso aprovada (core/llm_exp_access.py), conferida de novo a cada clique,
com registro de acesso sem identidade.

Desde a liberação da camada com modelo (orientador, 01/12/2026), o texto vem do modelo validado (Gemini,
prompt v1.1 aprovado) quando ele é o provedor escolhido em Configurações e há chave; só aparece depois de
passar nas 17 verificações. Em qualquer falha (provedor não validado, sem chave, teto, API, bloqueio), o
texto é o do template determinístico (template-v1), também verificado, e a tela diz que é o template.
"""

from __future__ import annotations

import html
from typing import Optional

import pandas as pd
import streamlit as st

from app.ui.catalog_state import preferred_provider
from core import llm_exp_access as acc
from core import llm_exp_policy as policy
from core import llm_provider as lp
from core.llm_render import format_value
from core.llm_service import UsageLimiter, context_key
from experiments.llm_v1_exp import gemini, tela

TITULO = "Explicação assistida (ambiente experimental)"
AVISO = (
    "Explicação dos dados deste período em linguagem simples, gerada por modelo de linguagem (Gemini, "
    "prompt v1.1 aprovado) ou, se o modelo não estiver disponível, por regras fixas (template-v1). "
    "Só aparece depois de passar nas 17 verificações. Descreve dados históricos; não é recomendação de "
    "investimento nem previsão."
)
ORIGEM_MODELO = "Gerado por modelo de linguagem ({provedor}, prompt v1.1) e conferido nas 17 verificações."
ORIGEM_TEMPLATE = "Texto do template (regras fixas, sem modelo). Motivo: {motivo}."
MOTIVOS = {
    "camada_desligada": "a camada com modelo está desligada",
    "provedor_nao_validado": "o provedor escolhido em Configurações não é o validado (Gemini)",
    "sem_chave": "a chave do provedor não está configurada",
    "validacao_reprovada": "a resposta do modelo não passou nas verificações",
    "contador_indisponivel": "o contador de custo não pôde ser aberto",
}
LIMITER_KEY = "tpl_limiter"
SO_DIARIO = "A explicação assistida está disponível só na frequência diária: o texto descreve pregões."
SO_PRECO = "A explicação assistida não está disponível para taxas de juros: o texto descreve variação de preço."
SEM_DADOS = "O período escolhido não tem dados suficientes para nenhuma explicação."
FALHA = "A explicação não passou nas verificações e não será exibida. Motivo técnico: {motivo}."
SEM_LISTA = ("O ambiente experimental está sem lista de acesso válida, e ninguém pode usar a explicação. "
             "Motivo técnico: {motivo}.")
PEDIR_IDENTIDADE = "Acesso nominal: informe a identidade cadastrada na lista de acesso para usar a explicação."
FORA_DA_LISTA = "Esta identidade não está na lista de acesso do ambiente experimental."
IDENTIDADE_KEY = "tpl_identidade"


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


def _motivo(codigo: str) -> str:
    base = codigo.split(":")[0]
    if base.startswith("teto"):
        return "o teto de custo da tela foi atingido"
    if base.startswith("api") or base in ("indisponivel", "resposta_incompleta"):
        return "o provedor não respondeu"
    return MOTIVOS.get(base, base)


def _origem(resultado) -> None:
    if resultado.origem == tela.ORIGEM_MODELO:
        st.caption(ORIGEM_MODELO.format(provedor=lp.provider_label(preferred_provider())))
    elif resultado.motivo_do_template:
        st.caption(ORIGEM_TEMPLATE.format(motivo=_motivo(resultado.motivo_do_template)))


def _explicar(recurso: str, ctx: dict):
    """Modelo validado com fallback ao template; o contador é o da tela (core/llm_provider.py)."""
    provedor = preferred_provider()
    chave = gemini.chave_do_usuario(lp.PROVIDERS[provedor]) if provedor in lp.VALIDATED_PROVIDERS else None
    try:
        ledger = lp.BudgetLedger(lp.SCREEN_LEDGER_FILE, cap_usd=lp.SCREEN_CAP_USD, max_calls=lp.SCREEN_MAX_CALLS)
    except OSError:
        resultado = tela.explicar(recurso, ctx)
        resultado.motivo_do_template = "contador_indisponivel"
        return resultado
    limiter = st.session_state.setdefault(LIMITER_KEY, UsageLimiter())
    return tela.explicar_com_modelo(recurso, ctx, provedor=provedor, chave=chave, ledger=ledger, limiter=limiter)


def _identidade() -> tuple:
    """(identidade, método): o login do Streamlit, se configurado e ativo; senão, a declarada na sessão."""
    try:
        usuario = st.user
        if usuario.is_logged_in and usuario.get("email"):
            return usuario.get("email"), acc.METODO_VERIFICADO
    except Exception:  # login não configurado nesta instalação
        pass
    return st.session_state.get(IDENTIDADE_KEY), acc.METODO_DECLARADO


def _registrar(decisao: acc.Decisao, evento: str, pagina: str) -> None:
    try:
        acc.registrar(decisao, evento, pagina, caminho=acc.REGISTRO)
    except OSError:  # sistema de arquivos somente leitura: o acesso continua negado ou permitido igual
        pass


def _acesso(key: str) -> Optional[acc.Decisao]:
    """Decisão de acesso da sessão; desenha o pedido de identificação quando falta. None: parar aqui."""
    identidade, metodo = _identidade()
    decisao = acc.verificar(identidade, metodo)
    if decisao.problema_na_lista:
        st.warning(SEM_LISTA.format(motivo=decisao.motivo))
        return None
    if decisao.motivo == acc.MOTIVO_SEM_IDENTIDADE:
        st.caption(PEDIR_IDENTIDADE)
        declarada = st.text_input("Identidade", key=f"tpl_id_{key}")
        if st.button("Entrar", key=f"tpl_entrar_{key}"):
            st.session_state[IDENTIDADE_KEY] = declarada
            decisao = acc.verificar(declarada, acc.METODO_DECLARADO)
            _registrar(decisao, "identificacao", key)
            if decisao.permitido or decisao.motivo == acc.MOTIVO_FORA:
                st.rerun()
        return None
    if not decisao.permitido:
        st.error(FORA_DA_LISTA)
        if metodo == acc.METODO_DECLARADO and st.button("Trocar identidade", key=f"tpl_trocar_{key}"):
            st.session_state.pop(IDENTIDADE_KEY, None)
            st.rerun()
        return None
    st.caption(f"Acesso liberado: conta {decisao.codigo} (identidade {decisao.metodo}).")
    return decisao


def render_template_section(df: pd.DataFrame, symbol: str, frequency: str, is_rate: bool, key: str) -> None:
    """Seção do template; no ambiente público não desenha nada, e só atua para quem está na lista."""
    if tela.ambiente() != policy.ENV_EXPERIMENTAL:
        return
    st.divider()
    st.subheader(TITULO)
    st.caption(AVISO)
    if _acesso(key) is None:
        return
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
    _botao_e_resultado(recurso, contextos[recurso], key)


def _botao_e_resultado(recurso: str, ctx: dict, key: str) -> None:
    """Botão "Explicar" e resultado: acesso conferido no clique, modelo validado ou template em falha."""
    estado = f"tpl_result_{key}"
    if st.button("Explicar", key=f"tpl_btn_{key}"):
        identidade, metodo = _identidade()
        decisao = acc.verificar(identidade, metodo)          # confere de novo no momento da ação
        _registrar(decisao, "explicacao", key)
        if not decisao.permitido:
            st.session_state.pop(estado, None)
            st.error(FORA_DA_LISTA)
            return
        with st.spinner("Gerando a explicação..."):
            st.session_state[estado] = (context_key(ctx), _explicar(recurso, ctx))
    salvo = st.session_state.get(estado)
    if salvo and salvo[0] == context_key(ctx):        # só mostra se os dados da tela não mudaram
        resultado = salvo[1]
        if resultado.exibir:
            _origem(resultado)
            _mostrar(resultado.dados)
        else:
            st.warning(FALHA.format(motivo=resultado.motivo))


# ---------------------------------------------------------------- ícone ao lado de cada gráfico (DL3)

ICONE = ":material/auto_awesome:"
ICONE_AJUDA = "Explicação assistida deste gráfico (ambiente experimental)"
PARAMETROS_DIFERENTES = ("A explicação deste gráfico foi validada com {validados}. Com os parâmetros "
                         "escolhidos agora, ela não está disponível.")


def render_chart_explanation(df: pd.DataFrame, symbol: str, frequency: str, is_rate: bool, recurso: str,
                             key: str, parametros: Optional[str] = None) -> None:
    """
    Ícone discreto ao lado de um gráfico (desenho da DL3, autorizado em 01/12/2026): abre a explicação do
    recurso daquele gráfico, no mesmo padrão do botão "Explicar" (acesso nominal, Gemini com o prompt v1.1,
    17 verificações, template em falha, mesmo contador e teto). No ambiente público não desenha nada.

    `parametros`: quando o gráfico usa parâmetros escolhidos pelo usuário diferentes dos validados (por
    exemplo, médias de 20 e 50 em vez de 50 e 200), a descrição dos validados; o ícone avisa e não explica.
    """
    if tela.ambiente() != policy.ENV_EXPERIMENTAL:
        return
    nome = dict(tela.RECURSOS)[recurso]
    with st.popover("", icon=ICONE, help=ICONE_AJUDA, key=f"tpl_pop_{key}"):
        st.markdown(f"**{TITULO}: {nome}**")
        st.caption(AVISO)
        if _acesso(key) is None:
            return
        if frequency != "Diário":
            st.info(SO_DIARIO)
            return
        if is_rate:
            st.info(SO_PRECO)
            return
        if parametros:
            st.info(PARAMETROS_DIFERENTES.format(validados=parametros))
            return
        ctx = tela.contexto(recurso, tela.serie_da_tela(df), symbol)
        if ctx is None:
            st.info(SEM_DADOS)
            return
        _botao_e_resultado(recurso, ctx, key)
