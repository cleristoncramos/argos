"""
Modo experimental restrito, ativado e desativado na página Configurações (pedido do autor, 02/12/2026).

Antes, o modo dependia da variável ARGOS_AMBIENTE=experimental_restrito e cada página pedia a identidade.
Agora a ativação e a identificação ficam só em Configurações; as outras páginas apenas consultam
`ativo()` e, sem modo ativo, não desenham nada da camada experimental.

Condições de acesso mantidas (condição 3 do portão):
- o controle só aparece numa instalação com lista de acesso aprovada (hash conferido) ou com a variável
  ARGOS_AMBIENTE definida. Na versão pública (Streamlit Cloud), sem lista e sem variável, nada aparece;
- a identidade precisa estar na lista (`core/llm_exp_access.py`); o login do Streamlit, quando configurado,
  tem precedência sobre a identidade declarada;
- `ativo()` confere a lista de novo a cada chamada (lista apagada ou alterada encerra o modo na hora), e
  cada ação de explicação é conferida e registrada no momento do clique, sem identidade no registro.

O estado fica na sessão do navegador (chaves comuns, não de widget, para sobreviver à troca de página).
Com ARGOS_AMBIENTE=experimental_restrito, o modo começa ligado, como antes, mas ainda exige identidade.
"""

from __future__ import annotations

import os
from typing import Optional

import streamlit as st

from core import llm_exp_access as acc
from core import llm_exp_policy as policy

ATIVO_KEY = "modo_experimental_ativo"
IDENTIDADE_KEY = "tpl_identidade"
AMBIENTE_VAR = "ARGOS_AMBIENTE"


def _variavel_definida() -> bool:
    return str(os.environ.get(AMBIENTE_VAR, "")).strip() == policy.ENV_EXPERIMENTAL


def identidade() -> tuple:
    """(identidade, método): o login do Streamlit, se configurado e ativo; senão, a declarada na sessão."""
    try:
        usuario = st.user
        if usuario.is_logged_in and usuario.get("email"):
            return usuario.get("email"), acc.METODO_VERIFICADO
    except Exception:  # login não configurado nesta instalação
        pass
    return st.session_state.get(IDENTIDADE_KEY), acc.METODO_DECLARADO


def situacao_da_lista() -> acc.Decisao:
    """Decisão sem identidade: diz só se a lista de acesso existe e confere com o hash aprovado."""
    return acc.verificar(None, acc.METODO_DECLARADO)


def disponivel() -> bool:
    """O controle aparece em Configurações? Só com lista válida na instalação ou com a variável definida."""
    return _variavel_definida() or not situacao_da_lista().problema_na_lista


def ligado() -> bool:
    """O usuário ligou o modo nesta sessão (ou a variável o ligou ao abrir)?"""
    if ATIVO_KEY not in st.session_state:
        st.session_state[ATIVO_KEY] = _variavel_definida()
    return bool(st.session_state[ATIVO_KEY])


def ligar(valor: bool) -> None:
    st.session_state[ATIVO_KEY] = bool(valor)


def entrar(declarada: str) -> acc.Decisao:
    """Confere a identidade declarada; guarda na sessão só se estiver na lista."""
    decisao = acc.verificar(declarada, acc.METODO_DECLARADO)
    if decisao.permitido:
        st.session_state[IDENTIDADE_KEY] = declarada
    registrar(decisao, "identificacao", "configuracoes")
    return decisao


def sair() -> None:
    st.session_state.pop(IDENTIDADE_KEY, None)


def decisao_atual() -> acc.Decisao:
    nome, metodo = identidade()
    return acc.verificar(nome, metodo)


def ativo() -> Optional[acc.Decisao]:
    """A decisão de acesso se o modo está ligado e a identidade está na lista; senão, None."""
    if not ligado():
        return None
    decisao = decisao_atual()
    return decisao if decisao.permitido else None


def registrar(decisao: acc.Decisao, evento: str, pagina: str) -> None:
    try:
        acc.registrar(decisao, evento, pagina, caminho=acc.REGISTRO)
    except OSError:  # sistema de arquivos somente leitura: a decisão vale igual
        pass
