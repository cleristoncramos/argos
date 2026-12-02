"""
Lista de acesso do ambiente experimental: condição 3 do portão de ativação (DL1; DL1-C; DL2-I, 29/11/2026).

Regras:
- a lista fica FORA do Git, num arquivo JSON local (padrão: ~/.argos/acesso_experimental.json, ou o
  caminho de ARGOS_ACESSO_LISTA), com até cinco contas (DL1-C);
- a lista é versionada pelo hash: o SHA-256 do arquivo tem de ser igual ao hash aprovado e registrado
  na DL2-I (`APPROVED_ACCESS_LIST_HASH`). Editar a lista muda o hash e bloqueia o acesso até o novo
  hash ser registrado. O campo `sal` (aleatório) impede que o hash publicado permita adivinhar as
  identidades da lista;
- a identificação é por identidade verificada (login do Streamlit, quando configurado) ou declarada
  pela pessoa no início da sessão. Nenhum token ou credencial fica no repositório;
- o registro de acesso (logs/, fora do Git) grava o código da conta (P01 a P05), nunca a identidade
  nem o e-mail, junto do resultado, do método de identificação e do hash da lista.

Formato da lista:
    {"versao": 1, "sal": "<texto aleatório>", "contas": [{"codigo": "P01", "identidade": "nome@exemplo"}]}
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os
import re
import secrets
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable, Mapping, Optional

from core.clock import now_brasilia

MAX_CONTAS = 5
LISTA_VAR = "ARGOS_ACESSO_LISTA"
LISTA_PADRAO = Path.home() / ".argos" / "acesso_experimental.json"
# Versão publicada (Streamlit Cloud; pedido do autor de 02/12/2026, com autorização do orientador informada
# por ele): a lista vem de um segredo do app, em base64 (os bytes exatos, para o hash conferir). O Streamlit
# Cloud expõe os segredos de primeiro nível como variáveis de ambiente. A lista é gravada numa pasta
# temporária do sistema, fora do repositório, e passa pela mesma conferência de hash e de formato.
LISTA_SEGREDO_VAR = "ARGOS_ACESSO_LISTA_B64"
LISTA_DO_SEGREDO = Path(tempfile.gettempdir()) / "argos" / "acesso_experimental.json"
REGISTRO = Path(__file__).resolve().parent.parent / "logs" / "acesso_experimental.jsonl"
RAIZ_DO_REPOSITORIO = Path(__file__).resolve().parent.parent

# Hash da lista aprovada (DL2-I, 29/11/2026: 4 contas, P01 a P04). Editar a lista muda o hash e
# bloqueia o acesso até o novo valor ser registrado aqui e na DL2-I.
APPROVED_ACCESS_LIST_HASH: Optional[str] = "6ad03dc2c4e26d7a4f4a1da143d08c736a0375b4d8015adb6a477ff1f8b2061c"

METODO_VERIFICADO = "verificada"
METODO_DECLARADO = "declarada"

MOTIVO_SEM_HASH = "hash_da_lista_nao_registrado"
MOTIVO_AUSENTE = "lista_ausente"
MOTIVO_HASH = "hash_da_lista_divergente"
MOTIVO_INVALIDA = "lista_invalida"
MOTIVO_SEM_IDENTIDADE = "sem_identidade"
MOTIVO_FORA = "fora_da_lista"
MOTIVOS_DA_LISTA = (MOTIVO_SEM_HASH, MOTIVO_AUSENTE, MOTIVO_HASH, MOTIVO_INVALIDA)

_CODIGO = re.compile(r"^P0[1-5]$")


class ListaInvalida(ValueError):
    def __init__(self, motivo: str, detalhe: str = ""):
        super().__init__(f"{motivo}: {detalhe}" if detalhe else motivo)
        self.motivo = motivo


@dataclass(frozen=True)
class Decisao:
    permitido: bool
    motivo: str = ""
    codigo: Optional[str] = None
    metodo: str = ""
    lista_hash: str = ""

    @property
    def problema_na_lista(self) -> bool:
        return self.motivo in MOTIVOS_DA_LISTA


def caminho_da_lista(env: Optional[Mapping] = None, destino: Optional[Path] = None) -> Path:
    """O arquivo indicado em ARGOS_ACESSO_LISTA; senão, a lista do segredo (se houver); senão, ~/.argos."""
    env = os.environ if env is None else env
    valor = str(env.get(LISTA_VAR, "")).strip()
    if valor:
        return Path(valor).expanduser()
    segredo = str(env.get(LISTA_SEGREDO_VAR, "")).strip()
    if segredo:
        return lista_do_segredo(segredo, destino or LISTA_DO_SEGREDO)
    return LISTA_PADRAO


def lista_do_segredo(valor_b64: str, destino: Path) -> Path:
    """Grava os bytes do segredo (base64) em `destino`, só se mudaram. Base64 inválido: lista ilegível."""
    try:
        conteudo = base64.b64decode(valor_b64, validate=True)
    except (binascii.Error, ValueError):
        conteudo = b"segredo em base64 invalido"
    destino = Path(destino)
    try:
        if not destino.is_file() or destino.read_bytes() != conteudo:
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(conteudo)
    except OSError:  # pasta temporária indisponível: a lista fica ausente e ninguém entra
        pass
    return destino


def segredo_da_lista(conteudo: bytes) -> str:
    """A linha do arquivo de segredos do Streamlit com a lista em base64 (não imprimir em lugar público)."""
    return f'{LISTA_SEGREDO_VAR} = "{base64.b64encode(conteudo).decode("ascii")}"'



def normalizar(identidade: Optional[str]) -> str:
    return " ".join(str(identidade or "").split()).casefold()


def sha256(conteudo: bytes) -> str:
    return hashlib.sha256(conteudo).hexdigest()


def _validar(dados) -> dict:
    """{identidade normalizada: código}; erro se o formato não for o da lista."""
    if not isinstance(dados, dict) or dados.get("versao") != 1:
        raise ListaInvalida(MOTIVO_INVALIDA, "versão ausente ou desconhecida")
    if not isinstance(dados.get("sal"), str) or len(dados["sal"]) < 16:
        raise ListaInvalida(MOTIVO_INVALIDA, "sal ausente ou curto")
    contas = dados.get("contas")
    if not isinstance(contas, list) or not 1 <= len(contas) <= MAX_CONTAS:
        raise ListaInvalida(MOTIVO_INVALIDA, f"a lista deve ter de 1 a {MAX_CONTAS} contas")
    mapa = {}
    for conta in contas:
        codigo = conta.get("codigo") if isinstance(conta, dict) else None
        identidade = normalizar(conta.get("identidade")) if isinstance(conta, dict) else ""
        if not isinstance(codigo, str) or not _CODIGO.match(codigo) or not identidade:
            raise ListaInvalida(MOTIVO_INVALIDA, "conta sem código (P01 a P05) ou sem identidade")
        if identidade in mapa or codigo in mapa.values():
            raise ListaInvalida(MOTIVO_INVALIDA, "código ou identidade repetidos")
        mapa[identidade] = codigo
    return mapa


def carregar_lista(caminho: Path, hash_aprovado: Optional[str]) -> tuple[dict, str]:
    """(identidade normalizada → código, hash do arquivo). Levanta ListaInvalida com o motivo."""
    if not hash_aprovado:
        raise ListaInvalida(MOTIVO_SEM_HASH)
    caminho = Path(caminho)
    if not caminho.is_file():
        raise ListaInvalida(MOTIVO_AUSENTE, str(caminho))
    conteudo = caminho.read_bytes()
    atual = sha256(conteudo)
    if atual != hash_aprovado:
        raise ListaInvalida(MOTIVO_HASH, f"arquivo {atual[:12]}…, aprovado {hash_aprovado[:12]}…")
    try:
        dados = json.loads(conteudo.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as erro:
        raise ListaInvalida(MOTIVO_INVALIDA, "JSON ilegível") from erro
    return _validar(dados), atual


def verificar(identidade: Optional[str], metodo: str, caminho: Optional[Path] = None,
              hash_aprovado: Optional[str] = None, env: Optional[Mapping] = None) -> Decisao:
    """Decide o acesso de uma identidade. Sem lista válida, ninguém entra."""
    hash_aprovado = APPROVED_ACCESS_LIST_HASH if hash_aprovado is None else hash_aprovado
    try:
        mapa, atual = carregar_lista(caminho or caminho_da_lista(env), hash_aprovado)
    except ListaInvalida as erro:
        return Decisao(False, erro.motivo, metodo=metodo)
    chave = normalizar(identidade)
    if not chave:
        return Decisao(False, MOTIVO_SEM_IDENTIDADE, metodo=metodo, lista_hash=atual)
    codigo = mapa.get(chave)
    if codigo is None:
        return Decisao(False, MOTIVO_FORA, metodo=metodo, lista_hash=atual)
    return Decisao(True, "", codigo, metodo, atual)


def registrar(decisao: Decisao, evento: str, pagina: str, caminho: Path = REGISTRO,
              now: Callable[[], datetime] = now_brasilia) -> dict:
    """Uma linha por evento de acesso, sem identidade nem e-mail. Devolve a linha gravada."""
    linha = {"quando": now().isoformat(timespec="seconds"), "evento": evento, "pagina": pagina,
             "resultado": "permitido" if decisao.permitido else "negado", "motivo": decisao.motivo,
             "conta": decisao.codigo or "", "metodo": decisao.metodo, "lista_sha256": decisao.lista_hash}
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(linha, ensure_ascii=False) + "\n")
    return linha


def montar_lista(identidades: Iterable[str], sal: Optional[str] = None) -> bytes:
    """Conteúdo de uma lista nova, com códigos P01 em diante e sal aleatório. Valida antes de devolver."""
    contas = [{"codigo": f"P{n:02d}", "identidade": " ".join(str(i).split())}
              for n, i in enumerate(identidades, start=1)]
    dados = {"versao": 1, "sal": sal or secrets.token_hex(16), "contas": contas}
    _validar(dados)
    return (json.dumps(dados, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def fora_do_repositorio(caminho: Path, raiz: Path = RAIZ_DO_REPOSITORIO) -> bool:
    """A lista não pode ficar dentro da pasta do repositório (iria para o Git por engano)."""
    caminho, raiz = Path(caminho).resolve(), Path(raiz).resolve()
    return raiz != caminho and raiz not in caminho.parents
