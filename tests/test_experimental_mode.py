"""Modo experimental restrito ativado e identificado na página Configurações (pedido de 02/12/2026)."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest

PAGINA = str(Path(__file__).resolve().parents[1] / "app" / "views" / "configuracoes.py")


@pytest.fixture
def lista(tmp_path, monkeypatch):
    """Lista de acesso aprovada fora do repositório, com o registro de acesso num arquivo temporário."""
    from core import llm_exp_access as acc
    caminho = tmp_path / "acesso.json"
    conteudo = acc.montar_lista(["ana@exemplo.org"], sal="0123456789abcdef0123")
    caminho.write_bytes(conteudo)
    monkeypatch.setenv(acc.LISTA_VAR, str(caminho))
    monkeypatch.setattr(acc, "APPROVED_ACCESS_LIST_HASH", acc.sha256(conteudo))
    monkeypatch.setattr(acc, "REGISTRO", tmp_path / "acesso.jsonl")
    monkeypatch.setenv("ARGOS_CATALOGO_ARQUIVO", str(tmp_path / "catalogo.sqlite"))
    return SimpleNamespace(caminho=caminho, registro=tmp_path / "acesso.jsonl")


def _pagina():
    at = AppTest.from_file(PAGINA, default_timeout=60)
    at.run()
    assert not at.exception, [e.message for e in at.exception]
    return at


def _registro(caminho):
    return [json.loads(l) for l in caminho.read_text(encoding="utf-8").splitlines()] if caminho.exists() else []


def _aba(at):
    return [t for t in at.tabs if t.label.endswith("Modo experimental")]


def test_versao_publica_sem_lista_nao_mostra_a_aba():
    at = _pagina()
    # Rótulos com ícone (":material/tune: Padrões da análise"); compara só o texto.
    assert {"Padrões da análise", "Catálogo de ativos", "Instalação local e SQLite", "Ambiente"} <= {
        t.label.split(": ", 1)[-1] for t in at.tabs}
    assert not _aba(at) and not any("Provedor da camada de linguagem" in m.value for m in at.markdown)


def test_variavel_sem_lista_mostra_o_aviso(monkeypatch):
    monkeypatch.setenv("ARGOS_AMBIENTE", "experimental_restrito")
    at = _pagina()
    assert _aba(at) and any("não tem lista de acesso válida" in w.value for w in at.warning)
    assert len(at.toggle) == 0


def test_ativar_identificar_e_sair(lista):
    at = _pagina()
    assert _aba(at) and at.toggle[0].value is False
    assert any(i.value.startswith("Modo desligado") for i in at.info)
    at.toggle[0].set_value(True).run()
    assert at.session_state["modo_experimental_ativo"] is True
    campo = next(t for t in at.text_input if t.label == "Identidade")
    campo.set_value("carla@exemplo.org").run()
    next(b for b in at.button if b.label == "Entrar").click().run()
    assert any("não está na lista" in e.value for e in at.error)
    campo = next(t for t in at.text_input if t.label == "Identidade")
    campo.set_value("  ANA@exemplo.org ").run()
    next(b for b in at.button if b.label == "Entrar").click().run()
    assert any(s.value == "Modo experimental ativo: conta P01 (identidade declarada)." for s in at.success)
    assert any("Provedor da camada de linguagem" in m.value for m in at.markdown)   # só com o modo ativo
    eventos = [(l["evento"], l["resultado"]) for l in _registro(lista.registro)]
    assert ("ativacao", "negado") in eventos and ("identificacao", "negado") in eventos
    assert ("identificacao", "permitido") in eventos
    assert "ana" not in lista.registro.read_text(encoding="utf-8").replace("analise", "")
    next(b for b in at.button if b.label == "Sair (trocar identidade)").click().run()
    assert any(t.label == "Identidade" for t in at.text_input)
    at.toggle[0].set_value(False).run()
    assert at.session_state["modo_experimental_ativo"] is False
    assert _registro(lista.registro)[-1]["evento"] == "desativacao"


def test_funcoes_do_modo(lista, monkeypatch):
    from app.ui import experimental_mode as modo
    estado = {}
    monkeypatch.setattr(modo.st, "session_state", estado)
    monkeypatch.setattr(modo.st, "user", SimpleNamespace(is_logged_in=False, get=lambda k: None), raising=False)
    assert modo.disponivel() and modo.ligado() is False and modo.ativo() is None
    modo.ligar(True)
    assert modo.ativo() is None                                   # ligado, mas sem identidade
    assert modo.entrar("ana@exemplo.org").permitido and modo.ativo().codigo == "P01"
    modo.sair()
    assert modo.ativo() is None
    monkeypatch.setenv("ARGOS_AMBIENTE", "experimental_restrito")
    estado.clear()
    assert modo.ligado() is True                                  # a variável liga o modo ao abrir
    lista.caminho.unlink()
    monkeypatch.delenv("ARGOS_AMBIENTE")
    assert modo.disponivel() is False
