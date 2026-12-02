"""Conjunto de validação da rodada 3, fase3-v1: congelado, regenerável e distinto dos anteriores."""

import json

import pytest

from experiments.llm_v1_exp import conjunto as cal
from experiments.llm_v1_exp import conjunto_fase3 as f3
from experiments.llm_v1_exp import janelas as j
from experiments.llm_v1_exp import rodada, validacao


@pytest.fixture(scope="module")
def dados():
    return json.loads(f3.ARQUIVO.read_text(encoding="utf-8"))


def test_congelado_e_distinto_dos_conjuntos_anteriores(dados):
    assert cal.sha256_arquivo(f3.ARQUIVO) == f3.HASH_CONGELADO
    assert dados["versao"] == "fase3-v1" and len(dados["casos"]) == 28
    assert f3.conferir(dados, [rodada.carregar_conjunto(), validacao.carregar_conjunto()]) == []
    anteriores = [rodada.carregar_conjunto(), validacao.carregar_conjunto()]
    for caso in dados["casos"]:
        for conjunto in anteriores:
            outro = next(c for c in conjunto["casos"] if c["id"] == caso["id"])
            if caso["bloco"] == "grafico":
                assert caso["metadados"]["fim"] < outro["metadados"]["inicio"]
            if caso["bloco"] == "sintese":
                assert caso["metadados"]["fim"] != outro["metadados"]["fim"]
    assert dados["parametros"]["conjuntos_anteriores"]["fase2-v1"].startswith("c4d70371")


def test_regeneravel_a_partir_do_snapshot(capsys):
    if not (j.SNAPSHOT / "PETR4_SA_ajustado.csv").exists():
        pytest.skip("snapshot do piloto fora do Git; regeneração só no ambiente do pesquisador")
    fechamentos = {a: j.carregar_fechamento(a) for a in j.ATIVOS}
    assert cal.serializar(f3.montar(fechamentos)) == f3.ARQUIVO.read_bytes()
    assert f3.main([]) == 0 and "congelado sim" in capsys.readouterr().out
