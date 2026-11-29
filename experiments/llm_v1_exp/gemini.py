"""
Exploração do Gemini nos casos de média (DL2-I: decisão pós-fase 1 e ordem das tarefas, 29/11/2026).

Separada da fase 1 e fora da rubrica humana. Mesmo conjunto congelado (fase1-v2), mesmo prompt,
esquema, textos fixos e validador (hashes aprovados); só o provedor muda (`core/llm_provider.GEMINI`).

Etapas, cada uma com uma execução por caso (desvio consciente da regra de duas execuções):
- `aquecimento`: S01 e G01 (2 chamadas, mais uma regeneração no máximo por caso). Confere o que a API
  aceita (saída estruturada, temperatura, nível de raciocínio) antes de gastar nos casos de média;
- `media`: M01 a M08.

Critério de leitura (DL2-I): o Gemini "passa" só se for aprovado nas 17 verificações nos 8 casos de
média, em especial na `ressalva_media_historica`; um resultado parcial fica registrado como parcial.

Custo no contador próprio (`logs/llm_custos_gemini.jsonl`, teto de US$ 2 e 40 tentativas), separado do
contador da fase com o xAI. A chave vem de GEMINI_API_KEY; se o processo ainda não a enxergar (variável
criada depois de aberto), é lida das variáveis de usuário do Windows. Nunca é impressa nem gravada.

Uso, a partir da raiz:
    python -m experiments.llm_v1_exp.gemini --etapa aquecimento --plano   # só lista, sem chamar
    python -m experiments.llm_v1_exp.gemini --etapa aquecimento
    python -m experiments.llm_v1_exp.gemini --etapa media
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from core import llm_provider as lp
from core.llm_client import ApiError
from experiments.llm_v1_exp import rodada

ETAPAS = {"aquecimento": ("S01", "G01"), "media": tuple(f"M{n:02d}" for n in range(1, 9))}
VERIFICACAO_CHAVE = "ressalva_media_historica"


def chave_do_usuario(provider: lp.Provider = lp.GEMINI, ler_registro: Optional[Callable] = None) -> Optional[str]:
    """Chave do ambiente do processo ou, no Windows, das variáveis de usuário. Nunca é impressa."""
    chave = lp.api_key(provider)
    if chave:
        return chave
    ler_registro = ler_registro or _registro_do_usuario
    valor = (ler_registro(provider.key_env) or "").strip()
    return valor or None


def _registro_do_usuario(nome: str) -> Optional[str]:  # pragma: no cover - depende do Windows
    if os.name != "nt":
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as chave:
            return winreg.QueryValueEx(chave, nome)[0]
    except OSError:
        return None


def transporte_com_erros(erros: list, transport: Callable = lp.http_transport) -> Callable:
    """Guarda a mensagem de erro da API (sem a chave) para o registro, e repassa o erro."""
    def chamar(provider, payload, key, timeout):
        try:
            return transport(provider, payload, key, timeout)
        except ApiError as erro:
            erros.append({"status": erro.status, "mensagem": str(erro.message).replace(key, "***")[:500]})
            raise
    return chamar


def itens_da_etapa(dados: dict, etapa: str) -> list:
    casos = ETAPAS[etapa]
    return [item for item in rodada.plano(dados) if item[0] in casos]


def leitura(linhas: list, etapa: str) -> dict:
    """Resumo da etapa e, nos casos de média, a leitura pelo critério da DL2-I."""
    aprovados = [l["caso"] for l in linhas if l["status"] == "avaliacao"]
    chave = sum(VERIFICACAO_CHAVE in l["verificacoes_reprovadas"] for l in linhas)
    resumo = {"etapa": etapa, "casos": len(linhas), "aprovados": len(aprovados),
              "situacoes": dict(Counter(f"{l['status']}:{l['motivo'].split(':')[0]}" for l in linhas)),
              "reprovadas_na_ressalva_de_amostra": chave,
              "versoes_devolvidas": sorted({v for l in linhas for v in l["versoes_devolvidas"]})}
    if etapa == "media":
        n = len(ETAPAS["media"])
        resumo["leitura"] = ("passa" if len(aprovados) == n and len(linhas) == n else
                             "falha" if not aprovados else f"parcial ({len(aprovados)} de {n})")
    return resumo


def main(argv: Optional[list] = None, transport: Callable = lp.http_transport,
         ler_registro: Optional[Callable] = None) -> int:
    args = argparse.ArgumentParser(description="Exploração do Gemini nos casos de média (DL2-I).")
    args.add_argument("--etapa", choices=sorted(ETAPAS), required=True)
    args.add_argument("--plano", action="store_true", help="só mostra o plano, sem chamar")
    args.add_argument("--ledger", default=str(lp.GEMINI_LEDGER_FILE))
    args.add_argument("--saida", default=str(rodada.PASTA))
    opts = args.parse_args(argv)
    try:
        dados = rodada.carregar_conjunto()
        rodada.conferir_protocolo()
    except (rodada.RodadaRecusada, ValueError) as erro:
        print(f"Exploração recusada: {erro}")
        return 2
    itens = itens_da_etapa(dados, opts.etapa)
    print(f"Plano: {opts.etapa}, {len(itens)} casos x 1 execução ({lp.GEMINI.model}): "
          + ", ".join(i for i, _ in itens))
    if opts.plano:
        return 0
    chave = chave_do_usuario(lp.GEMINI, ler_registro)
    if not chave:
        print(f"Exploração recusada: {lp.GEMINI.key_env} ausente.")
        return 2
    ledger = lp.BudgetLedger(opts.ledger, cap_usd=lp.GEMINI_CAP_USD, max_calls=lp.GEMINI_MAX_CALLS)
    erros: list = []
    saida = Path(opts.saida) / f"gemini_{opts.etapa}_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.jsonl"
    linhas = rodada.executar(itens, 1, chave, ledger, saida, transport=transporte_com_erros(erros, transport),
                             provider=lp.GEMINI)
    del chave
    resumo = {**leitura(linhas, opts.etapa), "erros_da_api": erros,
              "gasto_no_contador_usd": round(ledger.spent(), 6), "tentativas_no_contador": len(ledger.entries())}
    for l in linhas:
        print(f"{l['caso']} {l['status']} ({l['motivo']}) reprovadas={l['verificacoes_reprovadas']} "
              f"regeneracoes={l['regeneracoes']} tokens={l['tokens_entrada']}/{l['tokens_saida']}")
    print(json.dumps(resumo, ensure_ascii=False))
    saida.with_suffix(".resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Respostas: {saida}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
