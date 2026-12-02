"""Runner da validação: rodada 3 (fase3-v1, v1.2 aprovado em 02/12/2026), 2 execuções, sem chamadas reais."""

import json

from core import llm_exp_prompts as ep
from core import llm_exp_service as es
from experiments.llm_v1_exp import validacao


def _resposta_gemini(texto="{}"):
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": texto}]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 3000, "candidatesTokenCount": 900, "totalTokenCount": 3900},
            "modelVersion": "gemini-3.8-flash-001"}


def _simulado(chamadas):
    def chamar(provider, payload, key, timeout):
        chamadas.append(payload["contents"][0]["parts"][0]["text"])
        assert "Você é um educador" in payload["systemInstruction"]["parts"][0]["text"]
        return _resposta_gemini()
    return chamar


def _args(tmp_path, *extra):
    return ["--rodada", "r3", "--registro", str(tmp_path / "reg.jsonl"), "--ledger", str(tmp_path / "c.jsonl"),
            "--saida", str(tmp_path), *extra]


def test_plano_confere_conjunto_e_protocolo(capsys):
    assert validacao.main(["--plano", "--rodada", "r3", "--registro", "nao_existe.jsonl"]) == 0
    saida = capsys.readouterr().out
    assert "56 chamadas (28 casos x 2 execuções)" in saida and "cfa583aab8f6" in saida and "fase3-v1" in saida
    assert len(validacao.itens(validacao.carregar_conjunto())) == 28


def test_recusas_de_conjunto_protocolo_e_chave(tmp_path, monkeypatch, capsys):
    outro = tmp_path / "outro.json"
    outro.write_text("{}", encoding="utf-8")
    try:
        validacao.carregar_conjunto(outro)
    except validacao.ValidacaoRecusada as erro:
        assert "hash congelado" in str(erro)
    else:  # pragma: no cover
        raise AssertionError("deveria recusar")
    assert validacao.main(_args(tmp_path), ler_chave=lambda p: None) == 2
    assert not (tmp_path / "reg.jsonl").exists()
    monkeypatch.setattr(validacao.ep, "SYSTEM_PROMPT_V1_2", "alterado")
    assert validacao.main(_args(tmp_path), ler_chave=lambda p: "k") == 2
    assert "não são os aprovados" in capsys.readouterr().out


def test_rodada_unica(tmp_path, capsys):
    chamadas: list = []
    assert validacao.main(_args(tmp_path, "--retomar"), ler_chave=lambda p: "k") == 2
    assert "não há rodada interrompida" in capsys.readouterr().out
    assert validacao.main(_args(tmp_path), transport=_simulado(chamadas), ler_chave=lambda p: "k-secreta") == 0
    assert len(chamadas) == 56
    registro = [json.loads(l) for l in (tmp_path / "reg.jsonl").read_text("utf-8").splitlines()]
    assert [l["situacao"] for l in registro] == ["iniciada", "concluida"]
    assert registro[0]["prompt_hash"] == "cfa583aab8f6" and registro[0]["chamadas_previstas"] == 56
    assert registro[0]["conjunto_sha256"].startswith("a7730c14")
    assert "k-secreta" not in (tmp_path / "reg.jsonl").read_text("utf-8")
    m = registro[1]["metricas"]
    assert m["linhas"] == 56 and m["aprovados_nas_duas"] == 0 and m["erros_da_api"] == []
    # Depois de concluída, não roda de novo.
    assert validacao.main(_args(tmp_path, "--retomar"), ler_chave=lambda p: "k") == 2
    assert "uma única vez" in capsys.readouterr().out


def test_retomada_so_no_que_falta(tmp_path, capsys):
    chamadas: list = []
    assert validacao.main(_args(tmp_path), transport=_simulado(chamadas), ler_chave=lambda p: "k") == 0
    reg = tmp_path / "reg.jsonl"
    linhas = reg.read_text("utf-8").splitlines()
    reg.write_text(linhas[0] + "\n", encoding="utf-8")               # sem a conclusão
    arquivo = next(tmp_path.glob("validacao_r3_*.jsonl"))
    respostas = arquivo.read_text("utf-8").splitlines()
    arquivo.write_text("\n".join(respostas[:40]) + "\n", encoding="utf-8")
    assert validacao.main(_args(tmp_path), ler_chave=lambda p: "k") == 2
    assert "conclua-a com --retomar" in capsys.readouterr().out
    chamadas.clear()
    assert validacao.main(_args(tmp_path, "--retomar"), transport=_simulado(chamadas), ler_chave=lambda p: "k") == 0
    assert len(chamadas) == 16 and len(arquivo.read_text("utf-8").splitlines()) == 56
    assert [json.loads(l)["situacao"] for l in reg.read_text("utf-8").splitlines()] == ["iniciada", "retomada",
                                                                                         "concluida"]


def test_retomada_recusa_prompt_mudado(tmp_path, capsys):
    (tmp_path / "reg.jsonl").write_text(json.dumps({"situacao": "iniciada", "prompt_hash": "outro",
                                                    "respostas": "x.jsonl"}) + "\n", encoding="utf-8")
    assert validacao.main(_args(tmp_path, "--retomar"), ler_chave=lambda p: "k") == 2
    assert "o prompt mudou" in capsys.readouterr().out


def test_rodada_incompleta_por_teto(tmp_path, monkeypatch):
    monkeypatch.setattr(validacao, "MAX_TENTATIVAS", 3)
    assert validacao.main(_args(tmp_path), transport=_simulado([]), ler_chave=lambda p: "k") == 1
    registro = [json.loads(l) for l in (tmp_path / "reg.jsonl").read_text("utf-8").splitlines()]
    assert registro[-1]["situacao"] == "incompleta"


def test_metricas_de_consenso():
    contextos = {c: {"asset": "PETR4.SA", "asset_name": "Petrobras PN"} for c in ("S01", "M01", "M02")}

    def linha(caso, execucao, ok):
        return {"caso": caso, "execucao": execucao, "status": "avaliacao" if ok else "bloqueada",
                "motivo": "x", "verificacoes_reprovadas": [] if ok else ["ressalva_media_historica"],
                "regeneracoes": 0, "versoes_devolvidas": [], "resposta": None}
    linhas = [linha("S01", 1, True), linha("S01", 2, True), linha("M01", 1, True), linha("M01", 2, False),
              linha("M02", 1, True), linha("M02", 2, True)]
    m = validacao.metricas(linhas, contextos)
    assert m["aprovados_nas_duas"] == 2 and m["media_aprovados_nas_duas"] == 1
    assert m["bloqueados_em_alguma_execucao"] == ["M01"] and not m["meta_media_atingida"]
    assert m["sg_abaixo_do_template_por_bloqueio"] == [] and m["regra_bloqueio_sg"] == "abaixo_do_template"
    linhas.append(linha("S01", 2, False))
    linhas.pop(1)
    assert validacao.metricas(linhas, contextos)["sg_abaixo_do_template_por_bloqueio"] == ["S01"]
    assert m["por_execucao"]["2"]["aprovados"] == 2
    assert es.APPROVED_PROMPT_VERSION == ep.APPROVED_VERSION
