"""Etapa 4 da DL2: catálogo editável local (B2) e referência padrão (B1)."""

import pandas as pd
import pytest

from core.assets import ASSETS
from core.benchmark import PREFERRED_REASON, reference_name, resolve_reference, suggest_benchmark
from core.local_catalog import (
    ENV_VAR,
    LOCAL_GROUP_PREFIX,
    REFERENCE_SETTING,
    CatalogError,
    LocalCatalog,
    editable_enabled,
    local_group_labels,
    merged_catalog,
)


def _ok(ticker):
    return pd.DataFrame({"Close": [1.0]})


def _missing(ticker):
    return pd.DataFrame()


@pytest.fixture
def cat(tmp_path):
    return LocalCatalog(tmp_path / "sub" / "catalogo.sqlite", base_assets=ASSETS)


def test_edicao_so_na_instalacao_local(monkeypatch):
    monkeypatch.delenv(ENV_VAR, raising=False)
    monkeypatch.delenv("ARGOS_DEMO_MODE", raising=False)
    assert editable_enabled() is False                     # versão pública: sem a variável
    monkeypatch.setenv(ENV_VAR, "on")
    assert editable_enabled() is True
    monkeypatch.setenv(ENV_VAR, "talvez")
    assert editable_enabled() is False
    monkeypatch.setenv(ENV_VAR, "sim")
    monkeypatch.setenv("ARGOS_DEMO_MODE", "on")
    assert editable_enabled() is False                     # nunca no modo de demonstração


def test_grupos(cat):
    assert cat.groups() == []
    key = cat.add_group("  Tecnologia  ", "Ação")
    assert key == LOCAL_GROUP_PREFIX + "tecnologia"
    assert cat.groups() == [{"key": key, "label": "⭐ Tecnologia", "name": "Tecnologia", "class": "Ação"}]
    assert local_group_labels(cat.groups()) == {key: "⭐ Tecnologia"}
    assert cat.group_class(key) == "Ação" and cat.group_class("br_stocks") == "Ação"
    assert cat.group_class("nao_existe") is None
    assert cat.add_group("Energia & Petróleo", "Ação") == "local_energia_petroleo"

    for label, cls, msg in [
        ("", "Ação", "nome do grupo"),
        ("Bancos", "Inexistente", "classe"),
        ("!!!", "Ação", "letras ou números"),
        ("tecnologia", "Ação", "Já existe"),
        ("Criptomoedas", "Criptomoeda", "Já existe"),          # nome de grupo base
    ]:
        with pytest.raises(CatalogError, match=msg):
            cat.add_group(label, cls)


def test_ativos_validados_antes_de_salvar(cat):
    key = cat.add_group("Tecnologia", "Ação")
    assert cat.add_asset(" amd ", " AMD ", key, _ok) == "AMD"
    assert cat.add_asset("EMBR3.SA", "", "br_stocks", _ok) == "EMBR3.SA"   # grupo base; nome = ticker
    assert cat.assets() == [
        {"ticker": "EMBR3.SA", "name": "EMBR3.SA", "group": "br_stocks"},
        {"ticker": "AMD", "name": "AMD", "group": key},
    ]

    for ticker, group, fetch, msg in [
        ("PLTR", "nao_existe", _ok, "grupo existente"),
        ("XYZ123", key, _missing, "não encontrado"),
        ("??", key, _ok, "Formato inválido"),
        ("PETR4.SA", "br_stocks", _ok, "catálogo base"),
        ("AMD", key, _ok, "já está no seu catálogo"),
    ]:
        with pytest.raises(CatalogError, match=msg):
            cat.add_asset(ticker, "", group, fetch)

    with pytest.raises(CatalogError, match="Remova os ativos"):
        cat.remove_group(key)
    cat.remove_asset("AMD")
    cat.remove_group(key)
    assert cat.groups() == [] and [a["ticker"] for a in cat.assets()] == ["EMBR3.SA"]


def test_editar_e_apagar_ativos(cat):
    key = cat.add_group("Tecnologia", "Ação")
    cat.add_asset("AMD", "AMD", key, _ok)
    cat.set_setting(REFERENCE_SETTING, "^GSPC")
    cat.update_asset("AMD", "  Advanced Micro Devices ", "us_stocks")
    assert cat.assets() == [{"ticker": "AMD", "name": "Advanced Micro Devices", "group": "us_stocks"}]
    cat.update_asset("AMD", "", key)                     # nome vazio volta a ser o ticker
    assert cat.assets()[0] == {"ticker": "AMD", "name": "AMD", "group": key}
    with pytest.raises(CatalogError, match="não está no seu catálogo"):
        cat.update_asset("NVDA", "x", key)
    with pytest.raises(CatalogError, match="grupo existente"):
        cat.update_asset("AMD", "x", "nao_existe")
    assert cat.table_counts() == {"grupos": 1, "ativos": 1, "preferencias": 1}
    cat.clear_entries()
    assert cat.table_counts() == {"grupos": 0, "ativos": 0, "preferencias": 1}   # preferências ficam


def test_registros_no_formato_do_catalogo(cat):
    key = cat.add_group("Tecnologia", "Ação")
    cat.add_asset("AMD", "AMD", key, _ok)
    cat.add_asset("MATIC-USD", "Polygon", "crypto", _ok)
    # Grupo apagado direto na base: o ativo órfão não entra no catálogo.
    cat._execute("INSERT INTO ativos (ticker, nome, grupo) VALUES ('ORF', 'Órfão', 'local_sumiu')")
    records = {r["ticker"]: r for r in cat.records()}
    assert set(records) == {"AMD", "MATIC-USD"}
    assert set(records["AMD"]) >= set(ASSETS[0]) and records["AMD"]["class"] == "Ação"
    assert records["MATIC-USD"]["data_type"] == "crypto" and records["MATIC-USD"]["local"] == "sim"
    merged = merged_catalog(ASSETS, cat.records())
    assert len(merged) == len(ASSETS) + 2 and merged[: len(ASSETS)] == ASSETS


def test_preferencias(cat):
    assert cat.get_setting(REFERENCE_SETTING) is None
    cat.set_setting(REFERENCE_SETTING, "^GSPC")
    cat.set_setting(REFERENCE_SETTING, "BTC-USD")
    assert cat.get_setting(REFERENCE_SETTING) == "BTC-USD"
    cat.set_setting(REFERENCE_SETTING, None)
    assert cat.get_setting(REFERENCE_SETTING) is None


def test_referencia_padrao_tem_prioridade_e_automatica_continua_padrao():
    asset = next(a for a in ASSETS if a["ticker"] == "PETR4.SA")
    assert resolve_reference("PETR4.SA", asset, None) == suggest_benchmark("PETR4.SA", asset)
    assert resolve_reference("PETR4.SA", asset, "") == suggest_benchmark("PETR4.SA", asset)
    chosen = resolve_reference("PETR4.SA", asset, " ^gspc ")
    assert chosen.ticker == "^GSPC" and chosen.reason == PREFERRED_REASON
    # O próprio ativo nunca é a referência dele: volta à sugestão automática.
    assert resolve_reference("^GSPC", None, "^GSPC") == suggest_benchmark("^GSPC", None)


def test_nome_da_referencia():
    assert reference_name("^BVSP") == "Ibovespa"
    assert reference_name("petr4.sa", ASSETS) == next(a["name"] for a in ASSETS if a["ticker"] == "PETR4.SA")
    assert reference_name("^STOXX50E", ASSETS) == "^STOXX50E"
    assert reference_name("X", [{"ticker": "X", "name": ""}]) == "X"


def test_arquivo_da_base(monkeypatch, tmp_path):
    from core.local_catalog import DB_ENV_VAR, DB_FILE, db_path
    monkeypatch.delenv(DB_ENV_VAR, raising=False)
    assert db_path() == DB_FILE and DB_FILE.parent.name == "data"     # data/ fica fora do git
    monkeypatch.setenv(DB_ENV_VAR, str(tmp_path / "x.sqlite"))
    assert db_path() == tmp_path / "x.sqlite"


def _settings_page():
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    return AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app" / "views" / "configuracoes.py"),
                             default_timeout=60)


def test_pagina_publica_mostra_catalogo_somente_leitura(monkeypatch):
    monkeypatch.delenv(ENV_VAR, raising=False)
    at = _settings_page()
    at.run()
    assert not at.exception, [e.message for e in at.exception]
    assert any("fixo e somente leitura" in i.value for i in at.info)
    # Só o formulário dos padrões da análise: nada de edição do catálogo.
    assert len(at.get("form")) == 1
    assert not any(b.label in ("Acrescentar", "Criar grupo") for b in at.button)
    assert any("ARGOS_CATALOGO_EDITAVEL" in c.value for c in at.code)
    at.selectbox(key="config_referencia").set_value("^GSPC")
    at.button[0].click().run()
    assert at.session_state["referencia_padrao"] == "^GSPC"
    assert any("S&P 500" in s.value for s in at.success)


def test_pagina_local_cria_grupo_e_salva_referencia(monkeypatch, tmp_path):
    monkeypatch.setenv(ENV_VAR, "on")
    monkeypatch.delenv("ARGOS_DEMO_MODE", raising=False)
    monkeypatch.setenv("ARGOS_CATALOGO_ARQUIVO", str(tmp_path / "catalogo.sqlite"))
    at = _settings_page()
    at.run()
    assert not at.exception, [e.message for e in at.exception]
    assert len(at.get("form")) == 3
    at.text_input[-1].set_value("Tecnologia")
    at.get("form")  # garante que os formulários foram desenhados
    next(b for b in at.button if b.label == "Criar grupo").click().run()
    assert not at.exception, [e.message for e in at.exception]
    assert any("Tecnologia" in s.value for s in at.success)
    assert LocalCatalog(tmp_path / "catalogo.sqlite").groups()[0]["name"] == "Tecnologia"

    at.selectbox(key="config_referencia").set_value("BTC-USD")
    next(b for b in at.button if b.label == "Salvar referência").click().run()
    assert LocalCatalog(tmp_path / "catalogo.sqlite").get_setting(REFERENCE_SETTING) == "BTC-USD"


def test_pagina_local_padroes_consulta_e_arquivo(monkeypatch, tmp_path):
    from core.settings_info import FREQUENCY_SETTING, PERIOD_SETTING, RISK_FREE_SETTING

    monkeypatch.setenv(ENV_VAR, "on")
    monkeypatch.delenv("ARGOS_DEMO_MODE", raising=False)
    path = tmp_path / "catalogo.sqlite"
    monkeypatch.setenv("ARGOS_CATALOGO_ARQUIVO", str(path))
    base = LocalCatalog(path, base_assets=ASSETS)
    key = base.add_group("Tecnologia", "Ação")
    base.add_asset("AMD", "AMD", key, _ok)

    at = _settings_page()
    at.run()
    assert not at.exception, [e.message for e in at.exception]
    assert any(m.label == "Ativos acrescentados" and m.value == "1" for m in at.metric)

    # Padrões da análise gravados no SQLite.
    at.selectbox[1].set_value("10 anos")
    at.selectbox[2].set_value("Semanal")
    at.number_input[0].set_value(10.5)
    next(b for b in at.button if b.label == "Salvar padrões").click().run()
    assert not at.exception, [e.message for e in at.exception]
    saved = LocalCatalog(path)
    assert saved.get_setting(PERIOD_SETTING) == "10 anos" and saved.get_setting(FREQUENCY_SETTING) == "Semanal"
    assert saved.get_setting(RISK_FREE_SETTING) == "10.5"
    assert any("Padrões da análise salvos" in s.value for s in at.success)
    # Análises ainda não consultadas passam a abrir com os novos padrões.
    assert at.session_state["asset_period"] == "10 anos" and at.session_state["asset_frequency"] == "Semanal"
    assert at.session_state["comparison_risk_free_rate_pct"] == 10.5
    next(b for b in at.button if b.label == "Voltar aos padrões do Argos").click().run()
    assert LocalCatalog(path).get_setting(PERIOD_SETTING) is None

    # Consulta do catálogo: busca pelo ativo acrescentado.
    at.text_input(key="config_consulta_busca").set_value("amd").run()
    assert any("1 ativo(s) encontrado(s)" in c.value for c in at.caption)

    # Edição do ativo e remoção.
    next(b for b in at.button if b.label == "Salvar alterações").click().run()
    assert any("AMD atualizado" in s.value for s in at.success)
    next(b for b in at.button if b.label == "Remover do catálogo").click().run()
    assert LocalCatalog(path).assets() == []

    # Apagar exige a confirmação.
    apagar = next(b for b in at.button if b.label == "Apagar grupos e ativos acrescentados")
    assert apagar.disabled
    at.checkbox(key="config_confirma_apagar").check().run()
    next(b for b in at.button if b.label == "Apagar grupos e ativos acrescentados").click().run()
    assert not at.exception, [e.message for e in at.exception]
    assert LocalCatalog(path).groups() == []


# ---------------------------------------------------------------- provedor (só informação desde 03/12/2026)

def test_provedor_so_no_ambiente_experimental(monkeypatch):
    monkeypatch.delenv(ENV_VAR, raising=False)
    monkeypatch.delenv("ARGOS_AMBIENTE", raising=False)
    at = _settings_page()
    at.run()
    assert not at.exception
    assert not any("Provedor da camada de linguagem" in m.value for m in at.markdown)


def test_provedor_aparece_so_como_informacao_e_escolha_antiga_de_xai_volta_ao_gemini(monkeypatch, tmp_path):
    from core import llm_provider as lp

    def proibido(*a, **k):
        raise AssertionError("abrir Configurações não pode chamar o modelo")

    monkeypatch.setattr(lp, "http_transport", proibido)
    # O provedor só aparece com o modo experimental ativo e identificado (Configurações, 02/12/2026).
    from core import llm_exp_access as acc
    conteudo = acc.montar_lista(["ana@exemplo.org"], sal="0123456789abcdef0123")
    (tmp_path / "acesso.json").write_bytes(conteudo)
    monkeypatch.setenv(acc.LISTA_VAR, str(tmp_path / "acesso.json"))
    monkeypatch.setattr(acc, "APPROVED_ACCESS_LIST_HASH", acc.sha256(conteudo))
    monkeypatch.setattr(acc, "REGISTRO", tmp_path / "acesso.jsonl")
    monkeypatch.setenv(ENV_VAR, "on")
    monkeypatch.delenv("ARGOS_DEMO_MODE", raising=False)
    monkeypatch.setenv("ARGOS_CATALOGO_ARQUIVO", str(tmp_path / "catalogo.sqlite"))
    # Uma instalação que tinha escolhido o xAI antes de 03/12/2026: a escolha antiga não vale mais.
    LocalCatalog(tmp_path / "catalogo.sqlite").set_setting(lp.PROVIDER_SETTING, "xai")
    at = _settings_page()
    at.session_state["modo_experimental_ativo"] = True
    at.session_state["tpl_identidade"] = "ana@exemplo.org"
    at.run()
    assert not at.exception, [e.message for e in at.exception]
    assert not any(r.label == "Provedor preferido" for r in at.radio)     # sem escolha na tela
    textos = " ".join(m.value for m in at.markdown)
    assert "**Google · gemini-3.8-flash** (prompt v1.2), o provedor validado" in textos
    assert "grok" not in textos.lower() and "xAI" not in textos
    assert any(c.value == "Camada com modelo: ativa." for c in at.caption)


def test_provedores_e_camada_ativa_so_com_o_validado():
    """Liberação de 01/12/2026: camada ativa, só o Gemini validado; o padrão é o validado."""
    from core import llm_provider as lp
    assert lp.MODEL_LAYER_ACTIVE is True and lp.VALIDATED_PROVIDERS == ("gemini",)
    assert set(lp.PROVIDERS) == {"xai", "gemini"} and lp.DEFAULT_PROVIDER == "gemini"
    assert lp.chosen_provider("xai") == "xai" and lp.chosen_provider("openai") == "gemini"
    assert lp.chosen_provider(None) == "gemini"
    assert lp.SCREEN_LEDGER_FILE.name == "llm_custos_tela.jsonl" and lp.SCREEN_CAP_USD == 2.0
    assert lp.provider_label("gemini") == "Google · gemini-3.8-flash" and lp.provider_label("xai") == "xAI · grok-4.3"
    assert lp.provider_label("x") == "Google · gemini-3.8-flash"
