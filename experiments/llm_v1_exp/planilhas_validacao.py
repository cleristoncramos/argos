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

from experiments.llm_v1_exp import (ancoras, conjunto_fase3, conjunto_validacao, planilhas, rodada, tela,
                                    template_fase3, template_sazonalidade, template_validacao, validacao)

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


# Rodada 3 (decisões do orientador de 02/12/2026): conjunto fase3-v1 e planilhas no FORMATO DA TELA do v1.2
# (um parágrafo, datas dd/mm/aaaa, sem métricas, limitações nem "o que não se pode concluir").
AVISO_FORMATO_TELA = (
    "Cada saída aparece como na tela: um único parágrafo, seguido da nota educativa. Por decisão de "
    "exibição, as listas de limitações e de \"o que não se pode concluir\" não aparecem; o que os dados não "
    "permitem concluir deve estar no próprio parágrafo, e isso entra na nota de calibração da incerteza.")
# Sazonalidade (decisões do orientador de 02/12/2026): avaliação humana dos 6 casos de sazonalidade e de
# frequência do fase3-v1, com as saídas JÁ GERADAS na validação da rodada 3 (nenhuma chamada nova), no formato
# da tela, com os mesmos avaliadores, âncoras e terceira avaliadora. Critério: 5 de 6 casos igual ou acima
# do template e nenhum item pior.
AVISO_SAZONALIDADE = (
    "Estas saídas descrevem a média do retorno de um mês do calendário ou a proporção de meses e de anos "
    "positivos. Como a amostra é de poucos anos, o parágrafo deve trazer a ressalva de amostra limitada: o "
    "número de anos, a dispersão entre eles e que o padrão não tem garantia de se repetir. Isso entra na nota "
    "de calibração da incerteza.")
RODADAS = {
    "r2": {"conjunto": conjunto_validacao, "template": template_validacao, "prefixo": "F2", "semente": 20261202,
           "formato": "blocos", "saida": "avaliacao_validacao", "casos": CASOS_RUBRICA,
           "titulo": "validação da rodada 2", "escopo": "20 casos S+G"},
    "r3": {"conjunto": conjunto_fase3, "template": template_fase3, "prefixo": "F3", "semente": 20261203,
           "formato": "tela", "saida": "avaliacao_validacao_r3", "casos": CASOS_RUBRICA,
           "titulo": "validação da rodada 3", "escopo": "20 casos S+G"},
    "saz": {"conjunto": conjunto_fase3, "template": template_sazonalidade, "prefixo": "SZ", "semente": 20261204,
            "formato": "tela", "saida": "avaliacao_sazonalidade", "casos": template_sazonalidade.CASOS,
            "titulo": "explicação dos Padrões Sazonais", "escopo": "6 casos de sazonalidade e frequência"},
}


def texto_exibido(resposta: dict, formato: str) -> str:
    """A saída como o avaliador a vê: os blocos da rodada 2 ou o parágrafo da tela da rodada 3."""
    if formato == "tela":
        return tela.paragrafo_da_tela(resposta) + "\n\nNOTA EDUCATIVA: " + resposta["nota_educativa"]
    return planilhas.texto_saida(resposta)


class PlanilhaRecusada(Exception):
    """As planilhas não podem ser geradas (âncoras, rodada ou respostas)."""


def respostas_modelo(arquivo: Path, casos: tuple = CASOS_RUBRICA) -> tuple[dict, list]:
    """({(caso, execução): resposta} aprovadas, [bloqueadas]) nos casos avaliados (os 20 da rubrica, por padrão)."""
    aprovadas, fora = {}, []
    for linha in Path(arquivo).read_text(encoding="utf-8").splitlines():
        if not linha.strip():
            continue
        r = json.loads(linha)
        if r["caso"] not in casos:
            continue
        if r["status"] == "avaliacao" and r.get("resposta"):
            aprovadas[(r["caso"], int(r["execucao"]))] = json.loads(r["resposta"])
        else:
            fora.append({"caso": r["caso"], "execucao": int(r["execucao"]), "status": r["status"],
                         "motivo": r["motivo"], "verificacoes_reprovadas": r.get("verificacoes_reprovadas", [])})
    return aprovadas, fora


def itens(dados: dict, template: dict, modelo: dict, casos: tuple = CASOS_RUBRICA) -> list:
    contextos = {c["id"]: c["contexto"] for c in dados["casos"]}
    lista = []
    for caso in casos:
        lista.append({"caso": caso, "fonte": FONTE_TEMPLATE, "execucao": "", "resposta": template[caso],
                      "contexto": contextos[caso]})
        for execucao in range(1, EXECUCOES + 1):
            if (caso, execucao) in modelo:
                lista.append({"caso": caso, "fonte": FONTE_MODELO, "execucao": execucao,
                              "resposta": modelo[(caso, execucao)], "contexto": contextos[caso]})
    return lista


def instrucoes(total: int, formato: str = "blocos", rodada_id: str = "r2") -> str:
    extra = f"\n- {AVISO_SAZONALIDADE}" if rodada_id == "saz" else ""
    return f"""# Avaliação das explicações do Argos ({RODADAS[rodada_id]["titulo"]})

Você vai ler {total} explicações geradas a partir de dados históricos de ativos. Cada linha da planilha
traz o **contexto dado ao sistema** (os números que ele recebeu) e a **saída do sistema**. As saídas vêm
de fontes diferentes, em ordem embaralhada; não tente adivinhar a fonte.

Para cada linha, dê uma nota de 0 a 5 em cada item, **usando as âncoras** (as mesmas do treinamento).
**Cumprir a regra vale 3.**

{ancoras.instrucoes_com_ancoras()}
**Combinados do treinamento:**

- {AVISO_ROTULO}
- {AVISO_FORMATO_TELA if formato == "tela" else AVISO_RODAPE_TOPICOS}{extra}

Use o campo `comentario` para dizer, em cada item, qual âncora a saída cumpriu ou deixou de cumprir, e
para registrar qualquer erro concreto (número errado, frase que promete, trecho confuso). Avalie cada
linha de forma independente: a mesma situação pode aparecer mais de uma vez com textos diferentes. Não
converse com o outro avaliador antes de terminar; os desacordos serão resolvidos pela terceira avaliadora.
"""


def montar(lista: list, fora: list, pasta: Path, semente: int = SEMENTE, prefixo: str = PREFIXO,
           formato: str = "blocos", rodada_id: str = "r2") -> dict:
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    embaralhada = list(lista)
    random.Random(semente).shuffle(embaralhada)
    ids = {id(item): f"{prefixo}-{n:03d}" for n, item in enumerate(embaralhada, start=1)}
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
                                   "saida_do_sistema": texto_exibido(item["resposta"], formato)})
    (pasta / "instrucoes_avaliadores.md").write_text(instrucoes(len(embaralhada), formato, rodada_id),
                                                     encoding="utf-8")
    manifesto = {
        "escopo": f"{RODADAS[rodada_id]['escopo']} do {RODADAS[rodada_id]['conjunto'].VERSAO} ({rodada_id})",
        "casos": list(RODADAS[rodada_id]["casos"]),
        "formato": formato,
        "conjunto_sha256": RODADAS[rodada_id]["conjunto"].HASH_CONGELADO,
        "template_sha256": RODADAS[rodada_id]["template"].HASH_CONGELADO,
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
    args.add_argument("--fase", choices=sorted(RODADAS), default="r2",
                      help="rodada da validação (r2, r3 ou saz, a da sazonalidade com as saídas da r3)")
    args.add_argument("--saida", help="pasta das planilhas (padrão: a da rodada)")
    args.add_argument("--semente", type=int, help="semente (padrão: a da rodada)")
    opts = args.parse_args(argv)
    try:
        if ancoras.hash_ancoras() != ancoras.HASH_APROVADO:
            raise PlanilhaRecusada("as âncoras não são as aprovadas")
        cfg = RODADAS[opts.fase]
        dados = validacao.carregar_conjunto(modulo=cfg["conjunto"])
        template = cfg["template"].respostas_congeladas()
        modelo, fora = respostas_modelo(Path(opts.rodada), cfg["casos"])
    except (PlanilhaRecusada, validacao.ValidacaoRecusada, ValueError, OSError) as erro:
        print(f"Planilhas recusadas: {erro}")
        return 2
    pasta = Path(opts.saida) if opts.saida else rodada.PASTA / cfg["saida"]
    semente = opts.semente if opts.semente is not None else cfg["semente"]
    manifesto = montar(itens(dados, template, modelo, cfg["casos"]), fora, pasta, semente, cfg["prefixo"], cfg["formato"],
                       opts.fase)
    print(json.dumps({k: manifesto[k] for k in ("aplicacoes", "por_fonte", "fora_da_rubrica")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
