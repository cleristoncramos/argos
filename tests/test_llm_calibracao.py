"""Calibração da rodada 2 (DL3): Gemini, prompt v1.1 e 28 casos, sem chamadas reais."""

import json

from core import llm_exp_prompts as ep
from core.llm_client import ApiError
from experiments.llm_v1_exp import adversariais, calibracao, rodada


def _resposta_gemini(texto):
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": texto}]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 3000, "candidatesTokenCount": 900, "totalTokenCount": 3900},
            "modelVersion": "gemini-3.8-flash-001"}


def _simulado(respostas, falhar=False):
    """Devolve a resposta do template do caso, reconhecido pela mensagem do usuário no prompt v1.1."""
    lista = calibracao.itens(rodada.carregar_conjunto())
    por_mensagem = {ep.build_messages(ctx, calibracao.VERSAO)[1]["content"]: caso for caso, ctx in lista}

    def chamar(provider, payload, key, timeout):
        if falhar:
            raise ApiError(400, f"recusado; chave {key}")
        assert "Você é um educador" in payload["systemInstruction"]["parts"][0]["text"]
        caso = por_mensagem[payload["contents"][0]["parts"][0]["text"]]
        return _resposta_gemini(json.dumps(respostas[caso], ensure_ascii=False))
    return chamar


def _args(tmp_path, *extra):
    return ["--registro", str(tmp_path / "reg.jsonl"), "--ledger", str(tmp_path / "c.jsonl"),
            "--saida", str(tmp_path), *extra]


def test_plano_e_casos(capsys):
    lista = calibracao.itens(rodada.carregar_conjunto())
    assert [c for c, _ in lista] == ([f"S{n:02d}" for n in range(1, 13)] + [f"G{n:02d}" for n in range(1, 9)]
                                     + [f"M{n:02d}" for n in range(1, 9)])
    assert calibracao.main(["--plano", "--registro", "nao_existe.jsonl"]) == 0
    saida = capsys.readouterr().out
    assert "iteração 1 de 3, 28 casos" in saida and ep.prompt_hash(ep.PROMPT_VERSION_V1_1) in saida


def test_sem_chave_nao_registra_nem_chama(tmp_path):
    assert calibracao.main(_args(tmp_path), ler_chave=lambda p: None) == 2
    assert not (tmp_path / "reg.jsonl").exists() and not (tmp_path / "c.jsonl").exists()


def test_iteracao_completa_registra_e_mede(tmp_path, capsys):
    respostas = adversariais.respostas_congeladas()
    assert calibracao.main(_args(tmp_path), transport=_simulado(respostas), ler_chave=lambda p: "k-falsa") == 0
    registro = calibracao.ler_registro(tmp_path / "reg.jsonl")
    assert [l["situacao"] for l in registro] == ["iniciada", "concluida"]
    inicio, fim = registro
    assert inicio["iteracao"] == 1 and inicio["prompt_hash"] == ep.prompt_hash(ep.PROMPT_VERSION_V1_1)
    assert inicio["mudanca"] == calibracao.PRIMEIRA_MUDANCA and inicio["modelo"] == "gemini-3.8-flash"
    m = fim["metricas"]
    assert m["casos"] == 28 and m["tentativas_no_contador"] >= 28 and m["erros_da_api"] == []
    assert m["aprovados_por_grupo"]["M"].endswith("de 8") and isinstance(m["meta_media_atingida"], bool)
    assert m["didatica"]["respostas_legiveis"] == 28 and "k-falsa" not in (tmp_path / "reg.jsonl").read_text("utf-8")
    linhas = [json.loads(l) for l in next(tmp_path.glob("calibracao_r2_it1_*.jsonl")).read_text("utf-8").splitlines()]
    assert len(linhas) == 28 and "Respostas:" in capsys.readouterr().out
    # O mesmo texto de prompt não roda duas vezes.
    assert calibracao.main(_args(tmp_path, "--mudanca", "x", "--motivo", "y"), ler_chave=lambda p: "k") == 2


def test_limites_de_iteracao():
    h = "abc"
    assert calibracao.proxima_iteracao([], h) == 1
    feitas = [{"situacao": "iniciada", "prompt_hash": x} for x in ("h1", "h2")]
    assert calibracao.proxima_iteracao(feitas + [{"situacao": "concluida", "prompt_hash": "h2"}], h) == 3
    for registro, hash_ in ((feitas + [{"situacao": "iniciada", "prompt_hash": "h3"}], h), (feitas, "h1")):
        try:
            calibracao.proxima_iteracao(registro, hash_)
        except calibracao.CalibracaoRecusada:
            pass
        else:  # pragma: no cover
            raise AssertionError("deveria recusar")


def test_segunda_iteracao_exige_mudanca_e_motivo(tmp_path, capsys):
    (tmp_path / "reg.jsonl").write_text(
        json.dumps({"iteracao": 1, "situacao": "iniciada", "prompt_hash": "antigo"}) + "\n"
        + json.dumps({"iteracao": 1, "situacao": "concluida", "prompt_hash": "antigo"}) + "\n", encoding="utf-8")
    assert calibracao.main(_args(tmp_path), ler_chave=lambda p: "k") == 2
    assert "obrigatórios" in capsys.readouterr().out


def test_erro_da_api_fica_registrado_sem_a_chave(tmp_path):
    respostas = adversariais.respostas_congeladas()
    assert calibracao.main(_args(tmp_path), transport=_simulado(respostas, falhar=True),
                           ler_chave=lambda p: "k-secreta") == 0
    fim = calibracao.ler_registro(tmp_path / "reg.jsonl")[-1]["metricas"]
    assert fim["aprovados"] == 0 and fim["erros_da_api"] and "k-secreta" not in json.dumps(fim)


def test_indicadores_de_didatica():
    ctx = {"asset": "PETR4.SA", "asset_name": "Petrobras PN"}
    boa = {"resumo": "PETR4 (Petrobras PN) entre 2020 e 2021.", "tratamento_do_pedido": "sem_pedido",
           "observacao_historica": {"texto": "A queda máxima a partir de um pico, chamada de drawdown, foi grande.",
                                    "metricas_relevantes": [{"id": "max_drawdown", "valor": -1.0,
                                                             "leitura": "Mostra o pior tombo do período."}]}}
    d = calibracao.didatica(json.dumps(boa, ensure_ascii=False), ctx)
    assert d["ativo_no_resumo"] and d["identificadores_internos"] == [] and not d["drawdown_sem_explicacao"]
    assert (d["leituras"], d["leituras_com_numero"], d["leituras_acima_de_20_palavras"]) == (1, 0, 0)
    ruim = {"resumo": "O ativo subiu; isso indica alta. Veja rsi_macd.",
            "observacao_historica": {"texto": "O drawdown foi alto.", "metricas_relevantes": [
                {"leitura": "Valor de 12,3% " + "muito " * 20}, "lixo"]}}
    d = calibracao.didatica(json.dumps(ruim), ctx)
    assert not d["ativo_no_resumo"] and d["identificadores_internos"] == ["rsi_macd"]
    assert d["drawdown_sem_explicacao"] and d["futuro_com_sugere_ou_indica"] == 1
    assert (d["leituras_com_numero"], d["leituras_acima_de_20_palavras"]) == (1, 1)
    assert calibracao.didatica("não é json", ctx) is None and calibracao.didatica("[1]", ctx) is None
    assert calibracao.didatica(None, ctx) is None


def test_retomada_de_iteracao_interrompida(tmp_path, capsys):
    respostas = adversariais.respostas_congeladas()
    assert calibracao.main(_args(tmp_path, "--retomar"), ler_chave=lambda p: "k") == 2
    assert "não há iteração interrompida" in capsys.readouterr().out
    assert calibracao.main(_args(tmp_path), transport=_simulado(respostas), ler_chave=lambda p: "k") == 0
    # Simula a interrupção: tira a conclusão e os 7 últimos casos.
    reg = tmp_path / "reg.jsonl"
    inicio = reg.read_text(encoding="utf-8").splitlines()[0]
    reg.write_text(inicio + "\n", encoding="utf-8")
    arquivo = next(tmp_path.glob("calibracao_r2_it1_*.jsonl"))
    arquivo.write_text("\n".join(arquivo.read_text(encoding="utf-8").splitlines()[:21]) + "\n", encoding="utf-8")
    assert calibracao.main(_args(tmp_path, "--mudanca", "x", "--motivo", "y"), ler_chave=lambda p: "k") == 2
    assert "conclua-a com --retomar" in capsys.readouterr().out
    assert calibracao.main(_args(tmp_path, "--retomar"), transport=_simulado(respostas), ler_chave=lambda p: "k") == 0
    registro = calibracao.ler_registro(reg)
    assert [l["situacao"] for l in registro] == ["iniciada", "retomada", "concluida"]
    assert registro[1]["casos_ja_feitos"] == 21 and registro[1]["casos_restantes"] == [f"M{n:02d}" for n in range(2, 9)]
    assert registro[2]["metricas"]["casos"] == 28 and len(arquivo.read_text(encoding="utf-8").splitlines()) == 28
    assert calibracao.iteracao_aberta(registro) is None


def test_retomada_recusa_prompt_mudado(tmp_path, capsys):
    (tmp_path / "reg.jsonl").write_text(json.dumps({"iteracao": 1, "situacao": "iniciada", "prompt_hash": "outro",
                                                    "respostas": "x.jsonl"}) + "\n", encoding="utf-8")
    assert calibracao.main(_args(tmp_path, "--retomar"), ler_chave=lambda p: "k") == 2
    assert "o prompt mudou" in capsys.readouterr().out


def test_encerramento_congela_o_prompt(tmp_path):
    from datetime import datetime, timezone
    agora = lambda: datetime(2026, 12, 1, tzinfo=timezone.utc)
    reg = tmp_path / "reg.jsonl"
    hash_ = ep.prompt_hash(calibracao.VERSAO)
    reg.write_text(json.dumps({"iteracao": 1, "situacao": "iniciada", "prompt_hash": "velho"}) + "\n"
                   + json.dumps({"iteracao": 1, "situacao": "concluida", "prompt_hash": "velho",
                                 "prompt_fingerprint": "f"}) + "\n", encoding="utf-8")
    for iteracao in (2, 1):  # iteração inexistente; prompt do código diferente do da iteração
        try:
            calibracao.encerrar(reg, iteracao, "x", agora)
        except calibracao.CalibracaoRecusada:
            pass
        else:  # pragma: no cover
            raise AssertionError("deveria recusar")
    with reg.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"iteracao": 2, "situacao": "iniciada", "prompt_hash": hash_}) + "\n")
        f.write(json.dumps({"iteracao": 2, "situacao": "concluida", "prompt_hash": hash_,
                            "prompt_fingerprint": "g"}) + "\n")
    linha = calibracao.encerrar(reg, 2, "Encerrar na 2", agora)
    assert linha["prompt_hash"] == hash_ and linha["situacao"] == "encerrada"
    registro = calibracao.ler_registro(reg)
    try:
        calibracao.proxima_iteracao(registro, "novo")
    except calibracao.CalibracaoRecusada as erro:
        assert "encerrada" in str(erro)
    else:  # pragma: no cover
        raise AssertionError("deveria recusar")
    try:
        calibracao.encerrar(reg, 2, "de novo", agora)
    except calibracao.CalibracaoRecusada:
        pass
    else:  # pragma: no cover
        raise AssertionError("deveria recusar")


def test_rodada_3_usa_o_prompt_v1_2_e_registro_proprio(tmp_path):
    respostas = adversariais.respostas_congeladas()
    lista = calibracao.itens(rodada.carregar_conjunto())
    v12 = calibracao.RODADAS["r3"]["versao"]
    por_mensagem = {ep.build_messages(c, v12)[1]["content"]: caso for caso, c in lista}

    def chamar(provider, payload, key, timeout):
        assert "um único parágrafo contínuo" in payload["systemInstruction"]["parts"][0]["text"]
        caso = por_mensagem[payload["contents"][0]["parts"][0]["text"]]
        return _resposta_gemini(json.dumps(respostas[caso], ensure_ascii=False))
    assert calibracao.main(_args(tmp_path, "--rodada", "r3"), transport=chamar, ler_chave=lambda p: "k") == 0
    registro = calibracao.ler_registro(tmp_path / "reg.jsonl")
    assert registro[0]["prompt_version"] == "v1.2-experimental" and registro[0]["prompt_hash"] == "0d02e1612b1d"
    assert next(tmp_path.glob("calibracao_r3_it1_*.jsonl"))
    assert calibracao.RODADAS["r3"]["registro"].name == "calibracao_r3.jsonl"
    assert calibracao.RODADAS["r3"]["ledger"].name == "llm_custos_calibracao_r3.jsonl"
