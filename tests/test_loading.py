"""Carregamento com o símbolo Argo Navis girando (pedido do autor, 03/12/2026)."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

from app.ui import loading
from app.ui.brand import symbol_svg

RAIZ = Path(__file__).resolve().parents[1]


def test_html_usa_o_simbolo_da_marca_animado_e_acessivel():
    html = loading.loading_html("Gerando <a> explicação...")
    assert symbol_svg(None, detail="icon", title=None) in html      # o mesmo desenho do favicon
    assert "@keyframes argos-giro" in html and "rotateY(360deg)" in html
    assert "prefers-reduced-motion" in html
    assert 'role="status"' in html and "Gerando &lt;a&gt; explicação..." in html


def test_carregamento_some_ao_terminar():
    roteiro = """
import streamlit as st
from app.ui.loading import argos_loading
with argos_loading("Gerando a explicação..."):
    pass
st.write("pronto")
"""
    at = AppTest.from_string(roteiro).run()
    assert not at.exception
    assert not any(loading.CLASSE in m.value for m in at.markdown)


def test_botoes_de_explicacao_usam_o_simbolo_e_nao_o_spinner_padrao():
    for arquivo in ("app/ui/llm_template.py", "app/ui/llm_explain.py"):
        fonte = (RAIZ / arquivo).read_text(encoding="utf-8")
        assert "with argos_loading(" in fonte and "st.spinner(" not in fonte, arquivo
