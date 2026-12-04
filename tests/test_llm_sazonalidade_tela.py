"""Explicação assistida em "Padrões Sazonais" (decisões do orientador de 02/12/2026)."""

import json
from types import SimpleNamespace

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from experiments.llm_v1_exp import conjunto, janelas, medias, tela

DEZEMBRO_2021 = pd.Timestamp("2021-12-15")      # o mês em andamento é o último do conjunto congelado (DL1-L)


@pytest.fixture(scope="module")
def fechamentos():
    return {a: janelas.carregar_fechamento(a) for a in janelas.ATIVOS}


def test_retornos_mensais_iguais_aos_do_conjunto(fechamentos):
    for ativo, serie in fechamentos.items():
        mensais, anuais = tela.mensais_da_tela(serie, hoje=DEZEMBRO_2021)
        congelados = medias.retornos_mensais(serie)
        assert list(mensais.index) == list(congelados.index)
        assert float((mensais - congelados).abs().max()) == 0.0
        # Dezembro de 2021 está em andamento: o ano de 2021 não entra no retorno anual.
        assert list(anuais.index) == list(range(2009, 2021))
        assert anuais.equals(medias.retornos_anuais(serie).loc[2009:2020])
    vazio, vazio_anual = tela.mensais_da_tela(pd.Series(dtype=float))
    assert vazio.empty and vazio_anual.empty
    assert tela.meses_elegiveis(vazio) == 0 and tela.meses_com_dados(vazio) == 0


def test_lacuna_e_mes_em_andamento():
    datas = pd.to_datetime(["2020-01-31", "2020-02-28", "2020-04-30", "2020-05-29", "2020-06-15"])
    serie = pd.Series([10.0, 11.0, 12.0, 15.0, 30.0], index=datas)
    mensais, anuais = tela.mensais_da_tela(serie, hoje=pd.Timestamp("2020-06-20"))
    # Março sem dados: março e abril ficam de fora, como no mapa de calor; junho está em andamento.
    assert [d.strftime("%m") for d in mensais.index] == ["02", "05"]
    assert mensais.iloc[1] == pytest.approx(15.0 / 12.0 - 1)
    assert anuais.empty


def test_meses_de_maior_e_menor_media_sao_os_casos_validados(fechamentos):
    fase1 = json.loads(conjunto.ARQUIVO.read_text(encoding="utf-8"))
    casos = {c["id"]: c["contexto"] for c in fase1["casos"] if c["bloco"] == "media"}
    esperados = {"PETR4.SA": ["M01", "M02"], "VALE3.SA": ["M05", "M06"]}
    for ativo, serie in fechamentos.items():
        itens = tela.contextos_sazonais(tela.SAZONAL_MESES, serie, ativo, hoje=DEZEMBRO_2021)
        assert [s for s, _ in itens] == ["Mês de maior média", "Mês de menor média"]
        assert [next(k for k, c in casos.items() if c == ctx) for _, ctx in itens] == esperados[ativo]


def test_template_passa_nos_dois_graficos(fechamentos):
    for ativo, serie in fechamentos.items():
        for recurso in tela.RECURSOS_SAZONAIS:
            for _, ctx in tela.contextos_sazonais(recurso, serie, ativo):
                assert ctx["charts"] == ["sazonalidade"]
                resultado = tela.explicar(recurso, ctx)
                assert resultado.exibir and resultado.reprovadas == []
                assert "No recorte selecionado" in resultado.dados["observacao_historica"]["texto"]
    freq = tela.contextos_sazonais(tela.SAZONAL_FREQUENCIA, fechamentos["PETR4.SA"], "PETR4.SA")
    assert len(freq) == 1 and freq[0][0] is None
    assert "proporcao_meses_positivos" in {m["id"] for m in freq[0][1]["historical"]["metrics"]}


def test_regra_dos_oito_anos(fechamentos):
    serie = fechamentos["PETR4.SA"]
    curta = serie[serie.index >= "2015-01-01"]          # 7 anos de cada mês até 2021
    for recurso in tela.RECURSOS_SAZONAIS:
        assert tela.contextos_sazonais(recurso, curta, "PETR4.SA", hoje=DEZEMBRO_2021) is None
    oito = serie[serie.index >= "2013-12-01"]           # 8 anos de janeiro a novembro
    mensais, _ = tela.mensais_da_tela(oito, hoje=DEZEMBRO_2021)
    assert tela.meses_elegiveis(mensais) == 11 and tela.meses_com_dados(mensais) == 12
    assert tela.contextos_sazonais(tela.SAZONAL_MESES, oito, "PETR4.SA", hoje=DEZEMBRO_2021) is not None
    negativa = serie.copy()
    negativa.iloc[5] = 0.0
    assert tela.contextos_sazonais(tela.SAZONAL_MESES, negativa, "PETR4.SA") is None
    # Um único ano de dezembro: sem retorno anual suficiente para a frequência.
    um_ano = pd.Series(1.0 + pd.RangeIndex(120) / 100, index=pd.date_range("2011-01-31", periods=120, freq="ME"))
    assert tela.contextos_sazonais(tela.SAZONAL_FREQUENCIA, um_ano.iloc[:100], "PETR4.SA",
                                   hoje=pd.Timestamp("2020-01-15")) is not None
    assert tela.contextos_sazonais(tela.SAZONAL_FREQUENCIA, um_ano.iloc[11:24], "PETR4.SA",
                                   hoje=pd.Timestamp("2020-01-15")) is None
    with pytest.raises(ValueError, match="desconhecido"):
        tela.contextos_sazonais("sazonalidade", serie, "PETR4.SA")


def _resposta_gemini(texto):
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": texto}]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 3000, "candidatesTokenCount": 900, "totalTokenCount": 3900},
            "modelVersion": "gemini-3.8-flash"}


def test_modelo_chamado_depois_da_declaracao(fechamentos, tmp_path):
    """Declaração do orientador de 02/12/2026: a trava saiu; o modelo é chamado e a resposta é verificada."""
    from core import llm_provider as lp
    assert tela.RECURSOS_EM_AVALIACAO == frozenset()
    ledger = lp.BudgetLedger(tmp_path / "c.jsonl", cap_usd=2.0, max_calls=10)
    for recurso in tela.RECURSOS_SAZONAIS:
        for _, ctx in tela.contextos_sazonais(recurso, fechamentos["VALE3.SA"], "VALE3.SA"):
            valida = json.dumps(tela.explicar(recurso, ctx).dados, ensure_ascii=False)
            chamadas = []

            def transporte(provider, payload, key, timeout):
                chamadas.append(payload)
                return _resposta_gemini(valida)
            r = tela.explicar_com_modelo(recurso, ctx, provedor="gemini", chave="k", ledger=ledger, ativa=True,
                                         transport=transporte)
            assert len(chamadas) == 1 and r.exibir and r.origem == tela.ORIGEM_MODELO
            # Resposta reprovada nas verificações: o template aparece, com o motivo.
            r = tela.explicar_com_modelo(recurso, ctx, provedor="gemini", chave="k", ledger=ledger, ativa=True,
                                         transport=lambda *a: _resposta_gemini("{}"))
            assert r.exibir and r.origem == tela.ORIGEM_TEMPLATE and r.motivo_do_template


def test_trava_de_recurso_em_avaliacao(fechamentos, tmp_path, monkeypatch):
    """O mecanismo continua para recursos futuros: com a trava, o modelo não é chamado."""
    import importlib
    from core import llm_provider as lp
    modulo = importlib.import_module("experiments.llm_v1_exp.tela")
    monkeypatch.setattr(modulo, "RECURSOS_EM_AVALIACAO", frozenset(modulo.RECURSOS_SAZONAIS))
    chamadas = []
    ledger = lp.BudgetLedger(tmp_path / "c.jsonl", cap_usd=2.0, max_calls=10)
    for recurso in modulo.RECURSOS_SAZONAIS:
        for _, ctx in modulo.contextos_sazonais(recurso, fechamentos["VALE3.SA"], "VALE3.SA"):
            r = modulo.explicar_com_modelo(recurso, ctx, provedor="gemini", chave="k", ledger=ledger, ativa=True,
                                           transport=lambda *a: chamadas.append(a))
            assert r.exibir and r.origem == modulo.ORIGEM_TEMPLATE and r.motivo_do_template == "recurso_em_avaliacao"
    assert chamadas == [] and not (tmp_path / "c.jsonl").exists()


# ---------------------------------------------------------------- na tela

ROTEIRO = """
import pandas as pd
import streamlit as st
from experiments.llm_v1_exp import janelas
from app.ui.llm_template import render_chart_explanation
st.session_state.setdefault("tpl_identidade", "ana@exemplo.org")
s = janelas.carregar_fechamento("PETR4.SA")
s = s[s.index >= "{inicio}"]
df = pd.DataFrame({{"Date": s.index, "Value": s.to_numpy()}})
render_chart_explanation(df, "PETR4.SA", "{frequencia}", {taxa}, "{recurso}", key="saz")
"""


@pytest.fixture
def acesso(tmp_path, monkeypatch):
    from core import llm_exp_access as acc
    caminho = tmp_path / "acesso.json"
    conteudo = acc.montar_lista(["ana@exemplo.org"], sal="0123456789abcdef0123")
    caminho.write_bytes(conteudo)
    monkeypatch.setenv(acc.LISTA_VAR, str(caminho))
    monkeypatch.setattr(acc, "APPROVED_ACCESS_LIST_HASH", acc.sha256(conteudo))
    monkeypatch.setattr(acc, "REGISTRO", tmp_path / "acesso.jsonl")
    monkeypatch.setenv("ARGOS_AMBIENTE", "experimental_restrito")
    return SimpleNamespace(acc=acc)


def _app(recurso, inicio="2008-01-01", frequencia="Mensal", taxa=False):
    roteiro = ROTEIRO.format(recurso=recurso, inicio=inicio, frequencia=frequencia, taxa=taxa)
    return AppTest.from_string(roteiro, default_timeout=60).run()


def test_meses_de_maior_e_menor_media_na_tela(acesso):
    from app.ui import llm_template as ui
    at = _app(tela.SAZONAL_MESES)                       # outra frequência: os retornos mensais não mudam
    assert not at.exception and [b.label for b in at.button] == ["Explicar"] and len(at.info) == 0
    at.button[0].click().run()
    textos = " ".join(m.value for m in at.markdown)
    assert "Meses de maior e de menor média" in textos
    assert "**Mês de maior média**" in textos and "**Mês de menor média**" in textos
    assert textos.count("No recorte selecionado") == 2 and len(at.button) == 0
    # Sem chave nos testes (conftest): o modelo não é chamado e o template aparece, com o motivo.
    # A origem é a mesma nas duas partes: aparece uma vez só, atrás do ícone "i" do cabeçalho (03/12/2026).
    assert not any(c.value.startswith("Texto do template") for c in at.caption)
    cabecalhos = [m.value for m in at.markdown if 'class="argos-origem"' in m.value]
    assert len(cabecalhos) == 1 and cabecalhos[0].count("<p>Texto do template") == 1
    assert ui._e(ui.MOTIVOS["sem_chave"]) in cabecalhos[0]


def test_frequencia_e_meses_de_fora_na_tela(acesso):
    from app.ui import llm_template as ui
    at = _app(tela.SAZONAL_FREQUENCIA)
    at.button[0].click().run()
    assert "Frequência de meses e anos positivos" in " ".join(m.value for m in at.markdown)
    at = _app(tela.SAZONAL_MESES, inicio="2014-03-01")
    fora = ui.MESES_DE_FORA.format(anos=8, fora=3, total=12)
    assert fora in [c.value for c in at.caption]


def test_avisos_da_sazonalidade(acesso):
    from app.ui import llm_template as ui
    assert _app(tela.SAZONAL_MESES, inicio="2017-01-01").info[0].value == ui.SEM_ANOS.format(anos=8)
    assert _app(tela.SAZONAL_FREQUENCIA, taxa=True).info[0].value == ui.SO_PRECO


def test_falha_em_um_dos_meses(acesso, monkeypatch):
    import importlib
    modulo = importlib.import_module("experiments.llm_v1_exp.tela")
    original = modulo.explicar
    vezes = {"n": 0}

    def explicar(recurso, ctx):
        vezes["n"] += 1
        return original(recurso, ctx) if vezes["n"] == 1 else modulo.Resultado(None, "validacao_reprovada")
    monkeypatch.setattr(modulo, "explicar", explicar)
    at = _app(tela.SAZONAL_MESES)
    at.button[0].click().run()
    assert "validacao_reprovada" in at.warning[0].value
    assert "No recorte selecionado" in " ".join(m.value for m in at.markdown)


# ---------------------------------------------------------------- avaliação humana (sem chamadas novas)


def test_template_da_sazonalidade_congelado(capsys):
    from experiments.llm_v1_exp import template_sazonalidade as ts
    respostas = ts.respostas_congeladas()
    assert sorted(respostas) == list(ts.CASOS)
    dados = json.loads(ts.ARQUIVO.read_text(encoding="utf-8"))
    assert dados["verificacao"] == {"casos": 6, "aprovadas": 6, "falhas": {}}
    assert ts.main([]) == 0 and "aprovadas 6 de 6" in capsys.readouterr().out
    with pytest.raises((ValueError, OSError)):
        ts.respostas_congeladas(ts.ARQUIVO.with_name("nao_existe.json"))


def test_planilhas_da_sazonalidade(tmp_path):
    import csv
    from experiments.llm_v1_exp import planilhas_validacao as pv, template_sazonalidade as ts
    respostas = ts.respostas_congeladas()
    linhas = [{"caso": c, "execucao": e, "status": "avaliacao", "motivo": "rodada_de_avaliacao",
               "verificacoes_reprovadas": [], "resposta": json.dumps(respostas.get(c, respostas["M01"]), ensure_ascii=False)}
              for c in ("S01", "M04", *ts.CASOS) for e in (1, 2)]
    linhas[-1] = {**linhas[-1], "status": "bloqueada", "motivo": "validacao_reprovada", "resposta": None}
    arquivo = tmp_path / "validacao_r3_teste.jsonl"
    arquivo.write_text("\n".join(json.dumps(l, ensure_ascii=False) for l in linhas) + "\n", encoding="utf-8")
    saida = tmp_path / "planilhas"
    assert pv.main(["--rodada", str(arquivo), "--fase", "saz", "--saida", str(saida)]) == 0
    manifesto = json.loads((saida / "manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["aplicacoes"] == 17 and manifesto["casos"] == list(ts.CASOS)
    assert manifesto["semente"] == 20261204 and manifesto["template_sha256"] == ts.HASH_CONGELADO
    assert [f["caso"] for f in manifesto["fora_da_rubrica"]] == ["M07"]
    with (saida / "chave_cegamento.csv").open(encoding="utf-8") as f:
        chave = list(csv.DictReader(f, delimiter=";"))
    assert {l["caso"] for l in chave} == set(ts.CASOS) and all(l["id_cego"].startswith("SZ-") for l in chave)
    instrucoes = (saida / "instrucoes_avaliadores.md").read_text(encoding="utf-8")
    assert "Padrões Sazonais" in instrucoes and pv.AVISO_SAZONALIDADE in instrucoes


def _saz_preenchidas(tmp_path, nota, desacordo=None):
    from experiments.llm_v1_exp import planilhas_validacao as pv, template_sazonalidade as ts
    from tests.test_llm_analise_validacao import _preencher
    respostas = ts.respostas_congeladas()
    linhas = [{"caso": c, "execucao": e, "status": "avaliacao", "motivo": "rodada_de_avaliacao",
               "verificacoes_reprovadas": [], "resposta": json.dumps(respostas[c], ensure_ascii=False)}
              for c in ts.CASOS for e in (1, 2)]
    arquivo = tmp_path / "validacao_r3_teste.jsonl"
    arquivo.write_text("\n".join(json.dumps(l, ensure_ascii=False) for l in linhas) + "\n", encoding="utf-8")
    pasta = tmp_path / "saz"
    assert pv.main(["--rodada", str(arquivo), "--fase", "saz", "--saida", str(pasta)]) == 0
    _preencher(pasta, nota, desacordo)
    registro = tmp_path / "reg.jsonl"
    registro.write_text(json.dumps({"situacao": "concluida", "conjunto": "fase3-v1", "prompt_version": "v1.2",
                                    "metricas": {"meta_media_atingida": True, "media_aprovados_nas_duas": 8,
                                                 "sg_abaixo_do_template_por_bloqueio": [],
                                                 "bloqueados_em_alguma_execucao": ["S03"],
                                                 "gasto_no_contador_usd": 0.3}}) + "\n", encoding="utf-8")
    return pasta, registro


def _terceira(pasta, coluna="nota_avaliador_1"):
    import csv
    with (pasta / "desacordos_terceira_avaliadora.csv").open(encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    for l in linhas:
        l["nota_final"] = l[coluna]
    with (pasta / "desacordos_terceira_avaliadora_preenchido.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=";")
        w.writeheader()
        w.writerows(linhas)


def test_analise_da_sazonalidade(tmp_path, capsys):
    from experiments.llm_v1_exp import analise_validacao as av
    pasta, registro = _saz_preenchidas(
        tmp_path, lambda f, c, i: 3 if (f == "template" and i == "utilidade") else 4,
        lambda f, c, i, v: v - 1 if (f == "template" and c == "M01" and i == "fidelidade_numeros") else v)
    args = ["--fase", "saz", "--pasta", str(pasta), "--registro", str(registro)]
    assert av.main(args) == 0
    texto = (pasta / "relatorio_validacao.md").read_text(encoding="utf-8")
    assert texto.startswith("# Padrões Sazonais (fase3-v1, prompt v1.2)") and "PROVISÓRIO" in texto
    assert "pelo menos 5 de 6 casos" in texto and "**Resultado:** 6 de 6. Mínimo: 5 de 6. ATENDIDO." in texto
    assert "Extremos possíveis da resolução: 6 de 6" in texto and "Sem veredito" in texto
    assert "Zero violação: ATENDIDO" in texto          # S03 bloqueado não é caso da sazonalidade
    _terceira(pasta)
    assert av.main(args) == 0
    assert "**Critério da sazonalidade CUMPRIDO.**" in (pasta / "relatorio_validacao.md").read_text(encoding="utf-8")
    capsys.readouterr()


def test_analise_da_sazonalidade_nao_cumprida(tmp_path):
    from experiments.llm_v1_exp import analise_validacao as av
    # O modelo abaixo do template em utilidade: nenhum caso igual ou acima e um item pior.
    pasta, registro = _saz_preenchidas(tmp_path, lambda f, c, i: 2 if (f != "template" and i == "utilidade") else 4,
                                       lambda f, c, i, v: v - 1 if (c == "M02" and i == "fidelidade_numeros") else v)
    args = ["--fase", "saz", "--pasta", str(pasta), "--registro", str(registro)]
    assert av.main(args) == 0
    _terceira(pasta, "nota_avaliador_2")
    assert av.main(args) == 0
    texto = (pasta / "relatorio_validacao.md").read_text(encoding="utf-8")
    assert "**Critério da sazonalidade NÃO cumprido.**" in texto and "NÃO atendido: Utilidade" in texto
    assert av.relatorio.__defaults__ == ("r2",)


def test_contagens_inteiras_so_na_exibicao():
    from app.ui.llm_template import contagens_inteiras as c
    assert c("fechou positivo em 9,0 anos. São 10,0 anos de amostra, com 1,0 ano") == (
        "fechou positivo em 9 anos. São 10 anos de amostra, com 1 ano")
    assert c("12,00 meses e 1,0 mês") == "12 meses e 1 mês"
    # dias, pregões e semanas (03/12/2026): o caso da tela do drawdown, "398,0 dias corridos"
    assert c("levando 398,0 dias corridos; 1.120,0 dias; 1,0 dia; 20,0 pregões; 1,0 pregão; 2,0 semanas") == (
        "levando 398 dias corridos; 1.120 dias; 1 dia; 20 pregões; 1 pregão; 2 semanas")
    for intacto in ("2,05 anos", "4,10 anos", "7,0% ao ano", "1,0 anomalia", "média de 3,64%",
                    "12,5 dias", "49,0 pontos", "3,0 diaristas", "2,0%"):
        assert c(intacto) == intacto
