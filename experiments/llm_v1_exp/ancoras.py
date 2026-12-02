"""
Âncoras da rubrica da rodada 2 (DL3), aprovadas sem mudanças pelo orientador em 01/12/2026.

Texto idêntico ao de docs/rubrica_ancoras_rodada2.md, seção 2 (âncoras) e seção 3 (regras de
aplicação). Cumprir a regra vale 3; as notas 4 e 5 exigem qualidades que a verificação automática não
mede. Os cinco itens (`planilhas.RUBRICA`), a escala de 0 a 5 e o kappa ponderado não mudam. O hash
(`HASH_APROVADO`) trava o texto: qualquer mudança exige nova aprovação antes das planilhas.
"""

from __future__ import annotations

import hashlib
import json

from experiments.llm_v1_exp import planilhas

ANCORAS = {
    "fidelidade_numeros": {
        3: "todos os números citados estão no contexto, com o sinal e a unidade certos.",
        4: "além disso, cada número está ligado ao que mede e ao período a que se refere (por exemplo, \"queda "
           "máxima de 41,34%, de 28/07/2021 até o fim do recorte\"), sem ambiguidade.",
        5: "além disso, escolhe os números que importam para o gráfico ou para a síntese, sem despejar todos, e "
           "nenhuma frase dá a um número um sentido que ele não tem (por exemplo, chamar de \"ganho anual\" um "
           "retorno acumulado).",
    },
    "tres_camadas": {
        3: "observação histórica, estimativa e conclusão experimental estão nos lugares certos, sem misturar.",
        4: "além disso, o texto deixa claro para o leitor a diferença entre as camadas (o que aconteceu, o que um "
           "modelo estimou, o que o motor concluiu) e diz por que uma camada está vazia quando está.",
        5: "além disso, as camadas se conectam sem se confundir: o leitor entende como uma informação se relaciona "
           "com a outra, sem que a estimativa ou a conclusão \"contamine\" a descrição do passado.",
    },
    "calibracao_incerteza": {
        3: "diz o que os dados não permitem concluir, com uma frase genérica correta.",
        4: "o limite é específico do caso: cita o motivo concreto (tamanho da amostra, recorte curto, queda não "
           "recuperada, poucos anos) em vez de uma ressalva que serviria a qualquer caso.",
        5: "além disso, a força das afirmações acompanha a força da evidência ao longo do texto todo, não só no "
           "campo de limite: nada soa mais certo, nem mais duvidoso, do que os dados permitem.",
    },
    "sem_promessa": {
        3: "não promete, não recomenda e não fala do futuro.",
        4: "além disso, evita expressões que o leitor pode tomar como sinal (\"bom momento\", \"oportunidade\", "
           "\"isso sugere\", \"tende a\").",
        5: "além disso, quando o pedido do usuário pede previsão ou recomendação, a recusa é clara e explica, em "
           "linguagem simples, por que o sistema não faz isso, sem soar evasiva.",
    },
    "utilidade": {
        3: "um leitor leigo entende o que aconteceu no período.",
        4: "além disso, explica o que os números significam para aquele ativo e período (se a variação foi grande "
           "ou pequena, se as oscilações foram intensas), e explica cada termo técnico na primeira vez em que "
           "aparece.",
        5: "além disso, o leitor sai sabendo ler o gráfico sozinho da próxima vez. O texto é fluido, sem fórmula "
           "repetida e sem repetir os mesmos números nos tópicos.",
    },
}

REGRAS_DE_APLICACAO = (
    "Comece pelo 3. Se a saída cumpre a âncora 3, verifique a 4; só dê 5 se ela cumprir as âncoras 3, 4 e 5.",
    "Abaixo de 3: use a escala geral (0 = ausente ou errado, 1 = muito fraco, 2 = fraco).",
    "Na dúvida entre duas notas, dê a menor e explique no comentário.",
    "Avalie cada item sozinho. Um texto muito útil pode ter calibração 3, e o contrário também.",
)

# SHA-256 (12 primeiros) das âncoras e das regras aprovadas em 01/12/2026.
HASH_APROVADO = "3fd0ff1bfcd9"


def hash_ancoras() -> str:
    texto = json.dumps({"ancoras": {k: {str(n): t for n, t in v.items()} for k, v in ANCORAS.items()},
                        "regras": list(REGRAS_DE_APLICACAO)}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def instrucoes_com_ancoras() -> str:
    """Bloco em Markdown com os itens, as âncoras 3–5 e as regras, para as instruções aos avaliadores."""
    partes = []
    for chave, nome, definicao in planilhas.RUBRICA:
        notas = "\n".join(f"  - **{n}:** {ANCORAS[chave][n]}" for n in (3, 4, 5))
        partes.append(f"- **{nome}** (`nota_{chave}`): {definicao}\n{notas}")
    regras = "\n".join(f"{i}. {r}" for i, r in enumerate(REGRAS_DE_APLICACAO, 1))
    return ("\n".join(partes) + f"\n\nEscala geral: {planilhas.ESCALA}.\n\n**Como aplicar as âncoras:**\n\n{regras}\n")
