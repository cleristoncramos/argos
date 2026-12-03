"""Valores negativos em vermelho nos textos da explicação assistida (pedido do autor, 03/12/2026)."""
from app.ui.colors import NEGATIVE_FG, negatives_in_red

ABRE = f'<span class="argos-negativo" style="color:{NEGATIVE_FG}">'


def _marcados(texto: str) -> str:
    return negatives_in_red(texto).replace(ABRE, "[").replace("</span>", "]")


def test_negativos_ficam_vermelhos():
    assert _marcados("A pior queda foi de -33,4%.") == "A pior queda foi de [-33,4%]."
    assert _marcados("média de −2,16% e (-0,45)") == "média de [−2,16%] e ([-0,45])"
    assert _marcados("-5 p.p. e -R$ 1.234,56") == "[-5 p.p.] e [-R$ 1.234,56]"
    assert _marcados("valor -1.82.") == "valor [-1.82]."


def test_positivos_datas_e_hifens_ficam_na_cor_padrao():
    for texto in ("subiu 12,5% e +3%", "de 2019-2021 e 2021-10-11", "médio-prazo e x-1", "de 3 - 5%",
                  "03/01/2022", "zero: 0,00%"):
        assert negatives_in_red(texto) == texto


def test_explicacao_do_icone_pinta_so_os_negativos(monkeypatch):
    from app.ui import llm_template as ui
    escritos = []
    monkeypatch.setattr(ui.st, "markdown", lambda t, **k: escritos.append(t))
    monkeypatch.setattr(ui.st, "caption", lambda t, **k: escritos.append(t))
    monkeypatch.setattr(ui.tela, "paragrafo_da_tela", lambda dados: "Caiu -14,92% e depois subiu 5,76% em 2021-12-30.")
    ui._mostrar({"nota_educativa": "Nota."})
    assert f"{ABRE}-14,92%</span>" in escritos[0]
    assert "subiu 5,76%" in escritos[0] and "30/12/2021" in escritos[0]
    assert escritos[0].count(ABRE) == 1


def test_secao_explicar_com_ia_pinta_so_os_negativos_e_escapa_o_texto():
    from app.ui import llm_explain
    assert llm_explain._red("queda de -3,1% <b>") == f"queda de {ABRE}-3,1%</span> &lt;b&gt;"
