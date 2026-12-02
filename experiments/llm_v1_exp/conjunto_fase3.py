"""
Conjunto de validação da rodada 3, `fase3-v1` (decisão do orientador de 02/12/2026: conjunto NOVO, sem
reutilizar o fase2-v1, que os avaliadores já viram).

Mesmo snapshot, mesma trava em 30/12/2021, mesmos ativos e mesma estrutura (12 sínteses, 8 gráficos e
8 médias). As regras, escritas antes de gerar o arquivo, afastam o conjunto tanto da calibração (fase1-v2)
quanto da validação da rodada 2 (fase2-v1):

Sínteses (S01–S12): as mesmas células (ativo × comprimento × regime) e as mesmas candidatas. De cada célula
saem: as janelas escolhidas no fase1-v2 e no fase2-v1; as candidatas que terminam no mesmo mês de qualquer
síntese desses dois conjuntos para o mesmo ativo; e as que dividem mais da metade dos pregões com a janela
da célula em qualquer um dos dois. Entre as restantes, a variação mais próxima da mediana; em empate, a mais
antiga. Sem restantes, a de menor sobreposição máxima com as duas janelas (empate: a mais antiga).

Gráficos (G01–G08): 504 pregões até o último pregão do mês anterior ao início do recorte do fase2-v1, sem
sobreposição com ele nem com o da calibração.

Médias (M01–M08), por ativo e na mesma ordem: o 3º mês de maior e o 3º de menor média; a frequência
histórica de 2016 a 2021 (mensais de jan/2016 a nov/2021, anuais de 2016 a 2021); e a comparação de 2019
(12 meses) com 2014–2018.

Nada é chamado. O arquivo é congelado com SHA-256 antes de qualquer chamada.

Uso, a partir da raiz:  python -m experiments.llm_v1_exp.conjunto_fase3 [--gravar]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from core import llm_context as lc
from core import llm_exp_context as ec
from core import llm_exp_prompts as ep
from experiments.llm_v1_exp import conjunto as cal
from experiments.llm_v1_exp import conjunto_validacao as f2
from experiments.llm_v1_exp import janelas as j
from experiments.llm_v1_exp import medias as m

ARQUIVO = Path(__file__).resolve().parent / "casos_fase3.json"
VERSAO = "fase3-v1"
# SHA-256 do arquivo congelado em 02/12/2026, antes de qualquer chamada.
HASH_CONGELADO = "a7730c14eecb6f9e4fa53a5c948d05778b59458e1787c6423ef3918f3e8a70cf"
ORDEM_DO_MES = 3
FREQUENCIA_DE = 2016
COMPARACAO_ANO = 2019
COMPARACAO_ANTERIORES = (2014, 2015, 2016, 2017, 2018)
PROMPT_V1_2_NO_CONGELAMENTO = "0d02e1612b1d"


# ---------------------------------------------------------------- sínteses

def selecionar(fechamentos: dict) -> list:
    calibracao = j.selecionar(fechamentos)
    validacao = f2.selecionar(fechamentos, calibracao)
    casos = []
    for celula, anterior in zip(calibracao, validacao):
        ativo, pregoes = celula["ativo"], j.JANELAS[celula["janela"]]
        serie = fechamentos[ativo]
        usadas = (celula["escolhida"], anterior["escolhida"])
        meses = {c["escolhida"]["fim"][:7] for lista in (calibracao, validacao) for c in lista if c["ativo"] == ativo}
        todas = [c for c in j.candidatas(serie, pregoes) if c["regime"] == celula["regime_alvo"]
                 and c["fim"] not in {u["fim"] for u in usadas}]

        def maior_sobreposicao(c):
            return max(f2._sobreposicao(c, u, serie.index) for u in usadas)
        livres = [c for c in todas if c["fim"][:7] not in meses and maior_sobreposicao(c) <= pregoes / 2]
        if livres:
            escolhida, regra = j.escolher(livres), "mediana_das_restantes"
        else:
            escolhida, regra = min(todas, key=lambda c: (maior_sobreposicao(c), c["fim"])), "menor_sobreposicao"
        escolhida = {**escolhida, "sobreposicao_maxima": maior_sobreposicao(escolhida),
                     "candidatas_livres": len(livres), "regra": regra}
        casos.append({**celula, "escolhida": escolhida})
    return casos


def casos_sintese(fechamentos: dict) -> list:
    casos = []
    for n, c in enumerate(selecionar(fechamentos), 1):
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
    """504 pregões até o último pregão do mês anterior ao início do recorte do fase2-v1."""
    inicio_f2 = pd.Timestamp(f2.janela_grafico(fechamento)["inicio"])
    antes = fechamento.index[fechamento.index < inicio_f2.replace(day=1)]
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

ORDINAIS = {3: ("terceira maior", "terceira menor")}


def sazonalidade(ativo: str, mensais: pd.Series) -> list:
    por_mes = {k: mensais[mensais.index.month == k] for k in range(1, 13)}
    por_mes = {k: v for k, v in por_mes.items() if len(v) >= m.MINIMO_OBSERVACOES_MES}
    medias = {k: float(v.mean()) for k, v in por_mes.items()}
    desvios = {k: float(v.std(ddof=1)) for k, v in por_mes.items()}
    maiores = sorted(medias, key=lambda k: (-medias[k], desvios[k], k))
    menores = sorted(medias, key=lambda k: (medias[k], desvios[k], k))
    i = ORDEM_DO_MES - 1
    return [{"ativo": ativo, "tipo": "sazonalidade", "escolha": escolha, "mes": mes,
             "periodo": f"{por_mes[mes].index.min().year}-{por_mes[mes].index.max().year}", **m._resumo(por_mes[mes])}
            for escolha, mes in (("terceira_maior_media", maiores[i]), ("terceira_menor_media", menores[i]))]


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
        ordem = ORDINAIS[ORDEM_DO_MES][0 if c["escolha"].startswith("terceira_maior") else 1]
        contexto["historical"]["notes"] = [
            f"Mês de calendário: {cal.MESES[c['mes']]}, o de {ordem} média mensal entre os meses elegíveis."]
        return contexto
    if c["tipo"] == "frequencia_historica":
        return cal._contexto_media(c, mensais[mensais.index.year >= FREQUENCIA_DE])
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
        freq = m.frequencia(ativo, mensais[mensais.index.year >= FREQUENCIA_DE], anuais[anuais.index >= FREQUENCIA_DE])
        for c in sazonalidade(ativo, mensais) + [freq, comparacao(ativo, mensais, anuais)]:
            n += 1
            casos.append({"id": f"M{n:02d}", "bloco": "media", "ativo": ativo, "tipo": c["tipo"],
                          "metadados": c, "contexto": _contexto_media(c, mensais)})
    return casos


# ---------------------------------------------------------------- conjunto

def parametros() -> dict:
    return {
        "base": "decisão do orientador de 02/12/2026: conjunto novo, mesmo snapshot, outras janelas",
        "snapshot": "snap-20261108-01 (CSV ajustado, hash conferido pelo manifesto)",
        "trava_temporal": j.TRAVA_TEMPORAL,
        "ativos": list(j.ATIVOS),
        "conjuntos_anteriores": {cal.VERSAO: cal.HASH_CONGELADO, f2.VERSAO: f2.HASH_CONGELADO},
        "sinteses": "mesmas células; exclui as janelas, os meses de fim e as sobreposições acima da metade do "
                    "fase1-v2 e do fase2-v1; mediana das restantes; sem restantes, a de menor sobreposição máxima",
        "graficos": "504 pregões até o último pregão do mês anterior ao início do recorte do fase2-v1",
        "medias": {"sazonalidade": "3º maior e 3º menor mês", "frequencia": f"{FREQUENCIA_DE} a 2021",
                   "comparacao": f"{COMPARACAO_ANO} contra {COMPARACAO_ANTERIORES[0]}–{COMPARACAO_ANTERIORES[-1]}"},
        "parametros_de_calculo": cal.PARAMETROS_DE_CALCULO,
        # Hash do v1.2 no momento do congelamento (iteração 1 da calibração); fixo, para o arquivo continuar
        # regenerável depois que o prompt mudou na iteração 2 (cfa583aab8f6).
        "protocolo_de_referencia": {"prompt_v1_2": PROMPT_V1_2_NO_CONGELAMENTO,
                                    "esquema": ep.schema_hash(), "textos_fixos": ep.fixed_text_hashes()["conjunto"]},
        "uso": "só validação da rodada 3, uma única vez, com o prompt já congelado; nunca para ajustar o prompt",
    }


def montar(fechamentos: dict) -> dict:
    casos = casos_sintese(fechamentos) + casos_grafico(fechamentos) + casos_media(fechamentos)
    return {"versao": VERSAO, "parametros": parametros(), "casos": casos, "adversariais": [], "controles": []}


def conferir(conjunto: dict, anteriores: list) -> list:
    """Mesmas conferências do fase2-v1, contra cada conjunto anterior."""
    problemas = []
    for anterior in anteriores:
        problemas += [p for p in f2.conferir(conjunto, anterior) if p not in problemas]
    return problemas


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Gera ou confere o conjunto de validação fase3-v1.")
    parser.add_argument("--gravar", action="store_true", help="grava o arquivo (só antes do congelamento)")
    args = parser.parse_args(argv)
    from experiments.llm_v1_exp import rodada, validacao
    fechamentos = {a: j.carregar_fechamento(a) for a in j.ATIVOS}
    conjunto = montar(fechamentos)
    problemas = conferir(conjunto, [rodada.carregar_conjunto(), validacao.carregar_conjunto()])
    for p in problemas:
        print(f"PROBLEMA: {p}")
    conteudo = cal.serializar(conjunto)
    if args.gravar and not problemas:
        ARQUIVO.write_bytes(conteudo)
    igual = ARQUIVO.exists() and ARQUIVO.read_bytes() == conteudo
    sha = hashlib.sha256(conteudo).hexdigest()
    print(f"sha256 {sha} | arquivo {'igual' if igual else 'DIFERENTE'} | congelado {'sim' if sha == HASH_CONGELADO else 'não'}")
    return 0 if igual and not problemas else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
