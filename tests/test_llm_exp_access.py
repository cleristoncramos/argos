"""Lista de acesso do ambiente experimental (core/llm_exp_access.py): condição 3 do portão."""

import json
from datetime import datetime

import pytest

from core import llm_exp_access as acc
from scripts import lista_acesso

SAL = "0123456789abcdef0123"


@pytest.fixture
def lista(tmp_path):
    caminho = tmp_path / "fora" / "acesso.json"
    caminho.parent.mkdir()
    conteudo = acc.montar_lista(["Ana@Exemplo.org", "  Bruno   Silva "], sal=SAL)
    caminho.write_bytes(conteudo)
    return caminho, acc.sha256(conteudo)


def test_usuario_na_lista(lista):
    caminho, hash_ = lista
    d = acc.verificar(" ana@exemplo.ORG ", acc.METODO_VERIFICADO, caminho, hash_)
    assert d.permitido and d.codigo == "P01" and d.metodo == "verificada" and d.lista_hash == hash_
    assert acc.verificar("bruno silva", acc.METODO_DECLARADO, caminho, hash_).codigo == "P02"
    assert not d.problema_na_lista


def test_usuario_fora_da_lista_e_sem_identidade(lista):
    caminho, hash_ = lista
    fora = acc.verificar("carla@exemplo.org", acc.METODO_DECLARADO, caminho, hash_)
    assert not fora.permitido and fora.motivo == acc.MOTIVO_FORA and fora.codigo is None
    assert not fora.problema_na_lista and fora.lista_hash == hash_
    for vazio in (None, "", "   "):
        assert acc.verificar(vazio, acc.METODO_DECLARADO, caminho, hash_).motivo == acc.MOTIVO_SEM_IDENTIDADE


def test_lista_ausente_ou_sem_hash_registrado(lista, tmp_path, monkeypatch):
    caminho, hash_ = lista
    ausente = acc.verificar("ana@exemplo.org", acc.METODO_DECLARADO, tmp_path / "nao_existe.json", hash_)
    assert ausente.motivo == acc.MOTIVO_AUSENTE and ausente.problema_na_lista
    # O hash aprovado (DL2-I) não confere com uma lista qualquer.
    assert acc.APPROVED_ACCESS_LIST_HASH and len(acc.APPROVED_ACCESS_LIST_HASH) == 64
    assert acc.verificar("ana@exemplo.org", acc.METODO_DECLARADO, caminho).motivo == acc.MOTIVO_HASH
    # Sem hash aprovado, ninguém entra.
    monkeypatch.setattr(acc, "APPROVED_ACCESS_LIST_HASH", None)
    assert acc.verificar("ana@exemplo.org", acc.METODO_DECLARADO, caminho).motivo == acc.MOTIVO_SEM_HASH


def test_editar_a_lista_muda_o_hash_e_bloqueia(lista):
    caminho, hash_ = lista
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    dados["contas"].append({"codigo": "P03", "identidade": "intrusa@exemplo.org"})
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    d = acc.verificar("intrusa@exemplo.org", acc.METODO_DECLARADO, caminho, hash_)
    assert not d.permitido and d.motivo == acc.MOTIVO_HASH
    # Com o hash novo registrado, a edição passa a valer.
    novo = acc.sha256(caminho.read_bytes())
    assert novo != hash_ and acc.verificar("intrusa@exemplo.org", "declarada", caminho, novo).codigo == "P03"


@pytest.mark.parametrize("conteudo, detalhe", [
    (b"\xff\xfe nao e json", "ilegível"),
    (b"{nao json", "ilegível"),
    (b'{"versao": 2, "sal": "0123456789abcdef", "contas": []}', "versão"),
    (b"[1, 2]", "versão"),
    (b'{"versao": 1, "sal": "curto", "contas": [{"codigo": "P01", "identidade": "a"}]}', "sal"),
    (b'{"versao": 1, "sal": "0123456789abcdef", "contas": []}', "de 1 a 5"),
    (b'{"versao": 1, "sal": "0123456789abcdef", "contas": {"P01": "a"}}', "de 1 a 5"),
    (b'{"versao": 1, "sal": "0123456789abcdef", "contas": [{"codigo": "P06", "identidade": "a"}]}', "código"),
    (b'{"versao": 1, "sal": "0123456789abcdef", "contas": [{"codigo": "P01", "identidade": " "}]}', "código"),
    (b'{"versao": 1, "sal": "0123456789abcdef", "contas": ["P01"]}', "código"),
    (b'{"versao": 1, "sal": "0123456789abcdef", "contas": [{"codigo": "P01", "identidade": "a"}, '
     b'{"codigo": "P02", "identidade": "A"}]}', "repetidos"),
    (b'{"versao": 1, "sal": "0123456789abcdef", "contas": [{"codigo": "P01", "identidade": "a"}, '
     b'{"codigo": "P01", "identidade": "b"}]}', "repetidos"),
])
def test_lista_corrompida(tmp_path, conteudo, detalhe):
    caminho = tmp_path / "acesso.json"
    caminho.write_bytes(conteudo)
    hash_ = acc.sha256(conteudo)                      # o hash confere; o defeito está no conteúdo
    d = acc.verificar("a", acc.METODO_DECLARADO, caminho, hash_)
    assert not d.permitido and d.motivo == acc.MOTIVO_INVALIDA and d.problema_na_lista
    with pytest.raises(acc.ListaInvalida, match=detalhe):
        acc.carregar_lista(caminho, hash_)


def test_mais_de_cinco_contas_recusado():
    with pytest.raises(acc.ListaInvalida, match="de 1 a 5"):
        acc.montar_lista([f"p{n}@exemplo.org" for n in range(6)])
    assert len(json.loads(acc.montar_lista(["a"]))["sal"]) == 32       # sal aleatório


def test_registro_de_acesso_sem_identidade(lista, tmp_path):
    caminho, hash_ = lista
    registro = tmp_path / "logs" / "acesso.jsonl"
    agora = lambda: datetime(2026, 11, 29, 20, 0, 0)
    permitido = acc.verificar("ana@exemplo.org", acc.METODO_VERIFICADO, caminho, hash_)
    negado = acc.verificar("carla@exemplo.org", acc.METODO_DECLARADO, caminho, hash_)
    acc.registrar(permitido, "identificacao", "analise_individual", registro, agora)
    linha = acc.registrar(negado, "explicacao", "analise_individual", registro, agora)
    assert linha == {"quando": "2026-11-29T20:00:00", "evento": "explicacao", "pagina": "analise_individual",
                     "resultado": "negado", "motivo": "fora_da_lista", "conta": "", "metodo": "declarada",
                     "lista_sha256": hash_}
    texto = registro.read_text(encoding="utf-8")
    linhas = [json.loads(l) for l in texto.splitlines()]
    assert [l["resultado"] for l in linhas] == ["permitido", "negado"] and linhas[0]["conta"] == "P01"
    assert "exemplo" not in texto.lower() and "carla" not in texto.lower() and "@" not in texto


def test_caminho_da_lista_e_repositorio(tmp_path):
    assert acc.caminho_da_lista({}) == acc.LISTA_PADRAO
    assert acc.caminho_da_lista({acc.LISTA_VAR: str(tmp_path / "x.json")}) == tmp_path / "x.json"
    assert acc.fora_do_repositorio(acc.LISTA_PADRAO)
    assert not acc.fora_do_repositorio(acc.RAIZ_DO_REPOSITORIO / "data" / "acesso.json")
    assert not acc.fora_do_repositorio(acc.RAIZ_DO_REPOSITORIO)
    assert acc.REGISTRO.parent.name == "logs"
    assert "logs/" in (acc.RAIZ_DO_REPOSITORIO / ".gitignore").read_text(encoding="utf-8")


# ---------------------------------------------------------------- script de criação


def _respostas(*linhas):
    fila = list(linhas)
    return lambda prompt: fila.pop(0)


def test_script_cria_e_confere(tmp_path, capsys, monkeypatch):
    caminho = tmp_path / "fora" / "acesso.json"
    assert lista_acesso.main(["criar", "--lista", str(caminho)], ler=_respostas("ana@exemplo.org", "bruno", "")) == 0
    saida = capsys.readouterr().out
    assert "2 conta(s)" in saida and "ana@" not in saida
    hash_ = acc.sha256(caminho.read_bytes())
    assert hash_ in saida
    monkeypatch.setattr(acc, "APPROVED_ACCESS_LIST_HASH", None)
    assert lista_acesso.main(["conferir", "--lista", str(caminho)]) == 1         # ainda não aprovado
    assert "nenhum registrado" in capsys.readouterr().out
    monkeypatch.setattr(acc, "APPROVED_ACCESS_LIST_HASH", hash_)
    assert lista_acesso.main(["conferir", "--lista", str(caminho)]) == 0
    assert "(confere)" in capsys.readouterr().out
    # Já existe: só substitui com "s".
    assert lista_acesso.main(["criar", "--lista", str(caminho)], ler=_respostas("n")) == 1
    assert acc.sha256(caminho.read_bytes()) == hash_
    assert lista_acesso.main(["criar", "--lista", str(caminho)], ler=_respostas("s", "c1", "c2", "c3", "c4", "c5")) == 0
    assert len(json.loads(caminho.read_text(encoding="utf-8"))["contas"]) == 5


def test_script_recusa(tmp_path, capsys, monkeypatch):
    dentro = acc.RAIZ_DO_REPOSITORIO / "acesso_teste.json"
    assert lista_acesso.main(["criar", "--lista", str(dentro)], ler=_respostas("a", "")) == 2
    assert not dentro.exists()
    assert lista_acesso.main(["criar", "--lista", str(tmp_path / "v.json")], ler=_respostas("")) == 2
    assert "não gravada" in capsys.readouterr().out
    assert lista_acesso.main(["conferir", "--lista", str(tmp_path / "nao.json")]) == 2
    monkeypatch.setenv(acc.LISTA_VAR, str(tmp_path / "env.json"))
    assert lista_acesso.main(["conferir"]) == 2 and "env.json" in capsys.readouterr().out


# ---------------------------------------------------------------- lista vinda do segredo (versão publicada, 02/12/2026)


def test_lista_vinda_do_segredo_em_base64(tmp_path, monkeypatch):
    import base64
    from core import llm_exp_access as acc
    conteudo = acc.montar_lista(["ana@exemplo.org"], sal="0123456789abcdef0123")
    linha = acc.segredo_da_lista(conteudo)
    assert linha.startswith('ARGOS_ACESSO_LISTA_B64 = "') and "ana@" not in linha
    valor = linha.split('"')[1]
    destino = tmp_path / "tmp" / "acesso.json"
    env = {acc.LISTA_SEGREDO_VAR: valor}
    assert acc.caminho_da_lista(env, destino) == destino and destino.read_bytes() == conteudo
    antes = destino.stat().st_mtime_ns
    acc.caminho_da_lista(env, destino)                                    # mesmo conteúdo: não regrava
    assert destino.stat().st_mtime_ns == antes
    decisao = acc.verificar("ana@exemplo.org", acc.METODO_DECLARADO, caminho=acc.caminho_da_lista(env, destino),
                            hash_aprovado=acc.sha256(conteudo))
    assert decisao.permitido and decisao.codigo == "P01"
    # A variável do arquivo tem precedência; sem nenhuma das duas, vale ~/.argos.
    assert acc.caminho_da_lista({acc.LISTA_VAR: str(tmp_path / "x.json"), **env}, destino) == tmp_path / "x.json"
    assert acc.caminho_da_lista({}, destino) == acc.LISTA_PADRAO
    # Base64 inválido vira lista ilegível: ninguém entra.
    acc.caminho_da_lista({acc.LISTA_SEGREDO_VAR: "não é base64!"}, destino)
    assert destino.read_bytes() == b"segredo em base64 invalido"
    assert base64.b64decode(valor) == conteudo


def test_segredo_com_pasta_indisponivel(tmp_path, monkeypatch):
    from core import llm_exp_access as acc
    bloqueio = tmp_path / "arquivo"
    bloqueio.write_text("x", encoding="utf-8")
    destino = bloqueio / "acesso.json"                                    # o "pai" é um arquivo: falha ao criar
    assert acc.lista_do_segredo("YWJj", destino) == destino and not destino.exists()


def test_comando_segredo(tmp_path, monkeypatch, capsys):
    from scripts import lista_acesso
    acc = lista_acesso.acc            # o módulo que o script usa (outro teste pode recarregar o módulo)
    conteudo = acc.montar_lista(["ana@exemplo.org"], sal="0123456789abcdef0123")
    caminho = tmp_path / "acesso.json"
    caminho.write_bytes(conteudo)
    monkeypatch.setattr(acc, "APPROVED_ACCESS_LIST_HASH", acc.sha256(conteudo))
    assert lista_acesso.main(["segredo", "--lista", str(caminho)]) == 0
    assert acc.segredo_da_lista(conteudo) in capsys.readouterr().out
    monkeypatch.setattr(acc, "APPROVED_ACCESS_LIST_HASH", "0" * 64)
    assert lista_acesso.main(["segredo", "--lista", str(caminho)]) == 2
    assert "Segredo não gerado" in capsys.readouterr().out
