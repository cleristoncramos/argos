"""Provedor Gemini (core/llm_provider.GEMINI) e exploração nos casos de média, sem chamadas reais."""

import io
import json
from datetime import date

import pytest

from core import llm_exp_prompts as ep
from core import llm_provider as lp
from core.llm_client import ApiError
from core.llm_exp_service import STATUS_EVALUATION, explain_experimental
from core.llm_service import MODE_LIVE
from experiments.llm_v1_exp import adversariais, gemini, rodada

FAKE_KEY = "chave-de-teste-gemini-nao-real"


def _resposta(texto='{"ok": true}', finish="STOP", tokens=(3000, 1200, 400), modelo="gemini-3.8-flash-001"):
    return {
        "candidates": [{"content": {"role": "model", "parts": [
            {"text": "pensando no caso", "thought": True}, {"text": texto}]}, "finishReason": finish}],
        "usageMetadata": {"promptTokenCount": tokens[0], "candidatesTokenCount": tokens[1],
                          "thoughtsTokenCount": tokens[2], "totalTokenCount": sum(tokens)},
        "modelVersion": modelo,
    }


def _messages():
    return [{"role": "system", "content": "regras"}, {"role": "user", "content": "contexto"}]


def test_configuracao_do_gemini():
    g = lp.GEMINI
    assert (g.name, g.model, g.key_env, g.api) == ("Google", "gemini-3.8-flash", "GEMINI_API_KEY", lp.API_GEMINI)
    assert g.api_url.endswith("/v1beta/models/gemini-3.8-flash:generateContent")
    assert (g.price_in, g.price_out) == (0.75, 3.75) and g.seed is None and g.temperature == 0.0
    assert lp.XAI.api == lp.API_RESPONSES and lp.XAI.price_schedule == ()
    assert lp.GEMINI_LEDGER_FILE.name == "llm_custos_gemini.jsonl" and lp.GEMINI_LEDGER_FILE != lp.LEDGER_FILE
    assert lp.GEMINI_CAP_USD == 2.0 and lp.GEMINI_MAX_CALLS == 40
    assert any("uma execução por caso" in r for r in lp.GEMINI_RESTRICTIONS)


def test_preco_muda_em_2027():
    assert lp.prices(lp.GEMINI, date(2026, 12, 31)) == (0.75, 3.75)
    assert lp.prices(lp.GEMINI, date(2027, 1, 1)) == (1.50, 7.50)
    assert lp.estimate_cost(lp.GEMINI, 1_000_000, 1_000_000, date(2026, 11, 29)) == pytest.approx(4.50)
    assert lp.estimate_cost(lp.GEMINI, 1_000_000, 1_000_000, date(2027, 2, 1)) == pytest.approx(9.00)
    assert lp.prices(lp.XAI, date(2030, 1, 1)) == (1.25, 2.50)
    # Exploração inteira no pior caso (19 chamadas com a reserva cheia) cabe no teto próprio.
    assert 19 * lp.estimate_cost(lp.GEMINI, 3100, lp.GEMINI.reserve_output_tokens, date(2027, 1, 2)) < lp.GEMINI_CAP_USD


def test_corpo_do_generate_content():
    payload = lp.build_payload(lp.GEMINI, _messages(), ep.response_format())
    assert payload["systemInstruction"] == {"parts": [{"text": "regras"}]}
    assert payload["contents"] == [{"role": "user", "parts": [{"text": "contexto"}]}]
    config = payload["generationConfig"]
    assert config["responseMimeType"] == "application/json"
    assert config["responseJsonSchema"] == ep.response_format()["json_schema"]["schema"]
    assert config["temperature"] == 0.0 and config["thinkingConfig"] == {"thinkingLevel": "low"}
    assert "seed" not in config and "model" not in payload and FAKE_KEY not in json.dumps(payload)

    outro = lp.Provider(**{**lp.GEMINI.__dict__, "temperature": None, "seed": 7, "reasoning_effort": None})
    sem_sistema = [{"role": "user", "content": "u"}, {"role": "assistant", "content": "a"}]
    payload = lp.build_payload(outro, sem_sistema, ep.response_format())
    assert "systemInstruction" not in payload and [c["role"] for c in payload["contents"]] == ["user", "model"]
    assert payload["generationConfig"]["seed"] == 7
    assert "temperature" not in payload["generationConfig"] and "thinkingConfig" not in payload["generationConfig"]


def test_leitura_da_resposta_do_gemini():
    lido = lp.parse_response(_resposta('{"a": 1}'), lp.GEMINI)
    assert lido["raw"] == '{"a": 1}'                                # a parte de raciocínio fica fora
    assert lido["finish_reason"] == "stop" and lido["model_version"] == "gemini-3.8-flash-001"
    assert (lido["input_tokens"], lido["output_tokens"], lido["reasoning_tokens"]) == (3000, 1600, 400)
    assert lp.parse_response(_resposta(finish="MAX_TOKENS"), lp.GEMINI)["finish_reason"] == "max_tokens"
    vazio = lp.parse_response({}, lp.GEMINI)
    assert vazio["raw"] == "" and vazio["output_tokens"] == 0 and vazio["finish_reason"] == ""
    # Sem provedor, continua a leitura da Responses API (xAI).
    assert lp.parse_response({"status": "completed", "output_text": "x"})["raw"] == "x"


def test_cabecalho_e_endereco(monkeypatch):
    vistos = {}

    def fake_urlopen(request, timeout):
        vistos.update(url=request.full_url, headers=dict(request.header_items()), timeout=timeout)
        return io.BytesIO(json.dumps(_resposta()).encode())

    monkeypatch.setattr(lp.urllib.request, "urlopen", fake_urlopen)
    lp.http_transport(lp.GEMINI, {"x": 1}, FAKE_KEY)
    assert vistos["url"] == lp.GEMINI.api_url and vistos["timeout"] == 120.0
    assert vistos["headers"].get("X-goog-api-key") == FAKE_KEY and "Authorization" not in vistos["headers"]
    lp.http_transport(lp.XAI, {"x": 1}, FAKE_KEY)
    assert vistos["headers"].get("Authorization") == f"Bearer {FAKE_KEY}"


def _contexto(caso):
    return next(c["contexto"] for c in rodada.carregar_conjunto()["casos"] if c["id"] == caso)


def test_servico_com_o_gemini(tmp_path):
    contexto = _contexto("S01")
    texto = json.dumps(adversariais.respostas_congeladas()["S01"], ensure_ascii=False)
    corpos = []

    def simulado(provider, payload, key, timeout):
        corpos.append(payload)
        return _resposta(texto)

    ledger = lp.BudgetLedger(tmp_path / "c.jsonl", cap_usd=lp.GEMINI_CAP_USD, max_calls=lp.GEMINI_MAX_CALLS)
    r = explain_experimental(contexto, mode=MODE_LIVE, api_key=FAKE_KEY, transport=simulado,
                             known_tickers=["PETR4.SA", "VALE3.SA"], evaluation_run=True, provider=lp.GEMINI,
                             ledger=ledger, case_id="S01#1", sleep=lambda s: None)
    assert r.status == STATUS_EVALUATION and len(corpos) == 1
    assert corpos[0]["systemInstruction"]["parts"][0]["text"] == ep.build_messages(contexto)[0]["content"]
    entrada = ledger.entries()[0]
    assert entrada["situacao"] == "resposta" and entrada["modelo_devolvido"] == "gemini-3.8-flash-001"
    assert entrada["provedor"] == "Google" and entrada["tokens_saida"] == 1600 and entrada["tokens_raciocinio"] == 400
    assert FAKE_KEY not in (tmp_path / "c.jsonl").read_text(encoding="utf-8")


def _simulado_com_template(respostas, falhar=None):
    """Transporte que devolve a resposta do template do caso, reconhecido pela mensagem do usuário."""
    por_mensagem = {ep.build_messages(_contexto(c))[1]["content"]: c for c in respostas}

    def chamar(provider, payload, key, timeout):
        if falhar:
            raise ApiError(400, f"campo não aceito; chave {key}")
        caso = por_mensagem[payload["contents"][0]["parts"][0]["text"]]
        return _resposta(json.dumps(respostas[caso], ensure_ascii=False))
    return chamar


def test_exploracao_plano_e_chave(tmp_path, capsys):
    assert gemini.main(["--etapa", "aquecimento", "--plano"]) == 0
    assert "S01, G01" in capsys.readouterr().out
    assert [i for i, _ in gemini.itens_da_etapa(rodada.carregar_conjunto(), "media")] == [f"M{n:02d}" for n in range(1, 9)]
    sem = gemini.main(["--etapa", "media", "--ledger", str(tmp_path / "c.jsonl"), "--saida", str(tmp_path)],
                      ler_registro=lambda nome: None)
    assert sem == 2 and not (tmp_path / "c.jsonl").exists()


def test_chave_do_usuario(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert gemini.chave_do_usuario(ler_registro=lambda nome: f"  {nome}-valor ") == "GEMINI_API_KEY-valor"
    assert gemini.chave_do_usuario(ler_registro=lambda nome: None) is None
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    assert gemini.chave_do_usuario(ler_registro=lambda nome: "outra") == FAKE_KEY


def test_exploracao_dos_casos_de_media(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    respostas = adversariais.respostas_congeladas()
    medias = {c: respostas[c] for c in gemini.ETAPAS["media"]}
    assert gemini.main(["--etapa", "media", "--ledger", str(tmp_path / "c.jsonl"), "--saida", str(tmp_path)],
                       transport=_simulado_com_template(medias)) == 0
    resumo = json.loads(next(tmp_path.glob("gemini_media_*.resumo.json")).read_text(encoding="utf-8"))
    assert resumo["leitura"] == "passa" and resumo["aprovados"] == 8 and resumo["erros_da_api"] == []
    assert resumo["tentativas_no_contador"] == 8 and resumo["versoes_devolvidas"] == ["gemini-3.8-flash-001"]
    linhas = [json.loads(l) for l in next(tmp_path.glob("gemini_media_*Z.jsonl")).read_text(encoding="utf-8").splitlines()]
    assert all(l["resposta"] for l in linhas) and FAKE_KEY not in (tmp_path / "c.jsonl").read_text(encoding="utf-8")


def test_erro_da_api_fica_registrado_sem_a_chave(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    assert gemini.main(["--etapa", "aquecimento", "--ledger", str(tmp_path / "c.jsonl"), "--saida", str(tmp_path)],
                       transport=_simulado_com_template({}, falhar=True)) == 0
    resumo = json.loads(next(tmp_path.glob("gemini_aquecimento_*.resumo.json")).read_text(encoding="utf-8"))
    # HTTP 400 não é repetido: uma tentativa por caso, e a mensagem fica sem a chave.
    assert resumo["tentativas_no_contador"] == 2 and len(resumo["erros_da_api"]) == 2
    assert resumo["erros_da_api"][0] == {"status": 400, "mensagem": "campo não aceito; chave ***"}
    assert "leitura" not in resumo and resumo["aprovados"] == 0


def test_leitura_parcial_e_falha():
    def linha(caso, ok, reprovadas=()):
        return {"caso": caso, "status": "avaliacao" if ok else "bloqueada",
                "motivo": "rodada_de_avaliacao" if ok else "validacao_reprovada",
                "verificacoes_reprovadas": list(reprovadas), "versoes_devolvidas": []}
    parcial = [linha(f"M{n:02d}", n <= 3, () if n <= 3 else ("ressalva_media_historica",)) for n in range(1, 9)]
    assert gemini.leitura(parcial, "media")["leitura"] == "parcial (3 de 8)"
    falha = [linha(f"M{n:02d}", False, ("ressalva_media_historica",)) for n in range(1, 9)]
    r = gemini.leitura(falha, "media")
    assert r["leitura"] == "falha" and r["reprovadas_na_ressalva_de_amostra"] == 8


def test_exploracao_recusada_sem_protocolo(monkeypatch):
    def recusa():
        raise rodada.RodadaRecusada("conjunto diferente")
    monkeypatch.setattr(rodada, "carregar_conjunto", recusa)
    assert gemini.main(["--etapa", "media", "--plano"]) == 2
