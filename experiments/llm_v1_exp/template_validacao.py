"""
Respostas do template para o conjunto de validação `fase2-v1` (DL3), só nos 20 casos da rubrica (S e G).

Usa o template congelado (`template.py`, template-v1) **sem nenhuma mudança no código**: o hash do código
é conferido antes. Os casos de média ficam de fora, como na fase 1 (fora da rubrica), e o compositor de
médias do template é específico das janelas da fase 1 (2021 contra 2016–2020).

Cada resposta é reverificada nas 17 verificações e na composição própria do template. O arquivo
`respostas_template_fase2.json` é congelado com SHA-256 (`HASH_CONGELADO`), sem nenhuma chamada.

Uso, a partir da raiz:  python -m experiments.llm_v1_exp.template_validacao [--gravar]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from experiments.llm_v1_exp import adversariais, conjunto, conjunto_validacao, template

ARQUIVO = Path(__file__).resolve().parent / "respostas_template_fase2.json"
# SHA-256 do arquivo congelado em 01/12/2026, sem chamadas.
HASH_CONGELADO = "7d0b7db5dc32c90eee804addafeb23f2ced388b29bdd231b333a18d59d56f332"
BLOCOS_DA_RUBRICA = ("sintese", "grafico")


def casos_da_rubrica(dados: dict) -> list:
    return [c for c in dados["casos"] if c["bloco"] in BLOCOS_DA_RUBRICA]


def montar(dados: dict) -> dict:
    if conjunto.sha256_arquivo(Path(template.__file__)) != adversariais.HASH_TEMPLATE_CODIGO:
        raise ValueError("O código do template não é o congelado (template-v1).")
    casos = casos_da_rubrica(dados)
    return {"versao": template.VERSAO, "conjunto": dados["versao"],
            "conjunto_sha256": conjunto_validacao.HASH_CONGELADO,
            "codigo_sha256": adversariais.HASH_TEMPLATE_CODIGO,
            "verificacao": template.verificar(casos),
            "respostas": {c["id"]: template.responder(c) for c in casos}}


def respostas_congeladas(arquivo: Path = ARQUIVO) -> dict:
    if conjunto.sha256_arquivo(arquivo) != HASH_CONGELADO:
        raise ValueError("As respostas do template do fase2-v1 não conferem com o congelamento.")
    return json.loads(Path(arquivo).read_text(encoding="utf-8"))["respostas"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Respostas do template no fase2-v1 (casos S e G).")
    parser.add_argument("--gravar", action="store_true")
    args = parser.parse_args(argv)
    dados = json.loads(conjunto_validacao.ARQUIVO.read_text(encoding="utf-8"))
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
