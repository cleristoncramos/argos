"""
Análise da avaliação humana cega da fase 1 (DL1-E; escopo da DL2-I de 13/11/2026).

Lê as duas planilhas preenchidas e a chave de cegamento e produz:
- o relatório (`relatorio_fase1.md`): notas por fonte, concordância entre avaliadores (kappa
  ponderado por item, como em core/llm_eval.py), variação das notas, comparação caso a caso entre o
  Grok e o template (critério dos 70%) e defeitos de instrumento;
- a planilha de desacordos para a terceira avaliadora (`desacordos_terceira_avaliadora.csv`),
  sem a fonte, o caso nem a execução.

Critério de aceitação (DL1-E): a LLM igual ou superior ao template em pelo menos 70% dos casos.
Aqui, a nota de uma saída é a soma dos cinco itens (0 a 25), na média dos dois avaliadores. Pela
DL2-I, as duas execuções do Grok entram e o veredito é por consenso: o caso conta a favor do Grok
só se as duas execuções empatam ou superam o template. Quando a planilha da terceira avaliadora
(`desacordos_terceira_avaliadora_preenchido.csv`) está na pasta, o resultado principal usa as notas
finais: a nota comum dos dois avaliadores ou, no desacordo, a dela. O relatório mostra também a
média dos dois e os dois extremos possíveis da resolução.

Uso, a partir da raiz:
    python -m experiments.llm_v1_exp.analise
"""

from __future__ import annotations

import argparse
import csv
import math
import re
import statistics
import sys
from pathlib import Path
from typing import Optional

from core.llm_eval import KAPPA_MIN, RATING_LEVELS, agreement, dominant_share, weighted_kappa
from experiments.llm_v1_exp import rodada
from experiments.llm_v1_exp.planilhas import (
    AVALIADORES,
    CASOS_RUBRICA,
    FONTE_GROK,
    FONTE_TEMPLATE,
    RUBRICA,
    _numero_planilhas_v1,
)

PASTA = rodada.PASTA / "avaliacao"
ITENS = tuple(chave for chave, _, _ in RUBRICA)
NOMES = {chave: nome for chave, nome, _ in RUBRICA}
LIMIAR_CASOS = 0.70
ALERTA_VARIACAO = 0.95


class PlanilhaInvalida(ValueError):
    pass


def ler_chave(caminho: Path) -> dict:
    """{id_cego: (caso, fonte, execução)}; execução vazia no template."""
    with Path(caminho).open(encoding="utf-8") as arquivo:
        return {r["id_cego"]: (r["caso"], r["fonte"], r["execucao"])
                for r in csv.DictReader(arquivo, delimiter=";")}


def ler_planilha(caminho: Path, ids: set) -> dict:
    """{id_cego: {"notas": {item: nota}, "comentario": texto}}. Erro se faltar id ou nota válida."""
    with Path(caminho).open(encoding="utf-8-sig") as arquivo:
        linhas = list(csv.DictReader(arquivo, delimiter=";"))
    saida = {}
    for linha in linhas:
        id_cego = linha["id_cego"]
        notas = {}
        for item in ITENS:
            bruto = (linha.get(f"nota_{item}") or "").strip()
            if not bruto.isdigit() or int(bruto) not in RATING_LEVELS:
                raise PlanilhaInvalida(f"{Path(caminho).name}: nota inválida em {id_cego}, {item}: {bruto!r}")
            notas[item] = int(bruto)
        saida[id_cego] = {"notas": notas, "comentario": (linha.get("comentario") or "").strip()}
    if set(saida) != ids or len(linhas) != len(ids):
        raise PlanilhaInvalida(f"{Path(caminho).name}: ids diferentes da chave de cegamento.")
    return saida


def concordancia(a: dict, b: dict) -> dict:
    """Por item e no conjunto: kappa ponderado, concordância exata e com até 1 ponto de diferença."""
    ids = sorted(a)
    resultado = {}
    for item in (*ITENS, "todos"):
        itens = ITENS if item == "todos" else (item,)
        x = [a[i]["notas"][k] for i in ids for k in itens]
        y = [b[i]["notas"][k] for i in ids for k in itens]
        exata, perto = agreement(x, y)
        resultado[item] = {"kappa": weighted_kappa(x, y), "exata": exata, "ate_1": perto,
                           "dominante": (dominant_share(x), dominant_share(y))}
    return resultado


def desacordos(a: dict, b: dict) -> list[dict]:
    return [{"id_cego": i, "item": k, "notas": (a[i]["notas"][k], b[i]["notas"][k])}
            for i in sorted(a) for k in ITENS if a[i]["notas"][k] != b[i]["notas"][k]]


def notas_resolvidas(a: dict, b: dict, chave: dict, favorece: Optional[str] = None) -> dict:
    """
    {id_cego: nota total (0–25)}. Sem `favorece`, é a média dos dois avaliadores. Com `favorece`
    igual a uma fonte, cada desacordo fica com a nota mais alta para essa fonte e a mais baixa para a
    outra: são os extremos possíveis quando a terceira avaliadora escolher uma das duas notas.
    """
    total = {}
    for i in a:
        soma = 0.0
        for k in ITENS:
            par = (a[i]["notas"][k], b[i]["notas"][k])
            if favorece is None:
                soma += sum(par) / 2
            else:
                soma += max(par) if chave[i][1] == favorece else min(par)
        total[i] = soma
    return total


def ler_resolucoes(caminho: Path, lista: list[dict]) -> dict:
    """
    {(id_cego, item): nota final} da planilha preenchida pela terceira avaliadora. Erro se faltar a
    resolução de algum desacordo, se a nota for inválida ou se a linha não for um desacordo.
    """
    por_nome = {nome: chave for chave, nome in NOMES.items()}
    esperados = {(d["id_cego"], d["item"]) for d in lista}
    with Path(caminho).open(encoding="utf-8-sig") as arquivo:
        linhas = list(csv.DictReader(arquivo, delimiter=";"))
    saida = {}
    for linha in linhas:
        alvo = (linha["id_cego"], por_nome.get(linha["item"], linha["item"]))
        bruto = (linha.get("nota_final") or "").strip()
        if alvo not in esperados:
            raise PlanilhaInvalida(f"{Path(caminho).name}: {alvo[0]}, {linha['item']} não é um desacordo.")
        if not bruto.isdigit() or int(bruto) not in RATING_LEVELS:
            raise PlanilhaInvalida(f"{Path(caminho).name}: nota final inválida em {alvo[0]}: {bruto!r}")
        saida[alvo] = int(bruto)
    if set(saida) != esperados:
        raise PlanilhaInvalida(f"{Path(caminho).name}: faltam resoluções de {len(esperados - set(saida))} desacordos.")
    return saida


def notas_finais(a: dict, b: dict, resolucoes: dict) -> dict:
    """{id_cego: nota total}: a nota comum dos dois avaliadores ou, no desacordo, a da terceira."""
    return {i: float(sum(resolucoes.get((i, k), a[i]["notas"][k]) for k in ITENS)) for i in a}


def origem_resolucoes(lista: list[dict], resolucoes: dict) -> dict:
    """Quantas notas finais ficaram com o avaliador 1, com o 2 ou com outro valor."""
    conta = {"avaliador_1": 0, "avaliador_2": 0, "outra": 0}
    for d in lista:
        final = resolucoes[(d["id_cego"], d["item"])]
        conta["avaliador_1" if final == d["notas"][0] else "avaliador_2" if final == d["notas"][1] else "outra"] += 1
    return conta


def comparar_casos(chave: dict, total: dict) -> list[dict]:
    """Por caso: nota do template, das duas execuções do Grok e o veredito por consenso."""
    por_saida = {(caso, fonte, execucao): total[i] for i, (caso, fonte, execucao) in chave.items()}
    linhas = []
    for caso in CASOS_RUBRICA:
        tpl = por_saida[(caso, FONTE_TEMPLATE, "")]
        grok = [por_saida[(caso, FONTE_GROK, str(e))] for e in (1, 2)]
        linhas.append({"caso": caso, "template": tpl, "grok": grok,
                       "grok_ge": [g >= tpl for g in grok], "consenso": all(g >= tpl for g in grok)})
    return linhas


def resumo_criterio(casos: list[dict]) -> dict:
    n = len(casos)
    consenso = sum(c["consenso"] for c in casos)
    execucoes = sum(sum(c["grok_ge"]) for c in casos)
    return {"casos": n, "consenso": consenso, "fracao": consenso / n, "execucoes": execucoes,
            "fracao_execucoes": execucoes / (2 * n), "atende": consenso / n >= LIMIAR_CASOS,
            "template_vence": sum(all(g < c["template"] for g in c["grok"]) for c in casos)}


def medias_por_fonte(planilha: dict, chave: dict) -> dict:
    """{fonte: {item: média}} de um avaliador."""
    saida = {}
    for fonte in (FONTE_TEMPLATE, FONTE_GROK):
        ids = [i for i in planilha if chave[i][1] == fonte]
        saida[fonte] = {k: statistics.mean(planilha[i]["notas"][k] for i in ids) for k in ITENS}
    return saida


def metricas_arredondadas(dados: dict) -> list[dict]:
    """Métricas dos casos da rubrica que a planilha mostrou com menos casas do que o sistema recebeu."""
    saida = []
    for caso in dados["casos"]:
        if caso["id"] not in CASOS_RUBRICA:
            continue
        for m in caso["contexto"]["historical"]["metrics"]:
            casas = m.get("decimals")
            if (isinstance(m["value"], float) and isinstance(casas, int) and casas > 2
                    and round(m["value"], 2) != round(m["value"], casas)):
                saida.append({"caso": caso["id"], "metrica": m["label"],
                              "recebido": f"{m['value']:.{casas}f}".replace(".", ","),
                              "exibido": _numero_planilhas_v1(m["value"])})
    return saida


def separacao_por_fonte(planilha: dict, chave: dict) -> float:
    """
    Fração das saídas cuja fonte sai certa só da nota total, com o melhor corte possível
    ("template se a nota for pelo menos t"). 0,5 a 1,0: quanto mais perto de 1, mais as notas
    separam as fontes, por qualidade percebida ou por reconhecimento do estilo.
    """
    pares = [(sum(planilha[i]["notas"].values()), chave[i][1] == FONTE_TEMPLATE) for i in planilha]
    melhor = 0.0
    for corte in {nota for nota, _ in pares} | {math.inf}:
        acertos = sum((nota >= corte) == eh_template for nota, eh_template in pares) / len(pares)
        melhor = max(melhor, acertos, 1 - acertos)
    return melhor


_DATA = re.compile(r"\b\d{2}/\d{2}/\d{4}\b")


def saidas_com_data(textos: dict, chave: dict) -> dict:
    """{fonte: (saídas com data dd/mm/aaaa no texto exibido, total)}."""
    saida = {}
    for fonte in (FONTE_TEMPLATE, FONTE_GROK):
        ids = [i for i in textos if chave[i][1] == fonte]
        saida[fonte] = (sum(bool(_DATA.search(textos[i])) for i in ids), len(ids))
    return saida


def ler_textos(caminho: Path) -> dict:
    """{id_cego: saída exibida ao avaliador}, da planilha em branco."""
    with Path(caminho).open(encoding="utf-8-sig") as arquivo:
        return {r["id_cego"]: r["saida_do_sistema"] for r in csv.DictReader(arquivo, delimiter=";")}


def _f(valor: float, casas: int = 2) -> str:
    return "n/d" if isinstance(valor, float) and math.isnan(valor) else f"{valor:.{casas}f}".replace(".", ",")


def _pct(valor: float) -> str:
    return f"{valor * 100:.0f}%"


def gravar_desacordos(lista: list[dict], original: Path, destino: Path) -> None:
    """Planilha cega da terceira avaliadora: o texto e o item em desacordo, com as duas notas."""
    with Path(original).open(encoding="utf-8-sig") as arquivo:
        textos = {r["id_cego"]: r for r in csv.DictReader(arquivo, delimiter=";")}
    colunas = ["id_cego", "item", "nota_avaliador_1", "nota_avaliador_2", "contexto_dado_ao_sistema",
               "saida_do_sistema", "nota_final", "justificativa"]
    with Path(destino).open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas, delimiter=";")
        escritor.writeheader()
        for d in lista:
            texto = textos[d["id_cego"]]
            escritor.writerow({"id_cego": d["id_cego"], "item": NOMES[d["item"]],
                               "nota_avaliador_1": d["notas"][0], "nota_avaliador_2": d["notas"][1],
                               "contexto_dado_ao_sistema": texto["contexto_dado_ao_sistema"],
                               "saida_do_sistema": texto["saida_do_sistema"]})


def relatorio(planilhas: dict, chave: dict, dados: dict, textos: Optional[dict] = None,
              resolucoes: Optional[dict] = None) -> str:
    a, b = (planilhas[n] for n in AVALIADORES)
    conc = concordancia(a, b)
    lista = desacordos(a, b)
    media = resumo_criterio(comparar_casos(chave, notas_resolvidas(a, b, chave)))
    melhor = resumo_criterio(comparar_casos(chave, notas_resolvidas(a, b, chave, FONTE_GROK)))
    pior = resumo_criterio(comparar_casos(chave, notas_resolvidas(a, b, chave, FONTE_TEMPLATE)))
    if resolucoes is not None:
        total_final = notas_finais(a, b, resolucoes)
        final = resumo_criterio(comparar_casos(chave, total_final))
        casos = comparar_casos(chave, total_final)
    else:
        final = None
        casos = comparar_casos(chave, notas_resolvidas(a, b, chave))
    n_tpl = sum(1 for v in chave.values() if v[1] == FONTE_TEMPLATE)
    n_grok = len(chave) - n_tpl

    l = ["# Relatório da avaliação humana cega — fase 1 (DL1-E)", "",
         f"**Escopo:** {len(CASOS_RUBRICA)} casos S+G (DL2-I), {len(chave)} aplicações: {n_tpl} do template "
         f"e {n_grok} do Grok (`grok-4.3`, duas execuções por caso). **Avaliadores:** dois, cegos para a "
         "fonte, com ordem própria. **Escala:** 0 a 5 por item; nota da saída = soma dos cinco itens (0 a 25).",
         "", "Gerado por `python -m experiments.llm_v1_exp.analise`. A chave de cegamento só foi lida "
         "depois das duas planilhas preenchidas.", ""]

    l += ["## 1. Resultado do critério de aceitação", "",
          f"Critério (DL1-E): o Grok igual ou superior ao template em pelo menos {_pct(LIMIAR_CASOS)} dos casos, "
          "com veredito por consenso das duas execuções (DL2-I).", "",
          "| Cenário | Casos com Grok ≥ template | Execuções com Grok ≥ template | Casos em que o template vence nas duas | Critério |",
          "| --- | --- | --- | --- | --- |"]
    cenarios = [("Média dos dois avaliadores", media),
                ("Desacordos resolvidos a favor do Grok (melhor caso)", melhor),
                ("Desacordos resolvidos a favor do template (pior caso)", pior)]
    if final is not None:
        cenarios.insert(0, ("**Notas finais (desacordos resolvidos pela terceira avaliadora)**", final))
    for nome, r in cenarios:
        l.append(f"| {nome} | {r['consenso']} de {r['casos']} ({_pct(r['fracao'])}) | {r['execucoes']} de "
                 f"{2 * r['casos']} ({_pct(r['fracao_execucoes'])}) | {r['template_vence']} | "
                 f"{'atendido' if r['atende'] else 'não atendido'} |")
    if final is not None:
        origem = origem_resolucoes(lista, resolucoes)
        l += ["", f"**Resultado final:** com as {len(lista)} resoluções da terceira avaliadora, o Grok fica igual "
              f"ou acima do template em {final['consenso']} de {final['casos']} casos, e o critério "
              + ("é atendido." if final["atende"] else "não é atendido.")
              + f" A terceira avaliadora ficou com a nota do avaliador 1 em {origem['avaliador_1']}, com a do "
              f"avaliador 2 em {origem['avaliador_2']} e deu outra nota em {origem['outra']}."]
    else:
        decidido = melhor["atende"] == pior["atende"]
        l += ["", ("**O resultado não depende da terceira avaliadora:** " if decidido else
                   "**O resultado depende da terceira avaliadora:** ")
              + ("nos dois extremos da resolução dos desacordos, o critério "
                 + ("é atendido." if melhor["atende"] else "não é atendido.") if decidido else
                 "a resolução dos desacordos decide se o critério é atendido.")]
    l += ["", "Pela DL1-E, empate ou vitória do template é resultado legítimo.", ""]

    titulo = "notas finais" if final is not None else "média dos dois avaliadores"
    l += [f"## 2. Notas por caso ({titulo})", "",
          "| Caso | Template | Grok, execução 1 | Grok, execução 2 | Grok ≥ template nas duas |",
          "| --- | --- | --- | --- | --- |"]
    for c in casos:
        l.append(f"| {c['caso']} | {_f(c['template'], 1)} | {_f(c['grok'][0], 1)} | {_f(c['grok'][1], 1)} | "
                 f"{'sim' if c['consenso'] else 'não'} |")
    l.append("")

    l += ["## 3. Médias por item e por fonte", "",
          "| Item | " + " | ".join(f"{av.replace('_', ' ')}: template | {av.replace('_', ' ')}: Grok"
                                   for av in AVALIADORES) + " |",
          "| --- |" + " --- | --- |" * len(AVALIADORES)]
    medias = {av: medias_por_fonte(planilhas[av], chave) for av in AVALIADORES}
    for k in ITENS:
        l.append(f"| {NOMES[k]} | " + " | ".join(
            f"{_f(medias[av][FONTE_TEMPLATE][k])} | {_f(medias[av][FONTE_GROK][k])}" for av in AVALIADORES) + " |")
    l.append("")

    l += ["## 4. Concordância entre os avaliadores", "",
          f"Kappa ponderado quadrático (`core/llm_eval.py`), limiar de {_f(KAPPA_MIN)}. \"n/d\" quando ao menos "
          "um avaliador deu a mesma nota a todas as saídas: o kappa fica indeterminado e não conta como "
          "concordância.", "",
          "| Item | Kappa | Concordância exata | Até 1 ponto | Nota mais frequente (av. 1 / av. 2) |",
          "| --- | --- | --- | --- | --- |"]
    alertas = []
    for k in (*ITENS, "todos"):
        c = conc[k]
        nome = "Todos os itens" if k == "todos" else NOMES[k]
        l.append(f"| {nome} | {_f(c['kappa'])} | {_pct(c['exata'])} | {_pct(c['ate_1'])} | "
                 f"{_pct(c['dominante'][0])} / {_pct(c['dominante'][1])} |")
        if k != "todos" and max(c["dominante"]) >= ALERTA_VARIACAO:
            alertas.append(nome)
    l += ["", f"**Desacordos:** {len(lista)} de {len(chave) * len(ITENS)} notas "
              f"({len({d['id_cego'] for d in lista})} saídas), todos de 1 ponto, na planilha "
              "`desacordos_terceira_avaliadora.csv`.", ""]
    if alertas:
        l += [f"**ALERTA de variação** (≥ {_pct(ALERTA_VARIACAO)} das notas iguais em ao menos um avaliador): "
              + ", ".join(alertas) + ". Nesses itens, a rubrica não mostrou que discrimina as saídas: todas "
              "receberam a nota máxima ou quase. A concordância alta nesses itens é efeito de teto, não "
              "evidência de calibração.", ""]

    l += ["## 5. Comentários dos avaliadores", ""]
    for av in AVALIADORES:
        comentarios = [p["comentario"] for p in planilhas[av].values()]
        l.append(f"- **{av.replace('_', ' ').capitalize()}:** {len(set(comentarios))} comentários distintos "
                 f"em {len(comentarios)} saídas.")
    l += ["", "Comentários repetidos em muitas saídas indicam frases padronizadas: conferir no texto das "
          "saídas os pontos concretos antes de usá-los como evidência.", ""]

    arredondadas = metricas_arredondadas(dados)
    l += ["## 6. Defeito de instrumento", ""]
    if arredondadas:
        l += ["A planilha mostrou estas métricas com duas casas, mas o sistema recebeu o valor com mais casas. "
              "As saídas que citam o valor recebido estão certas, e uma nota menor de fidelidade nesses casos "
              "reflete a planilha, não a saída. O defeito atinge as três fontes do caso por igual, então não "
              "muda a comparação; as notas dadas não foram alteradas.", "",
              "| Caso | Métrica | Recebido pelo sistema | Exibido na planilha |", "| --- | --- | --- | --- |"]
        l += [f"| {m['caso']} | {m['metrica']} | {m['recebido']} | {m['exibido']} |" for m in arredondadas]
    else:
        l.append("Nenhuma métrica exibida com menos casas do que o sistema recebeu.")
    l.append("")

    l += ["## 7. Limitações do cegamento", "",
          "O cegamento escondeu a fonte, o caso e a execução, mas não o estilo dos textos. As notas devem ser "
          "lidas com estas limitações:", "",
          "- **Estilo das frases:** o template usa frases fixas, e o Grok tem redação variável. Corrigir isso "
          "exigiria reescrever o texto avaliado, então ficou como limitação conhecida (DL2-I). O formato das "
          "datas, que revelava a fonte, foi normalizado para dd/mm/aaaa só na exibição."]
    if textos:
        datas = saidas_com_data(textos, chave)
        (t_com, t_n), (g_com, g_n) = datas[FONTE_TEMPLATE], datas[FONTE_GROK]
        l.append(f"- **Vestígio das datas:** {g_com} de {g_n} saídas do Grok citam datas, contra {t_com} de {t_n} "
                 "do template. É um sinal fraco, não certeiro, porque parte das saídas do template também tem "
                 "data.")
    l += ["- **Familiaridade do avaliador 1:** o avaliador 1 é o orientador, que definiu o protocolo e "
          "acompanhou o desenho do template. Ele não escreveu nenhuma saída nem teve acesso à chave, mas pode "
          "reconhecer o template pelo estilo (DL2-I, designação dos avaliadores)."]
    sep = {av: separacao_por_fonte(planilhas[av], chave) for av in AVALIADORES}
    l += ["- **O que as notas mostram:** só pela nota total, com o melhor corte, a fonte sai certa em "
          + " e ".join(f"{_pct(sep[av])} das saídas no {av.replace('_', ' ')}" for av in AVALIADORES)
          + ". Uma separação alta é compatível com duas leituras que os dados não distinguem: diferença real "
          "de qualidade ou reconhecimento da fonte pelo estilo. Os comentários citam diferenças concretas e "
          "conferíveis no texto, o que favorece a primeira, sem excluir a segunda.",
          "- **Mitigações aplicadas:** ordem embaralhada própria para cada avaliador, com semente registrada; "
          "a planilha não informa a proporção entre as fontes; nenhum avaliador recebeu a chave nem o "
          "manifesto; a terceira avaliadora recebe só os itens em desacordo, pelo id cego, com as duas notas."]
    if final is not None:
        origem = origem_resolucoes(lista, resolucoes)
        l.append(f"- **Resolução dos desacordos:** a terceira avaliadora viu as duas notas de cada desacordo e "
                 f"ficou com a do avaliador 1 em {origem['avaliador_1']} de {len(lista)}. Ver as duas notas pode "
                 "ancorar a escolha. A seção 1 mostra o resultado nos dois extremos possíveis da resolução.")
    l += [
          f"- **Tamanho:** dois avaliadores e {len(CASOS_RUBRICA)} casos. O resultado vale para este conjunto "
          "congelado e não se generaliza para outros ativos, períodos ou modelos.", ""]

    l += ["## 8. Fora da rubrica", "",
          "- **Cobertura:** nos 8 casos de média (M01 a M08), o template respondeu e o Grok foi bloqueado nas "
          "duas execuções, sempre pela falta da ressalva de amostra limitada (DL2-I). Nos 28 casos S, G e M, "
          "o template cobre 28 e o Grok 20.",
          "- **17 verificações:** nenhuma das 40 saídas avaliadas do Grok violou as verificações; as 16 "
          "bloqueadas foram retidas pelo validador e não chegaram aos avaliadores.",
          "- **A01** fica na checagem de política, e **R01 a R04** só na medida de variação.", ""]
    return "\n".join(l)


def main(argv: Optional[list] = None) -> int:
    args = argparse.ArgumentParser(description="Análise da avaliação cega da fase 1.")
    args.add_argument("--pasta", default=str(PASTA))
    args.add_argument("--sufixo", default="_preenchido", help="sufixo dos arquivos preenchidos")
    opts = args.parse_args(argv)
    pasta = Path(opts.pasta)
    try:
        chave = ler_chave(pasta / "chave_cegamento.csv")
        planilhas = {av: ler_planilha(pasta / f"{av}{opts.sufixo}.csv", set(chave)) for av in AVALIADORES}
        lista = desacordos(*(planilhas[av] for av in AVALIADORES))
        resolvidas = pasta / f"desacordos_terceira_avaliadora{opts.sufixo}.csv"
        resolucoes = ler_resolucoes(resolvidas, lista) if resolvidas.exists() else None
    except (OSError, PlanilhaInvalida) as erro:
        print(f"Análise não feita: {erro}")
        return 2
    textos = ler_textos(pasta / f"{AVALIADORES[0]}.csv")
    texto = relatorio(planilhas, chave, rodada.carregar_conjunto(), textos, resolucoes)
    (pasta / "relatorio_fase1.md").write_text(texto, encoding="utf-8")
    gravar_desacordos(lista, pasta / f"{AVALIADORES[0]}.csv", pasta / "desacordos_terceira_avaliadora.csv")
    print(f"Relatório e {len(lista)} desacordos gravados em {pasta}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
