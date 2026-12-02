"""Rodada 3 (v1.2): template no fase3-v1, trava da validação até a ratificação e planilhas no formato da tela."""

import csv
import json

from experiments.llm_v1_exp import conjunto, planilhas_validacao as pv, template_fase3 as tf3, validacao


def test_template_do_fase3_congelado_e_aprovado(capsys):
    respostas = tf3.respostas_congeladas()
    assert sorted(respostas) == sorted(pv.CASOS_RUBRICA)
    dados = json.loads(tf3.ARQUIVO.read_text(encoding="utf-8"))
    assert dados["verificacao"] == {"casos": 20, "aprovadas": 20, "falhas": {}}
    assert dados["conjunto_sha256"].startswith("a7730c14")
    fase3 = validacao.carregar_conjunto(modulo=validacao.RODADAS["r3"]["conjunto"])
    assert conjunto.serializar(tf3.montar(fase3)) == tf3.ARQUIVO.read_bytes()
    assert tf3.main([]) == 0 and "aprovadas 20 de 20" in capsys.readouterr().out
    outro = tf3.ARQUIVO.with_name("nao_existe.json")
    try:
        tf3.respostas_congeladas(outro)
    except (ValueError, OSError):
        pass
    else:  # pragma: no cover
        raise AssertionError("deveria recusar")


def test_validacao_da_rodada_3_espera_a_ratificacao_do_v1_2(tmp_path, capsys, monkeypatch):
    args = ["--rodada", "r3", "--registro", str(tmp_path / "reg.jsonl"), "--ledger", str(tmp_path / "c.jsonl"),
            "--saida", str(tmp_path)]
    assert validacao.main(args, ler_chave=lambda p: "k") == 2
    assert "aguarda a ratificação" in capsys.readouterr().out
    # Depois da ratificação (v1.2 aprovado e com os hashes conferidos), o plano usa o fase3-v1.
    ep = validacao.ep              # o módulo que o runner usa (outro teste pode ter recarregado o pacote)
    monkeypatch.setattr(ep, "APPROVED_VERSION", ep.PROMPT_VERSION_V1_2)
    monkeypatch.setattr(validacao, "conferir_protocolo", lambda: None)
    assert validacao.main(args + ["--plano"]) == 0
    assert "conjunto fase3-v1" in capsys.readouterr().out
    assert validacao.RODADAS["r3"]["registro"].name == "validacao_r3.jsonl"


def test_planilhas_da_rodada_3_no_formato_da_tela(tmp_path):
    respostas = tf3.respostas_congeladas()
    linhas = [{"caso": c, "execucao": e, "status": "avaliacao", "motivo": "rodada_de_avaliacao",
               "verificacoes_reprovadas": [], "resposta": json.dumps(respostas[c], ensure_ascii=False)}
              for c in pv.CASOS_RUBRICA for e in (1, 2)]
    arquivo = tmp_path / "validacao_r3_teste.jsonl"
    arquivo.write_text("\n".join(json.dumps(l, ensure_ascii=False) for l in linhas) + "\n", encoding="utf-8")
    saida = tmp_path / "planilhas"
    assert pv.main(["--rodada", str(arquivo), "--fase", "r3", "--saida", str(saida)]) == 0
    manifesto = json.loads((saida / "manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["aplicacoes"] == 60 and manifesto["formato"] == "tela" and manifesto["semente"] == 20261203
    assert manifesto["conjunto_sha256"].startswith("a7730c14") and manifesto["template_sha256"] == tf3.HASH_CONGELADO
    with (saida / "avaliador_1.csv").open(encoding="utf-8-sig") as f:
        planilha = list(csv.DictReader(f, delimiter=";"))
    assert all(l["id_cego"].startswith("F3-") for l in planilha)
    for l in planilha:
        texto = l["saida_do_sistema"]
        assert "RESUMO:" not in texto and "LIMITAÇÃO" not in texto and "NÃO SE PODE CONCLUIR" not in texto
        assert "NOTA EDUCATIVA:" in texto and texto.count("\n") == 2
    instrucoes = (saida / "instrucoes_avaliadores.md").read_text(encoding="utf-8")
    assert pv.AVISO_FORMATO_TELA in instrucoes and pv.AVISO_RODAPE_TOPICOS not in instrucoes
