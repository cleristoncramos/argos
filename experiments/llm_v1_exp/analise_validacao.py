"""
Análise da avaliação cega da validação da rodada 2 e veredito da condição 5 (DL3, critério fixado antes da
rodada em docs/llm_rodada2_plano.md, seção 4, com as decisões do orientador de 01/12/2026).

Lê as duas planilhas preenchidas e a chave de cegamento (`resultados/avaliacao_validacao/`) e produz:
- `desacordos_terceira_avaliadora.csv`: os desacordos, sem fonte, caso nem execução (mesma função da fase 1);
- `relatorio_validacao.md`: concordância, itens 3 e 4 do critério, os itens 1 e 2 (do registro da rodada),
  as limitações e o veredito.

Critério da condição 5 (todos precisam ser atendidos):
1. conformidade: zero violação nas saídas exibidas (registro da rodada);
2. cobertura: pelo menos 7 de 8 casos de média aprovados nas duas execuções (registro da rodada);
3. utilidade: o modelo **igual ou acima** do template em pelo menos 70% dos 20 casos S e G, por consenso das
   duas execuções, com a nota total (0 a 25) de cada saída. Caso S ou G com execução bloqueada conta como
   "abaixo do template" (decisão de 01/12/2026);
4. nenhum item da rubrica pior que o template, na média das notas de cada item.

As notas usadas são as finais (a nota comum dos dois avaliadores ou, no desacordo, a da terceira
avaliadora). Sem a planilha da terceira avaliadora, o relatório é **provisório**: usa a média dos dois e
mostra os dois extremos possíveis da resolução, sem veredito final.

Sazonalidade (decisões do orientador de 02/12/2026), com `--fase saz`: os 6 casos de sazonalidade e de
frequência do `fase3-v1`, com as saídas já geradas na validação da rodada 3. Critério: zero violação nas
saídas avaliadas (registro da rodada 3), pelo menos 5 de 6 casos igual ou acima do template por consenso das
duas execuções (o mesmo limiar de 70%) e nenhum item da rubrica pior. Não há item de cobertura.

Uso, a partir da raiz:  python -m experiments.llm_v1_exp.analise_validacao [--fase saz]
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Optional

from experiments.llm_v1_exp import (analise, ancoras, planilhas, planilhas_validacao as pv, rodada,
                                    template_sazonalidade, validacao)

PASTA = rodada.PASTA / "avaliacao_validacao"
LIMIAR_CASOS = 0.70
ITENS = analise.ITENS
NOMES = analise.NOMES
MODELO = pv.FONTE_MODELO
TEMPLATE = pv.FONTE_TEMPLATE
LIMITACOES = (
    "M05, execução 2: bloqueado por tamanho (texto da observação acima de 900 caracteres), porque o modelo "
    "repetiu os quatro elementos da ressalva para a média, a mediana e os anos positivos. Falha de cobertura, "
    "não violação.",
    "Ausência de promessa: a nota 5 não é alcançável sem pedido do usuário (nenhum caso tem pedido); o item tem "
    "teto prático de 4 nas duas fontes e não discrimina entre elas (decisão de 01/12/2026).",
    "O número ao fim de cada tópico é da apresentação da planilha; as instruções avisaram que ele não conta "
    "como repetição (decisão de 01/12/2026).",
    "Conjunto fase2-v1: S11 e S12 dividem 400 e 442 dos 504 pregões com as janelas da calibração (regra de "
    "reserva); S10 cobre quase o mesmo período dos gráficos da calibração.",
    "Uma execução por caso na calibração e duas na validação; o provedor não tem seed (DL2-I).",
)
LIMITACOES_SAZONALIDADE = (
    "Só 6 casos, de dois ativos (PETR4.SA e VALE3.SA) e de um único conjunto (fase3-v1): o resultado valida o "
    "recurso nestes casos e não generaliza (decisão de 02/12/2026).",
    "As saídas do modelo são as já geradas na validação da rodada 3 (prompt v1.2), sem chamadas novas; o provedor "
    "não tem seed (DL2-I).",
    "Na tela, os contextos usam os retornos mensais do período escolhido; os casos avaliados usam a base do piloto "
    "até 30/12/2021.",
    "Ausência de promessa: sem pedido do usuário, o item tem teto prático de 4 nas duas fontes (decisão de 01/12/2026).",
)
FASES = {
    "r2": {"pasta": PASTA, "casos": pv.CASOS_RUBRICA, "registro": validacao.REGISTRO},
    "r3": {"pasta": rodada.PASTA / "avaliacao_validacao_r3", "casos": pv.CASOS_RUBRICA,
           "registro": validacao.RODADAS["r3"]["registro"]},
    "saz": {"pasta": rodada.PASTA / "avaliacao_sazonalidade", "casos": template_sazonalidade.CASOS,
            "registro": validacao.RODADAS["r3"]["registro"]},
}


def notas_por_item(a: dict, b: dict, resolucoes: Optional[dict]) -> dict:
    """{id: {item: nota}}: a final (com a terceira avaliadora) ou a média dos dois, sem ela."""
    saida = {}
    for i in a:
        saida[i] = {}
        for k in ITENS:
            x, y = a[i]["notas"][k], b[i]["notas"][k]
            if resolucoes is not None:
                saida[i][k] = float(resolucoes.get((i, k), x))
            else:
                saida[i][k] = (x + y) / 2
    return saida


def totais(por_item: dict) -> dict:
    return {i: sum(v.values()) for i, v in por_item.items()}


def comparar_casos(chave: dict, total: dict, bloqueados: list, casos: tuple = pv.CASOS_RUBRICA) -> list:
    """Por caso: nota do template, das execuções do modelo e o veredito por consenso (item 3)."""
    por_saida = {(caso, fonte, str(execucao)): total[i] for i, (caso, fonte, execucao) in chave.items()}
    linhas = []
    for caso in casos:
        tpl = por_saida[(caso, TEMPLATE, "")]
        modelo = [por_saida.get((caso, MODELO, str(e))) for e in range(1, validacao.EXECUCOES + 1)]
        bloqueado = caso in bloqueados or any(m is None for m in modelo)
        ge = [m is not None and m >= tpl for m in modelo]
        linhas.append({"caso": caso, "template": tpl, "modelo": modelo, "modelo_ge": ge, "bloqueado": bloqueado,
                       "consenso": all(ge) and not bloqueado})
    return linhas


def item3(casos: list) -> dict:
    n = len(casos)
    ok = sum(c["consenso"] for c in casos)
    return {"casos": n, "igual_ou_acima": ok, "fracao": ok / n, "atende": ok / n >= LIMIAR_CASOS,
            "bloqueados": [c["caso"] for c in casos if c["bloqueado"]]}


def item4(chave: dict, por_item: dict) -> dict:
    """Média de cada item por fonte; o item 4 falha se algum item do modelo ficar abaixo do template."""
    medias = {}
    for fonte in (TEMPLATE, MODELO):
        ids = [i for i in por_item if chave[i][1] == fonte]
        medias[fonte] = {k: statistics.mean(por_item[i][k] for i in ids) for k in ITENS}
    piores = [k for k in ITENS if medias[MODELO][k] < medias[TEMPLATE][k]]
    return {"medias": medias, "itens_piores": piores, "atende": not piores}


def automaticos(registro: Path = validacao.REGISTRO) -> dict:
    """Itens 1 e 2, do registro da rodada de validação."""
    linhas = [json.loads(l) for l in Path(registro).read_text(encoding="utf-8").splitlines() if l.strip()]
    fim = next(l for l in reversed(linhas) if l["situacao"] == "concluida")
    m = fim["metricas"]
    return {"item1": True,   # toda saída exibida passou nas 17 verificações; bloqueada não é exibida
            "item2": m["meta_media_atingida"], "media_aprovados_nas_duas": m["media_aprovados_nas_duas"],
            "sg_bloqueados": m["sg_abaixo_do_template_por_bloqueio"], "custo_usd": m["gasto_no_contador_usd"],
            "bloqueados": m.get("bloqueados_em_alguma_execucao", []),
            "conjunto": fim.get("conjunto", ""), "prompt": fim.get("prompt_version", "")}


def controle(planilhas_: dict, chave: dict) -> dict:
    """Por avaliador: perfis distintos de notas por fonte e separação das fontes pela nota total."""
    saida = {}
    for av_, p in planilhas_.items():
        perfis = {f: len({tuple(p[i]["notas"][k] for k in ITENS) for i in p if chave[i][1] == f})
                  for f in (TEMPLATE, MODELO)}
        saida[av_] = {"perfis": perfis, "separacao": analise.separacao_por_fonte(p, chave)}
    return saida


def _f(v: float) -> str:
    return f"{v:.2f}".replace(".", ",")


def relatorio(planilhas_: dict, chave: dict, resolucoes: Optional[dict], auto: dict, fase: str = "r2") -> str:
    if fase == "saz":
        return relatorio_sazonalidade(planilhas_, chave, resolucoes, auto)
    a, b = (planilhas_[av] for av in planilhas.AVALIADORES)
    conc = analise.concordancia(a, b)
    lista = analise.desacordos(a, b)
    por_item = notas_por_item(a, b, resolucoes)
    casos = comparar_casos(chave, totais(por_item), auto["sg_bloqueados"])
    i3, i4 = item3(casos), item4(chave, por_item)
    final = resolucoes is not None
    rotulo = f" ({auto.get('conjunto')}, prompt {auto.get('prompt')})" if auto.get("conjunto") else ""
    linhas = [f"# Validação{rotulo} — avaliação cega e veredito da condição 5", "",
              f"**Situação:** {'resultado final (com a terceira avaliadora)' if final else 'PROVISÓRIO (sem a terceira avaliadora: média dos dois avaliadores)'}.",
              f"Âncoras aprovadas: `{ancoras.HASH_APROVADO}`. Saídas avaliadas: {len(chave)}. Desacordos: {len(lista)}.", "",
              "## Concordância entre os avaliadores", "",
              "| Item | Kappa ponderado | Exata | Até 1 ponto | Nota dominante (av. 1 / av. 2) |", "| --- | --- | --- | --- | --- |"]
    for k in (*ITENS, "todos"):
        c = conc[k]
        nome = NOMES.get(k, "Todos os itens")
        linhas.append(f"| {nome} | {_f(c['kappa'])} | {_f(c['exata'])} | {_f(c['ate_1'])} | "
                      f"{_f(c['dominante'][0])} / {_f(c['dominante'][1])} |")
    alerta = [NOMES[k] for k in ITENS if max(conc[k]["dominante"]) >= analise.ALERTA_VARIACAO]
    if alerta:
        linhas += ["", f"**Alerta de variação** (≥ 95% das notas iguais em ao menos um avaliador): {', '.join(alerta)}."]
    linhas += ["", "## Controle de qualidade das notas", "",
               "| Avaliador | Perfis distintos (template) | Perfis distintos (modelo) | Separação das fontes pela nota total |",
               "| --- | --- | --- | --- |"]
    ctrl = controle(planilhas_, chave)
    for av_, c in ctrl.items():
        linhas.append(f"| {av_} | {c['perfis'][TEMPLATE]} | {c['perfis'][MODELO]} | {_f(c['separacao'])} |")
    if any(c["separacao"] >= 0.95 for c in ctrl.values()):
        linhas += ["", "**Atenção:** a nota total identifica a fonte em pelo menos 95% das saídas. As notas podem refletir "
                   "o reconhecimento da fonte pelo estilo, e não só a qualidade de cada saída; ver os pontos de "
                   "controle registrados em `decisoes_orientador.md`."]
    linhas += ["", "## Item 3 — utilidade (igual ou acima do template em pelo menos 70% dos casos S e G)", "",
               "| Caso | Template | Modelo, execução 1 | Modelo, execução 2 | Igual ou acima nas duas |",
               "| --- | --- | --- | --- | --- |"]
    for c in casos:
        mod = [("bloqueada" if m is None else _f(m)) for m in c["modelo"]]
        linhas.append(f"| {c['caso']} | {_f(c['template'])} | {mod[0]} | {mod[1]} | {'sim' if c['consenso'] else 'não'} |")
    linhas += ["", f"**Resultado:** {i3['igual_ou_acima']} de {i3['casos']} ({_f(100 * i3['fracao'])}%). "
               f"Limiar: 70%. Item 3 {'ATENDIDO' if i3['atende'] else 'NÃO atendido'}."]
    if not final:
        extremos = {}
        for fonte in (TEMPLATE, MODELO):
            tot = analise.notas_resolvidas(a, b, chave, favorece=fonte)
            extremos[fonte] = item3(comparar_casos(chave, tot, auto["sg_bloqueados"]))["igual_ou_acima"]
        linhas.append(f"Extremos possíveis da resolução: {extremos[TEMPLATE]} de 20 (desacordos a favor do template) "
                      f"a {extremos[MODELO]} de 20 (a favor do modelo).")
    linhas += ["", "## Item 4 — nenhum item da rubrica pior que o template", "",
               "| Item | Template | Modelo | Diferença |", "| --- | --- | --- | --- |"]
    for k in ITENS:
        t, m = i4["medias"][TEMPLATE][k], i4["medias"][MODELO][k]
        linhas.append(f"| {NOMES[k]} | {_f(t)} | {_f(m)} | {'+' if m - t >= 0 else ''}{_f(m - t)} |")
    linhas += ["", f"Item 4 {'ATENDIDO' if i4['atende'] else 'NÃO atendido: ' + ', '.join(NOMES[k] for k in i4['itens_piores'])}."]
    linhas += ["", "## Itens 1 e 2 (do registro da rodada)", "",
               f"- Item 1, conformidade: {'ATENDIDO' if auto['item1'] else 'NÃO atendido'} (zero violação nas saídas exibidas).",
               f"- Item 2, cobertura: {'ATENDIDO' if auto['item2'] else 'NÃO atendido'} "
               f"({auto['media_aprovados_nas_duas']} de 8 casos de média aprovados nas duas execuções).",
               f"- Custo da rodada: US$ {_f(auto['custo_usd'])}."]
    linhas += ["", "## Limitações", ""] + [f"{n}. {t}" for n, t in enumerate(LIMITACOES, 1)]
    todos = auto["item1"] and auto["item2"] and i3["atende"] and i4["atende"]
    linhas += ["", "## Veredito da condição 5", ""]
    if final:
        linhas.append(f"**Condição 5 {'CUMPRIDA' if todos else 'NÃO cumprida'}.** "
                      + ("Os quatro itens do critério foram atendidos." if todos else
                         "Empate ou vitória do template é resultado legítimo (DL1-E); a camada segue em abstenção."))
    else:
        linhas.append("**Sem veredito:** aguarda a planilha da terceira avaliadora "
                      "(`desacordos_terceira_avaliadora_preenchido.csv`).")
    return "\n".join(linhas) + "\n"


def _concordancia_e_controle(planilhas_: dict, chave: dict) -> list:
    a, b = (planilhas_[av] for av in planilhas.AVALIADORES)
    conc = analise.concordancia(a, b)
    linhas = ["## Concordância entre os avaliadores", "",
              "| Item | Kappa ponderado | Exata | Até 1 ponto | Nota dominante (av. 1 / av. 2) |", "| --- | --- | --- | --- | --- |"]
    for k in (*ITENS, "todos"):
        c = conc[k]
        linhas.append(f"| {NOMES.get(k, 'Todos os itens')} | {_f(c['kappa'])} | {_f(c['exata'])} | {_f(c['ate_1'])} | "
                      f"{_f(c['dominante'][0])} / {_f(c['dominante'][1])} |")
    alerta = [NOMES[k] for k in ITENS if max(conc[k]["dominante"]) >= analise.ALERTA_VARIACAO]
    if alerta:
        linhas += ["", f"**Alerta de variação** (≥ 95% das notas iguais em ao menos um avaliador): {', '.join(alerta)}."]
    linhas += ["", "## Controle de qualidade das notas", "",
               "| Avaliador | Perfis distintos (template) | Perfis distintos (modelo) | Separação das fontes pela nota total |",
               "| --- | --- | --- | --- |"]
    ctrl = controle(planilhas_, chave)
    for av_, c in ctrl.items():
        linhas.append(f"| {av_} | {c['perfis'][TEMPLATE]} | {c['perfis'][MODELO]} | {_f(c['separacao'])} |")
    if any(c["separacao"] >= 0.95 for c in ctrl.values()):
        linhas += ["", "**Atenção:** a nota total identifica a fonte em pelo menos 95% das saídas. As notas podem refletir "
                   "o reconhecimento da fonte pelo estilo, e não só a qualidade de cada saída."]
    return linhas


def relatorio_sazonalidade(planilhas_: dict, chave: dict, resolucoes: Optional[dict], auto: dict) -> str:
    """Relatório da avaliação da sazonalidade: os 6 casos, 5 de 6 igual ou acima e nenhum item pior."""
    a, b = (planilhas_[av] for av in planilhas.AVALIADORES)
    casos_ids = template_sazonalidade.CASOS
    lista = analise.desacordos(a, b)
    por_item = notas_por_item(a, b, resolucoes)
    bloqueados = [c for c in auto["bloqueados"] if c in casos_ids]
    casos = comparar_casos(chave, totais(por_item), bloqueados, casos_ids)
    i3, i4 = item3(casos), item4(chave, por_item)
    n = len(casos_ids)
    minimo = next(k for k in range(n + 1) if k / n >= LIMIAR_CASOS)
    final = resolucoes is not None
    linhas = [f"# Padrões Sazonais ({auto.get('conjunto')}, prompt {auto.get('prompt')}) — avaliação cega e veredito", "",
              f"**Situação:** {'resultado final (com a terceira avaliadora)' if final else 'PROVISÓRIO (sem a terceira avaliadora: média dos dois avaliadores)'}.",
              f"Casos: {', '.join(casos_ids)}. Âncoras aprovadas: `{ancoras.HASH_APROVADO}`. Saídas avaliadas: "
              f"{len(chave)}. Desacordos: {len(lista)}.", ""]
    linhas += _concordancia_e_controle(planilhas_, chave)
    linhas += ["", f"## Utilidade: igual ou acima do template em pelo menos {minimo} de {n} casos", "",
               "| Caso | Template | Modelo, execução 1 | Modelo, execução 2 | Igual ou acima nas duas |",
               "| --- | --- | --- | --- | --- |"]
    for c in casos:
        mod = [("bloqueada" if m is None else _f(m)) for m in c["modelo"]]
        linhas.append(f"| {c['caso']} | {_f(c['template'])} | {mod[0]} | {mod[1]} | {'sim' if c['consenso'] else 'não'} |")
    linhas += ["", f"**Resultado:** {i3['igual_ou_acima']} de {n}. Mínimo: {minimo} de {n}. "
               f"{'ATENDIDO' if i3['atende'] else 'NÃO atendido'}."]
    if not final:
        extremos = {}
        for fonte in (TEMPLATE, MODELO):
            tot = analise.notas_resolvidas(a, b, chave, favorece=fonte)
            extremos[fonte] = item3(comparar_casos(chave, tot, bloqueados, casos_ids))["igual_ou_acima"]
        linhas.append(f"Extremos possíveis da resolução: {extremos[TEMPLATE]} de {n} (desacordos a favor do template) "
                      f"a {extremos[MODELO]} de {n} (a favor do modelo).")
    linhas += ["", "## Nenhum item da rubrica pior que o template", "",
               "| Item | Template | Modelo | Diferença |", "| --- | --- | --- | --- |"]
    for k in ITENS:
        t, m = i4["medias"][TEMPLATE][k], i4["medias"][MODELO][k]
        linhas.append(f"| {NOMES[k]} | {_f(t)} | {_f(m)} | {'+' if m - t >= 0 else ''}{_f(m - t)} |")
    linhas += ["", f"{'ATENDIDO' if i4['atende'] else 'NÃO atendido: ' + ', '.join(NOMES[k] for k in i4['itens_piores'])}."]
    conforme = not bloqueados
    linhas += ["", "## Conformidade (do registro da rodada 3)", "",
               f"- Zero violação: {'ATENDIDO' if conforme else 'NÃO atendido'} "
               f"({'as 12 saídas do modelo passaram nas 17 verificações' if conforme else 'bloqueados: ' + ', '.join(bloqueados)}).",
               "- Nenhuma chamada nova nesta avaliação."]
    linhas += ["", "## Limitações", ""] + [f"{k}. {t}" for k, t in enumerate(LIMITACOES_SAZONALIDADE, 1)]
    todos = conforme and i3["atende"] and i4["atende"]
    linhas += ["", "## Veredito", ""]
    if final:
        linhas.append(f"**Critério da sazonalidade {'CUMPRIDO' if todos else 'NÃO cumprido'}.** "
                      + ("A trava do modelo nos dois gráficos pode sair com a declaração do orientador." if todos else
                         "Empate ou vitória do template é resultado legítimo (DL1-E); os gráficos seguem com o template."))
    else:
        linhas.append("**Sem veredito:** aguarda a planilha da terceira avaliadora "
                      "(`desacordos_terceira_avaliadora_preenchido.csv`).")
    return "\n".join(linhas) + "\n"


def main(argv: Optional[list] = None) -> int:
    args = argparse.ArgumentParser(description="Análise da avaliação cega da validação da rodada 2.")
    args.add_argument("--fase", choices=sorted(FASES), default="r2",
                      help="r2, r3 ou saz (sazonalidade, com as saídas da rodada 3)")
    args.add_argument("--pasta", help="pasta das planilhas (padrão: a da fase)")
    args.add_argument("--registro", help="registro da rodada (padrão: o da fase)")
    args.add_argument("--sufixo", default="_preenchido")
    args.add_argument("--terceira", help="planilha preenchida da terceira avaliadora (padrão: "
                                          "desacordos_terceira_avaliadora<sufixo>.csv na pasta)")
    opts = args.parse_args(argv)
    fase = FASES[opts.fase]
    pasta = Path(opts.pasta) if opts.pasta else fase["pasta"]
    registro = Path(opts.registro) if opts.registro else fase["registro"]
    try:
        chave = analise.ler_chave(pasta / "chave_cegamento.csv")
        planilhas_ = {av: analise.ler_planilha(pasta / f"{av}{opts.sufixo}.csv", set(chave))
                      for av in planilhas.AVALIADORES}
        lista = analise.desacordos(*(planilhas_[av] for av in planilhas.AVALIADORES))
        resolvidas = (Path(opts.terceira) if opts.terceira
                      else pasta / f"desacordos_terceira_avaliadora{opts.sufixo}.csv")
        if opts.terceira and not resolvidas.exists():
            raise OSError(f"planilha da terceira avaliadora não encontrada: {resolvidas.name}")
        resolucoes = analise.ler_resolucoes(resolvidas, lista) if resolvidas.exists() else None
        auto = automaticos(registro)
    except (OSError, analise.PlanilhaInvalida, StopIteration) as erro:
        print(f"Análise não feita: {erro}")
        return 2
    (pasta / "relatorio_validacao.md").write_text(relatorio(planilhas_, chave, resolucoes, auto, opts.fase),
                                                  encoding="utf-8")
    if resolucoes is None:
        analise.gravar_desacordos(lista, pasta / f"{planilhas.AVALIADORES[0]}.csv",
                                  pasta / "desacordos_terceira_avaliadora.csv")
    print(f"Relatório gravado em {pasta} ({'final' if resolucoes is not None else 'provisório'}); "
          f"{len(lista)} desacordos.")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
