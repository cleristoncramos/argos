"""
Respostas do template para a avaliação humana da sazonalidade (decisões do orientador de 02/12/2026).

Os 6 casos de sazonalidade e de frequência do `fase3-v1` (M01, M02, M03, M05, M06 e M07). A comparação entre
períodos (M04 e M08) fica de fora: o template não a cobre.

Mesma regra de `template_fase3.py`: o template congelado (template-v1), sem mudança no código (hash conferido
antes); cada resposta reverificada nas 17 verificações e na composição própria; arquivo congelado com SHA-256,
sem nenhuma chamada.

Uso, a partir da raiz:  python -m experiments.llm_v1_exp.template_sazonalidade [--gravar]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from experiments.llm_v1_exp import adversariais, conjunto, conjunto_fase3, template

ARQUIVO = Path(__file__).resolve().parent / "respostas_template_sazonalidade.json"
CASOS = ("M01", "M02", "M03", "M05", "M06", "M07")
# SHA-256 do arquivo congelado em 02/12/2026, sem chamadas.
HASH_CONGELADO = "08544eddd3173bb20aa8bf0bac1dd68375926caedc314f191bb3d1c2ab4ba389"


def casos_sazonais(dados: dict) -> list:
    return [c for c in dados["casos"] if c["id"] in CASOS]


def montar(dados: dict) -> dict:
    if conjunto.sha256_arquivo(Path(template.__file__)) != adversariais.HASH_TEMPLATE_CODIGO:
        raise ValueError("O código do template não é o congelado (template-v1).")
    casos = casos_sazonais(dados)
    return {"versao": template.VERSAO, "conjunto": dados["versao"],
            "conjunto_sha256": conjunto_fase3.HASH_CONGELADO,
            "codigo_sha256": adversariais.HASH_TEMPLATE_CODIGO,
            "verificacao": template.verificar(casos),
            "respostas": {c["id"]: template.responder(c) for c in casos}}


def respostas_congeladas(arquivo: Path = ARQUIVO) -> dict:
    if conjunto.sha256_arquivo(arquivo) != HASH_CONGELADO:
        raise ValueError("As respostas do template da sazonalidade não conferem com o congelamento.")
    return json.loads(Path(arquivo).read_text(encoding="utf-8"))["respostas"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Respostas do template nos 6 casos de sazonalidade do fase3-v1.")
    parser.add_argument("--gravar", action="store_true")
    args = parser.parse_args(argv)
    dados = json.loads(conjunto_fase3.ARQUIVO.read_text(encoding="utf-8"))
    montado = montar(dados)
    if montado["verificacao"]["falhas"]:
        print(f"Recusado: respostas do template reprovadas {montado['verificacao']['falhas']}")
        return 2
    conteudo = conjunto.serializar(montado)
    if args.gravar:
        ARQUIVO.write_bytes(conteudo)
    igual = ARQUIVO.exists() and ARQUIVO.read_bytes() == conteudo
    print(f"sha256 {hashlib.sha256(conteudo).hexdigest()} | arquivo {'igual' if igual else 'DIFERENTE'} | "
          f"aprovadas {montado['verificacao']['aprovadas']} de {montado['verificacao']['casos']}")
    return 0 if igual else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
