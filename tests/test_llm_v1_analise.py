"""Análise da avaliação cega da fase 1 (experiments/llm_v1_exp/analise.py), com planilhas sintéticas."""

import csv
import math

import pytest

from experiments.llm_v1_exp import analise, rodada
from experiments.llm_v1_exp.planilhas import CASOS_RUBRICA, FONTE_GROK, FONTE_TEMPLATE

COLUNAS = ["id_cego", "contexto_dado_ao_sistema", "saida_do_sistema",
           *[f"nota_{k}" for k in analise.ITENS], "comentario"]


def _chave():
    chave, n = {}, 0
    for caso in CASOS_RUBRICA:
        for fonte, execucao in ((FONTE_TEMPLATE, ""), (FONTE_GROK, "1"), (FONTE_GROK, "2")):
            n += 1
            chave[f"F1-{n:03d}"] = (caso, fonte, execucao)
    return chave


def _gravar_chave(pasta, chave):
    with (pasta / "chave_cegamento.csv").open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(["id_cego", "caso", "fonte", "execucao"])
        for i, (caso, fonte, execucao) in chave.items():
            escritor.writerow([i, caso, fonte, execucao])


def _gravar(caminho, chave, notas, comentario="ok"):
    """`notas(id, caso, fonte, execução)` devolve as cinco notas."""
    with caminho.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS, delimiter=";")
        escritor.writeheader()
        for i, info in reversed(list(chave.items())):
            linha = {"id_cego": i, "contexto_dado_ao_sistema": f"ctx {i}", "saida_do_sistema": f"saída {i}",
                     "comentario": comentario}
            linha.update({f"nota_{k}": v for k, v in zip(analise.ITENS, notas(i, *info))})
            escritor.writerow(linha)


def _pasta(tmp_path, notas_1, notas_2):
    chave = _chave()
    _gravar_chave(tmp_path, chave)
    for nome in ("avaliador_1", "avaliador_2"):
        _gravar(tmp_path / f"{nome}.csv", chave, lambda *a: [""] * 5)
    _gravar(tmp_path / "avaliador_1_preenchido.csv", chave, notas_1)
    _gravar(tmp_path / "avaliador_2_preenchido.csv", chave, notas_2, comentario="")
    return tmp_path, chave


def test_template_vence_e_resultado_nao_depende_da_terceira(tmp_path):
    def av1(i, caso, fonte, execucao):
        return [5, 5, 5, 5, 5 if fonte == FONTE_TEMPLATE else 4]

    def av2(i, caso, fonte, execucao):
        return [5, 5, 5, 5, 4]

    pasta, chave = _pasta(tmp_path, av1, av2)
    assert analise.main(["--pasta", str(pasta)]) == 0
    texto = (pasta / "relatorio_fase1.md").read_text(encoding="utf-8")
    assert "| Média dos dois avaliadores | 0 de 20 (0%)" in texto
    assert "a favor do Grok (melhor caso) | 20 de 20 (100%)" in texto
    assert "O resultado depende da terceira avaliadora" in texto
    assert "ALERTA de variação" in texto and "Calibração da incerteza" in texto

    with (pasta / "desacordos_terceira_avaliadora.csv").open(encoding="utf-8-sig") as arquivo:
        linhas = list(csv.DictReader(arquivo, delimiter=";"))
    # Só os 20 templates divergem, na utilidade; a planilha não revela fonte, caso nem execução.
    assert len(linhas) == 20 and {l["item"] for l in linhas} == {"Utilidade para o leitor"}
    assert {(l["nota_avaliador_1"], l["nota_avaliador_2"]) for l in linhas} == {("5", "4")}
    assert all(l["saida_do_sistema"] == f"saída {l['id_cego']}" for l in linhas)
    assert not any(c in linhas[0] for c in ("caso", "fonte", "execucao"))


def test_grok_atende_o_criterio(tmp_path):
    def notas(i, caso, fonte, execucao):
        return [5, 5, 4, 5, 5] if fonte == FONTE_GROK or caso == "S01" else [5, 4, 4, 5, 3]

    pasta, chave = _pasta(tmp_path, notas, notas)
    a, b = (analise.ler_planilha(pasta / f"{n}_preenchido.csv", set(chave)) for n in ("avaliador_1", "avaliador_2"))
    casos = analise.comparar_casos(chave, analise.notas_resolvidas(a, b, chave))
    resumo = analise.resumo_criterio(casos)
    assert resumo["consenso"] == 20 and resumo["atende"] and resumo["template_vence"] == 0
    assert casos[0]["template"] == casos[0]["grok"][0] == 24
    conc = analise.concordancia(a, b)
    assert conc["todos"]["exata"] == 1 and math.isnan(conc["sem_promessa"]["kappa"])
    assert analise.desacordos(a, b) == []
    texto = analise.relatorio({"avaliador_1": a, "avaliador_2": b}, chave, rodada.carregar_conjunto())
    assert "O resultado não depende da terceira avaliadora" in texto and "o critério é atendido." in texto


def test_consenso_exige_as_duas_execucoes(tmp_path):
    def notas(i, caso, fonte, execucao):
        return [5, 5, 5, 5, 3 if execucao == "2" else 5]

    pasta, chave = _pasta(tmp_path, notas, notas)
    a = analise.ler_planilha(pasta / "avaliador_1_preenchido.csv", set(chave))
    resumo = analise.resumo_criterio(analise.comparar_casos(chave, analise.notas_resolvidas(a, a, chave)))
    assert resumo["consenso"] == 0 and resumo["execucoes"] == 20 and resumo["fracao_execucoes"] == 0.5
    assert not resumo["atende"] and resumo["template_vence"] == 0


def test_planilha_invalida(tmp_path):
    pasta, chave = _pasta(tmp_path, lambda *a: [5, 5, 5, 5, 6], lambda *a: [5] * 5)
    assert analise.main(["--pasta", str(pasta)]) == 2
    with pytest.raises(analise.PlanilhaInvalida, match="nota inválida"):
        analise.ler_planilha(pasta / "avaliador_1_preenchido.csv", set(chave))
    with pytest.raises(analise.PlanilhaInvalida, match="ids diferentes"):
        analise.ler_planilha(pasta / "avaliador_2_preenchido.csv", set(chave) | {"F1-999"})
    assert analise.main(["--pasta", str(tmp_path / "nao_existe")]) == 2


def test_metricas_arredondadas_na_planilha():
    lista = analise.metricas_arredondadas(rodada.carregar_conjunto())
    # -0,733 virou -0,73 na planilha; -0,260 com três casas não perde nada.
    assert {(m["caso"], m["recebido"], m["exibido"]) for m in lista} == {("G02", "-0,733", "-0,73")}
    dados = {"casos": [{"id": "S01", "contexto": {"historical": {"metrics": [
        {"label": "x", "value": 1.5, "decimals": 2}, {"label": "y", "value": 0.1234, "decimals": 4}]}}},
        {"id": "M01", "contexto": {"historical": {"metrics": [{"label": "z", "value": 0.1234, "decimals": 4}]}}}]}
    assert [m["metrica"] for m in analise.metricas_arredondadas(dados)] == ["y"]
    texto = analise.relatorio(*_minimo(), {"casos": []})
    assert "Nenhuma métrica exibida com menos casas" in texto


def _minimo():
    chave = _chave()
    planilha = {i: {"notas": dict.fromkeys(analise.ITENS, 5), "comentario": ""} for i in chave}
    return {"avaliador_1": planilha, "avaliador_2": planilha}, chave


def test_limitacoes_do_cegamento(tmp_path):
    chave = _chave()

    def planilha(regra):
        return {i: {"notas": dict(zip(analise.ITENS, regra(*chave[i]))), "comentario": ""} for i in chave}

    separa = planilha(lambda caso, fonte, ex: [5, 5, 5, 5, 5 if fonte == FONTE_TEMPLATE else 4])
    igual = planilha(lambda caso, fonte, ex: [5] * 5)
    assert analise.separacao_por_fonte(separa, chave) == 1.0
    # Sem diferença nas notas, o melhor que se faz é chutar a fonte mais comum (40 de 60).
    assert analise.separacao_por_fonte(igual, chave) == pytest.approx(40 / 60)

    textos = {i: ("em 29/07/2016" if fonte == FONTE_GROK or caso == "S01" else "sem data")
              for i, (caso, fonte, _) in chave.items()}
    assert analise.saidas_com_data(textos, chave) == {FONTE_TEMPLATE: (1, 20), FONTE_GROK: (40, 40)}

    texto = analise.relatorio({"avaliador_1": separa, "avaliador_2": igual}, chave, {"casos": []}, textos)
    secao = texto.split("## 7. Limitações do cegamento")[1].split("## 8. Fora da rubrica")[0]
    assert "40 de 40 saídas do Grok citam datas, contra 1 de 20 do template" in secao
    assert "100% das saídas no avaliador 1 e 67% das saídas no avaliador 2" in secao
    assert "Familiaridade do avaliador 1" in secao and "Mitigações aplicadas" in secao
    assert "Vestígio das datas" not in analise.relatorio(*_minimo(), {"casos": []})

    pasta, _ = _pasta(tmp_path, lambda *a: [5] * 5, lambda *a: [5] * 5)
    assert analise.main(["--pasta", str(pasta)]) == 0
    assert "Vestígio das datas:** 0 de 40" in (pasta / "relatorio_fase1.md").read_text(encoding="utf-8")


def _gravar_resolucoes(pasta, linhas):
    with (pasta / "desacordos_terceira_avaliadora_preenchido.csv").open("w", newline="", encoding="utf-8-sig") as arq:
        escritor = csv.writer(arq, delimiter=";")
        escritor.writerow(["id_cego", "item", "nota_avaliador_1", "nota_avaliador_2", "contexto_dado_ao_sistema",
                           "saida_do_sistema", "nota_final", "justificativa"])
        for id_cego, item, final in linhas:
            escritor.writerow([id_cego, item, "", "", "", "", final, "motivo"])


def test_notas_finais_da_terceira_avaliadora(tmp_path):
    # Avaliador 1 dá 5 de utilidade ao template e 4 ao Grok; avaliador 2 dá 4 a todos.
    def av1(i, caso, fonte, execucao):
        return [5, 5, 5, 5, 5 if fonte == FONTE_TEMPLATE else 4]

    pasta, chave = _pasta(tmp_path, av1, lambda *a: [5, 5, 5, 5, 4])
    ids_tpl = sorted(i for i, v in chave.items() if v[1] == FONTE_TEMPLATE)
    # Fica com o avaliador 2 em todos, menos um, em que fica com o 1, e outro com nota própria.
    linhas = [(i, "Utilidade para o leitor", "4") for i in ids_tpl]
    linhas[0] = (ids_tpl[0], "Utilidade para o leitor", "5")
    linhas[1] = (ids_tpl[1], "Utilidade para o leitor", "3")
    _gravar_resolucoes(pasta, linhas)
    assert analise.main(["--pasta", str(pasta)]) == 0
    texto = (pasta / "relatorio_fase1.md").read_text(encoding="utf-8")
    assert "**Notas finais (desacordos resolvidos pela terceira avaliadora)** | 19 de 20 (95%)" in texto
    assert "em 19 de 20 casos, e o critério é atendido" in texto
    assert "nota do avaliador 1 em 1, com a do avaliador 2 em 18 e deu outra nota em 1" in texto
    assert "## 2. Notas por caso (notas finais)" in texto and "ficou com a do avaliador 1 em 1 de 20" in texto

    a, b = (analise.ler_planilha(pasta / f"{n}_preenchido.csv", set(chave)) for n in ("avaliador_1", "avaliador_2"))
    lista = analise.desacordos(a, b)
    final = analise.notas_finais(a, b, analise.ler_resolucoes(pasta / "desacordos_terceira_avaliadora_preenchido.csv", lista))
    assert final[ids_tpl[0]] == 25 and final[ids_tpl[1]] == 23 and final[ids_tpl[2]] == 24


@pytest.mark.parametrize("linhas, erro", [
    ([("F1-001", "Utilidade para o leitor", "")], "nota final inválida"),
    ([("F1-002", "Utilidade para o leitor", "4")], "não é um desacordo"),
    ([], "faltam resoluções de 1"),
])
def test_resolucoes_invalidas(tmp_path, linhas, erro):
    def av1(i, caso, fonte, execucao):
        return [5, 5, 5, 5, 4 if i == "F1-001" else 5]

    pasta, chave = _pasta(tmp_path, av1, lambda *a: [5] * 5)
    _gravar_resolucoes(pasta, linhas)
    assert analise.main(["--pasta", str(pasta)]) == 2
    a, b = (analise.ler_planilha(pasta / f"{n}_preenchido.csv", set(chave)) for n in ("avaliador_1", "avaliador_2"))
    with pytest.raises(analise.PlanilhaInvalida, match=erro):
        analise.ler_resolucoes(pasta / "desacordos_terceira_avaliadora_preenchido.csv", analise.desacordos(a, b))
