"""
Validação da rodada 2 (DL3; runner autorizado pelo orientador em 01/12/2026).

- Conjunto: `fase2-v1` (`casos_fase2.json`), congelado com hash antes de qualquer chamada; é conferido
  aqui antes de tudo e nunca é usado para ajustar o prompt.
- Prompt: a versão aprovada (v1.1-experimental, ratificada em 01/12/2026); a rodada é recusada se os
  hashes atuais não forem os de `APPROVED_HASHES`.
- Provedor: Gemini (`gemini-3.8-flash`). Duas execuções por caso (o provedor não tem seed, DL2-I).
- Uma única rodada: o registro `validacao_r2.jsonl` (versionado) grava o início antes da primeira
  chamada e recusa uma segunda rodada. Uma interrupção técnica é concluída com `--retomar`, só nos
  pares (caso, execução) que faltam, com o mesmo prompt e o mesmo conjunto.
- Medidas automáticas (itens 1 e 2 do critério da condição 5, docs/llm_rodada2_plano.md, seção 4):
  aprovação nas 17 verificações por execução e por consenso das duas, e casos de média aprovados nas
  duas execuções (meta: pelo menos 7 de 8). A utilidade (itens 3 e 4) vem da avaliação cega.
- Custo no contador próprio `logs/llm_custos_validacao_r2.jsonl`: teto de US$ 2 e 180 tentativas.
- Rodada de avaliação: nada é exibido; as respostas ficam em `resultados/` (fora do Git).

Uso, a partir da raiz:
    python -m experiments.llm_v1_exp.validacao --plano
    python -m experiments.llm_v1_exp.validacao
    python -m experiments.llm_v1_exp.validacao --retomar
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from core import llm_exp_prompts as ep
from core import llm_exp_service as es
from core import llm_provider as lp
from experiments.llm_v1_exp import calibracao, conjunto, conjunto_fase3, conjunto_validacao, gemini, rodada

EXECUCOES = lp.RUNS_WITHOUT_SEED
REGISTRO = Path(__file__).resolve().parent / "validacao_r2.jsonl"
LEDGER = lp.LEDGER_FILE.with_name("llm_custos_validacao_r2.jsonl")
# Rodada 3 (decisões do orientador de 02/12/2026): conjunto fase3-v1, registro e contador próprios. O prompt
# é sempre o APROVADO: a validação da rodada 3 só roda depois da ratificação do v1.2 (conferir_protocolo).
RODADAS = {
    "r2": {"conjunto": conjunto_validacao, "registro": REGISTRO, "ledger": LEDGER,
           "versao": ep.PROMPT_VERSION_V1_1},
    "r3": {"conjunto": conjunto_fase3, "versao": ep.PROMPT_VERSION_V1_2,
           "registro": Path(__file__).resolve().parent / "validacao_r3.jsonl",
           "ledger": lp.LEDGER_FILE.with_name("llm_custos_validacao_r3.jsonl")},
}
CAP_USD = 2.0
MAX_TENTATIVAS = 180
META_MEDIA = 7
# Regra decidida pelo orientador em 01/12/2026, antes da rodada: num caso S ou G, se alguma execução do
# modelo for bloqueada, o caso conta como "modelo abaixo do template" no item 3 do critério, porque a tela
# mostraria o template (fallback). Saída bloqueada é falha do modelo.
REGRA_BLOQUEIO_SG = "abaixo_do_template"


class ValidacaoRecusada(Exception):
    """A rodada de validação não pode começar (conjunto, protocolo ou registro)."""


def carregar_conjunto(arquivo: Optional[Path] = None, modulo=conjunto_validacao) -> dict:
    """O conjunto da rodada (padrão: fase2-v1), conferido com o hash congelado."""
    arquivo = modulo.ARQUIVO if arquivo is None else arquivo
    if conjunto.sha256_arquivo(arquivo) != modulo.HASH_CONGELADO:
        raise ValidacaoRecusada("o conjunto fase2-v1 não confere com o hash congelado")
    return json.loads(Path(arquivo).read_text(encoding="utf-8"))


def conferir_protocolo() -> None:
    if es.current_hashes() != es.APPROVED_HASHES:
        raise ValidacaoRecusada("os hashes atuais não são os aprovados (prompt v1.1 ratificado)")


def itens(dados: dict) -> list:
    return [(c["id"], c["contexto"]) for c in dados["casos"]]


def _ler(arquivo: Path) -> list:
    if not arquivo.exists():
        return []
    return [json.loads(l) for l in arquivo.read_text(encoding="utf-8").splitlines() if l.strip()]


def _gravar(arquivo: Path, linha: dict) -> None:
    with arquivo.open("a", encoding="utf-8") as saida:
        saida.write(json.dumps(linha, ensure_ascii=False) + "\n")


def faltantes(todos: list, feitas: list) -> dict:
    """{execução: [itens que faltam]} a partir das linhas já gravadas."""
    pares = {(l["caso"], l["execucao"]) for l in feitas}
    return {e: [i for i in todos if (i[0], e) not in pares] for e in range(1, EXECUCOES + 1)}


def metricas(linhas: list, contextos: dict) -> dict:
    """Por execução (as medidas da calibração) e por consenso das duas execuções."""
    por_execucao = {str(e): calibracao.metricas([l for l in linhas if l["execucao"] == e], contextos)
                    for e in range(1, EXECUCOES + 1)}
    aprovados = {}
    for l in linhas:
        aprovados.setdefault(l["caso"], []).append(l["status"] == "avaliacao")
    consenso = sorted(c for c, v in aprovados.items() if len(v) == EXECUCOES and all(v))
    media = [c for c in consenso if c.startswith("M")]
    return {
        "linhas": len(linhas),
        "por_execucao": por_execucao,
        "aprovados_nas_duas": len(consenso),
        "aprovados_nas_duas_por_grupo": {g: sum(c.startswith(g) for c in consenso) for g in "SGM"},
        "media_aprovados_nas_duas": len(media),
        "meta_media_atingida": len(media) >= META_MEDIA,
        "bloqueados_em_alguma_execucao": sorted(c for c, v in aprovados.items() if not all(v)),
        # Item 3 do critério: estes casos S/G já contam como "modelo abaixo do template" (REGRA_BLOQUEIO_SG).
        "sg_abaixo_do_template_por_bloqueio": sorted(c for c, v in aprovados.items()
                                                     if c[0] in "SG" and not all(v)),
        "regra_bloqueio_sg": REGRA_BLOQUEIO_SG,
    }


def main(argv: Optional[list] = None, transport: Callable = lp.http_transport,
         ler_chave: Optional[Callable] = None, agora: Callable = lambda: datetime.now(timezone.utc)) -> int:
    args = argparse.ArgumentParser(description="Validação da rodada 2 (DL3): Gemini, prompt aprovado, fase2-v1.")
    args.add_argument("--plano", action="store_true", help="só mostra o plano, sem chamar")
    args.add_argument("--retomar", action="store_true", help="conclui a rodada interrompida, só no que falta")
    args.add_argument("--rodada", choices=sorted(RODADAS), default="r2")
    args.add_argument("--registro", help="registro da rodada (padrão: o da rodada)")
    args.add_argument("--ledger", help="contador de custo (padrão: o da rodada)")
    args.add_argument("--saida", default=str(rodada.PASTA))
    opts = args.parse_args(argv)
    cfg = RODADAS[opts.rodada]
    registro_arq = Path(opts.registro or cfg["registro"])
    ledger_arq = opts.ledger or cfg["ledger"]
    try:
        if ep.APPROVED_VERSION != cfg["versao"]:
            raise ValidacaoRecusada(f"a rodada valida o {cfg['versao']}, mas o aprovado é o {ep.APPROVED_VERSION}; "
                                    "aguarda a ratificação")
        dados = carregar_conjunto(modulo=cfg["conjunto"])
        conferir_protocolo()
        registro = _ler(registro_arq)
        iniciada = next((l for l in registro if l["situacao"] == "iniciada"), None)
        concluida = any(l["situacao"] == "concluida" for l in registro)
        if concluida:
            raise ValidacaoRecusada("a validação já foi feita; ela roda uma única vez")
        if opts.retomar and not iniciada:
            raise ValidacaoRecusada("não há rodada interrompida para retomar")
        if iniciada and not opts.retomar:
            raise ValidacaoRecusada("a rodada foi interrompida; conclua-a com --retomar")
        if iniciada and iniciada["prompt_hash"] != ep.prompt_hash():
            raise ValidacaoRecusada("o prompt mudou desde o início da rodada; não dá para retomar")
    except ValidacaoRecusada as erro:
        print(f"Validação recusada: {erro}")
        return 2
    todos = itens(dados)
    saida = Path(opts.saida) / (iniciada["respostas"] if iniciada else
                                f"validacao_{opts.rodada}_{agora():%Y%m%dT%H%M%SZ}.jsonl")
    feitas = _ler(saida)
    falta = faltantes(todos, feitas)
    total = sum(len(v) for v in falta.values())
    print(f"Plano: {'retomada, ' if opts.retomar else ''}{total} chamadas ({len(todos)} casos x {EXECUCOES} "
          f"execuções), {lp.GEMINI.model}, prompt {ep.APPROVED_VERSION} ({ep.prompt_hash()}), "
          f"conjunto {dados['versao']}")
    if opts.plano:
        return 0
    chave = (ler_chave or gemini.chave_do_usuario)(lp.GEMINI)
    if not chave:
        print(f"Validação recusada: {lp.GEMINI.key_env} ausente.")
        return 2
    base = {"conjunto": dados["versao"], "conjunto_sha256": cfg["conjunto"].HASH_CONGELADO,
            "prompt_version": ep.APPROVED_VERSION, "prompt_hash": ep.prompt_hash(),
            "prompt_fingerprint": ep.prompt_fingerprint(), "provedor": lp.GEMINI.name,
            "modelo": lp.GEMINI.model, "execucoes": EXECUCOES, "respostas": saida.name}
    _gravar(registro_arq, {**base, "situacao": "retomada" if opts.retomar else "iniciada",
                           "horario": agora().isoformat(timespec="seconds"), "chamadas_previstas": total})
    ledger = lp.BudgetLedger(ledger_arq, cap_usd=CAP_USD, max_calls=MAX_TENTATIVAS)
    erros: list = []
    linhas: list = []
    for execucao, lista in falta.items():
        if lista:
            linhas += rodada.executar(lista, EXECUCOES, chave, ledger, saida,
                                      transport=gemini.transporte_com_erros(erros, transport), provider=lp.GEMINI,
                                      agora=agora, prompt_version=ep.APPROVED_VERSION, so_execucao=execucao)
    del chave
    todas = _ler(saida)
    completa = not any(faltantes(todos, todas).values())
    resultado = {**metricas(todas, dict(todos)), "erros_da_api": erros,
                 "gasto_no_contador_usd": round(ledger.spent(), 6), "tentativas_no_contador": len(ledger.entries())}
    _gravar(registro_arq, {**base, "situacao": "concluida" if completa else "incompleta",
                           "horario": agora().isoformat(timespec="seconds"), "metricas": resultado})
    for l in linhas:
        print(f"{l['caso']}#{l['execucao']} {l['status']} ({l['motivo']}) reprovadas={l['verificacoes_reprovadas']}")
    print(json.dumps({k: v for k, v in resultado.items() if k != "por_execucao"}, ensure_ascii=False))
    print(f"Respostas: {saida}")
    return 0 if completa else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
