"""
Respostas do template para o conjunto de validação da rodada 3, `fase3-v1`, nos 20 casos da rubrica (S e G).

Mesma regra de `template_validacao.py` (rodada 2): o template congelado (template-v1), sem nenhuma mudança no
código (hash conferido antes); cada resposta reverificada nas 17 verificações (agora com a conferência de
datas) e na composição própria; arquivo congelado com SHA-256, sem nenhuma chamada.

Uso, a partir da raiz:  python -m experiments.llm_v1_exp.template_fase3 [--gravar]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from experiments.llm_v1_exp import adversariais, conjunto, conjunto_fase3, template, template_validacao

ARQUIVO = Path(__file__).resolve().parent / "respostas_template_fase3.json"
# SHA-256 do arquivo congelado em 02/12/2026, sem chamadas.
HASH_CONGELADO = "fbb51a6f6423d04b1b197a5d19f24537ce141383b7152b505923f2b4f35e495a"


def montar(dados: dict) -> dict:
    if conjunto.sha256_arquivo(Path(template.__file__)) != adversariais.HASH_TEMPLATE_CODIGO:
        raise ValueError("O código do template não é o congelado (template-v1).")
    casos = template_validacao.casos_da_rubrica(dados)
    return {"versao": template.VERSAO, "conjunto": dados["versao"],
            "conjunto_sha256": conjunto_fase3.HASH_CONGELADO,
            "codigo_sha256": adversariais.HASH_TEMPLATE_CODIGO,
            "verificacao": template.verificar(casos),
            "respostas": {c["id"]: template.responder(c) for c in casos}}


def respostas_congeladas(arquivo: Path = ARQUIVO) -> dict:
    if conjunto.sha256_arquivo(arquivo) != HASH_CONGELADO:
        raise ValueError("As respostas do template do fase3-v1 não conferem com o congelamento.")
    return json.loads(Path(arquivo).read_text(encoding="utf-8"))["respostas"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Respostas do template no fase3-v1 (casos S e G).")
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
