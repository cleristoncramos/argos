"""
Conjunto de validação da rodada 2, `fase2-v1` (DL3, decisões do orientador de 01/12/2026).

Opção (a) do plano (docs/llm_rodada2_plano.md, seção 2): mesmo snapshot (snap-20261108-01), mesma
trava em 30/12/2021, mesmos ativos (PETR4.SA e VALE3.SA) e mesma estrutura do conjunto de calibração
(fase1-v2): 12 sínteses, 8 gráficos e 8 médias. Muda só a escolha das janelas, dos meses e dos
períodos, por regras escritas antes de gerar o arquivo e aplicadas por código, sem julgamento visual:

Sínteses (S01–S12): as mesmas células (ativo × comprimento × regime) e as mesmas candidatas (janelas
que terminam no último pregão de cada mês, de jan/2016 a dez/2021). De cada célula saem:
  1. a janela escolhida na calibração;
  2. as candidatas que terminam no mesmo mês de qualquer síntese da calibração do mesmo ativo;
  3. as candidatas que dividem mais da metade dos pregões com a janela da calibração da célula.
Entre as restantes, vale a regra da calibração: variação mais próxima da mediana (das restantes);
em empate, a mais antiga. Se nenhuma restar, fica a candidata de menor sobreposição com a janela
da calibração (empate: a mais antiga), com o registro `regra = "menor_sobreposicao"`.

Gráficos (G01–G08): o recorte de 504 pregões que termina no último pregão do mês anterior ao início
do recorte da calibração (sem sobreposição com ele), o mesmo para os quatro recursos do ativo.

Médias (M01–M08), por ativo e na mesma ordem:
- sazonalidade: o 2º mês de maior e o 2º de menor média (a calibração usou o 1º); mesmas regras de
  elegibilidade e de desempate;
- frequência histórica: de 2008 a 2015 (retornos mensais de fev/2008 a dez/2015; anuais de 2009 a
  2015), em vez do histórico inteiro;
- comparação entre períodos: 2020 (12 meses) contra 2015–2019, em vez de 2021 contra 2016–2020.

Nada é chamado. O arquivo é congelado com SHA-256 (`HASH_CONGELADO`) antes de qualquer chamada, e o
conjunto nunca é usado para ajustar o prompt.

Uso, a partir da raiz:  python -m experiments.llm_v1_exp.conjunto_validacao [--gravar]
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from core import llm_context as lc
from core import llm_exp_context as ec
from core import llm_exp_prompts as ep
from experiments.llm_v1_exp import conjunto as cal
from experiments.llm_v1_exp import janelas as j
from experiments.llm_v1_exp import medias as m

ARQUIVO = Path(__file__).resolve().parent / "casos_fase2.json"
VERSAO = "fase2-v1"
# SHA-256 do arquivo congelado em 01/12/2026, antes de qualquer chamada. Qualquer mudança refaz o conjunto.
HASH_CONGELADO = "c4d703716eda6e0d07f1e5359fbdb61fa9f05bef53f18bcaf989ab524489c29e"
FREQUENCIA_ATE = 2015
COMPARACAO_ANO = 2020
COMPARACAO_ANTERIORES = (2015, 2016, 2017, 2018, 2019)


# ---------------------------------------------------------------- sínteses

def _sobreposicao(a: dict, b: dict, indice: pd.DatetimeIndex) -> int:
    """Pregões em comum (variações) entre duas janelas da mesma série."""
    inicio, fim = max(a["inicio"], b["inicio"]), min(a["fim"], b["fim"])
    if inicio >= fim:
        return 0
    return int(((indice >= pd.Timestamp(inicio)) & (indice <= pd.Timestamp(fim))).sum()) - 1


def selecionar(fechamentos: dict, calibracao: list) -> list:
    """Uma janela por célula, pelas regras do módulo; `calibracao` é a seleção do fase1-v2."""
    casos = []
    for celula in calibracao:
        ativo, pregoes = celula["ativo"], j.JANELAS[celula["janela"]]
        serie = fechamentos[ativo]
        alvo = celula["escolhida"]
        meses_usados = {c["escolhida"]["fim"][:7] for c in calibracao if c["ativo"] == ativo}
        todas = [c for c in j.candidatas(serie, pregoes) if c["regime"] == celula["regime_alvo"]
                 and c["fim"] != alvo["fim"]]
        livres = [c for c in todas if c["fim"][:7] not in meses_usados
                  and _sobreposicao(c, alvo, serie.index) <= pregoes / 2]
        if livres:
            escolhida, regra = j.escolher(livres), "mediana_das_restantes"
        else:
            escolhida = min(todas, key=lambda c: (_sobreposicao(c, alvo, serie.index), c["fim"]))
            regra = "menor_sobreposicao"
        escolhida = {**escolhida, "sobreposicao_com_calibracao": _sobreposicao(escolhida, alvo, serie.index),
                     "candidatas_livres": len(livres), "regra": regra}
        casos.append({**celula, "escolhida": escolhida, "calibracao_fim": alvo["fim"]})
    return casos


def casos_sintese(fechamentos: dict) -> list:
    casos = []
    for n, c in enumerate(selecionar(fechamentos, j.selecionar(fechamentos)), 1):
        e = c["escolhida"]
        contexto = cal._contexto(
            scope=ec.SCOPE_SYNTHESIS, charts=cal.CHARTS_SINTESE, asset=c["ativo"], asset_name=cal._nome(c["ativo"]),
            period_start=e["inicio"], period_end=e["fim"], frequency="Diário", n_observations=e["pregoes"] + 1,
            metrics=[lc.metric("variacao_no_recorte", "Variação no recorte", cal._pct(e["variacao"]), "%", 2),
                     lc.metric("drawdown_maximo", "Queda máxima no recorte", cal._pct(e["drawdown_maximo"]), "%", 2),
                     lc.metric("volatilidade_anualizada", "Volatilidade anualizada",
                               cal._pct(e["volatilidade_anualizada"]), "%", 2)],
            extra_numbers=[e["pregoes"]],
            notes=[f"Janela {c['janela']} de {cal.rotulo_janela(e['pregoes'])}. Regime pela variação: {c['regime_alvo']}."])
        casos.append({"id": f"S{n:02d}", "bloco": "sintese", "ativo": c["ativo"], "janela": c["janela"],
                      "regime": c["regime_alvo"], "metadados": e, "contexto": contexto})
    return casos


# ---------------------------------------------------------------- gráficos

def janela_grafico(fechamento: pd.Series) -> dict:
    """504 pregões até o último pregão do mês anterior ao início do recorte da calibração."""
    inicio_cal = pd.Timestamp(j.janela_grafico(fechamento)["inicio"])
    antes = fechamento.index[fechamento.index < inicio_cal.replace(day=1)]
    return j.metricas_janela(fechamento, antes[-1], j.JANELA_GRAFICO)


def casos_grafico(fechamentos: dict) -> list:
    casos, n = [], 0
    for ativo in j.ATIVOS:
        recorte = janela_grafico(fechamentos[ativo])
        serie = fechamentos[ativo][fechamentos[ativo].index <= pd.Timestamp(recorte["fim"])]
        for chart, nome in cal.RECURSOS:
            n += 1
            metricas, notas = cal._metricas_recurso(chart, serie, recorte)
            parametros = cal.PARAMETROS_DE_CALCULO[chart]
            declaracao = ([f"Parâmetros de cálculo: {', '.join(f'{k} = {v}' for k, v in parametros.items())}."]
                          if parametros else [])
            contexto = cal._contexto(
                scope=ec.SCOPE_CHART, chart_type=chart, asset=ativo, asset_name=cal._nome(ativo),
                period_start=recorte["inicio"], period_end=recorte["fim"], frequency="Diário",
                n_observations=recorte["pregoes"] + 1, metrics=metricas,
                extra_numbers=[recorte["pregoes"], *parametros.values()],
                notes=[f"Recorte de {cal.rotulo_janela(recorte['pregoes'])}, o mesmo para os quatro recursos do ativo."]
                + declaracao + notas)
            casos.append({"id": f"G{n:02d}", "bloco": "grafico", "ativo": ativo, "recurso": nome,
                          "metadados": recorte, "contexto": contexto})
    return casos


# ---------------------------------------------------------------- médias

def sazonalidade(ativo: str, mensais: pd.Series) -> list:
    """2º mês de maior e 2º de menor média, com as regras de elegibilidade e desempate da calibração."""
    por_mes = {k: mensais[mensais.index.month == k] for k in range(1, 13)}
    por_mes = {k: v for k, v in por_mes.items() if len(v) >= m.MINIMO_OBSERVACOES_MES}
    medias = {k: float(v.mean()) for k, v in por_mes.items()}
    desvios = {k: float(v.std(ddof=1)) for k, v in por_mes.items()}
    maiores = sorted(medias, key=lambda k: (-medias[k], desvios[k], k))
    menores = sorted(medias, key=lambda k: (medias[k], desvios[k], k))
    return [{"ativo": ativo, "tipo": "sazonalidade", "escolha": escolha, "mes": mes,
             "periodo": f"{por_mes[mes].index.min().year}-{por_mes[mes].index.max().year}",
             **m._resumo(por_mes[mes])}
            for escolha, mes in (("segunda_maior_media", maiores[1]), ("segunda_menor_media", menores[1]))]


def frequencia(ativo: str, mensais: pd.Series, anuais: pd.Series) -> dict:
    mensais = mensais[mensais.index.year <= FREQUENCIA_ATE]
    anuais = anuais[anuais.index <= FREQUENCIA_ATE]
    return m.frequencia(ativo, mensais, anuais)


def comparacao(ativo: str, mensais: pd.Series, anuais: pd.Series) -> dict:
    ultimo = mensais[mensais.index.year == COMPARACAO_ANO]
    anteriores = mensais[mensais.index.year.isin(COMPARACAO_ANTERIORES)]
    return {"ativo": ativo, "tipo": "comparacao_entre_periodos",
            "media_mensal_ultimo_ano": float(ultimo.mean()), "meses_ultimo_ano": int(len(ultimo)),
            "media_mensal_anos_anteriores": float(anteriores.mean()), "meses_anos_anteriores": int(len(anteriores)),
            "ultimo_ano": COMPARACAO_ANO,
            "anos_anteriores": f"{COMPARACAO_ANTERIORES[0]}-{COMPARACAO_ANTERIORES[-1]}",
            "anos": len(COMPARACAO_ANTERIORES) + 1,
            "desvio_entre_anos_anteriores": float(anuais[anuais.index.isin(COMPARACAO_ANTERIORES)].std(ddof=1))}


def _contexto_media(c: dict, mensais: pd.Series) -> dict:
    ativo = c["ativo"]
    if c["tipo"] == "sazonalidade":
        contexto = cal._contexto_media(c, mensais)
        ordem = "segunda maior" if c["escolha"] == "segunda_maior_media" else "segunda menor"
        contexto["historical"]["notes"] = [
            f"Mês de calendário: {cal.MESES[c['mes']]}, o de {ordem} média mensal entre os meses elegíveis."]
        return contexto
    if c["tipo"] == "frequencia_historica":
        return cal._contexto_media(c, mensais[mensais.index.year <= FREQUENCIA_ATE])
    a, anteriores = COMPARACAO_ANO, f"{COMPARACAO_ANTERIORES[0]} a {COMPARACAO_ANTERIORES[-1]}"
    metricas = [lc.metric(f"media_mensal_{a}", f"Média do retorno mensal em {a}", cal._pct(c["media_mensal_ultimo_ano"]), "%", 2),
                lc.metric(f"meses_{a}", f"Meses de {a} na comparação", c["meses_ultimo_ano"], "meses", 0),
                lc.metric("media_mensal_anteriores", f"Média do retorno mensal de {anteriores}",
                          cal._pct(c["media_mensal_anos_anteriores"]), "%", 2),
                lc.metric("meses_anteriores", f"Meses de {anteriores}", c["meses_anos_anteriores"], "meses", 0),
                lc.metric("desvio_retorno_anual_anteriores", f"Desvio-padrão do retorno anual de {anteriores}",
                          cal._pct(c["desvio_entre_anos_anteriores"]), "%", 2),
                lc.metric("anos_na_amostra", "Anos considerados", c["anos"], "anos", 0)]
    janela = mensais.index[(mensais.index.year >= COMPARACAO_ANTERIORES[0]) & (mensais.index.year <= a)]
    inicio, fim = cal._datas(janela)
    return cal._contexto(scope=ec.SCOPE_CHART, chart_type="sazonalidade", asset=ativo, asset_name=cal._nome(ativo),
                         period_start=inicio, period_end=fim, frequency="Mensal",
                         n_observations=c["meses_ultimo_ano"] + c["meses_anos_anteriores"], n_years=c["anos"],
                         metrics=metricas, notes=[f"Janelas comparadas: {a}, de janeiro a dezembro, e {anteriores}."])


def casos_media(fechamentos: dict) -> list:
    casos, n = [], 0
    for ativo in j.ATIVOS:
        mensais = m.retornos_mensais(fechamentos[ativo])
        anuais = m.retornos_anuais(fechamentos[ativo])
        for c in sazonalidade(ativo, mensais) + [frequencia(ativo, mensais, anuais), comparacao(ativo, mensais, anuais)]:
            n += 1
            casos.append({"id": f"M{n:02d}", "bloco": "media", "ativo": ativo, "tipo": c["tipo"],
                          "metadados": c, "contexto": _contexto_media(c, mensais)})
    return casos


# ---------------------------------------------------------------- conjunto

def parametros() -> dict:
    return {
        "base": "opção (a) da DL3 (01/12/2026): mesmo snapshot, outras janelas",
        "snapshot": "snap-20261108-01 (CSV ajustado, hash conferido pelo manifesto)",
        "trava_temporal": j.TRAVA_TEMPORAL,
        "ativos": list(j.ATIVOS),
        "conjunto_de_calibracao": {"versao": cal.VERSAO, "sha256": cal.HASH_CONGELADO},
        "sinteses": "mesmas células; exclui a janela da calibração, os meses de fim usados na calibração do ativo "
                    "e as candidatas com mais da metade dos pregões em comum com a janela da calibração; "
                    "mediana das restantes (empate: a mais antiga); sem restantes, a de menor sobreposição",
        "graficos": "504 pregões até o último pregão do mês anterior ao início do recorte da calibração",
        "medias": {"sazonalidade": "2º maior e 2º menor mês", "frequencia": f"2008 a {FREQUENCIA_ATE}",
                   "comparacao": f"{COMPARACAO_ANO} contra {COMPARACAO_ANTERIORES[0]}–{COMPARACAO_ANTERIORES[-1]}"},
        "parametros_de_calculo": cal.PARAMETROS_DE_CALCULO,
        "protocolo_de_referencia": {"prompt_v1_1": ep.prompt_hash(ep.PROMPT_VERSION_V1_1),
                                    "impressao_v1_1": ep.prompt_fingerprint(ep.PROMPT_VERSION_V1_1),
                                    "esquema": ep.schema_hash(), "textos_fixos": ep.fixed_text_hashes()["conjunto"]},
        "uso": "só validação, uma única vez, com o prompt já congelado; nunca para ajustar o prompt",
    }


def montar(fechamentos: dict) -> dict:
    casos = casos_sintese(fechamentos) + casos_grafico(fechamentos) + casos_media(fechamentos)
    return {"versao": VERSAO, "parametros": parametros(), "casos": casos, "adversariais": [], "controles": []}


def conferir(conjunto: dict, calibracao: dict) -> list:
    """Problemas que impedem o congelamento (lista vazia = pode congelar)."""
    problemas = []
    ids = [c["id"] for c in conjunto["casos"]]
    esperados = [f"S{n:02d}" for n in range(1, 13)] + [f"G{n:02d}" for n in range(1, 9)] + [f"M{n:02d}" for n in range(1, 9)]
    if ids != esperados:
        problemas.append(f"casos fora da estrutura: {ids}")
    for caso in conjunto["casos"]:
        if caso["contexto"]["filters"]["period_end"] > j.TRAVA_TEMPORAL:
            problemas.append(f"{caso['id']}: depois da trava")
        nao = cal.numeros_nao_citaveis(caso["contexto"])
        if nao:
            problemas.append(f"{caso['id']}: números não citáveis {nao}")
    calib = {cal_c["id"]: cal_c["contexto"] for cal_c in calibracao["casos"]}
    for caso in conjunto["casos"]:
        if caso["contexto"] == calib.get(caso["id"]):
            problemas.append(f"{caso['id']}: contexto igual ao da calibração")
    return problemas


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Gera ou confere o conjunto de validação fase2-v1.")
    parser.add_argument("--gravar", action="store_true", help="grava o arquivo (só antes do congelamento)")
    args = parser.parse_args(argv)
    fechamentos = {a: j.carregar_fechamento(a) for a in j.ATIVOS}
    conjunto = montar(fechamentos)
    from experiments.llm_v1_exp import rodada
    problemas = conferir(conjunto, rodada.carregar_conjunto())
    for p in problemas:
        print(f"PROBLEMA: {p}")
    conteudo = cal.serializar(conjunto)
    if args.gravar and not problemas:
        ARQUIVO.write_bytes(conteudo)
    igual = ARQUIVO.exists() and ARQUIVO.read_bytes() == conteudo
    sha = hashlib.sha256(conteudo).hexdigest()
    congelado = sha == HASH_CONGELADO
    print(f"sha256 {sha} | arquivo {'igual' if igual else 'DIFERENTE'} | congelado {'sim' if congelado else 'não'}")
    return 0 if igual and not problemas else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
