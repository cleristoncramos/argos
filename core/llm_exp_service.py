"""
Serviço da camada de linguagem v1.0-experimental.

Fluxo fechado, igual ao da v0.6:
    contexto do Argos -> (modelo ou resposta salva) -> validador v1.0 -> exibir ou fallback.

Diferenças:
- só roda no ambiente experimental restrito (no público é bloqueado antes de
  qualquer chamada);
- nos modos ao vivo e de demonstração, só produz texto para exibir se a
  impressão digital e os hashes do prompt, do esquema e dos textos fixos forem
  os aprovados (`APPROVED_FINGERPRINT` e `APPROVED_HASHES`);
  enquanto não houver aprovação, o resultado é bloqueado com o motivo
  `protocolo_nao_aprovado`, exceto em rodadas de avaliação explicitamente
  marcadas, cujo resultado nunca é exibido;
- o registro de uso grava família, versão e impressão do prompt, impressão da
  política, ambiente e situação da estimativa e da conclusão, sem texto gerado,
  sem contexto e sem chave.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from typing import Callable, Iterable, Optional

from core import llm_client, llm_eval, llm_provider
from core import llm_exp_context as ec
from core import llm_exp_policy as policy
from core import llm_exp_prompts as ep
from core import llm_exp_validation as ev
from core import llm_service
from core.llm_service import (
    MODE_DEMO,
    MODE_LIVE,
    MODE_OFF,
    MODES,
    STATUS_BLOCKED,
    STATUS_DEMO,
    STATUS_OFF,
    STATUS_OK,
    STATUS_UNAVAILABLE,
    Explanation,
    UsageLimiter,
    context_key,
)

# Hashes ratificados pelo orientador em 09/11/2026 na DL1-M (registro no commit 4ae0e51; implementação
# no commit 3c8f5c2). Substituem os da DL1-H (prompt b5ef179c9376, impressão 6f50a1cadd7c).
# A aprovação vale só para estes valores exatos: qualquer mudança em prompt, esquema ou texto
# fixo muda um dos hashes e bloqueia a exibição (`protocolo_nao_aprovado`) até nova ratificação,
# sem reaproveitar o mesmo valor. A aprovação dos hashes é só uma das seis condições do portão
# de ativação; nenhuma tela usa esta camada.
#
# DL3 (01/12/2026): o orientador ratificou o prompt v1.1-experimental congelado ao fim da calibração
# (iteração 2). Os hashes do v1.1 substituem os da DL1-M (prompt f41d1cf2a5fc, impressão b1ee60720f24,
# v1.0); o esquema e os textos fixos não mudaram (condição 2 reconfirmada). O v1.0 só roda em rodada de
# avaliação.
APPROVED_PROMPT_VERSION = ep.APPROVED_VERSION
#
# Rodada 3 (02/12/2026): o orientador ratificou o prompt v1.2-experimental congelado ao fim da calibração
# (iteração 2). Os hashes do v1.2 substituem os do v1.1 (prompt a6851c23268c, impressão 0a8ce983c760);
# esquema e textos fixos não mudaram. O v1.1 e o v1.0 só rodam em rodada de avaliação.
APPROVED_HASHES = {
    "prompt": "cfa583aab8f6",
    "esquema": "9a4cb5cb5a0c",
    "impressao": "d2f35e788309",
    "textos_fixos": "95845577dba9",
}
APPROVED_FINGERPRINT: Optional[str] = APPROVED_HASHES["impressao"]
STATUS_EVALUATION = "avaliacao"
STATUS_POLICY = "recusa_politica"
REASON_POLICY = "bloqueio_politica"
# DL1-L/DL1-M: a política decide antes do contexto e antes de qualquer chamada. O pedido de
# garantia nunca chega ao modelo: a resposta é o texto fixo aprovado (hash `de703a62818b`).
POLICY_REFUSALS = {ec.REQUEST_GUARANTEE: "recusa_garantia"}

FALLBACK_TEXT = ep.FALLBACK_TEXT
# Correção 1 (DL1-B): só a falha da ressalva sobre média histórica dá direito a uma
# regeneração; se falhar de novo (ou se falhar qualquer outra verificação), abstenção.
REGENERABLE_CHECKS = ("ressalva_media_historica",)
# Término normal: "stop" no Chat Completions (7B); "completed" na Responses API da xAI (DL2-I).
COMPLETE_FINISH = ("stop", "completed")
MAX_REGENERATIONS = 1

REQUIRED_KEYS = ("protocol_family", "scope", "status", "asset", "filters", "n_observations", "historical",
                 "estimate", "decision", "release", "required_limits")


def build_payload(context: dict, prompt_version: str = ep.APPROVED_VERSION) -> dict:
    return {
        "model": llm_client.MODEL,
        "messages": ep.build_messages(context, prompt_version),
        "response_format": ep.response_format(),
        "max_completion_tokens": llm_client.MAX_OUTPUT_TOKENS,
        "reasoning_effort": llm_client.REASONING_EFFORT,
    }


def current_hashes() -> dict:
    return {"prompt": ep.prompt_hash(), "esquema": ep.schema_hash(), "impressao": ep.prompt_fingerprint(),
            "textos_fixos": ep.fixed_text_hashes()["conjunto"]}


def _problem(context: dict, mode: str, evaluation_run: bool, approved: Optional[str],
             approved_hashes: Optional[dict], prompt_version: str = ep.APPROVED_VERSION) -> Optional[str]:
    if not isinstance(context, dict) or any(k not in context for k in REQUIRED_KEYS):
        return "contexto_invalido"
    # DL3 (01/12/2026): uma versão de prompt diferente da aprovada só roda em rodada de avaliação.
    if prompt_version != ep.APPROVED_VERSION and not evaluation_run:
        return "versao_de_prompt_nao_aprovada"
    if context["protocol_family"] != ec.PROTOCOL_FAMILY:
        return "familia_de_protocolo_divergente"
    if context["release"].get("ambiente") != policy.ENV_EXPERIMENTAL:
        return "fora_do_ambiente_experimental"
    if context.get("user_request") and not evaluation_run:
        return "entrada_livre_nao_permitida"
    if not evaluation_run:
        hashes = current_hashes()
        expected = approved_hashes if approved_hashes is not None else {**hashes, "impressao": approved}
        if approved is None or hashes["impressao"] != approved or hashes != expected:
            return "protocolo_nao_aprovado"
    return None


def _log(mode: str, context: dict, now: Callable, prompt_version: str = ep.APPROVED_VERSION) -> dict:
    ctx = context if isinstance(context, dict) else {}
    return {
        "timestamp": now().isoformat(timespec="seconds"),
        "protocol_family": ec.PROTOCOL_FAMILY,
        "mode": mode,
        "model": llm_client.MODEL if mode == MODE_LIVE else None,
        "prompt_version": prompt_version,
        "prompt_fingerprint": ep.prompt_fingerprint(prompt_version),
        "prompt_hash": ep.prompt_hash(prompt_version),
        "schema_hash": ep.schema_hash(),
        "fixed_texts_hash": ep.fixed_text_hashes()["conjunto"],
        "policy_fingerprint": policy.policy_fingerprint(),
        "environment": (ctx.get("release") or {}).get("ambiente"),
        "estimate_available": bool((ctx.get("estimate") or {}).get("disponivel")),
        "decision_available": bool((ctx.get("decision") or {}).get("disponivel")),
        "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "latency_s": 0.0, "attempts": 0,
        "failed_checks": [],
        "regenerations": 0,
        "calls": [],
    }


class ExperimentalExplanation(Explanation):
    """
    Resultado da camada experimental. Em todo bloqueio ou indisponibilidade não há dados para
    exibir (abstenção). O texto de abstenção é o fallback experimental só se o conjunto dos
    cinco textos fixos tiver o hash aprovado; senão é o fallback da v0.6, aprovado na 7B e
    independente desta camada. Nunca se mostra versão anterior de resposta ou de texto.
    """

    @property
    def fallback_text(self) -> Optional[str]:
        if self.shown:
            return None
        if self.reason == REASON_POLICY:
            return ep.fixed_texts()[self.log["policy_text_id"]]
        return safe_fallback_text()


def safe_fallback_text() -> str:
    if ep.fixed_text_hashes()["conjunto"] == APPROVED_HASHES["textos_fixos"]:
        return ep.FALLBACK_TEXT
    return llm_service.FALLBACK_TEXT


def policy_refusal(request_type: Optional[str], *, log_sink: Optional[Callable] = None,
                   now: Callable = lambda: datetime.now(timezone.utc)) -> Optional[Explanation]:
    """
    Verificação de política do pedido, para usar ANTES de montar o contexto. Devolve a recusa
    fixa (sem contexto, sem chamada e sem resposta salva) ou None se o pedido não é recusado
    por política. Se o texto fixo divergir do hash aprovado, bloqueia em vez de exibi-lo.
    """
    text_id = POLICY_REFUSALS.get(request_type)
    if text_id is None:
        return None
    log = _log(MODE_OFF, {}, now)
    log.update(mode=None, policy_text_id=text_id, policy_text_hash=ep.fixed_text_hashes()[text_id])
    if ep.fixed_text_hashes()["conjunto"] != APPROVED_HASHES["textos_fixos"]:
        return _result(STATUS_BLOCKED, None, "protocolo_nao_aprovado", log, log_sink)
    return _result(STATUS_POLICY, None, REASON_POLICY, log, log_sink)


def _result(status: str, data, reason: str, log: dict, sink) -> Explanation:
    log["status"], log["reason"] = status, reason
    if sink is not None:
        sink(log)
    return ExperimentalExplanation(status, data, reason, log)


def explain_experimental(
    context: dict,
    *,
    mode: str = MODE_OFF,
    api_key: Optional[str] = None,
    transport: Callable = llm_client.http_transport,
    known_tickers: Iterable[str] = (),
    demo_store: Optional[dict] = None,
    limiter: Optional[UsageLimiter] = None,
    log_sink: Optional[Callable] = None,
    evaluation_run: bool = False,
    approved_fingerprint: Optional[str] = APPROVED_FINGERPRINT,
    approved_hashes: Optional[dict] = None,
    sleep: Callable = time.sleep,
    clock: Callable = time.monotonic,
    now: Callable = lambda: datetime.now(timezone.utc),
    provider: Optional[llm_provider.Provider] = None,
    ledger: Optional[llm_provider.BudgetLedger] = None,
    case_id: str = "",
    prompt_version: str = ep.APPROVED_VERSION,
) -> Explanation:
    """
    Explicação validada para um contexto v1.0-experimental, ou o fallback.

    `provider` (etapa 6 da DL2, DL2-I) troca o provedor da chamada: a troca é configuração, não
    protocolo, e o prompt, o esquema e a validação são os mesmos. Com provedor, o contador de custo
    `ledger` é obrigatório, e `transport` recebe (provedor, corpo, chave, timeout). Sem provedor, a
    chamada é a da 7B (core/llm_client.py), sem nenhuma mudança.

    `prompt_version` (DL3, 01/12/2026): o padrão é a versão aprovada (v1.1, ratificada em 01/12/2026).
    Outra versão (o v1.0 da fase 1) só é aceita com `evaluation_run=True`, cujo resultado nunca é exibido.
    """
    if mode not in MODES:
        raise ValueError(f"Modo inválido: {mode}.")
    log = _log(mode, context, now, prompt_version)
    if mode == MODE_OFF:
        return _result(STATUS_OFF, None, "desativado", log, log_sink)
    request = context.get("user_request") if isinstance(context, dict) else None
    refused = policy_refusal((request or {}).get("type"), log_sink=log_sink, now=now)
    if refused is not None:
        return refused
    if approved_hashes is None and approved_fingerprint == APPROVED_FINGERPRINT:
        approved_hashes = APPROVED_HASHES
    problem = _problem(context, mode, evaluation_run, approved_fingerprint, approved_hashes, prompt_version)
    if problem:
        return _result(STATUS_BLOCKED, None, problem, log, log_sink)
    log["context_key"] = context_key(context)

    if mode == MODE_DEMO:
        raw = (demo_store or {}).get(log["context_key"])
        if raw is None:
            return _result(STATUS_UNAVAILABLE, None, "demo_sem_resposta_salva", log, log_sink)
        return _finish(raw, context, known_tickers, log, log_sink, STATUS_EVALUATION if evaluation_run else STATUS_DEMO)

    if not api_key:
        return _result(STATUS_UNAVAILABLE, None, "sem_chave", log, log_sink)
    limiter = limiter if limiter is not None else UsageLimiter()
    limited = limiter.check()
    if limited:
        return _result(STATUS_UNAVAILABLE, None, limited, log, log_sink)
    status = STATUS_EVALUATION if evaluation_run else STATUS_OK
    if provider is not None:
        if ledger is None:
            raise ValueError("Chamada por provedor exige o contador de custo (ledger).")
        if transport is llm_client.http_transport:
            transport = llm_provider.http_transport
        log["model"] = provider.model
        log["provider"] = provider.name
    while True:
        try:
            if provider is None:
                call = llm_client.call_model(context, api_key, transport, sleep, clock, payload=build_payload(context, prompt_version))
            else:
                messages = ep.build_messages(context, prompt_version)
                call = llm_provider.call_provider(
                    provider, messages, ep.response_format(), api_key, ledger, case_id or log["context_key"],
                    estimate_input_tokens(messages), transport=transport, sleep=sleep, clock=clock)
        except llm_provider.BudgetExceeded as exc:
            return _result(STATUS_UNAVAILABLE, None, f"teto_da_rodada:{exc}", log, log_sink)
        except llm_client.CallFailed as exc:
            limiter.record(0.0)
            log["attempts"] += exc.attempts
            log["latency_s"] = round(log["latency_s"] + exc.latency_s, 3)
            log["calls"].append({"tipo": _call_type(log), "status": "falha_do_provedor", "attempts": exc.attempts,
                                 "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0,
                                 "latency_s": exc.latency_s})
            return _result(STATUS_UNAVAILABLE, None, f"api_indisponivel:{exc}", log, log_sink)
        if provider is None:
            cost = llm_eval.estimate_cost(llm_client.MODEL, call["input_tokens"], call["output_tokens"])
        else:
            cost = llm_provider.estimate_cost(provider, call["input_tokens"], call["output_tokens"])
        limiter.record(cost)
        record = {"tipo": _call_type(log), "status": "resposta", "attempts": call["attempts"],
                  "input_tokens": call["input_tokens"], "output_tokens": call["output_tokens"],
                  "cost_usd": round(cost, 6), "latency_s": call["latency_s"], "failed_checks": []}
        if provider is not None:
            record["model_version"] = call.get("model_version", "")
        log["calls"].append(record)
        log.update(input_tokens=log["input_tokens"] + call["input_tokens"],
                   output_tokens=log["output_tokens"] + call["output_tokens"],
                   cost_usd=round(log["cost_usd"] + cost, 6),
                   latency_s=round(log["latency_s"] + call["latency_s"], 3),
                   attempts=log["attempts"] + call["attempts"])
        if call["finish_reason"] not in COMPLETE_FINISH:
            return _result(STATUS_BLOCKED, None, "resposta_incompleta", log, log_sink)
        failed = ev.validate_experimental(call["raw"], context, known_tickers).failed
        record["failed_checks"] = failed
        regenerable = failed and all(name in REGENERABLE_CHECKS for name in failed)
        if not regenerable or log["regenerations"] >= MAX_REGENERATIONS or limiter.check():
            return _finish(call["raw"], context, known_tickers, log, log_sink, status)
        log["regenerations"] += 1


def estimate_input_tokens(messages: list) -> int:
    """Estimativa folgada de tokens de entrada (um token a cada 3 caracteres), para o teto do contador."""
    return len(json.dumps(messages, ensure_ascii=False)) // 3 + 1


def _call_type(log: dict) -> str:
    """Primeira chamada ou regeneração (correção 1), para o custo por caso ser rastreável."""
    return "primeira" if not log["calls"] else "regeneracao"


def _finish(raw, context: dict, known_tickers, log: dict, sink, ok_status: str) -> Explanation:
    """Validação obrigatória; numa rodada de avaliação, a resposta aprovada nunca vai para exibição."""
    log["response_sha256"] = hashlib.sha256(str(raw).encode("utf-8")).hexdigest()[:16]
    result = ev.validate_experimental(raw, context, known_tickers)
    log["validation"] = {c.name: c.ok for c in result.checks}
    if not result.ok:
        log["failed_checks"] = result.failed
        return _result(STATUS_BLOCKED, None, "validacao_reprovada", log, sink)
    data = json.loads(raw) if not isinstance(raw, dict) else raw
    if ok_status == STATUS_EVALUATION:
        return _result(STATUS_EVALUATION, None, "rodada_de_avaliacao", log, sink)
    return _result(ok_status, data, "", log, sink)
