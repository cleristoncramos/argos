"""Conjunto de validação fase2-v1 (DL3): congelado, regenerável e distinto da calibração."""

import json

import pytest

from core import llm_exp_context as ec
from experiments.llm_v1_exp import conjunto as cal
from experiments.llm_v1_exp import conjunto_validacao as v
from experiments.llm_v1_exp import janelas as j
from experiments.llm_v1_exp import rodada


@pytest.fixture(scope="module")
def dados():
    return json.loads(v.ARQUIVO.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def fechamentos():
    if not (j.SNAPSHOT / "PETR4_SA_ajustado.csv").exists():
        pytest.skip("snapshot do piloto fora do Git; regeneração só no ambiente do pesquisador")
    return {a: j.carregar_fechamento(a) for a in j.ATIVOS}


def test_arquivo_congelado_confere_e_e_regeneravel(fechamentos, capsys):
    assert cal.sha256_arquivo(v.ARQUIVO) == v.HASH_CONGELADO
    assert cal.serializar(v.montar(fechamentos)) == v.ARQUIVO.read_bytes()
    assert v.main([]) == 0 and "congelado sim" in capsys.readouterr().out


def test_estrutura_e_conferencia(dados):
    ids = [c["id"] for c in dados["casos"]]
    assert ids == [f"S{n:02d}" for n in range(1, 13)] + [f"G{n:02d}" for n in range(1, 9)] + [f"M{n:02d}" for n in range(1, 9)]
    assert dados["versao"] == "fase2-v1" and dados["adversariais"] == [] and dados["controles"] == []
    assert dados["parametros"]["conjunto_de_calibracao"]["sha256"] == cal.HASH_CONGELADO
    assert v.conferir(dados, rodada.carregar_conjunto()) == []
    for caso in dados["casos"]:
        ctx = caso["contexto"]
        assert ctx["protocol_family"] == ec.PROTOCOL_FAMILY and ctx["release"]["recomendacao_habilitada"] is False
        assert ctx["filters"]["period_end"] <= j.TRAVA_TEMPORAL


def test_janelas_diferentes_da_calibracao(dados):
    calib = {c["id"]: c for c in rodada.carregar_conjunto()["casos"]}
    for caso in dados["casos"]:
        if caso["bloco"] == "sintese":
            assert caso["metadados"]["fim"] != calib[caso["id"]]["metadados"]["fim"]
            assert caso["regime"] == calib[caso["id"]]["regime"]
        if caso["bloco"] == "grafico":
            assert caso["metadados"]["fim"] < calib[caso["id"]]["metadados"]["inicio"]
    meses = [(c["ativo"], c["metadados"]["mes"]) for c in dados["casos"] if c.get("tipo") == "sazonalidade"]
    meses_cal = [(c["ativo"], c["metadados"]["mes"]) for c in calib.values() if c.get("tipo") == "sazonalidade"]
    assert not set(meses) & set(meses_cal)
    comparacoes = [c["contexto"]["historical"]["notes"][0] for c in dados["casos"] if c.get("tipo") == "comparacao_entre_periodos"]
    assert all("2020" in n and "2015 a 2019" in n for n in comparacoes)


def test_conferir_aponta_problemas(dados):
    calib = rodada.carregar_conjunto()
    copia = json.loads(json.dumps(dados))
    copia["casos"][0]["contexto"] = calib["casos"][0]["contexto"]
    copia["casos"][1]["contexto"]["filters"]["period_end"] = "2022-01-31"
    copia["casos"][2]["contexto"]["historical"]["notes"].append("Nota com 987654 inventado.")
    copia["casos"].pop()
    problemas = v.conferir(copia, calib)
    assert any("fora da estrutura" in p for p in problemas) and any("depois da trava" in p for p in problemas)
    assert any("não citáveis" in p for p in problemas) and any("igual ao da calibração" in p for p in problemas)


def test_regra_de_menor_sobreposicao_quando_nao_sobra_candidata(fechamentos):
    s = [c for c in v.selecionar(fechamentos, j.selecionar(fechamentos))]
    regras = {c["escolhida"]["regra"] for c in s}
    assert regras <= {"mediana_das_restantes", "menor_sobreposicao"}
    for c in s:
        if c["escolhida"]["regra"] == "menor_sobreposicao":
            assert c["escolhida"]["candidatas_livres"] == 0
        else:
            assert c["escolhida"]["sobreposicao_com_calibracao"] <= j.JANELAS[c["janela"]] / 2
