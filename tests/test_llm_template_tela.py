"""Template da fase 1 ligado à tela, só no ambiente experimental (DL2-I, 29/11/2026)."""

from types import SimpleNamespace

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from core import llm_exp_policy as policy
from experiments.llm_v1_exp import adversariais, janelas, tela, template


@pytest.fixture(scope="module")
def serie():
    s = janelas.carregar_fechamento("PETR4.SA")
    return s[s.index >= "2019-01-01"]


def test_ambiente_so_com_a_variavel():
    assert tela.ambiente({}) == policy.ENV_PUBLIC
    assert tela.ambiente({"ARGOS_AMBIENTE": "publico"}) == policy.ENV_PUBLIC
    assert tela.ambiente({"ARGOS_AMBIENTE": "on"}) == policy.ENV_PUBLIC
    assert tela.ambiente({"ARGOS_AMBIENTE": " experimental_restrito "}) == policy.ENV_EXPERIMENTAL


def test_os_cinco_recursos_passam_nas_verificacoes(serie):
    assert tela.template_confere()
    for recurso, _ in tela.RECURSOS:
        ctx = tela.contexto(recurso, serie, "PETR4.SA")
        assert ctx["release"]["ambiente"] == policy.ENV_EXPERIMENTAL and ctx["filters"]["frequency"] == "Diário"
        assert ctx["n_observations"] == len(serie)
        resultado = tela.explicar(recurso, ctx)
        assert resultado.exibir and resultado.motivo == "" and resultado.reprovadas == []
        assert resultado.dados["estimativa"]["situacao"] == "abstencao"
        assert resultado.dados["conclusao_experimental"]["situacao"] == "nao_disponivel"
    assert tela.contexto(tela.SINTESE, serie, "PETR4.SA")["scope"] == "sintese_ativo"


def test_sem_dados_suficientes(serie):
    assert tela.contexto("preco_medias", serie[:150], "PETR4.SA") is None
    assert tela.contexto(tela.SINTESE, serie[:10], "PETR4.SA") is None
    negativa = serie.copy()
    negativa.iloc[5] = 0.0
    assert tela.contexto(tela.SINTESE, negativa, "PETR4.SA") is None
    # Série só de alta: a síntese existe, mas não há queda para o recurso de drawdown.
    alta = pd.Series(range(1, 41), index=pd.bdate_range("2021-01-04", periods=40), dtype=float)
    assert tela.contexto(tela.SINTESE, alta, "PETR4.SA") is not None
    assert tela.contexto("drawdown", alta, "PETR4.SA") is None
    with pytest.raises(ValueError, match="desconhecido"):
        tela.contexto("sazonalidade", serie, "PETR4.SA")


def test_nada_e_exibido_se_algo_divergir(serie, monkeypatch):
    ctx = tela.contexto(tela.SINTESE, serie, "PETR4.SA")
    monkeypatch.setattr(adversariais, "HASH_TEMPLATE_CODIGO", "0" * 64)
    assert tela.explicar(tela.SINTESE, ctx).motivo == "template_divergente"
    monkeypatch.undo()
    monkeypatch.setattr(template, "defeitos_de_composicao", lambda resposta, caso: ["média sem ressalva"])
    r = tela.explicar(tela.SINTESE, ctx)
    assert not r.exibir and r.motivo == "composicao_reprovada" and r.reprovadas == ["média sem ressalva"]
    monkeypatch.undo()
    monkeypatch.setattr(tela.ev, "validate_experimental",
                        lambda *a: SimpleNamespace(ok=False, failed=["valores_rastreaveis"]))
    r = tela.explicar(tela.SINTESE, ctx)
    assert not r.exibir and r.motivo == "validacao_reprovada" and r.reprovadas == ["valores_rastreaveis"]


def test_serie_da_tela():
    df = pd.DataFrame({"Date": ["2021-01-05", "2021-01-04", "2021-01-05", "2021-01-06"],
                       "Value": [2.0, 1.0, 3.0, None], "Outra": [0, 0, 0, 0]})
    s = tela.serie_da_tela(df)
    assert list(s.index.strftime("%d")) == ["04", "05"] and list(s) == [1.0, 3.0]


ROTEIRO = """
import pandas as pd
from experiments.llm_v1_exp import janelas
from app.ui.llm_template import render_template_section
s = janelas.carregar_fechamento("PETR4.SA")
s = s[s.index >= "2019-01-01"].iloc[:{n}]
df = pd.DataFrame({{"Date": s.index, "Value": s.to_numpy()}})
render_template_section(df, "PETR4.SA", "{frequencia}", {taxa}, key="teste")
"""


def _app(monkeypatch, ambiente="experimental_restrito", n=800, frequencia="Diário", taxa=False):
    if ambiente is None:
        monkeypatch.delenv("ARGOS_AMBIENTE", raising=False)
    else:
        monkeypatch.setenv("ARGOS_AMBIENTE", ambiente)
    return AppTest.from_string(ROTEIRO.format(n=n, frequencia=frequencia, taxa=taxa), default_timeout=60).run()


def test_versao_publica_nao_desenha_nada(monkeypatch):
    at = _app(monkeypatch, ambiente=None)
    assert not at.exception and len(at.subheader) == 0 and len(at.button) == 0


def test_avisos_de_frequencia_taxa_e_dados(monkeypatch):
    from app.ui import llm_template as ui
    assert _app(monkeypatch, frequencia="Mensal").info[0].value == ui.SO_DIARIO
    assert _app(monkeypatch, taxa=True).info[0].value == ui.SO_PRECO
    assert _app(monkeypatch, n=1).info[0].value == ui.SEM_DADOS


def test_explicacao_na_tela(monkeypatch):
    at = _app(monkeypatch, n=150)        # 150 pregões: sem médias de 200, as outras opções aparecem
    assert at.subheader[0].value == "Explicação assistida (ambiente experimental)"
    assert at.selectbox[0].options == ["Síntese do ativo", "RSI e MACD", "Volatilidade", "Quedas (drawdown)"]
    at.button[0].click().run()
    textos = " ".join(m.value for m in at.markdown)
    assert "**Resumo.** No recorte selecionado, PETR4.SA" in textos
    assert "Estimativa experimental" in textos and "O que não se pode concluir" in textos
    at.selectbox[0].set_value("volatilidade").run()        # contexto novo: resultado anterior some
    assert "Resumo." not in " ".join(m.value for m in at.markdown)


def test_falha_mostra_aviso(monkeypatch):
    monkeypatch.setattr(adversariais, "HASH_TEMPLATE_CODIGO", "0" * 64)
    at = _app(monkeypatch)
    at.button[0].click().run()
    assert "template_divergente" in at.warning[0].value
