"""Configuração comum dos testes: isola o ambiente do terminal e bloqueia a rede."""

import urllib.request

import pytest

ENV_VARS = (
    "ARGOS_DEMO_MODE",
    "ARGOS_DEMO_DIR",
    "ARGOS_LLM_MODE",
    "ARGOS_LLM_RECORD",
    "OPENAI_API_KEY",
    "XAI_API_KEY",
    "GEMINI_API_KEY",
    "ARGOS_AMBIENTE",
    "ARGOS_ACESSO_LISTA_B64",
)


def _rede_bloqueada(*args, **kwargs):
    raise RuntimeError("Chamada de rede bloqueada nos testes (tests/conftest.py).")


@pytest.fixture(autouse=True)
def _clean_argos_environment(monkeypatch, tmp_path):
    """Nenhum teste depende de variáveis deixadas no terminal, nem chama a API por engano.

    Desde 01/12/2026 as chaves do xAI e do Gemini ficam nas variáveis do usuário. Sem este
    isolamento, um teste que esperava "sem chave" chegou a fazer chamadas reais ao Gemini.
    Por isso, além de apagar as chaves, os testes não leem o registro do Windows e não abrem
    conexões HTTP: quem precisa de resposta usa um transporte simulado.
    """
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    # A lista de acesso real do pesquisador (~/.argos) nunca entra nos testes: por padrão, a lista aponta
    # para um arquivo que não existe; quem precisa de lista monta uma temporária (fixture `acesso`).
    monkeypatch.setenv("ARGOS_ACESSO_LISTA", str(tmp_path / "sem_lista_de_acesso.json"))
    monkeypatch.setattr(urllib.request, "urlopen", _rede_bloqueada)
    try:
        from experiments.llm_v1_exp import gemini
    except ImportError:  # pragma: no cover - o pacote de experimentos sempre existe no repositório
        return
    monkeypatch.setattr(gemini, "_registro_do_usuario", lambda nome: None)
