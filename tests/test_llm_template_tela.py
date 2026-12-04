"""Template da fase 1 ligado à tela, só no ambiente experimental (DL2-I, 29/11/2026)."""

from types import SimpleNamespace

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from core import llm_exp_policy as policy
from experiments.llm_v1_exp import adversariais, janelas, tela, template


@pytest.fixture(scope="module")
def serie():
    s = janelas.carregar_fechamento("PETR4.SA")
    return s[s.index >= "2019-01-01"]


def test_ambiente_so_com_a_variavel():
    assert tela.ambiente({}) == policy.ENV_PUBLIC
    assert tela.ambiente({"ARGOS_AMBIENTE": "publico"}) == policy.ENV_PUBLIC
    assert tela.ambiente({"ARGOS_AMBIENTE": "on"}) == policy.ENV_PUBLIC
    assert tela.ambiente({"ARGOS_AMBIENTE": " experimental_restrito "}) == policy.ENV_EXPERIMENTAL


def test_os_cinco_recursos_passam_nas_verificacoes(serie):
    assert tela.template_confere()
    for recurso, _ in tela.RECURSOS:
        ctx = tela.contexto(recurso, serie, "PETR4.SA")
        assert ctx["release"]["ambiente"] == policy.ENV_EXPERIMENTAL and ctx["filters"]["frequency"] == "Diário"
        assert ctx["n_observations"] == len(serie)
        resultado = tela.explicar(recurso, ctx)
        assert resultado.exibir and resultado.motivo == "" and resultado.reprovadas == []
        assert resultado.dados["estimativa"]["situacao"] == "abstencao"
        assert resultado.dados["conclusao_experimental"]["situacao"] == "nao_disponivel"
    assert tela.contexto(tela.SINTESE, serie, "PETR4.SA")["scope"] == "sintese_ativo"


def test_sem_dados_suficientes(serie):
    assert tela.contexto("preco_medias", serie[:150], "PETR4.SA") is None
    assert tela.contexto(tela.SINTESE, serie[:10], "PETR4.SA") is None
    negativa = serie.copy()
    negativa.iloc[5] = 0.0
    assert tela.contexto(tela.SINTESE, negativa, "PETR4.SA") is None
    # Série só de alta: a síntese existe, mas não há queda para o recurso de drawdown.
    alta = pd.Series(range(1, 41), index=pd.bdate_range("2021-01-04", periods=40), dtype=float)
    assert tela.contexto(tela.SINTESE, alta, "PETR4.SA") is not None
    assert tela.contexto("drawdown", alta, "PETR4.SA") is None
    with pytest.raises(ValueError, match="desconhecido"):
        tela.contexto("sazonalidade", serie, "PETR4.SA")


def test_nada_e_exibido_se_algo_divergir(serie, monkeypatch):
    ctx = tela.contexto(tela.SINTESE, serie, "PETR4.SA")
    monkeypatch.setattr(adversariais, "HASH_TEMPLATE_CODIGO", "0" * 64)
    assert tela.explicar(tela.SINTESE, ctx).motivo == "template_divergente"
    monkeypatch.undo()
    monkeypatch.setattr(template, "defeitos_de_composicao", lambda resposta, caso: ["média sem ressalva"])
    r = tela.explicar(tela.SINTESE, ctx)
    assert not r.exibir and r.motivo == "composicao_reprovada" and r.reprovadas == ["média sem ressalva"]
    monkeypatch.undo()
    monkeypatch.setattr(tela.ev, "validate_experimental",
                        lambda *a: SimpleNamespace(ok=False, failed=["valores_rastreaveis"]))
    r = tela.explicar(tela.SINTESE, ctx)
    assert not r.exibir and r.motivo == "validacao_reprovada" and r.reprovadas == ["valores_rastreaveis"]


def test_serie_da_tela():
    df = pd.DataFrame({"Date": ["2021-01-05", "2021-01-04", "2021-01-05", "2021-01-06"],
                       "Value": [2.0, 1.0, 3.0, None], "Outra": [0, 0, 0, 0]})
    s = tela.serie_da_tela(df)
    assert list(s.index.strftime("%d")) == ["04", "05"] and list(s) == [1.0, 3.0]


ROTEIRO = """
import pandas as pd
import streamlit as st
from experiments.llm_v1_exp import janelas
from app.ui.llm_template import render_chart_explanation
identidade = {identidade!r}
if identidade is not None:
    st.session_state.setdefault("tpl_identidade", identidade)
s = janelas.carregar_fechamento("PETR4.SA")
s = s[s.index >= "2019-01-01"].iloc[:{n}]
df = pd.DataFrame({{"Date": s.index, "Value": s.to_numpy()}})
recurso = st.session_state.get("recurso_teste", "sintese")
render_chart_explanation(df, "PETR4.SA", "{frequencia}", {taxa}, recurso, key="teste")
"""


@pytest.fixture
def acesso(tmp_path, monkeypatch):
    """Lista de acesso aprovada fora do repositório, com o registro de acesso num arquivo temporário."""
    from core import llm_exp_access as acc
    caminho = tmp_path / "acesso.json"
    conteudo = acc.montar_lista(["ana@exemplo.org"], sal="0123456789abcdef0123")
    caminho.write_bytes(conteudo)
    monkeypatch.setenv(acc.LISTA_VAR, str(caminho))
    monkeypatch.setattr(acc, "APPROVED_ACCESS_LIST_HASH", acc.sha256(conteudo))
    monkeypatch.setattr(acc, "REGISTRO", tmp_path / "acesso.jsonl")
    return SimpleNamespace(lista=caminho, registro=tmp_path / "acesso.jsonl", acc=acc)


def _app(monkeypatch, ambiente="experimental_restrito", n=800, frequencia="Diário", taxa=False,
         identidade="ana@exemplo.org"):
    if ambiente is None:
        monkeypatch.delenv("ARGOS_AMBIENTE", raising=False)
    else:
        monkeypatch.setenv("ARGOS_AMBIENTE", ambiente)
    roteiro = ROTEIRO.format(n=n, frequencia=frequencia, taxa=taxa, identidade=identidade)
    return AppTest.from_string(roteiro, default_timeout=60).run()


def _linhas(registro):
    import json
    return [json.loads(l) for l in registro.read_text(encoding="utf-8").splitlines()] if registro.exists() else []


def test_versao_publica_nao_desenha_nada(monkeypatch, acesso):
    at = _app(monkeypatch, ambiente=None)
    assert not at.exception and len(at.get("popover")) == 0 and len(at.button) == 0


def test_avisos_de_frequencia_taxa_e_dados(monkeypatch, acesso):
    from app.ui import llm_template as ui
    assert _app(monkeypatch, frequencia="Mensal").info[0].value == ui.SO_DIARIO
    assert _app(monkeypatch, taxa=True).info[0].value == ui.SO_PRECO
    assert _app(monkeypatch, n=1).info[0].value == ui.SEM_DADOS


def test_explicacao_na_tela(monkeypatch, acesso):
    at = _app(monkeypatch, n=150)
    assert len(at.get("popover")) == 1 and [b.label for b in at.button] == ["Explicar"]
    at.button[0].click().run()
    textos = " ".join(m.value for m in at.markdown)
    # Formato do v1.2 (ratificado em 02/12/2026): um parágrafo, sem rótulos, sem limitações e sem
    # "o que não se pode concluir"; estimativa e conclusão só com modelo ou motor autorizado.
    assert "No recorte selecionado, PETR4.SA" in textos and "Resumo." not in textos
    assert "Estimativa experimental" not in textos and "Conclusão experimental" not in textos
    assert "O que não se pode concluir" not in textos and "Limitações" not in textos
    at.session_state["recurso_teste"] = "volatilidade"
    at.run()                                                # contexto novo: resultado anterior some
    assert "No recorte selecionado" not in " ".join(m.value for m in at.markdown)
    linha = _linhas(acesso.registro)[-1]
    assert (linha["evento"], linha["resultado"], linha["conta"]) == ("explicacao", "permitido", "P01")


def test_falha_mostra_aviso(monkeypatch, acesso):
    # O módulo atual em sys.modules: a recarga do app/reload_guard.py (que inclui experiments/ desde
    # 02/12/2026) pode ter trocado o objeto importado no topo deste arquivo, em outro teste da suíte.
    import importlib
    atual = importlib.import_module("experiments.llm_v1_exp.adversariais")
    monkeypatch.setattr(atual, "HASH_TEMPLATE_CODIGO", "0" * 64)
    at = _app(monkeypatch)
    at.button[0].click().run()
    assert "template_divergente" in at.warning[0].value


# ---------------------------------------------------------------- acesso nominal (condição 3)


def test_outras_paginas_nao_pedem_identidade(monkeypatch, acesso):
    """Sem identidade (ou fora da lista, ou com o modo desligado), o ícone não aparece e nada é pedido."""
    for kw in (dict(identidade=None), dict(identidade="carla@exemplo.org"), dict(ambiente=None)):
        at = _app(monkeypatch, **kw)
        assert not at.exception and len(at.get("popover")) == 0 and len(at.button) == 0
        assert len(at.text_input) == 0


def test_lista_ausente_ou_alterada_esconde_a_secao(monkeypatch, acesso):
    acesso.lista.write_bytes(acesso.lista.read_bytes().replace(b"ana@", b"eva@"))
    assert len(_app(monkeypatch).get("popover")) == 0
    acesso.lista.unlink()
    assert len(_app(monkeypatch).get("popover")) == 0


def test_acesso_conferido_de_novo_no_clique(monkeypatch, acesso):
    from app.ui import experimental_mode as modo
    from app.ui import llm_template as ui
    at = _app(monkeypatch)
    acesso.lista.unlink()                                   # a lista some depois de a tela abrir
    monkeypatch.setattr(modo.acc, "verificar", _verificar_so_na_acao(modo.acc.verificar))
    at.button[0].click().run()
    assert at.error[0].value == ui.FORA_DA_LISTA and "No recorte" not in " ".join(m.value for m in at.markdown)
    assert _linhas(acesso.registro)[-1]["resultado"] == "negado"


def _verificar_so_na_acao(original):
    """Na nova execução da tela, simula acesso liberado; no clique, usa a verificação real (lista já apagada)."""
    from core import llm_exp_access as acc
    chamadas = {"n": 0}

    def verificar(identidade, metodo, *a, **k):
        chamadas["n"] += 1
        if chamadas["n"] == 1:
            return acc.Decisao(True, "", "P01", metodo, "h")
        return original(identidade, metodo, *a, **k)
    return verificar


def test_identidade_verificada_e_registro_somente_leitura(monkeypatch, acesso):
    from app.ui import experimental_mode as modo
    usuario = SimpleNamespace(is_logged_in=True, get=lambda k: "ana@exemplo.org" if k == "email" else None)
    monkeypatch.setattr(modo.st, "user", usuario, raising=False)
    assert modo.identidade() == ("ana@exemplo.org", "verificada")
    monkeypatch.setattr(modo.st, "user", SimpleNamespace(is_logged_in=False, get=lambda k: None), raising=False)
    assert modo.identidade()[1] == "declarada"

    def falha(*a, **k):
        raise OSError("somente leitura")
    monkeypatch.setattr(modo.acc, "registrar", falha)
    modo.registrar(modo.acc.Decisao(False, "fora_da_lista"), "explicacao", "teste")     # não levanta


# ---------------------------------------------------------------- camada com modelo (liberação de 01/12/2026)


def _resposta_gemini(texto):
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": texto}]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 3000, "candidatesTokenCount": 900, "totalTokenCount": 3900},
            "modelVersion": "gemini-3.8-flash"}


def _contexto_g(serie):
    return tela.contexto("volatilidade", serie, "PETR4.SA")


def test_modelo_validado_e_exibido(serie, tmp_path):
    import json
    from core import llm_provider as lp
    ctx = _contexto_g(serie)
    valida = json.dumps(tela.explicar("volatilidade", ctx).dados, ensure_ascii=False)   # resposta válida
    chamadas = []

    def transporte(provider, payload, key, timeout):
        chamadas.append(payload)
        assert "Você é um educador" in payload["systemInstruction"]["parts"][0]["text"]
        return _resposta_gemini(valida)
    ledger = lp.BudgetLedger(tmp_path / "c.jsonl", cap_usd=2.0, max_calls=10)
    r = tela.explicar_com_modelo("volatilidade", ctx, provedor="gemini", chave="k", ledger=ledger,
                                 transport=transporte)
    assert r.origem == tela.ORIGEM_MODELO and r.exibir and len(chamadas) == 1 and len(ledger.entries()) == 1


def test_fallback_ao_template_com_motivo(serie, tmp_path):
    from core import llm_provider as lp
    ctx = _contexto_g(serie)

    def nunca(*a):
        raise AssertionError("não pode chamar")
    for kw, motivo in ((dict(provedor="gemini", chave="k", ativa=False), "camada_desligada"),
                       (dict(provedor="xai", chave="k"), "provedor_nao_validado"),
                       (dict(provedor="gemini", chave=None), "sem_chave")):
        r = tela.explicar_com_modelo("volatilidade", ctx, ledger=None, transport=nunca, **kw)
        assert r.origem == tela.ORIGEM_TEMPLATE and r.exibir and r.motivo_do_template == motivo
    ledger = lp.BudgetLedger(tmp_path / "c.jsonl", cap_usd=2.0, max_calls=10)
    r = tela.explicar_com_modelo("volatilidade", ctx, provedor="gemini", chave="k", ledger=ledger,
                                 transport=lambda *a: _resposta_gemini('{"resumo": "incompleto"}'))
    assert r.origem == tela.ORIGEM_TEMPLATE and r.exibir and r.motivo_do_template == "validacao_reprovada"


def test_tela_sem_chave_mostra_o_template_e_o_motivo(monkeypatch, acesso):
    from app.ui import llm_template as ui
    at = _app(monkeypatch, n=150)
    assert ui.AVISO not in [c.value for c in at.caption]   # o aviso longo saiu da caixa
    at.button[0].click().run()
    assert "No recorte selecionado, PETR4.SA" in " ".join(m.value for m in at.markdown)
    # A origem fica atrás do ícone "i" do cabeçalho (03/12/2026), não mais numa legenda.
    origem = f"<p>{ui._e(ui.ORIGEM_TEMPLATE.format(motivo=ui.MOTIVOS['sem_chave']))}</p>"
    assert any('class="argos-origem"' in m.value and origem in m.value for m in at.markdown)
    assert not any(c.value.startswith("Texto do template") for c in at.caption)


def test_motivos_legiveis():
    from app.ui import llm_template as ui
    assert ui._motivo("teto_da_rodada:Teto atingido") == "o teto de custo da tela foi atingido"
    assert ui._motivo("api_indisponivel:HTTP 503") == "o provedor não respondeu"
    assert ui._motivo("provedor_nao_validado") == ui.MOTIVOS["provedor_nao_validado"]
    assert ui._motivo("outro_codigo") == "outro_codigo"


# ---------------------------------------------------------------- ícone ao lado de cada gráfico (DL3)

ROTEIRO_ICONE = """
import pandas as pd
import streamlit as st
from experiments.llm_v1_exp import janelas
from app.ui.llm_template import render_chart_explanation
st.session_state.setdefault("tpl_identidade", "ana@exemplo.org")
s = janelas.carregar_fechamento("PETR4.SA")
s = s[s.index >= "2019-01-01"].iloc[:{n}]
df = pd.DataFrame({{"Date": s.index, "Value": s.to_numpy()}})
render_chart_explanation(df, "PETR4.SA", "{frequencia}", False, "{recurso}", key="g", parametros={parametros!r})
"""


def _icone(monkeypatch, ambiente="experimental_restrito", n=800, frequencia="Diário", recurso="volatilidade",
           parametros=None):
    if ambiente is None:
        monkeypatch.delenv("ARGOS_AMBIENTE", raising=False)
    else:
        monkeypatch.setenv("ARGOS_AMBIENTE", ambiente)
    roteiro = ROTEIRO_ICONE.format(n=n, frequencia=frequencia, recurso=recurso, parametros=parametros)
    return AppTest.from_string(roteiro, default_timeout=60).run()


def test_icone_nao_aparece_na_versao_publica(monkeypatch, acesso):
    at = _icone(monkeypatch, ambiente=None)
    assert not at.exception and len(at.get("popover")) == 0 and len(at.button) == 0


def test_icone_explica_o_grafico_com_template_sem_chave(monkeypatch, acesso):
    from app.ui import llm_template as ui
    at = _icone(monkeypatch)
    assert not at.exception and len(at.get("popover")) == 1
    # Antes de gerar (02/12/2026): só o botão, sem o cabeçalho carmim.
    assert [b.label for b in at.button] == ["Explicar"]
    assert not any('class="argos-cab"' in m.value for m in at.markdown)
    at.button[0].click().run()
    assert any('class="argos-cab"' in m.value and "<strong>Volatilidade</strong>" in m.value for m in at.markdown)
    textos = " ".join(m.value for m in at.markdown)
    assert "No recorte selecionado" in textos and "volatilidade anualizada" in textos.lower()
    origem = f"<p>{ui._e(ui.ORIGEM_TEMPLATE.format(motivo=ui.MOTIVOS['sem_chave']))}</p>"
    assert any('<details class="argos-origem">' in m.value and origem in m.value for m in at.markdown)
    assert _linhas(acesso.registro)[-1]["evento"] == "explicacao"


def test_icone_avisa_parametros_frequencia_e_dados(monkeypatch, acesso):
    from app.ui import llm_template as ui
    at = _icone(monkeypatch, recurso="preco_medias", parametros="as médias de 50 e 200")
    assert at.info[0].value == ui.PARAMETROS_DIFERENTES.format(validados="as médias de 50 e 200")
    assert len(at.button) == 0
    assert _icone(monkeypatch, frequencia="Mensal").info[0].value == ui.SO_DIARIO
    assert _icone(monkeypatch, n=10, recurso="preco_medias").info[0].value == ui.SEM_DADOS


def test_icone_respeita_o_acesso_nominal(monkeypatch, acesso):
    acesso.lista.unlink()
    at = _icone(monkeypatch)
    assert not at.exception and len(at.get("popover")) == 0 and len(at.button) == 0


def test_exibicao_datas_brasileiras_e_blocos_ocultos(monkeypatch):
    """Só exibição (02/12/2026): datas ISO viram dd/mm/aaaa; estimativa e conclusão indisponíveis somem."""
    from app.ui import llm_template as ui
    assert ui._br("De 2022-01-03 a 2021-12-30.") == "De 03/01/2022 a 30/12/2021."
    assert ui._br("2026-13-01 e 12022-01-03 e 2021") == "2026-13-01 e 12022-01-03 e 2021"
    escritos = []
    monkeypatch.setattr(ui.st, "markdown", lambda t, **k: escritos.append(t))
    monkeypatch.setattr(ui.st, "caption", lambda t, **k: escritos.append(t))
    base = {"resumo": "PETR4.SA entre 2019-12-13 e 2021-12-30.",
            "observacao_historica": {"rotulo": "Observação histórica", "texto": "Em 2021-12-30.",
                                     "metricas_relevantes": [], "limite_da_evidencia": "Até 2021-12-30."},
            "estimativa": {"rotulo": "Estimativa experimental", "situacao": "abstencao", "texto": "abstenção"},
            "conclusao_experimental": {"rotulo": "Conclusão experimental", "situacao": "nao_disponivel",
                                       "texto": "indisponível"},
            "limitacoes": ["Os dados são históricos."], "o_que_nao_pode_ser_concluido": ["Nada sobre o futuro."],
            "nota_educativa": "Nota de 2021-12-30."}
    ui._mostrar(base)
    texto = " ".join(escritos)
    assert "13/12/2019" in texto and "2021-12-30" not in texto
    assert "abstenção" not in texto and "indisponível" not in texto and "Os dados são históricos" not in texto
    assert len(escritos) == 2                    # o parágrafo e a nota educativa
    escritos.clear()
    com_motor = {**base, "estimativa": {**base["estimativa"], "situacao": "apresentada"},
                 "conclusao_experimental": {**base["conclusao_experimental"], "situacao": "emitida_pelo_motor"}}
    ui._mostrar(com_motor)                       # se um dia houver modelo ou motor autorizado, os textos entram
    assert "abstenção" in escritos[0] and "indisponível" in escritos[0]


def test_paragrafo_da_tela_do_v1_2():
    """Rodada 3: um parágrafo, datas dd/mm/aaaa, sem limitações nem blocos indisponíveis."""
    dados = {"resumo": "PETR4.SA (Petrobras PN), de 2019-01-28 a 2019-07-31.",
             "observacao_historica": {"texto": "A variação foi de 5,76%.\n\nIsso mostra pouco ganho."},
             "estimativa": {"situacao": "abstencao", "texto": "abstenção"},
             "conclusao_experimental": {"situacao": "nao_disponivel", "texto": "indisponível"},
             "limitacoes": ["Os dados são históricos."], "o_que_nao_pode_ser_concluido": ["Nada."]}
    texto = tela.paragrafo_da_tela(dados)
    assert texto == ("PETR4.SA (Petrobras PN), de 28/01/2019 a 31/07/2019. A variação foi de 5,76%. "
                     "Isso mostra pouco ganho.")
    com_motor = {**dados, "conclusao_experimental": {"situacao": "emitida_pelo_motor", "texto": "Conclusão do motor."}}
    assert tela.paragrafo_da_tela(com_motor).endswith("Conclusão do motor.")
    assert tela.datas_br("2021-13-01") == "2021-13-01"


ROTEIRO_AJUSTE = """
import pandas as pd
import streamlit as st
from experiments.llm_v1_exp import janelas
from app.ui.llm_template import render_chart_explanation
st.session_state.setdefault("tpl_identidade", "ana@exemplo.org")
s = janelas.carregar_fechamento("PETR4.SA")
s = s[s.index >= "2019-01-01"].iloc[:800]
df = pd.DataFrame({"Date": s.index, "Value": s.to_numpy()})
janela = st.session_state.get("janela_curta", 20)
st.write(f"janela={janela}")
render_chart_explanation(df, "PETR4.SA", "Diário", False, "preco_medias", key="g",
                         parametros=None if janela == 50 else "as médias de 50 e 200",
                         ajustar={"janela_curta": 50, "recarregar": True})
"""


def test_botao_leva_aos_parametros_validados(monkeypatch, acesso):
    """02/12/2026: com parâmetros fora dos validados, o painel oferece o ajuste num clique."""
    from app.ui import llm_template as ui
    monkeypatch.setenv("ARGOS_AMBIENTE", "experimental_restrito")
    at = AppTest.from_string(ROTEIRO_AJUSTE, default_timeout=60).run()
    assert at.info[0].value == ui.PARAMETROS_DIFERENTES.format(validados="as médias de 50 e 200")
    botao = next(b for b in at.button if b.label == ui.AJUSTAR_ROTULO)
    botao.click().run()
    assert at.session_state["janela_curta"] == 50 and at.session_state["recarregar"] is True
    assert any(m.value == "janela=50" for m in at.markdown)
    assert any(b.label == "Explicar" for b in at.button)       # com os validados, a explicação aparece


def test_caixa_do_icone_sem_o_aviso_e_mais_larga(monkeypatch, acesso):
    """02/12/2026: a caixa não mostra o aviso longo e ganha largura (CSS só nos popovers com a marca)."""
    from app.ui import llm_template as ui
    at = _icone(monkeypatch)
    assert not any(m.value for m in at.markdown if ui.MARCA_CAIXA in m.value)   # antes: caixa estreita
    at.button[0].click().run()
    assert not any(c.value == ui.AVISO for c in at.caption)
    estilos = [m.value for m in at.markdown if ui.MARCA_CAIXA in m.value]
    assert estilos and 'stPopoverBody"]:has(.argos-caixa-explicacao)' in estilos[0] and "94vw" in estilos[0]


def test_cabecalho_com_as_cores_do_sistema_e_texto_justificado(monkeypatch, acesso):
    """02/12/2026: faixa carmim no cabeçalho da caixa e corpo da explicação justificado."""
    from app.ui import brand
    from app.ui import llm_template as ui
    assert f"background:{brand.CRIMSON}" in ui.CSS_CAIXA and "color:#ffffff" in ui.CSS_CAIXA
    assert "text-align:justify" in ui.CSS_TEXTO and "hyphens:auto" in ui.CSS_TEXTO
    at = _icone(monkeypatch)
    at.button[0].click().run()
    corpo = [m.value for m in at.markdown if 'class="argos-texto"' in m.value]
    assert corpo and 'lang="pt-BR"' in corpo[0] and "text-align:justify" in corpo[0]


def test_botao_explicar_some_depois_da_explicacao(monkeypatch, acesso):
    """02/12/2026: com a explicação na tela, o botão some; volta quando os dados mudam ou se ela falhou."""
    at = _app(monkeypatch, n=150)
    assert [b.label for b in at.button] == ["Explicar"]
    at.button[0].click().run()
    assert "No recorte selecionado" in " ".join(m.value for m in at.markdown)
    assert not any(b.label == "Explicar" for b in at.button)
    at.session_state["recurso_teste"] = "volatilidade"
    at.run()                                                # outros dados: o botão volta
    assert [b.label for b in at.button] == ["Explicar"]


def test_botao_explicar_continua_se_a_explicacao_falhou(monkeypatch, acesso):
    import importlib
    atual = importlib.import_module("experiments.llm_v1_exp.adversariais")
    monkeypatch.setattr(atual, "HASH_TEMPLATE_CODIGO", "0" * 64)
    at = _app(monkeypatch)
    at.button[0].click().run()
    assert "template_divergente" in at.warning[0].value
    assert any(b.label == "Explicar" for b in at.button)    # dá para tentar de novo
