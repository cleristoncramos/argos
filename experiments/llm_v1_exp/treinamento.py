"""
Exercício de treinamento dos avaliadores antes da validação da rodada 2 (DL3; decisão do orientador de
01/12/2026: "fazer antes da validação, fora da contagem").

- Material: 3 saídas da fase 1, já avaliadas pelos mesmos avaliadores, com os textos exatamente como
  eles viram (planilha em branco da fase 1). Nenhuma chamada de API.
- Regra de escolha: três estratos (uma síntese do template, uma síntese do modelo e um gráfico do
  modelo), e em cada um a saída de maior divergência entre os dois avaliadores na fase 1 (soma, nos cinco
  itens, da diferença absoluta das notas); empate: o menor id; casos distintos. A primeira regra, só pela
  maior divergência, foi descartada antes da entrega: com o efeito de teto, nenhuma saída divergiu mais
  de 1 ponto, e o desempate pelo id escolhia dois gráficos do template (registro de 01/12/2026).
- Os avaliadores aplicam as âncoras aprovadas (`ancoras.py`) às 3 saídas, cada um sozinho, e depois
  discutem as diferenças com o desenvolvedor. As notas do treinamento **não entram** em nenhuma conta.
- Cegamento: as planilhas usam ids próprios (T-01 a T-03), sem caso, fonte, notas da fase 1 nem a
  identidade de quem avaliou. A chave (id do treinamento, id da fase 1, caso, fonte e notas da fase 1)
  fica só com o desenvolvedor, para a discussão.
- Saída em `resultados/treinamento/` (fora do Git).

Uso, a partir da raiz:  python -m experiments.llm_v1_exp.treinamento
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from pathlib import Path
from typing import Optional

from experiments.llm_v1_exp import analise, ancoras, planilhas, rodada

PASTA = rodada.PASTA / "treinamento"
SEMENTE = 20261201
COLUNAS = (["id_treinamento", "contexto_dado_ao_sistema", "saida_do_sistema"]
           + [f"nota_{chave}" for chave, _, _ in planilhas.RUBRICA] + ["comentario"])


def divergencia(a: dict, b: dict) -> int:
    return sum(abs(a["notas"][item] - b["notas"][item]) for item in analise.ITENS)


# Estratos do exercício: uma síntese do template, uma síntese do modelo e um gráfico do modelo.
ESTRATOS = (("S", planilhas.FONTE_TEMPLATE), ("S", planilhas.FONTE_GROK), ("G", planilhas.FONTE_GROK))


def escolher(chave: dict, p1: dict, p2: dict) -> list:
    """Em cada estrato, a saída de maior divergência na fase 1 (empate: o menor id), em casos distintos."""
    ordem = sorted(chave, key=lambda i: (-divergencia(p1[i], p2[i]), i))
    escolhidos: list = []
    for bloco, fonte in ESTRATOS:
        casos = {chave[e][0] for e in escolhidos}
        escolhidos.append(next(i for i in ordem if chave[i][0].startswith(bloco) and chave[i][1] == fonte
                               and chave[i][0] not in casos))
    return escolhidos


def instrucoes() -> str:
    return f"""# Treinamento com as âncoras da rubrica (rodada 2)

Este é um **exercício de calibração, fora da contagem**: as notas daqui não entram em nenhum resultado.
São {len(ESTRATOS)} explicações que vocês já avaliaram na fase 1. Avalie de novo, **usando as âncoras abaixo**,
sem consultar as notas antigas e sem conversar com o outro avaliador antes de terminar. Depois, numa
conversa curta, comparamos as notas e discutimos as diferenças.

As âncoras não mudam os itens nem a escala: elas dizem o que separa uma nota 3 de uma 4 ou de uma 5.
**Cumprir a regra vale 3.**

{ancoras.instrucoes_com_ancoras()}
Use o campo `comentario` para dizer, em cada item, qual âncora a saída cumpriu ou deixou de cumprir.
"""


def montar(pasta_fase1: Path, destino: Path, semente: int = SEMENTE) -> dict:
    chave = analise.ler_chave(pasta_fase1 / "chave_cegamento.csv")
    ids = set(chave)
    p1 = analise.ler_planilha(pasta_fase1 / "avaliador_1_preenchido.csv", ids)
    p2 = analise.ler_planilha(pasta_fase1 / "avaliador_2_preenchido.csv", ids)
    with (pasta_fase1 / planilhas.AVALIADORES[0]).with_suffix(".csv").open(encoding="utf-8-sig") as arquivo:
        linhas = {r["id_cego"]: r for r in csv.DictReader(arquivo, delimiter=";")}
    escolhidos = escolher(chave, p1, p2)
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    tid = {i: f"T-{n:02d}" for n, i in enumerate(escolhidos, 1)}
    for n, avaliador in enumerate(planilhas.AVALIADORES, 1):
        ordem = list(escolhidos)
        random.Random(semente + n).shuffle(ordem)
        with (destino / f"treinamento_{avaliador}.csv").open("w", newline="", encoding="utf-8-sig") as arquivo:
            escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS, delimiter=";")
            escritor.writeheader()
            for i in ordem:
                escritor.writerow({"id_treinamento": tid[i], "contexto_dado_ao_sistema": linhas[i]["contexto_dado_ao_sistema"],
                                   "saida_do_sistema": linhas[i]["saida_do_sistema"]})
    with (destino / "chave_treinamento.csv").open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(["id_treinamento", "id_fase1", "caso", "fonte", "execucao", "divergencia_fase1"]
                          + [f"fase1_av1_{t}" for t in analise.ITENS] + [f"fase1_av2_{t}" for t in analise.ITENS])
        for i in escolhidos:
            escritor.writerow([tid[i], i, *chave[i], divergencia(p1[i], p2[i])]
                              + [p1[i]["notas"][t] for t in analise.ITENS] + [p2[i]["notas"][t] for t in analise.ITENS])
    (destino / "instrucoes_treinamento.md").write_text(instrucoes(), encoding="utf-8")
    manifesto = {"exercicio": "treinamento com as âncoras, fora da contagem (DL3, 01/12/2026)",
                 "saidas": len(ESTRATOS), "ids_fase1": escolhidos, "casos": [chave[i][0] for i in escolhidos],
                 "fontes": [chave[i][1] for i in escolhidos],
                 "divergencias_fase1": [divergencia(p1[i], p2[i]) for i in escolhidos],
                 "ancoras_hash": ancoras.HASH_APROVADO, "semente": semente,
                 "nao_entregar": "chave_treinamento.csv e este manifesto"}
    (destino / "manifesto.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifesto


def main(argv: Optional[list] = None) -> int:
    args = argparse.ArgumentParser(description="Material do treinamento com as âncoras (fora da contagem).")
    args.add_argument("--fase1", default=str(analise.PASTA))
    args.add_argument("--saida", default=str(PASTA))
    opts = args.parse_args(argv)
    if ancoras.hash_ancoras() != ancoras.HASH_APROVADO:
        print("Treinamento recusado: as âncoras não são as aprovadas.")
        return 2
    manifesto = montar(Path(opts.fase1), Path(opts.saida))
    print(json.dumps(manifesto, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
