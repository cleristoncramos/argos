"""
Seção "Explicação assistida" com o template, só no ambiente experimental (DL2-I, 29/11/2026).

Aparece só com o modo experimental restrito ativo, ligado e identificado na página Configurações
(`app/ui/experimental_mode.py`, pedido do autor de 02/12/2026); sem ele, a função volta sem desenhar
nada e nenhuma página pede identidade. Acesso nominal (condição 3 do portão): a lista de acesso aprovada
é conferida de novo a cada clique, com registro de acesso sem identidade.

Desde a liberação da camada com modelo (orientador, 01/12/2026), o texto vem do modelo validado (Gemini,
prompt v1.2 aprovado) quando ele é o provedor escolhido em Configurações e há chave; só aparece depois de
passar nas 17 verificações. Em qualquer falha (provedor não validado, sem chave, teto, API, bloqueio), o
texto é o do template determinístico (template-v1), também verificado, e a tela diz que é o template.
"""

from __future__ import annotations

import html
import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

import pandas as pd
import streamlit as st

from app.ui import experimental_mode
from app.ui.brand import CRIMSON, INK
from app.ui.colors import negatives_in_red
from app.ui.catalog_state import preferred_provider
from app.ui.loading import argos_loading
from core import llm_provider as lp
from core.llm_service import CombinedLimiter, DailyLimiter, UsageLimiter, context_key
from experiments.llm_v1_exp import gemini, tela

TITULO = "Explicação assistida (ambiente experimental)"
AVISO = (
    "Explicação dos dados deste período em linguagem simples, gerada por modelo de linguagem (Gemini, "
    "prompt v1.2 aprovado) ou, se o modelo não estiver disponível, por regras fixas (template-v1). "
    "Só aparece depois de passar nas 17 verificações. Descreve dados históricos; não é recomendação de "
    "investimento nem previsão."
)
ORIGEM_MODELO = "Gerado por modelo de linguagem ({provedor}, prompt v1.2) e conferido nas 17 verificações."
ORIGEM_TEMPLATE = "Texto do template (regras fixas, sem modelo). Motivo: {motivo}."
MOTIVOS = {
    "camada_desligada": "a camada com modelo está desligada",
    "provedor_nao_validado": "o provedor escolhido em Configurações não é o validado (Gemini)",
    "sem_chave": "a chave do provedor não está configurada",
    "validacao_reprovada": "a resposta do modelo não passou nas verificações",
    "contador_indisponivel": "o contador de custo não pôde ser aberto",
    "limite_de_uso": "o limite de explicações com o modelo nesta sessão foi atingido",
    "limite_de_custo": "o limite de custo desta sessão foi atingido",
    "limite_de_uso_diario": "o limite diário de explicações com o modelo foi atingido",
    "limite_de_custo_diario": "o limite diário de custo foi atingido",
    "recurso_em_avaliacao": "a explicação com modelo deste gráfico aguarda a avaliação humana",
}
LIMITER_KEY = "tpl_limiter"
SO_DIARIO = "A explicação assistida está disponível só na frequência diária: o texto descreve pregões."
SO_PRECO = "A explicação assistida não está disponível para taxas de juros: o texto descreve variação de preço."
SEM_DADOS = "O período escolhido não tem dados suficientes para nenhuma explicação."
# Padrões Sazonais (decisão de 02/12/2026): a regra validada exige 8 anos por mês do calendário.
SEM_ANOS = ("A explicação deste gráfico precisa de pelo menos {anos} anos de dados por mês do calendário, "
            "como nos casos validados. Escolha um período de {anos} anos ou mais.")
MESES_DE_FORA = ("Só entram na comparação os meses do calendário com pelo menos {anos} anos de dados no "
                 "período; {fora} de {total} meses ficaram de fora.")
FALHA = "A explicação não passou nas verificações e não será exibida. Motivo técnico: {motivo}."
FORA_DA_LISTA = ("O acesso do modo experimental não foi confirmado agora (a identidade ou a lista mudou). "
                 "Confira na página Configurações.")


# Ajustes só de exibição (decisão de 02/12/2026): não mudam o prompt, os textos fixos nem os hashes, e a
# resposta continua validada inteira, nas 17 verificações, antes de aparecer.
# - datas no formato ISO (2022-01-03) aparecem como dd/mm/aaaa (03/01/2022), só na tela;
# - os blocos de estimativa e de conclusão ficam ocultos quando estão em abstenção ou indisponíveis, o que
#   hoje é sempre o caso: não há modelo preditivo nem motor de decisão autorizado (core/llm_exp_policy.py).
_DATA_ISO = re.compile(r"\b((?:19|20)\d\d)-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])\b")
ESTIMATIVA_OCULTA = "abstencao"
CONCLUSAO_OCULTA = "nao_disponivel"


def _br(texto) -> str:
    """Datas ISO do texto em dd/mm/aaaa; o resto não muda."""
    return _DATA_ISO.sub(lambda m: f"{m.group(3)}/{m.group(2)}/{m.group(1)}", str(texto))


def _e(texto) -> str:
    return html.escape(_br(texto))


# Formatação do texto (pedido do autor, 02/12/2026): corpo justificado, com hifenização em português e
# entrelinha mais aberta, na seção e na caixa do ícone.
CSS_TEXTO = (
    "<style>.argos-texto{text-align:justify;hyphens:auto;-webkit-hyphens:auto;line-height:1.75;"
    "font-size:1rem;color:#111111;margin:4px 0 2px;}</style>"
)


# Ajuste só de exibição (pedido do autor, 03/12/2026): contagens inteiras de anos e meses que o modelo copia
# do contexto com uma casa decimal ("9,0 anos", "1,0 ano") aparecem sem ela ("9 anos"). O valor é o mesmo e a
# resposta já passou inteira nas 17 verificações; prompt, textos fixos e hashes não mudam.
# Também dias, pregões e semanas (pedido do autor, 03/12/2026): "398,0 dias corridos" aparece "398 dias corridos".
_CONTAGEM = re.compile(
    r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+|\d+),0+(?=\s+(?:anos?|m[eê]s(?:es)?|dias?|preg[õo]es|preg[ãa]o|semanas?)\b)"
)


def contagens_inteiras(texto: str) -> str:
    """Contagem "9,0 anos" vira "9 anos"; só antes de ano(s), mês(es), dia(s), pregão(ões) ou semana(s), e só com a
    parte decimal zerada."""
    return _CONTAGEM.sub(r"\1", str(texto))


# Ajustes só de exibição (pedido do autor, 03/12/2026), no mesmo espírito dos anteriores: a resposta já passou
# inteira nas 17 verificações e fica registrada como veio; prompt, contexto, textos fixos e hashes não mudam.
# - percentuais com três ou mais casas ("1,244%", que lembra o milhar americano) aparecem com duas ("1,24%"),
#   como no resto do Argos;
# - o período (datas de início e fim) aparece uma vez só, seguido da duração entre parênteses; as repetições
#   do mesmo período em "No recorte de X a Y," saem, e a frase fica "No recorte,".
_PCT_LONGO = re.compile(r"(?<![\d,.])(\d{1,3}(?:\.\d{3})+|\d+),(\d{3,})(?=\s?%)")
_D = r"\d{2}/\d{2}/\d{4}"
_PERIODO = re.compile(rf"\b([Ee]ntre|[Dd]e|[Dd]esde) ({_D}) (e|a|até) ({_D})")
_PERIODO_REPETIDO = r"(\b(?:[Nn]o|[Nn]este|[Dd]urante o) (?:recorte|período)(?: selecionado| analisado)?),? {}(?=,)"


def percentuais_com_duas_casas(texto: str) -> str:
    """ "1,244%" vira "1,24%" (arredondamento comercial); com até duas casas ou abaixo de 0,005, nada muda."""
    def arredondar(m: re.Match) -> str:
        valor = Decimal(f"{m.group(1).replace('.', '')}.{m.group(2)}").quantize(Decimal("0.01"), ROUND_HALF_UP)
        if not valor:                    # 0,004% não vira 0,00%: valores tão pequenos ficam como vieram
            return m.group(0)
        texto_valor = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return texto_valor if "." in m.group(1) else texto_valor.replace(".", "")
    return _PCT_LONGO.sub(arredondar, str(texto))


def duracao(inicio: pd.Timestamp, fim: pd.Timestamp) -> str:
    """Tempo entre as datas em anos e meses completos ("4 anos e 11 meses"); abaixo de um mês, em dias."""
    meses = (fim.year - inicio.year) * 12 + fim.month - inicio.month - (1 if fim.day < inicio.day else 0)
    if meses < 1:
        dias = max((fim - inicio).days, 0)
        return f"{dias} dia" if dias == 1 else f"{dias} dias"
    anos, resto = divmod(meses, 12)
    partes = ([f"{anos} ano" if anos == 1 else f"{anos} anos"] if anos else []) + (
        [f"{resto} mês" if resto == 1 else f"{resto} meses"] if resto else [])
    return " e ".join(partes)


def periodo_uma_vez(texto: str) -> str:
    """Primeira menção do período com a duração entre parênteses; as repetições em "No recorte de X a Y," saem."""
    texto = str(texto)
    primeiro = _PERIODO.search(texto)
    if primeiro is None:
        return texto
    inicio, fim = (pd.to_datetime(primeiro.group(i), format="%d/%m/%Y", errors="coerce") for i in (2, 4))
    if pd.isna(inicio) or pd.isna(fim) or fim < inicio:
        return texto
    trecho = rf"(?:[Ee]ntre|[Dd]e|[Dd]esde) {re.escape(primeiro.group(2))} (?:e|a|até) {re.escape(primeiro.group(4))}"
    resto = re.sub(_PERIODO_REPETIDO.format(trecho), r"\1", texto[primeiro.end():])
    return f"{texto[:primeiro.end()]} ({duracao(inicio, fim)}){resto}"


def texto_da_tela(dados: dict) -> str:
    """Parágrafo exibido: datas dd/mm/aaaa, contagens inteiras, percentuais com duas casas e período uma vez."""
    return periodo_uma_vez(percentuais_com_duas_casas(contagens_inteiras(tela.paragrafo_da_tela(dados))))


def _mostrar(dados: dict) -> None:
    """
    Formato da tela do v1.2 (ratificado em 02/12/2026): um único parágrafo (resumo e observação histórica, e
    estimativa e conclusão só com modelo ou motor autorizado), datas em dd/mm/aaaa, sem os tópicos das
    métricas e sem "Limitações" nem "O que não se pode concluir" (que continuam gerados e conferidos).
    Abaixo, a nota educativa. O template em falha aparece no mesmo formato.
    """
    st.markdown(CSS_TEXTO + f'<div class="argos-texto" lang="pt-BR">{negatives_in_red(_e(texto_da_tela(dados)))}</div>',
                unsafe_allow_html=True)
    st.caption(_br(dados["nota_educativa"]))


def _motivo(codigo: str) -> str:
    base = codigo.split(":")[0]
    if base.startswith("teto"):
        return "o teto de custo da tela foi atingido"
    if base.startswith("api") or base in ("indisponivel", "resposta_incompleta"):
        return "o provedor não respondeu"
    return MOTIVOS.get(base, base)


def _texto_origem(resultado) -> str:
    if resultado.origem == tela.ORIGEM_MODELO:
        return ORIGEM_MODELO.format(provedor=lp.provider_label(preferred_provider()))
    if resultado.motivo_do_template:
        return ORIGEM_TEMPLATE.format(motivo=_motivo(resultado.motivo_do_template))
    return ""


def _origem(resultado) -> None:
    texto = _texto_origem(resultado)
    if texto:
        st.caption(texto)


@st.cache_resource
def _limite_diario() -> DailyLimiter:
    """Um só limite diário para todas as sessões do processo (versão publicada, 02/12/2026)."""
    return DailyLimiter(lp.SCREEN_DAILY_MAX_CALLS, lp.SCREEN_DAILY_CAP_USD)


def _explicar(recurso: str, ctx: dict):
    """Modelo validado com fallback ao template; o contador é o da tela (core/llm_provider.py)."""
    provedor = preferred_provider()
    chave = gemini.chave_do_usuario(lp.PROVIDERS[provedor]) if provedor in lp.VALIDATED_PROVIDERS else None
    try:
        ledger = lp.BudgetLedger(lp.SCREEN_LEDGER_FILE, cap_usd=lp.SCREEN_CAP_USD, max_calls=lp.SCREEN_MAX_CALLS)
    except OSError:
        resultado = tela.explicar(recurso, ctx)
        resultado.motivo_do_template = "contador_indisponivel"
        return resultado
    sessao = st.session_state.setdefault(
        LIMITER_KEY, UsageLimiter(max_calls=lp.SCREEN_SESSION_MAX_CALLS, max_cost_usd=lp.SCREEN_SESSION_CAP_USD))
    limiter = CombinedLimiter(sessao, _limite_diario())
    return tela.explicar_com_modelo(recurso, ctx, provedor=provedor, chave=chave, ledger=ledger, limiter=limiter)


def _chave(itens: list) -> str:
    return "|".join(context_key(ctx) for _, ctx in itens)


ORIGEM_ICONE_AJUDA = "Como este texto foi gerado"


def _origens_do_cabecalho(itens: list, resultados: list) -> list[str]:
    """Textos de origem das partes exibidas: um só quando todos coincidem; senão, um por parte, com o subtítulo."""
    partes = [(sub, _texto_origem(r)) for (sub, _), r in zip(itens, resultados) if r.exibir and _texto_origem(r)]
    if len({texto for _, texto in partes}) <= 1:
        return [texto for _, texto in partes[:1]]
    return [f"{sub}: {texto}" if sub else texto for sub, texto in partes]


def cabecalho_html(cabecalho: str, origens: list[str]) -> str:
    """Faixa carmim com o recurso e, à direita, o ícone "i" que mostra a origem do texto ao ser clicado."""
    icone = ""
    if origens:
        paragrafos = "".join(f"<p>{_e(texto)}</p>" for texto in origens)
        icone = (f'<details class="argos-origem"><summary title="{ORIGEM_ICONE_AJUDA}" '
                 f'aria-label="{ORIGEM_ICONE_AJUDA}">i</summary>'
                 f'<div class="argos-origem-txt">{paragrafos}</div></details>')
    return (f'<div class="argos-cab"><div><small>{_e(TITULO)}</small><strong>{_e(cabecalho)}</strong></div>'
            f"{icone}</div>")


def _botao_e_resultado(recurso: str, ctx, key: str, cabecalho: Optional[str] = None) -> None:
    """
    Botão "Explicar" e resultado: acesso conferido no clique, modelo validado ou template em falha.

    Depois que a explicação aparece, o botão some (pedido do autor, 02/12/2026): ele só volta quando os dados
    da tela mudam (outro ativo, período ou parâmetro) ou quando a explicação não pôde ser exibida.

    `cabecalho` (caixa do ícone): o nome do recurso. O cabeçalho carmim e a caixa larga só aparecem junto com a
    explicação; antes de gerar, a caixa mostra apenas o botão "Explicar" (pedido do autor, 02/12/2026).

    `ctx` é um contexto ou uma lista de (subtítulo, contexto): o gráfico de médias mensais explica o mês de
    maior e o de menor média, gerados no mesmo clique e mostrados em sequência (decisão de 02/12/2026).
    """
    itens = list(ctx) if isinstance(ctx, list) else [(None, ctx)]
    estado = f"tpl_result_{key}"
    salvo = st.session_state.get(estado)
    resultados = salvo[1] if salvo and salvo[0] == _chave(itens) else None   # só vale para os dados da tela
    if resultados is None or not any(r.exibir for r in resultados):
        if st.button("Explicar", key=f"tpl_btn_{key}"):
            decisao = experimental_mode.decisao_atual()          # confere de novo no momento da ação
            experimental_mode.registrar(decisao, "explicacao", key)
            if not decisao.permitido:
                st.session_state.pop(estado, None)
                st.error(FORA_DA_LISTA)
                return
            with argos_loading("Gerando a explicação..."):
                st.session_state[estado] = (_chave(itens), [_explicar(recurso, c) for _, c in itens])
            st.rerun()                                       # a próxima execução já mostra sem o botão
    if resultados is None:
        return
    no_cabecalho = bool(cabecalho) and any(r.exibir for r in resultados)
    if no_cabecalho:
        st.markdown(CSS_CAIXA + cabecalho_html(cabecalho, _origens_do_cabecalho(itens, resultados)),
                    unsafe_allow_html=True)
    # Origem uma vez só quando é a mesma para todas as partes exibidas (pedido do autor, 03/12/2026).
    origens = {_texto_origem(r) for r in resultados if r.exibir}
    unica = len(origens) == 1 and len(itens) > 1
    if unica and next(iter(origens)) and not no_cabecalho:
        st.caption(next(iter(origens)))
    for (subtitulo, _), resultado in zip(itens, resultados):
        if subtitulo:
            st.markdown(f"**{subtitulo}**")
        if resultado.exibir:
            if not unica and not no_cabecalho:
                _origem(resultado)
            _mostrar(resultado.dados)
        else:
            st.warning(FALHA.format(motivo=resultado.motivo))


# ---------------------------------------------------------------- ícone ao lado de cada gráfico (DL3)

# Ícone na cor natural (emoji amarelo), sem caixa, no canto superior direito do gráfico (pedido do autor,
# 03/12/2026). Por isso render_chart_explanation é chamada logo ANTES do st.plotly_chart do gráfico.
ICONE = "✨"
# Faixa sem altura (CHAVE_ICONE + key): o ícone flutua sobre o canto superior direito do gráfico seguinte, sem
# ocupar uma linha própria; a barra de ferramentas do Plotly desse gráfico se afasta 30 px para a esquerda,
# para que um não cubra o outro. Antes da explicação, a caixa do popover some e fica só o botão "Explicar",
# em pílula dourada; com a explicação na tela (ou um aviso), a caixa volta ao normal.
CHAVE_ICONE = "argos_ai_"
CSS_ICONE = (
    "<style>"
    f'div[class*="st-key-{CHAVE_ICONE}"]{{height:0;min-height:0;position:relative;z-index:5;overflow:visible;}}'
    f'div[class*="st-key-{CHAVE_ICONE}"] [data-testid="stPopover"]{{position:absolute;top:2px;right:0;width:auto;}}'
    f'div[class*="st-key-{CHAVE_ICONE}"] [data-testid="stPopoverButton"]{{padding:0 4px;min-height:0;height:26px;'
    "background:transparent;border:none;box-shadow:none;}"
    f'div[class*="st-key-{CHAVE_ICONE}"] [data-testid="stPopoverButton"]:hover{{background:rgba(212,160,23,.10);}}'
    f'div[class*="st-key-{CHAVE_ICONE}"] [data-testid="stPopoverButton"] [data-testid="stIconMaterial"]{{display:none;}}'
    f'div:has(> div[class*="st-key-{CHAVE_ICONE}"]) + div .modebar-container{{right:30px!important;}}'
    'div[data-testid="stPopoverBody"]:has([class*="st-key-tpl_btn_"]):not(:has([data-testid="stAlert"]))'
    "{background:transparent;box-shadow:none;border:none;padding:4px;min-width:0;width:auto;}"
    '[class*="st-key-tpl_btn_"] button{background:#FFFDF5;border:1px solid #D4A017;border-radius:999px;'
    "color:#8A6A00;padding:2px 14px;min-height:0;height:30px;letter-spacing:.02em;"
    "box-shadow:0 1px 3px rgba(138,106,0,.15);}"
    '[class*="st-key-tpl_btn_"] button p{font-size:.85rem;}'
    '[class*="st-key-tpl_btn_"] button:hover{background:#FFF6D6;color:#6B5200;border-color:#B8860B;}'
    "</style>"
)
ICONE_AJUDA = "Explicação assistida deste gráfico (ambiente experimental)"
PARAMETROS_DIFERENTES = ("A explicação deste gráfico foi validada com {validados}. Com os parâmetros "
                         "escolhidos agora, ela não está disponível.")
# Caixa da explicação mais larga (pedido do autor, 02/12/2026): só os popovers que contêm a marca abaixo,
# para não mudar outros popovers da página (como o "Adicionar evento").
MARCA_CAIXA = "argos-caixa-explicacao"
# Cabeçalho com as cores do sistema (pedido do autor, 02/12/2026): faixa carmim (cor primária do tema,
# a dos botões) com texto branco; o rótulo pequeno em caixa alta e o recurso do gráfico em destaque.
CSS_CAIXA = (
    "<style>div[data-testid=\"stPopoverBody\"]:has(.argos-caixa-explicacao)"
    "{width:min(1100px,94vw)!important;max-width:94vw!important;"
    # Elemento flutuante (pedido do autor, 03/12/2026): borda preta fina e sombra em duas camadas, uma curta
    # que marca o contorno e outra longa e difusa que descola a caixa do gráfico ao fundo.
    "border:1px solid rgba(17,17,17,.55)!important;border-radius:6px!important;"
    "box-shadow:0 2px 6px rgba(17,17,17,.10),0 18px 40px -8px rgba(17,17,17,.28)!important;}"
    f".argos-cab{{background:{CRIMSON};color:#ffffff;padding:12px 18px;margin:0 0 14px;"
    f"border-left:6px solid {INK};position:relative;display:flex;align-items:flex-start;"
    "justify-content:space-between;gap:16px;}"
    ".argos-cab small{display:block;font-size:.72rem;font-weight:600;letter-spacing:.08em;"
    "text-transform:uppercase;opacity:.88;}"
    ".argos-cab strong{display:block;font-size:1.08rem;font-weight:650;margin-top:2px;}"
    # Origem do texto atrás de um ícone discreto (pedido do autor, 03/12/2026): o "i" no canto direito do
    # cabeçalho abre um balão com a origem; clicar de novo fecha. <details> nativo, sem recarregar a página.
    ".argos-origem{flex:0 0 auto;margin:0;}"
    ".argos-origem summary{list-style:none;cursor:pointer;width:22px;height:22px;border-radius:50%;"
    "border:1.5px solid rgba(255,255,255,.6);color:#ffffff;opacity:.7;display:flex;align-items:center;"
    "justify-content:center;font:italic 700 13px/1 Georgia,'Times New Roman',serif;"
    "transition:opacity .15s,background .15s;}"
    ".argos-origem summary::-webkit-details-marker{display:none;}"
    ".argos-origem summary:hover,.argos-origem[open] summary{opacity:1;background:rgba(255,255,255,.16);}"
    ".argos-origem summary:focus-visible{outline:2px solid #ffffff;outline-offset:2px;}"
    ".argos-origem-txt{position:absolute;right:12px;top:calc(100% + 6px);z-index:20;width:min(460px,80vw);"
    "background:#ffffff;color:#475569;border:1px solid rgba(17,17,17,.18);border-radius:6px;"
    "box-shadow:0 8px 24px -6px rgba(17,17,17,.25);padding:10px 14px;font-size:.82rem;line-height:1.5;"
    "letter-spacing:normal;text-transform:none;font-weight:400;}"
    ".argos-origem-txt p{margin:0;}.argos-origem-txt p+p{margin-top:6px;}</style>"
    f'<span class="{MARCA_CAIXA}"></span>'
)
AJUSTAR_ROTULO = "Usar os parâmetros validados e gerar de novo"
AJUSTAR_AJUDA = "Ajusta os controles da barra lateral aos parâmetros validados e refaz a análise; depois, clique no ícone de novo."


def _aplicar(valores: dict) -> None:
    """Callback do botão: muda o estado dos controles antes da próxima execução da página."""
    st.session_state.update(valores)


def render_chart_explanation(df: pd.DataFrame, symbol: str, frequency: str, is_rate: bool, recurso: str,
                             key: str, parametros: Optional[str] = None,
                             ajustar: Optional[dict] = None) -> None:
    """
    Ícone discreto ao lado de um gráfico (desenho da DL3, autorizado em 01/12/2026): abre a explicação do
    recurso daquele gráfico, no mesmo padrão do botão "Explicar" (acesso nominal, Gemini com o prompt v1.2,
    17 verificações, template em falha, mesmo contador e teto). No ambiente público não desenha nada.

    `parametros`: quando o gráfico usa parâmetros escolhidos pelo usuário diferentes dos validados (por
    exemplo, médias de 20 e 50 em vez de 50 e 200), a descrição dos validados; o ícone avisa e não explica.

    `ajustar` (02/12/2026): valores de `st.session_state` que levam a página aos parâmetros validados. Com ele,
    o aviso ganha um botão que aplica esses valores num clique (a página refaz a análise); sem ele, só o aviso.
    """
    if experimental_mode.ativo() is None:
        return
    nome = {**dict(tela.RECURSOS), **tela.RECURSOS_SAZONAIS}[recurso]
    sazonal = recurso in tela.RECURSOS_SAZONAIS
    with st.container(key=f"{CHAVE_ICONE}{key}"):
        st.markdown(CSS_ICONE, unsafe_allow_html=True)
        caixa = st.popover("", icon=ICONE, help=ICONE_AJUDA, type="tertiary", key=f"tpl_pop_{key}")
    with caixa:
        # O aviso longo (AVISO) saiu da caixa a pedido do autor (02/12/2026); a origem do texto continua
        # indicada abaixo de cada explicação, e a nota educativa também.
        # Os retornos mensais não dependem da frequência da tela (último fechamento de cada mês).
        if frequency != "Diário" and not sazonal:
            st.info(SO_DIARIO)
            return
        if is_rate:
            st.info(SO_PRECO)
            return
        if parametros:
            st.info(PARAMETROS_DIFERENTES.format(validados=parametros))
            if ajustar:
                st.button(AJUSTAR_ROTULO, key=f"tpl_ajustar_{key}", help=AJUSTAR_AJUDA,
                          on_click=_aplicar, args=(ajustar,))
            return
        serie = tela.serie_da_tela(df)
        if sazonal:
            itens = tela.contextos_sazonais(recurso, serie, symbol)
            if itens is None:
                st.info(SEM_ANOS.format(anos=tela.MINIMO_DE_ANOS))
                return
            _botao_e_resultado(recurso, itens, key, cabecalho=nome)
            if recurso == tela.SAZONAL_MESES:
                mensais, _ = tela.mensais_da_tela(serie)
                total, elegiveis = tela.meses_com_dados(mensais), tela.meses_elegiveis(mensais)
                if elegiveis < total:
                    st.caption(MESES_DE_FORA.format(anos=tela.MINIMO_DE_ANOS, fora=total - elegiveis, total=total))
            return
        ctx = tela.contexto(recurso, serie, symbol)
        if ctx is None:
            st.info(SEM_DADOS)
            return
        _botao_e_resultado(recurso, ctx, key, cabecalho=nome)
