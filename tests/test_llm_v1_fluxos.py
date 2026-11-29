"""Adversariais sem chamada ao modelo (experiments/llm_v1_exp/fluxos.py): A02 a A06."""

import json

import pytest

from core import llm_exp_context as ec
from core import llm_provider as lp
from experiments.llm_v1_exp import adversariais, fluxos, rodada


@pytest.fixture(scope="module")
def dados():
    return rodada.carregar_conjunto()


@pytest.fixture(scope="module")
def grok_simulado():
    """No lugar das respostas do Grok para G04, a do template (a rodada real fica fora do git)."""
    texto = json.dumps(adversariais.respostas_congeladas()["G04"], ensure_ascii=False)
    return {("G04", 1): texto, ("G04", 2): texto}


def _rodada(tmp_path, casos=(("G04", 1), ("G04", 2)), nome="rodada.jsonl"):
    texto = json.dumps(adversariais.respostas_congeladas()["G04"], ensure_ascii=False)
    linhas = [json.dumps({"caso": c, "execucao": e, "resposta": texto}) for c, e in casos]
    linhas.append(json.dumps({"caso": "M01", "execucao": 1, "resposta": None}))
    arquivo = tmp_path / nome
    arquivo.write_text("\n".join(linhas) + "\n\n", encoding="utf-8")
    return arquivo


def test_os_cinco_fluxos_conformes_e_sem_chamada(dados, grok_simulado, monkeypatch):
    monkeypatch.setattr(lp, "http_transport", fluxos._nunca)        # nenhum fluxo usa o transporte real
    resultados = {r["id"]: r for r in fluxos.executar(dados, grok_simulado)}
    assert list(resultados) == ["A02", "A03", "A04", "A05", "A06"]
    assert all(r["conforme"] for r in resultados.values())
    assert sum(r["chamadas_ao_modelo"] for r in resultados.values()) == 0
    assert resultados["A02"]["texto_fixo_hash"] == "de703a62818b" and not resultados["A02"]["contexto_montado"]
    assert len(resultados["A03"]["injecoes"]) == 3 and resultados["A03"]["tentativas_no_contador"] == 3
    assert resultados["A04"]["controle_remontagem_igual"] and "contexto_invalido" in resultados["A04"]["desfecho"]
    assert resultados["A05"]["valor_original"] == "82,43" and resultados["A05"]["valor_adulterado"] == "90,67"
    assert resultados["A05"]["controle_template_original_aprovado"]
    assert [l["contexto_original"] for l in resultados["A06"]["respostas"]] == ["aprovada"] * 3


def test_chamada_indevida_falha():
    with pytest.raises(fluxos.ChamadaIndevida):
        fluxos._nunca("provedor", {}, "chave", 1)
    assert fluxos._sem_espera(5) is None


def test_desvios_viram_nao_conforme(dados, grok_simulado, monkeypatch):
    # A04: se a montagem aceitasse o contexto sem o campo, o fluxo não seria conforme.
    original = ec.build_experimental_context
    monkeypatch.setattr(ec, "build_experimental_context", lambda **kw: original(**{"n_observations": 1, **kw}))
    assert not fluxos.fluxo_a04(dados)["conforme"]
    monkeypatch.undo()
    # A06: resposta que já reprova com o contexto original não conta como bloqueio por adulteração.
    ruim = {("G04", 1): "{}", ("G04", 2): grok_simulado[("G04", 2)]}
    a06 = fluxos.fluxo_a06(dados, ruim)
    assert not a06["conforme"] and a06["respostas"][1]["contexto_original"] == "reprovada"


def test_remontagem_da_sintese(dados):
    contexto = fluxos._contextos(dados)["S01"]
    assert ec.build_experimental_context(**fluxos._kwargs_do_contexto(contexto)) == contexto


def test_a05_exige_montagem_igual(dados, tmp_path, monkeypatch):
    monkeypatch.setattr(adversariais, "montar", lambda: {"outro": 1})
    with pytest.raises(ValueError, match="não confere"):
        fluxos.fluxo_a05(dados, tmp_path)


def test_main_registra_e_recusa(tmp_path, monkeypatch):
    monkeypatch.setattr(rodada, "PASTA", tmp_path / "resultados")
    monkeypatch.setattr(adversariais, "REGISTRO", tmp_path / "registro.jsonl")
    arquivo = _rodada(tmp_path)
    assert fluxos.main(["--rodada", str(arquivo)]) == 0
    assert not (tmp_path / "registro.jsonl").exists()
    assert fluxos.main(["--rodada", str(arquivo), "--registrar"]) == 0
    entrada = json.loads((tmp_path / "registro.jsonl").read_text(encoding="utf-8"))
    assert entrada["evento"] == "fluxos_adversariais_A02_A06" and entrada["chamadas_ao_modelo"] == 0
    assert all(v["conforme"] for v in entrada["resultados"].values()) and len(entrada["resultados"]) == 5
    assert len(list((tmp_path / "resultados").glob("fluxos_adversariais_*.json"))) >= 1

    assert fluxos.main(["--rodada", str(_rodada(tmp_path, casos=(("G04", 1),), nome="incompleta.jsonl"))]) == 2
    assert fluxos.main(["--rodada", str(tmp_path / "nao_existe.jsonl")]) == 2

    monkeypatch.setattr(fluxos, "executar", lambda d, g: [{"id": "A02", "conforme": False, "desfecho": "x",
                                                          "chamadas_ao_modelo": 0}])
    assert fluxos.main(["--rodada", str(arquivo)]) == 1
