"""Layout da página Configurações (pedido do autor, 03/12/2026): abas com ícones e quadro de cada seção."""

from pathlib import Path

PAGE = (Path(__file__).resolve().parents[1] / "app/views/configuracoes.py").read_text(encoding="utf-8")


def test_tabs_have_icons_and_minimal_style():
    for label in (
        ":material/tune: Padrões da análise",
        ":material/inventory_2: Catálogo de ativos",
        ":material/storage: Instalação local e SQLite",
        ":material/terminal: Ambiente",
        ":material/science: Modo experimental",
    ):
        assert f'"{label}"' in PAGE, label
    # Estilo leve só nesta página: o CSS fica preso ao contêiner das abas.
    assert 'with st.container(key="cfg_tabs"):' in PAGE
    assert ".st-key-cfg_tabs [data-testid=\"stTab\"][aria-selected=\"true\"]" in PAGE


def test_every_tab_opens_with_a_summary_of_what_it_allows():
    calls = [line for line in PAGE.splitlines() if line.strip() == "section_intro("]
    assert len(calls) == 5                    # padrões, catálogo, instalação local, ambiente, modo experimental
    for text in ("Referência de comparação", "Período padrão", "Frequência padrão", "Taxa livre de risco",
                 "Consultar ativos", "Como ligar a edição", "Valor lido", "Efeito agora"):
        assert text in PAGE, text
