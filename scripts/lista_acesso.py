"""
Cria ou confere a lista de acesso do ambiente experimental (condição 3 do portão; DL2-I).

A lista tem identidades reais e fica FORA do repositório; quem a cria é o pesquisador, na própria
máquina. O script mostra só o hash e os códigos (P01 a P05), nunca as identidades.

Uso, a partir da raiz:
    python -m scripts.lista_acesso criar       # pede as identidades, uma por linha, e grava a lista
    python -m scripts.lista_acesso conferir    # mostra o caminho, o hash e se confere com o aprovado
    python -m scripts.lista_acesso segredo     # linha para os segredos do Streamlit Cloud (versão publicada)

Depois de criar ou editar a lista, o hash impresso precisa ser registrado na DL2-I e em
`APPROVED_ACCESS_LIST_HASH` (core/llm_exp_access.py); até lá, ninguém entra.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Callable, Optional

from core import llm_exp_access as acc


def criar(caminho: Path, ler: Callable[[str], str] = input) -> int:
    if not acc.fora_do_repositorio(caminho):
        print("Recusado: a lista não pode ficar dentro da pasta do repositório.")
        return 2
    if caminho.exists() and ler(f"Já existe uma lista em {caminho}. Substituir? (s/n) ").strip().lower() != "s":
        print("Nada foi alterado.")
        return 1
    print(f"Digite as identidades (e-mail do login ou nome combinado), até {acc.MAX_CONTAS}; linha vazia termina.")
    identidades = []
    while len(identidades) < acc.MAX_CONTAS:
        linha = ler(f"P{len(identidades) + 1:02d}: ").strip()
        if not linha:
            break
        identidades.append(linha)
    try:
        conteudo = acc.montar_lista(identidades)
    except acc.ListaInvalida as erro:
        print(f"Lista não gravada: {erro}")
        return 2
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_bytes(conteudo)
    print(f"Lista gravada em {caminho} com {len(identidades)} conta(s).")
    print(f"SHA-256: {acc.sha256(conteudo)}")
    return 0


def conferir(caminho: Path) -> int:
    if not caminho.is_file():
        print(f"Lista ausente: {caminho}")
        return 2
    atual = acc.sha256(caminho.read_bytes())
    aprovado = acc.APPROVED_ACCESS_LIST_HASH
    print(f"Lista: {caminho}\nSHA-256: {atual}")
    print("Aprovado: " + (aprovado or "nenhum registrado") + (" (confere)" if atual == aprovado else " (NÃO confere)"))
    return 0 if atual == aprovado else 1


def segredo(caminho: Path) -> int:
    """
    Imprime a linha a colar nos segredos do app no Streamlit Cloud (Settings → Secrets). A linha contém a
    lista inteira em base64, com as identidades: só para o seu terminal, nunca para o Git nem para chat.
    """
    if conferir(caminho) != 0:
        print("Segredo não gerado: a lista precisa conferir com o hash aprovado.")
        return 2
    print()
    print("Cole a linha abaixo nos segredos do app (Settings → Secrets), junto com GEMINI_API_KEY.")
    print("Ela contém as identidades da lista: não a coloque no Git nem a envie por mensagem.")
    print()
    print(acc.segredo_da_lista(caminho.read_bytes()))
    return 0


def main(argv: Optional[list] = None, ler: Callable[[str], str] = input) -> int:
    args = argparse.ArgumentParser(description="Lista de acesso do ambiente experimental.")
    args.add_argument("acao", choices=("criar", "conferir", "segredo"))
    args.add_argument("--lista", help=f"caminho da lista (padrão: {acc.LISTA_VAR} ou {acc.LISTA_PADRAO})")
    opts = args.parse_args(argv)
    caminho = Path(opts.lista).expanduser() if opts.lista else acc.caminho_da_lista()
    if opts.acao == "criar":
        return criar(caminho, ler)
    return conferir(caminho) if opts.acao == "conferir" else segredo(caminho)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
