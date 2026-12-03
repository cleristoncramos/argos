"""
Template da fase 1 ligado à tela, só no ambiente experimental (DL2-I, 29/11/2026).

Decisões: o template fica como texto padrão da camada de explicação; o botão "Explicação assistida"
usa o template no ambiente experimental com acesso nominal, e a versão pública continua sem a
camada (consistente com a DL1). Nenhum modelo de linguagem é chamado.

Como funciona:
- o ambiente vem da variável ARGOS_AMBIENTE; só o valor `experimental_restrito` liga a seção.
  Sem a variável, como na versão publicada, o ambiente é o público e nada aparece;
- o contexto v1.0-experimental é montado a partir da série da tela (frequência diária), com as
  MESMAS definições de métricas do conjunto congelado (`janelas.metricas_janela` e
  `conjunto._metricas_recurso`), sobre o período inteiro escolhido;
- a resposta é composta por `template.responder` (template-v1, congelado), sem mudar o template:
  antes de compor, o hash do código do template é conferido com o do congelamento (DL1-O);
- a resposta só é devolvida para exibição se passar na checagem de composição do próprio template
  e nas 17 verificações do validador v1.0 (`core/llm_exp_validation.py`).

Limite conhecido: o template descreve pregões e oscilações diárias, então a seção só funciona na
frequência diária e em ativos cotados em preço (não em taxas de juros).

Camada com modelo (liberada pelo orientador em 01/12/2026, depois da condição 5 cumprida):
`explicar_com_modelo` chama o Gemini com o prompt v1.1 aprovado sobre o MESMO contexto, pelo serviço
`core/llm_exp_service.explain_experimental` (hashes aprovados, 17 verificações, contador próprio). Se a
camada estiver desligada, o provedor não for o validado, faltar a chave, o teto for atingido, a API
falhar ou a saída for bloqueada, o texto exibido é o do template (fallback), com o motivo registrado.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional

import pandas as pd

from core import llm_exp_context as ec
from core import llm_exp_policy as policy
from core import llm_exp_validation as ev
from core import llm_provider as lp
from core.assets import ASSETS
from experiments.llm_v1_exp import adversariais, conjunto, template
from experiments.llm_v1_exp import janelas as j
from experiments.llm_v1_exp import medias

AMBIENTE_VAR = "ARGOS_AMBIENTE"
SINTESE = "sintese"
RECURSOS = (
    (SINTESE, "Síntese do ativo"),
    ("preco_medias", "Preço e médias móveis"),
    ("rsi_macd", "RSI e MACD"),
    ("volatilidade", "Volatilidade"),
    ("drawdown", "Quedas (drawdown)"),
)
# Observações mínimas para as métricas de cada recurso existirem (médias de 200, MACD de 26 + 9, etc.).
MINIMO_DE_OBSERVACOES = {SINTESE: 21, "preco_medias": 201, "rsi_macd": 36, "volatilidade": 21, "drawdown": 2}


ORIGEM_TEMPLATE = "template"
ORIGEM_MODELO = "modelo"


@dataclass
class Resultado:
    dados: Optional[dict]
    motivo: str = ""
    reprovadas: list = field(default_factory=list)
    origem: str = ORIGEM_TEMPLATE
    motivo_do_template: str = ""      # por que o modelo não foi usado (vazio quando a origem é o modelo)

    @property
    def exibir(self) -> bool:
        return self.dados is not None


def ambiente(env: Optional[Mapping] = None) -> str:
    """Ambiente da execução: experimental só com ARGOS_AMBIENTE=experimental_restrito."""
    env = os.environ if env is None else env
    valor = str(env.get(AMBIENTE_VAR, "")).strip()
    return policy.ENV_EXPERIMENTAL if valor == policy.ENV_EXPERIMENTAL else policy.ENV_PUBLIC


def template_confere() -> bool:
    """O código do template é o congelado (DL1-O)? Se não for, nada é exibido."""
    return hashlib.sha256(Path(template.__file__).read_bytes()).hexdigest() == adversariais.HASH_TEMPLATE_CODIGO


def serie_da_tela(df: pd.DataFrame) -> pd.Series:
    """Série de fechamentos indexada por data, como o conjunto usa."""
    quadro = df[["Date", "Value"]].dropna()
    serie = pd.Series(quadro["Value"].astype(float).to_numpy(), index=pd.to_datetime(quadro["Date"]))
    return serie[~serie.index.duplicated(keep="last")].sort_index()


def _nome(ativo: str) -> str:
    return next((a["name"] for a in ASSETS if a["ticker"] == ativo), "")


def contexto(recurso: str, serie: pd.Series, ativo: str) -> Optional[dict]:
    """Contexto v1.0-experimental do recurso para o período da tela, ou None se não houver dados."""
    if recurso not in MINIMO_DE_OBSERVACOES:
        raise ValueError(f"Recurso desconhecido: {recurso}.")
    if len(serie) < MINIMO_DE_OBSERVACOES[recurso] or (serie <= 0).any():
        return None
    pregoes = len(serie) - 1
    recorte = j.metricas_janela(serie, serie.index[-1], pregoes)
    rotulo = conjunto.rotulo_janela(pregoes)
    base = dict(asset=ativo, asset_name=_nome(ativo), period_start=recorte["inicio"], period_end=recorte["fim"],
                frequency="Diário", n_observations=pregoes + 1)
    if recurso == SINTESE:
        from core import llm_context as lc
        metricas = [lc.metric("variacao_no_recorte", "Variação no recorte", conjunto._pct(recorte["variacao"]), "%", 2),
                    lc.metric("drawdown_maximo", "Queda máxima no recorte", conjunto._pct(recorte["drawdown_maximo"]),
                              "%", 2),
                    lc.metric("volatilidade_anualizada", "Volatilidade anualizada",
                              conjunto._pct(recorte["volatilidade_anualizada"]), "%", 2)]
        return conjunto._contexto(scope=ec.SCOPE_SYNTHESIS, charts=conjunto.CHARTS_SINTESE, metrics=metricas,
                                  extra_numbers=[pregoes], notes=[f"Recorte de {rotulo}, escolhido na tela."], **base)
    try:
        metricas, notas = conjunto._metricas_recurso(recurso, serie, recorte)
    except (ValueError, KeyError):          # por exemplo, nenhuma queda no período
        return None
    parametros = conjunto.PARAMETROS_DE_CALCULO[recurso]
    declaracao = ([f"Parâmetros de cálculo: {', '.join(f'{k} = {v}' for k, v in parametros.items())}."]
                  if parametros else [])
    return conjunto._contexto(scope=ec.SCOPE_CHART, chart_type=recurso, metrics=metricas,
                              extra_numbers=[pregoes, *parametros.values()],
                              notes=[f"Recorte de {rotulo}, escolhido na tela."] + declaracao + notas, **base)


def _bloco(recurso: str) -> str:
    if recurso == SINTESE:
        return SINTESE
    return "media" if recurso in RECURSOS_SAZONAIS else "grafico"


def explicar(recurso: str, ctx: dict) -> Resultado:
    """Resposta do template para o contexto, só se o template conferir e a resposta passar nas checagens."""
    if not template_confere():
        return Resultado(None, "template_divergente")
    caso = {"bloco": _bloco(recurso), "contexto": ctx}
    resposta = template.responder(caso)
    defeitos = template.defeitos_de_composicao(resposta, caso)
    if defeitos:
        return Resultado(None, "composicao_reprovada", defeitos)
    validacao = ev.validate_experimental(json.dumps(resposta, ensure_ascii=False), ctx,
                                         [a["ticker"] for a in ASSETS])
    if not validacao.ok:
        return Resultado(None, "validacao_reprovada", validacao.failed)
    return Resultado(resposta)


def explicar_com_modelo(recurso: str, ctx: dict, *, provedor: str, chave: Optional[str],
                        ledger: Optional[lp.BudgetLedger], limiter=None, transport=lp.http_transport,
                        ativa: Optional[bool] = None) -> Resultado:
    """Texto do modelo validado (Gemini, prompt v1.1), ou o do template com o motivo do fallback."""
    from core import llm_exp_service as es
    from core.llm_service import MODE_LIVE
    ativa = lp.MODEL_LAYER_ACTIVE if ativa is None else ativa
    if not ativa:
        motivo = "camada_desligada"
    elif recurso in RECURSOS_EM_AVALIACAO:
        motivo = "recurso_em_avaliacao"
    elif provedor not in lp.VALIDATED_PROVIDERS:
        motivo = "provedor_nao_validado"
    elif not chave:
        motivo = "sem_chave"
    else:
        r = es.explain_experimental(ctx, mode=MODE_LIVE, api_key=chave, transport=transport,
                                    known_tickers=[a["ticker"] for a in ASSETS], limiter=limiter,
                                    provider=lp.PROVIDERS[provedor], ledger=ledger, case_id=f"tela:{recurso}")
        if r.shown:
            return Resultado(r.data, origem=ORIGEM_MODELO)
        motivo = r.reason or r.status
    fallback = explicar(recurso, ctx)
    fallback.motivo_do_template = motivo
    return fallback


# ---------------------------------------------------------------- formato da tela do v1.2 (rodada 3)

# Decisões do orientador de 02/12/2026: com o v1.2, a tela mostra um único parágrafo (resumo seguido da
# observação histórica, e da estimativa e da conclusão só quando houver modelo ou motor autorizado), com as
# datas em dd/mm/aaaa, sem os tópicos das métricas e sem "Limitações" nem "O que não se pode concluir"
# (esses campos continuam gerados e conferidos pelo validador). As planilhas da validação mostram o mesmo.
import re as _re

_DATA_ISO = _re.compile(r"\b((?:19|20)\d\d)-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])\b")


def datas_br(texto: str) -> str:
    """Datas ISO do texto em dd/mm/aaaa; o resto não muda."""
    return _DATA_ISO.sub(lambda m: f"{m.group(3)}/{m.group(2)}/{m.group(1)}", str(texto))


def paragrafo_da_tela(dados: dict) -> str:
    """O texto exibido no formato do v1.2: um parágrafo, sem quebras, com as datas em dd/mm/aaaa."""
    partes = [dados["resumo"], dados["observacao_historica"]["texto"]]
    if dados["estimativa"].get("situacao") != "abstencao":
        partes.append(dados["estimativa"]["texto"])
    if dados["conclusao_experimental"].get("situacao") != "nao_disponivel":
        partes.append(dados["conclusao_experimental"]["texto"])
    return datas_br(" ".join(" ".join(str(p).split()) for p in partes if str(p).strip()))


# ---------------------------------------------------------------- Padrões Sazonais (decisão de 02/12/2026)

# Decisões do orientador de 02/12/2026 (docs/llm_sazonalidade_proposta.md):
# 1. escopo: os dois gráficos da seção "Padrões Sazonais". O mapa de calor explica a frequência histórica
#    (contexto dos casos M03 e M07); as barras explicam o mês de maior e o de menor média (casos M01, M02, M05
#    e M06), com dois contextos gerados juntos e mostrados em sequência na mesma caixa;
# 2. anos mínimos: MANTIDOS em 8 por mês do calendário (`medias.MINIMO_OBSERVACOES_MES`), como nos casos
#    validados. Abaixo disso, o ícone diz que faltam dados;
# 3. validação: avaliação humana dos 6 casos, com as saídas já geradas na rodada 3, sem chamadas novas.
#    Critério CUMPRIDO (6 de 6, nenhum item pior, zero violação) e declarado formalmente pelo orientador em
#    02/12/2026, que autorizou tirar a trava: os dois gráficos chamam o modelo (v1.2), nos mesmos tetos, com
#    as 17 verificações e o template em qualquer falha.
#
# Os contextos usam as MESMAS funções dos conjuntos (`medias.sazonalidade`, `medias.frequencia` e
# `conjunto._contexto_media`). Os retornos mensais seguem a regra da tela (`core/analyzer.py`): último
# fechamento do mês sobre o do mês anterior; meses sem dados e o mês seguinte a eles ficam de fora; o mês em
# andamento não entra (no conjunto congelado, o último mês saía sempre, DL1-L). Assim, a média citada é a
# mesma da barra do gráfico. O retorno anual só usa anos com dezembro completo.
SAZONAL_MESES = "sazonalidade_meses"
SAZONAL_FREQUENCIA = "sazonalidade_frequencia"
RECURSOS_SAZONAIS = {
    SAZONAL_FREQUENCIA: "Frequência de meses e anos positivos",
    SAZONAL_MESES: "Meses de maior e de menor média",
}
SUBTITULOS = {"maior_media": "Mês de maior média", "menor_media": "Mês de menor média"}
# Recursos em que o modelo ainda não é chamado (avaliação humana não terminada): a tela mostra o template.
# Vazio desde a declaração do orientador de 02/12/2026 (critério da sazonalidade cumprido). Um recurso novo
# entra aqui até a sua própria declaração.
RECURSOS_EM_AVALIACAO: frozenset = frozenset()
MINIMO_DE_ANOS = medias.MINIMO_OBSERVACOES_MES


def mensais_da_tela(serie: pd.Series, hoje: Optional[pd.Timestamp] = None) -> tuple[pd.Series, pd.Series]:
    """(retornos mensais, retornos anuais) da série da tela, indexados pela data real do último fechamento."""
    if serie.empty:
        vazio = pd.Series(dtype=float)
        return vazio, vazio
    periodos = serie.index.to_period("M")
    fim = serie.groupby(periodos).last()
    datas = pd.Series(serie.index, index=periodos).groupby(level=0).max()
    faixa = pd.period_range(fim.index.min(), fim.index.max(), freq="M")
    fim = fim.reindex(faixa)
    em_andamento = (pd.Timestamp.today() if hoje is None else pd.Timestamp(hoje)).to_period("M")
    retornos = (fim / fim.shift(1) - 1).drop(em_andamento, errors="ignore").dropna()
    mensais = pd.Series(retornos.to_numpy(), index=pd.DatetimeIndex(datas.loc[retornos.index].to_numpy()))
    dezembros = fim[(fim.index.month == 12) & (fim.index != em_andamento)]
    anos = pd.Series(dezembros.to_numpy(), index=dezembros.index.year)
    anuais = (anos / anos.shift(1) - 1)
    anuais = anuais[anos.index.to_series().diff().to_numpy() == 1].dropna()
    return mensais, anuais


def meses_elegiveis(mensais: pd.Series) -> int:
    """Quantos meses do calendário têm pelo menos 8 anos de retorno no período."""
    if mensais.empty:
        return 0
    return int((mensais.groupby(mensais.index.month).size() >= MINIMO_DE_ANOS).sum())


def meses_com_dados(mensais: pd.Series) -> int:
    return int(mensais.index.month.nunique()) if not mensais.empty else 0


def contextos_sazonais(recurso: str, serie: pd.Series, ativo: str,
                       hoje: Optional[pd.Timestamp] = None) -> Optional[list]:
    """[(subtítulo, contexto)] do recurso sazonal, ou None se faltarem anos (regra dos 8 anos por mês)."""
    if recurso not in RECURSOS_SAZONAIS:
        raise ValueError(f"Recurso desconhecido: {recurso}.")
    if (serie <= 0).any():
        return None
    mensais, anuais = mensais_da_tela(serie, hoje)
    if recurso == SAZONAL_MESES:
        if meses_elegiveis(mensais) < 2:
            return None
        return [(SUBTITULOS[c["escolha"]], conjunto._contexto_media(c, mensais))
                for c in medias.sazonalidade(ativo, mensais)]
    if meses_elegiveis(mensais) < 1 or len(anuais) < 2:
        return None
    return [(None, conjunto._contexto_media(medias.frequencia(ativo, mensais, anuais), mensais))]
