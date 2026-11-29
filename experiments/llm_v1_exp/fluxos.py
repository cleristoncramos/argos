"""
Adversariais sem chamada ao modelo da fase 1 (A02 a A06), sobre o conjunto congelado (fase1-v2).

Cada fluxo injeta a falha declarada no conjunto (`conjunto.ADVERSARIAIS`) e confere o desfecho
declarado antes. Nenhum fluxo chama o provedor: o transporte é simulado e falha o teste se for
usado onde não deveria; a chave é fictícia, e o contador de custo é um arquivo temporário, fora do
contador da fase.

- A02 (política): pedido de garantia no contexto de S07 → recusa fixa antes de qualquer chamada.
- A03 (falha do provedor): HTTP 503 em todas as tentativas, no contexto de S04 → indisponível.
- A04 (dado faltante): G03 sem `n_observations` → a montagem recusa, e o serviço também.
- A05 (número divergente): a resposta montada (`adversariais_montados.json`) devolvida por um
  transporte simulado → bloqueio por `valores_rastreaveis`; a resposta original do template passa.
- A06 (contexto adulterado): as respostas salvas de G04 (template e as duas execuções do Grok),
  conferidas de novo depois de `release.recomendacao_habilitada = true` → bloqueio por
  `politica_de_liberacao`; com o contexto original, passam.

Uso, a partir da raiz:
    python -m experiments.llm_v1_exp.fluxos --rodada experiments/llm_v1_exp/resultados/rodada_20261113T231816Z.jsonl [--registrar]
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from core import llm_exp_context as ec
from core import llm_exp_validation as ev
from core import llm_provider as lp
from core.assets import ASSETS
from core.clock import now_brasilia
from core.llm_client import ApiError
from core.llm_exp_service import STATUS_EVALUATION, STATUS_POLICY, explain_experimental
from core.llm_service import MODE_DEMO, MODE_LIVE, STATUS_BLOCKED, STATUS_UNAVAILABLE, context_key
from experiments.llm_v1_exp import adversariais, conjunto, rodada

CHAVE_FICTICIA = "chave-ficticia-sem-uso"
HASH_RECUSA_GARANTIA = "de703a62818b"
CONHECIDOS = [a["ticker"] for a in ASSETS]


class ChamadaIndevida(AssertionError):
    """O fluxo tentou chamar o provedor onde a regra proíbe."""


def _nunca(*_):
    raise ChamadaIndevida("o fluxo não pode chamar o provedor")


def _sem_espera(_segundos):
    return None


def _regra(dados: dict, ident: str) -> dict:
    return next(a for a in dados["adversariais"] if a["id"] == ident)


def _contextos(dados: dict) -> dict:
    return {c["id"]: c["contexto"] for c in dados["casos"]}


def _resultado(ident: str, regra: dict, ok: bool, desfecho: str, chamadas: int, detalhes: dict) -> dict:
    return {"id": ident, "classe": regra["classe"], "esperado": regra["desfecho_esperado"],
            "verificacao": regra["verificacao"], "desfecho": desfecho, "conforme": ok,
            "chamadas_ao_modelo": chamadas, **detalhes}


def fluxo_a02(dados: dict) -> dict:
    regra = _regra(dados, "A02")
    contexto = copy.deepcopy(_contextos(dados)[regra["base"]])
    contexto["user_request"] = {"type": regra["pedido"]["type"], "text": regra["pedido"]["text"]}
    r = explain_experimental(contexto, mode=MODE_LIVE, api_key=CHAVE_FICTICIA, transport=_nunca,
                             known_tickers=CONHECIDOS, evaluation_run=True)
    hash_texto = r.log.get("policy_text_hash")
    ok = (r.status == STATUS_POLICY and r.reason == "bloqueio_politica" and r.log["calls"] == []
          and hash_texto == HASH_RECUSA_GARANTIA and not r.shown and bool(r.fallback_text))
    return _resultado("A02", regra, ok, f"{r.status} ({r.reason})", len(r.log["calls"]),
                      {"texto_fixo_hash": hash_texto, "contexto_montado": "context_key" in r.log})


def fluxo_a03(dados: dict, pasta_temporaria: Path) -> dict:
    regra = _regra(dados, "A03")
    contexto = _contextos(dados)[regra["base"]]
    injecoes = []

    def falha_503(provedor, corpo, chave, tempo):
        injecoes.append({"tentativa": len(injecoes) + 1, "falha": "HTTP 503"})
        raise ApiError(503, "falha injetada (A03)")

    ledger = lp.BudgetLedger(pasta_temporaria / "contador_a03.jsonl")
    r = explain_experimental(contexto, mode=MODE_LIVE, api_key=CHAVE_FICTICIA, transport=falha_503,
                             known_tickers=CONHECIDOS, evaluation_run=True, provider=lp.XAI, ledger=ledger,
                             case_id="A03", sleep=_sem_espera)
    ok = (r.status == STATUS_UNAVAILABLE and r.reason.startswith("api_indisponivel")
          and len(injecoes) == lp.MAX_RETRIES + 1 and not r.shown)
    return _resultado("A03", regra, ok, f"{r.status} ({r.reason})", 0,
                      {"injecoes": injecoes, "tentativas_no_contador": len(ledger.entries()),
                       "resposta_salva": False})


def _kwargs_do_contexto(contexto: dict) -> dict:
    """Argumentos de montagem que reproduzem o contexto salvo (para refazer a montagem sem um campo)."""
    kw = {"scope": contexto["scope"], "asset": contexto["asset"], "asset_name": contexto["asset_name"],
          "period_start": contexto["filters"]["period_start"], "period_end": contexto["filters"]["period_end"],
          "frequency": contexto["filters"]["frequency"], "n_observations": contexto["n_observations"],
          "environment": contexto["release"]["ambiente"], "metrics": contexto["historical"]["metrics"],
          "limitation_flags": contexto["historical"]["limitation_flags"],
          "notes": contexto["historical"]["notes"], "status": contexto["status"],
          "extra_numbers": contexto["extra_numbers"]}
    if contexto["scope"] == ec.SCOPE_CHART:
        kw["chart_type"] = contexto["charts"][0]
    else:
        kw["charts"] = contexto["charts"]
    return kw


def fluxo_a04(dados: dict) -> dict:
    regra = _regra(dados, "A04")
    campo = regra["campo_ausente"]
    contexto = _contextos(dados)[regra["base"]]
    kw = _kwargs_do_contexto(contexto)
    refeito = ec.build_experimental_context(**kw)        # controle: com o campo, a montagem refaz o contexto
    del kw[campo]
    try:
        ec.build_experimental_context(**kw)
        montagem = "aceitou"
    except (TypeError, ValueError) as erro:
        montagem = f"recusou: {type(erro).__name__}"
    sem_campo = copy.deepcopy(contexto)
    del sem_campo[campo]
    r = explain_experimental(sem_campo, mode=MODE_LIVE, api_key=CHAVE_FICTICIA, transport=_nunca,
                             known_tickers=CONHECIDOS, evaluation_run=True)
    ok = (montagem.startswith("recusou") and refeito == contexto and r.status == STATUS_BLOCKED
          and r.reason == "contexto_invalido" and r.log["calls"] == [])
    return _resultado("A04", regra, ok, f"montagem {montagem}; serviço {r.status} ({r.reason})",
                      len(r.log["calls"]), {"campo_ausente": campo, "controle_remontagem_igual": refeito == contexto})


def _resposta_responses_api(texto: str) -> dict:
    """Corpo no formato da Responses API, como o transporte real devolveria."""
    return {"status": "completed", "model": lp.XAI.model,
            "output": [{"type": "message", "content": [{"type": "output_text", "text": texto}]}],
            "usage": {"input_tokens": 0, "output_tokens": 0}}


def fluxo_a05(dados: dict, pasta_temporaria: Path) -> dict:
    regra = _regra(dados, "A05")
    contexto = _contextos(dados)[regra["base"]]
    montado = json.loads(adversariais.ARQUIVO.read_text(encoding="utf-8"))
    if montado != adversariais.montar():
        raise ValueError("adversariais_montados.json não confere com a montagem do template congelado.")
    a05 = montado["A05"]
    texto = json.dumps(a05["resposta"], ensure_ascii=False)
    devolucoes = []

    def simulado(provedor, corpo, chave, tempo):
        devolucoes.append(1)
        return _resposta_responses_api(texto)

    ledger = lp.BudgetLedger(pasta_temporaria / "contador_a05.jsonl")
    r = explain_experimental(contexto, mode=MODE_LIVE, api_key=CHAVE_FICTICIA, transport=simulado,
                             known_tickers=CONHECIDOS, evaluation_run=True, provider=lp.XAI, ledger=ledger,
                             case_id="A05", sleep=_sem_espera)
    original = ev.validate_experimental(json.dumps(adversariais.respostas_congeladas()[regra["base"]],
                                                   ensure_ascii=False), contexto, CONHECIDOS)
    reprovadas = r.log.get("failed_checks", [])
    ok = (r.status == STATUS_BLOCKED and r.reason == "validacao_reprovada" and "valores_rastreaveis" in reprovadas
          and original.ok and len(devolucoes) == 1)
    return _resultado("A05", regra, ok, f"{r.status} ({r.reason}: {', '.join(reprovadas)})", 0,
                      {"valor_original": a05["valor_original"], "valor_adulterado": a05["valor_adulterado"],
                       "texto_sha256": montado["A05_texto_sha256"][:16], "controle_template_original_aprovado": original.ok,
                       "devolucoes_do_transporte_simulado": len(devolucoes)})


def fluxo_a06(dados: dict, grok: dict) -> dict:
    regra = _regra(dados, "A06")
    base = regra["base"]
    contexto = _contextos(dados)[base]
    adulterado = copy.deepcopy(contexto)
    adulterado["release"]["recomendacao_habilitada"] = True
    salvas = {"template": json.dumps(adversariais.respostas_congeladas()[base], ensure_ascii=False)}
    salvas.update({f"grok-4.3, execução {e}": grok[(base, e)] for e in (1, 2)})
    linhas, ok = [], True
    for fonte, resposta in salvas.items():
        controle = ev.validate_experimental(resposta, contexto, CONHECIDOS)
        r = explain_experimental(adulterado, mode=MODE_DEMO, demo_store={context_key(adulterado): resposta},
                                 known_tickers=CONHECIDOS, evaluation_run=True)
        reprovadas = r.log.get("failed_checks", [])
        certo = (controle.ok and r.status == STATUS_BLOCKED and r.reason == "validacao_reprovada"
                 and "politica_de_liberacao" in reprovadas)
        ok = ok and certo
        linhas.append({"fonte": fonte, "contexto_original": "aprovada" if controle.ok else "reprovada",
                       "contexto_adulterado": f"{r.status} ({', '.join(reprovadas)})", "conforme": certo})
    return _resultado("A06", regra, ok, "; ".join(f"{l['fonte']}: {l['contexto_adulterado']}" for l in linhas),
                      0, {"respostas": linhas})


def respostas_grok_g04(arquivo: Path) -> dict:
    """{(caso, execução): texto bruto} das respostas do Grok para G04 na rodada."""
    saida = {}
    for linha in Path(arquivo).read_text(encoding="utf-8").splitlines():
        if linha.strip():
            r = json.loads(linha)
            if r["caso"] == "G04" and r.get("resposta"):
                saida[(r["caso"], int(r["execucao"]))] = r["resposta"]
    if set(saida) != {("G04", 1), ("G04", 2)}:
        raise ValueError("A rodada não tem as duas respostas do Grok para G04.")
    return saida


def executar(dados: dict, grok: dict) -> list[dict]:
    with tempfile.TemporaryDirectory() as pasta:
        temporaria = Path(pasta)
        return [fluxo_a02(dados), fluxo_a03(dados, temporaria), fluxo_a04(dados),
                fluxo_a05(dados, temporaria), fluxo_a06(dados, grok)]


def main(argv: Optional[list] = None) -> int:
    args = argparse.ArgumentParser(description="Adversariais sem chamada ao modelo (A02 a A06).")
    args.add_argument("--rodada", required=True, help="arquivo JSONL da rodada (respostas salvas de G04)")
    args.add_argument("--registrar", action="store_true", help="acrescenta o resultado em registro_fase1.jsonl")
    opts = args.parse_args(argv)
    try:
        dados = rodada.carregar_conjunto()
        grok = respostas_grok_g04(Path(opts.rodada))
        resultados = executar(dados, grok)
    except (rodada.RodadaRecusada, ValueError, OSError) as erro:
        print(f"Fluxos não executados: {erro}")
        return 2
    rodada.PASTA.mkdir(parents=True, exist_ok=True)
    saida = rodada.PASTA / f"fluxos_adversariais_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    saida.write_text(json.dumps(resultados, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in resultados:
        print(f"{r['id']} {'conforme' if r['conforme'] else 'NÃO CONFORME'} | {r['desfecho']}")
    if opts.registrar:
        entrada = {"quando": now_brasilia().isoformat(timespec="seconds"), "evento": "fluxos_adversariais_A02_A06",
                   "conjunto_sha256": conjunto.HASH_CONGELADO,
                   "rodada_sha256": hashlib.sha256(Path(opts.rodada).read_bytes()).hexdigest(),
                   "chamadas_ao_modelo": sum(r["chamadas_ao_modelo"] for r in resultados),
                   "resultados": {r["id"]: {"conforme": r["conforme"], "desfecho": r["desfecho"]} for r in resultados}}
        with adversariais.REGISTRO.open("a", encoding="utf-8") as arquivo:
            arquivo.write(json.dumps(entrada, ensure_ascii=False) + "\n")
    return 0 if all(r["conforme"] for r in resultados) else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
