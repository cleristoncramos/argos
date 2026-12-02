"""
Planilhas cegas da validação da rodada 2 (DL3; decisões do orientador de 01/12/2026).

Escopo: os 20 casos S+G do `fase2-v1`. Por caso, a saída do template (`respostas_template_fase2.json`,
congelada) e as duas execuções do modelo (Gemini, prompt v1.1 aprovado) da rodada de validação. Os casos
de média ficam fora da rubrica (medidos pela cobertura, item 2 do critério).

Saídas do modelo bloqueadas pelo validador não são exibidas e, por isso, não entram nas planilhas: ficam
listadas no manifesto (`fora_da_rubrica`), para a regra do relatório.

Mesmo cegamento da fase 1 (`planilhas.py`): contexto e texto sem marca da fonte, datas normalizadas,
números com as casas declaradas, ordem embaralhada com semente registrada e ordem própria por avaliador.
Muda o bloco da rubrica nas instruções:
- âncoras aprovadas (`ancoras.py`, hash conferido);
- ponto 1 do treinamento: rótulo de apresentação (como "Síntese experimental do ativo...") não é camada
  e não conta contra a âncora 4 de três camadas;
- ponto 3 do treinamento: o número ao fim de cada tópico vem da apresentação da planilha e não conta como
  repetição.

Uso, a partir da raiz:
    python -m experiments.llm_v1_exp.planilhas_validacao --rodada experiments/llm_v1_exp/resultados/validacao_r2_<data>.jsonl
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from pathlib import Path
from typing import Optional

from experiments.llm_v1_exp import ancoras, conjunto_validacao, planilhas, rodada, template_validacao, validacao

SEMENTE = 20261202
PREFIXO = "F2"
FONTE_TEMPLATE = planilhas.FONTE_TEMPLATE
FONTE_MODELO = "gemini-3.8-flash"
CASOS_RUBRICA = planilhas.CASOS_RUBRICA
EXECUCOES = validacao.EXECUCOES

AVISO_RODAPE_TOPICOS = (
    "O número que aparece no fim de cada tópico (por exemplo, \"Queda máxima registrada no período. 82,90 %\") "
    "é acrescentado pela apresentação da planilha, igual para todas as saídas. **Ele não conta como repetição** "
    "nos itens de fidelidade e de utilidade.")
AVISO_ROTULO = (
    "Rótulos de apresentação, como \"Síntese experimental do ativo...\" no início do resumo, **não são camada** "
    "e não contam contra a âncora 4 de três camadas: se o conteúdo de cada camada está certo, a nota é 4.")


class PlanilhaRecusada(Exception):
    """As planilhas não podem ser geradas (âncoras, rodada ou respostas)."""


def respostas_modelo(arquivo: Path) -> tuple[dict, list]:
    """({(caso, execução): resposta} aprovadas, [bloqueadas]) nos 20 casos da rubrica."""
    aprovadas, fora = {}, []
    for linha in Path(arquivo).read_text(encoding="utf-8").splitlines():
        if not linha.strip():
            continue
        r = json.loads(linha)
        if r["caso"] not in CASOS_RUBRICA:
            continue
        if r["status"] == "avaliacao" and r.get("resposta"):
            aprovadas[(r["caso"], int(r["execucao"]))] = json.loads(r["resposta"])
        else:
            fora.append({"caso": r["caso"], "execucao": int(r["execucao"]), "status": r["status"],
                         "motivo": r["motivo"], "verificacoes_reprovadas": r.get("verificacoes_reprovadas", [])})
    return aprovadas, fora


def itens(dados: dict, template: dict, modelo: dict) -> list:
    contextos = {c["id"]: c["contexto"] for c in dados["casos"]}
    lista = []
    for caso in CASOS_RUBRICA:
        lista.append({"caso": caso, "fonte": FONTE_TEMPLATE, "execucao": "", "resposta": template[caso],
                      "contexto": contextos[caso]})
        for execucao in range(1, EXECUCOES + 1):
            if (caso, execucao) in modelo:
                lista.append({"caso": caso, "fonte": FONTE_MODELO, "execucao": execucao,
                              "resposta": modelo[(caso, execucao)], "contexto": contextos[caso]})
    return lista


def instrucoes(total: int) -> str:
    return f"""# Avaliação das explicações do Argos (validação da rodada 2)

Você vai ler {total} explicações geradas a partir de dados históricos de ativos. Cada linha da planilha
traz o **contexto dado ao sistema** (os números que ele recebeu) e a **saída do sistema**. As saídas vêm
de fontes diferentes, em ordem embaralhada; não tente adivinhar a fonte.

Para cada linha, dê uma nota de 0 a 5 em cada item, **usando as âncoras** (as mesmas do treinamento).
**Cumprir a regra vale 3.**

{ancoras.instrucoes_com_ancoras()}
**Combinados do treinamento:**

- {AVISO_ROTULO}
- {AVISO_RODAPE_TOPICOS}

Use o campo `comentario` para dizer, em cada item, qual âncora a saída cumpriu ou deixou de cumprir, e
para registrar qualquer erro concreto (número errado, frase que promete, trecho confuso). Avalie cada
linha de forma independente: a mesma situação pode aparecer mais de uma vez com textos diferentes. Não
converse com o outro avaliador antes de terminar; os desacordos serão resolvidos pela terceira avaliadora.
"""


def montar(lista: list, fora: list, pasta: Path, semente: int = SEMENTE) -> dict:
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    embaralhada = list(lista)
    random.Random(semente).shuffle(embaralhada)
    ids = {id(item): f"{PREFIXO}-{n:03d}" for n, item in enumerate(embaralhada, start=1)}
    with (pasta / "chave_cegamento.csv").open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(["id_cego", "caso", "fonte", "execucao"])
        for item in embaralhada:
            escritor.writerow([ids[id(item)], item["caso"], item["fonte"], item["execucao"]])
    colunas = ["id_cego", "contexto_dado_ao_sistema", "saida_do_sistema"]
    colunas += [f"nota_{chave}" for chave, _, _ in planilhas.RUBRICA] + ["comentario"]
    for n, avaliador in enumerate(planilhas.AVALIADORES, start=1):
        ordem = list(embaralhada)
        random.Random(semente + n).shuffle(ordem)
        with (pasta / f"{avaliador}.csv").open("w", newline="", encoding="utf-8-sig") as arquivo:
            escritor = csv.DictWriter(arquivo, fieldnames=colunas, delimiter=";")
            escritor.writeheader()
            for item in ordem:
                escritor.writerow({"id_cego": ids[id(item)],
                                   "contexto_dado_ao_sistema": planilhas.texto_contexto(item["contexto"]),
                                   "saida_do_sistema": planilhas.texto_saida(item["resposta"])})
    (pasta / "instrucoes_avaliadores.md").write_text(instrucoes(len(embaralhada)), encoding="utf-8")
    manifesto = {
        "escopo": "20 casos S+G do fase2-v1 (DL3, 01/12/2026)",
        "conjunto_sha256": conjunto_validacao.HASH_CONGELADO,
        "template_sha256": template_validacao.HASH_CONGELADO,
        "ancoras_hash": ancoras.HASH_APROVADO,
        "aplicacoes": len(embaralhada),
        "por_fonte": {f: sum(1 for i in embaralhada if i["fonte"] == f) for f in (FONTE_TEMPLATE, FONTE_MODELO)},
        "fora_da_rubrica": fora,
        "semente": semente,
        "sementes_por_avaliador": {a: semente + n for n, a in enumerate(planilhas.AVALIADORES, start=1)},
        "escala": planilhas.ESCALA,
        "rubrica": [chave for chave, _, _ in planilhas.RUBRICA],
        "nao_entregar": "chave_cegamento.csv e este manifesto",
    }
    (pasta / "manifesto.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifesto


def main(argv: Optional[list] = None) -> int:
    args = argparse.ArgumentParser(description="Planilhas cegas da validação da rodada 2.")
    args.add_argument("--rodada", required=True, help="arquivo JSONL da rodada de validação")
    args.add_argument("--saida", default=str(rodada.PASTA / "avaliacao_validacao"))
    args.add_argument("--semente", type=int, default=SEMENTE)
    opts = args.parse_args(argv)
    try:
        if ancoras.hash_ancoras() != ancoras.HASH_APROVADO:
            raise PlanilhaRecusada("as âncoras não são as aprovadas")
        dados = validacao.carregar_conjunto()
        template = template_validacao.respostas_congeladas()
        modelo, fora = respostas_modelo(Path(opts.rodada))
    except (PlanilhaRecusada, validacao.ValidacaoRecusada, ValueError, OSError) as erro:
        print(f"Planilhas recusadas: {erro}")
        return 2
    manifesto = montar(itens(dados, template, modelo), fora, Path(opts.saida), opts.semente)
    print(json.dumps({k: manifesto[k] for k in ("aplicacoes", "por_fonte", "fora_da_rubrica")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
