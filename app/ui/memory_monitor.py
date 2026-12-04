"""
Uso de memória (RAM) do aplicativo, para acompanhar o limite de 1 GB do Streamlit Community Cloud.

Desde 03/12/2026 (pedido do autor), o selo que ficava no canto inferior esquerdo de todas as páginas saiu do
rodapé da barra lateral, que ficou só com Configurações e "Sobre o Projeto":
- o acompanhamento contínuo fica em Configurações › Ambiente (`render_memory_panel`), atualizado a cada
  REFRESH_SECONDS segundos só enquanto a página está aberta;
- nas demais páginas, nada aparece; só perto do limite (acima de MEMORY_WARNING_MB) surge um aviso discreto
  no rodapé (`render_memory_alert`), lido a cada execução da página.
"""

from __future__ import annotations

import os

import psutil
import streamlit as st

MEMORY_LIMIT_MB = 1024  # limite de RAM do Streamlit Community Cloud (1 GB)
MEMORY_WARNING_MB = 850  # a partir daqui, o aviso aparece no rodapé
REFRESH_SECONDS = 10


def get_memory_usage() -> float:
    """Uso de RAM do processo atual, em megabytes (MB)."""
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / (1024 * 1024)


def memory_share(usage_mb: float, limit_mb: float = MEMORY_LIMIT_MB) -> float:
    """Fração do limite em uso, entre 0 e 1."""
    return min(max(usage_mb / limit_mb, 0.0), 1.0)


def is_near_limit(usage_mb: float, warning_mb: float = MEMORY_WARNING_MB) -> bool:
    return usage_mb > warning_mb


def usage_text(usage_mb: float) -> str:
    """ "246 MB de 1024 MB (24%)" """
    return f"{usage_mb:.0f} MB de {MEMORY_LIMIT_MB} MB ({memory_share(usage_mb):.0%})"


ALERT_CLASS = "argos-ram-alerta"


def memory_alert_html(usage_mb: float) -> str:
    """Aviso do rodapé: vazio abaixo do limite de atenção; perto dele, uma linha vermelha discreta."""
    if not is_near_limit(usage_mb):
        return ""
    return (
        f"<style>.{ALERT_CLASS}{{margin:2px 8px 0;font-size:.74rem;line-height:1.35;color:#b50e29;}}</style>"
        f'<div class="{ALERT_CLASS}" role="status">Memória alta: {usage_text(usage_mb)}. '
        "Detalhes em Configurações › Ambiente.</div>"
    )


def render_memory_alert() -> None:
    """Aviso perto do limite, no lugar onde é chamado (rodapé da barra lateral); abaixo dele, nada."""
    html = memory_alert_html(get_memory_usage())
    if html:
        st.markdown(html, unsafe_allow_html=True)


@st.fragment(run_every=REFRESH_SECONDS)
def render_memory_panel() -> None:
    """Quadro da aba Ambiente: uso atual, parte do limite e situação; atualiza sozinho, sem recarregar."""
    usage = get_memory_usage()
    st.metric("Uso de RAM agora", f"{usage:.0f} MB")
    st.progress(memory_share(usage), text=f"{usage_text(usage)} do limite do Streamlit Community Cloud")
    if is_near_limit(usage):
        st.warning(f"Uso próximo do limite (acima de {MEMORY_WARNING_MB} MB). Se passar de "
                   f"{MEMORY_LIMIT_MB} MB, o Streamlit Cloud reinicia o aplicativo.")
    else:
        st.caption(f"Atualizado a cada {REFRESH_SECONDS} segundos. Acima de {MEMORY_WARNING_MB} MB, "
                   "um aviso aparece no rodapé da barra lateral, em todas as páginas.")
