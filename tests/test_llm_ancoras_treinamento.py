"""Âncoras da rubrica aprovadas (DL3) e material do treinamento dos avaliadores (fora da contagem)."""

import csv
import json
from pathlib import Path

import pytest

from experiments.llm_v1_exp import analise, ancoras, planilhas, treinamento

RAIZ = Path(__file__).resolve().parents[1]


def test_ancoras_aprovadas_travadas_e_iguais_ao_documento():
    assert ancoras.hash_ancoras() == ancoras.HASH_APROVADO == "3fd0ff1bfcd9"
    assert set(ancoras.ANCORAS) == {chave for chave, _, _ in planilhas.RUBRICA}
    assert all(set(v) == {3, 4, 5} for v in ancoras.ANCORAS.values())
    doc = (RAIZ / "docs" / "rubrica_ancoras_rodada2.md").read_text(encoding="utf-8").replace("**", "")
    for v in ancoras.ANCORAS.values():
        for texto in v.values():
            assert texto in doc
    for regra in ancoras.REGRAS_DE_APLICACAO:
        assert regra in doc
    bloco = ancoras.instrucoes_com_ancoras()
    assert "Cumprir" not in bloco and bloco.count("  - **3:**") == 5 and planilhas.ESCALA in bloco


def _chave_e_notas():
    chave = {"F1-001": ("S01", "template", ""), "F1-002": ("S01", "grok-4.3", "1"),
             "F1-003": ("S02", "grok-4.3", "1"), "F1-004": ("G01", "grok-4.3", "2"),
             "F1-005": ("G02", "template", ""), "F1-006": ("S03", "template", "")}
    base = {i: 5 for i in analise.ITENS}
    p1 = {i: {"notas": dict(base)} for i in chave}
    p2 = {i: {"notas": dict(base)} for i in chave}
    p2["F1-003"]["notas"]["utilidade"] = 3                       # divergência 2
    p2["F1-006"]["notas"]["utilidade"] = 4                       # divergência 1
    return chave, p1, p2


def test_regra_estratificada_de_escolha():
    chave, p1, p2 = _chave_e_notas()
    # Síntese do template: F1-006 (diverge 1) antes de F1-001 (0); síntese do modelo: F1-003 (diverge 2);
    # gráfico do modelo: F1-004, o único.
    assert treinamento.escolher(chave, p1, p2) == ["F1-006", "F1-003", "F1-004"]
    assert treinamento.divergencia(p1["F1-003"], p2["F1-003"]) == 2


def test_treinamento_recusa_ancoras_alteradas(monkeypatch, capsys):
    monkeypatch.setitem(ancoras.ANCORAS["utilidade"], 3, "outro texto")
    assert treinamento.main(["--fase1", "nao_existe"]) == 2
    assert "não são as aprovadas" in capsys.readouterr().out


def test_material_gerado_sem_marca_da_fonte(tmp_path):
    if not (analise.PASTA / "avaliador_1_preenchido.csv").exists():
        pytest.skip("planilhas da fase 1 fora do Git; material só no ambiente do pesquisador")
    assert treinamento.main(["--saida", str(tmp_path)]) == 0
    manifesto = json.loads((tmp_path / "manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["saidas"] == 3 and manifesto["ancoras_hash"] == ancoras.HASH_APROVADO
    assert len(set(manifesto["casos"])) == 3
    for avaliador in planilhas.AVALIADORES:
        with (tmp_path / f"treinamento_{avaliador}.csv").open(encoding="utf-8-sig") as arquivo:
            linhas = list(csv.DictReader(arquivo, delimiter=";"))
        assert sorted(l["id_treinamento"] for l in linhas) == ["T-01", "T-02", "T-03"]
        texto = json.dumps(linhas, ensure_ascii=False)
        assert "grok" not in texto.lower() and "template" not in texto.lower() and "F1-" not in texto
    assert "fora da contagem" in (tmp_path / "instrucoes_treinamento.md").read_text(encoding="utf-8")
