"""Ícone ✨ da explicação assistida no canto superior direito do gráfico (pedido do autor, 03/12/2026)."""
import re
from pathlib import Path

from app.ui import llm_template as ui

RAIZ = Path(__file__).resolve().parents[1]
PAGINAS = ["app/views/analise_individual.py", "app/views/indicadores_tecnicos.py", "app/views/risco_retorno.py"]


def test_icone_amarelo_sem_caixa_e_botao_explicar_em_pilula():
    assert ui.ICONE == "✨"                      # emoji na cor natural, não o ícone cinza do Material
    css = ui.CSS_ICONE
    assert f'st-key-{ui.CHAVE_ICONE}' in css and "height:0" in css and "position:absolute" in css
    assert ".modebar-container{right:30px!important;}" in css          # não cobre a barra do Plotly
    assert "background:transparent;box-shadow:none;border:none" in css  # caixa do popover some antes de explicar
    assert ':not(:has([data-testid="stAlert"]))' in css                  # avisos continuam na caixa normal
    assert "border-radius:999px" in css and "#D4A017" in css
    fonte = (RAIZ / "app/ui/llm_template.py").read_text(encoding="utf-8")
    assert 'type="tertiary", key=f"tpl_pop_{key}"' in fonte
    assert 'st.container(key=f"{CHAVE_ICONE}{key}")' in fonte


def test_icone_vem_logo_antes_do_grafico_em_todas_as_paginas():
    total = 0
    for pagina in PAGINAS:
        fonte = (RAIZ / pagina).read_text(encoding="utf-8")
        for chamada in re.finditer(r"^\s*render_chart_explanation\(", fonte, flags=re.M):
            total += 1
            depois = fonte[chamada.end():]
            # o próximo elemento visual depois do ícone é o gráfico, não o guia "Como ler este gráfico"
            grafico = depois.find("st.plotly_chart(")
            assert grafico != -1, pagina
            for outro in ("render_chart_guide(", "st.caption(", "st.markdown(", "st.pills("):
                posicao = depois.find(outro)
                assert posicao == -1 or posicao > grafico, (pagina, outro)
    assert total == 9


def test_caixa_da_explicacao_flutua_com_borda_preta_e_sombra():
    """Pedido do autor (03/12/2026): borda preta fina e sombra em duas camadas, só na caixa com explicação."""
    css = ui.CSS_CAIXA
    assert 'stPopoverBody\\"]:has(.argos-caixa-explicacao)' in css or 'stPopoverBody"]:has(.argos-caixa-explicacao)' in css
    assert "border:1px solid rgba(17,17,17,.55)!important" in css
    assert "box-shadow:0 2px 6px rgba(17,17,17,.10),0 18px 40px -8px rgba(17,17,17,.28)!important" in css


def test_origem_atras_do_icone_i_do_cabecalho():
    """Pedido do autor (03/12/2026): a origem do texto só aparece ao clicar no "i" do cabeçalho."""
    html = ui.cabecalho_html("RSI e MACD", ["Gerado por modelo <x>."])
    assert html.startswith('<div class="argos-cab"><div><small>') and "<strong>RSI e MACD</strong>" in html
    assert '<details class="argos-origem"><summary title="Como este texto foi gerado"' in html
    assert '<div class="argos-origem-txt"><p>Gerado por modelo &lt;x&gt;.</p></div></details></div>' in html
    assert "<details" not in ui.cabecalho_html("RSI e MACD", [])       # sem origem, sem ícone
    assert ".argos-origem-txt{position:absolute" in ui.CSS_CAIXA


def test_origens_do_cabecalho_juntam_as_iguais_e_separam_as_diferentes(monkeypatch):
    from types import SimpleNamespace as R
    monkeypatch.setattr(ui, "_texto_origem", lambda r: r.texto)
    itens = [("Mês de maior média", None), ("Mês de menor média", None)]
    iguais = [R(exibir=True, texto="Modelo."), R(exibir=True, texto="Modelo.")]
    assert ui._origens_do_cabecalho(itens, iguais) == ["Modelo."]
    diferentes = [R(exibir=True, texto="Modelo."), R(exibir=True, texto="Template.")]
    assert ui._origens_do_cabecalho(itens, diferentes) == ["Mês de maior média: Modelo.",
                                                            "Mês de menor média: Template."]
    assert ui._origens_do_cabecalho([(None, None)] * 2, diferentes) == ["Modelo.", "Template."]
    assert ui._origens_do_cabecalho(itens, [R(exibir=False, texto="x"), R(exibir=True, texto="")]) == []
