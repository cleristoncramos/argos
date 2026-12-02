"""Template no fase2-v1 (congelado) e planilhas cegas da validação da rodada 2, sem chamadas."""

import csv
import json

from experiments.llm_v1_exp import ancoras, conjunto, planilhas_validacao as pv, template_validacao as tv, validacao


def test_template_do_fase2_congelado_e_aprovado(capsys):
    respostas = tv.respostas_congeladas()
    assert sorted(respostas) == sorted(pv.CASOS_RUBRICA)
    dados = json.loads(tv.ARQUIVO.read_text(encoding="utf-8"))
    assert dados["verificacao"] == {"casos": 20, "aprovadas": 20, "falhas": {}}
    assert dados["conjunto_sha256"].startswith("c4d70371")
    assert conjunto.serializar(tv.montar(validacao.carregar_conjunto())) == tv.ARQUIVO.read_bytes()
    assert tv.main([]) == 0 and "aprovadas 20 de 20" in capsys.readouterr().out


def test_template_recusa_arquivo_divergente(tmp_path):
    outro = tmp_path / "x.json"
    outro.write_text("{}", encoding="utf-8")
    try:
        tv.respostas_congeladas(outro)
    except ValueError as erro:
        assert "congelamento" in str(erro)
    else:  # pragma: no cover
        raise AssertionError("deveria recusar")


def _rodada(tmp_path):
    """Rodada simulada: as respostas do template no papel do modelo; G03#2 bloqueada; M01 fora da rubrica."""
    respostas = tv.respostas_congeladas()
    linhas = []
    for caso in [*pv.CASOS_RUBRICA, "M01"]:
        for execucao in (1, 2):
            bloqueada = (caso, execucao) == ("G03", 2)
            linhas.append({"caso": caso, "execucao": execucao, "status": "bloqueada" if bloqueada else "avaliacao",
                           "motivo": "validacao_reprovada" if bloqueada else "rodada_de_avaliacao",
                           "verificacoes_reprovadas": ["ressalva_media_historica"] if bloqueada else [],
                           "resposta": json.dumps(respostas.get(caso, {}), ensure_ascii=False)})
    arquivo = tmp_path / "validacao_r2_teste.jsonl"
    arquivo.write_text("\n".join(json.dumps(l, ensure_ascii=False) for l in linhas) + "\n", encoding="utf-8")
    return arquivo


def test_planilhas_cegas_com_instrucoes_ajustadas(tmp_path, capsys):
    saida = tmp_path / "planilhas"
    assert pv.main(["--rodada", str(_rodada(tmp_path)), "--saida", str(saida)]) == 0
    manifesto = json.loads((saida / "manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["aplicacoes"] == 59 and manifesto["por_fonte"] == {"template": 20, "gemini-3.8-flash": 39}
    assert manifesto["fora_da_rubrica"] == [{"caso": "G03", "execucao": 2, "status": "bloqueada",
                                             "motivo": "validacao_reprovada",
                                             "verificacoes_reprovadas": ["ressalva_media_historica"]}]
    assert manifesto["ancoras_hash"] == ancoras.HASH_APROVADO and manifesto["semente"] == 20261202
    ids = set()
    for avaliador in ("avaliador_1", "avaliador_2"):
        with (saida / f"{avaliador}.csv").open(encoding="utf-8-sig") as arquivo:
            linhas = list(csv.DictReader(arquivo, delimiter=";"))
        assert len(linhas) == 59 and all(l["id_cego"].startswith("F2-") for l in linhas)
        texto = json.dumps(linhas, ensure_ascii=False).lower()
        assert "gemini" not in texto and "template" not in texto and "2016-" not in texto
        ids.add(tuple(sorted(l["id_cego"] for l in linhas)))
    assert len(ids) == 1
    instrucoes = (saida / "instrucoes_avaliadores.md").read_text(encoding="utf-8")
    assert pv.AVISO_RODAPE_TOPICOS in instrucoes and pv.AVISO_ROTULO in instrucoes
    assert "Cumprir a regra vale 3" in instrucoes and instrucoes.count("  - **5:**") == 5
    assert "59 explicações" in instrucoes


def test_planilhas_recusadas(tmp_path, monkeypatch, capsys):
    assert pv.main(["--rodada", str(tmp_path / "nao_existe.jsonl"), "--saida", str(tmp_path)]) == 2
    monkeypatch.setitem(ancoras.ANCORAS["utilidade"], 4, "outro")
    assert pv.main(["--rodada", str(_rodada(tmp_path)), "--saida", str(tmp_path)]) == 2
    assert "âncoras não são as aprovadas" in capsys.readouterr().out
