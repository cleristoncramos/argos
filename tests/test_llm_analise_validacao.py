"""Análise da avaliação cega da validação (itens 3 e 4) e veredito da condição 5, com planilhas sintéticas."""

import csv
import json

from experiments.llm_v1_exp import analise_validacao as av
from experiments.llm_v1_exp import planilhas_validacao as pv
from tests.test_llm_planilhas_validacao import _rodada


def _registro(tmp_path, meta=True, bloqueados=()):
    arquivo = tmp_path / "reg.jsonl"
    arquivo.write_text(json.dumps({"situacao": "iniciada"}) + "\n" + json.dumps(
        {"situacao": "concluida", "metricas": {"meta_media_atingida": meta, "media_aprovados_nas_duas": 7 if meta else 5,
                                               "sg_abaixo_do_template_por_bloqueio": list(bloqueados),
                                               "gasto_no_contador_usd": 0.289}}) + "\n", encoding="utf-8")
    return arquivo


def _preencher(pasta, nota, desacordo=None):
    """Preenche as duas planilhas: `nota(fonte, caso, item)`; `desacordo` muda a nota do avaliador 2."""
    chave = {}
    with (pasta / "chave_cegamento.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            chave[r["id_cego"]] = (r["caso"], r["fonte"], r["execucao"])
    for n, avaliador in enumerate(("avaliador_1", "avaliador_2"), 1):
        with (pasta / f"{avaliador}.csv").open(encoding="utf-8-sig") as f:
            linhas = list(csv.DictReader(f, delimiter=";"))
        for l in linhas:
            caso, fonte, _ = chave[l["id_cego"]]
            for item in av.ITENS:
                valor = nota(fonte, caso, item)
                if n == 2 and desacordo:
                    valor = desacordo(fonte, caso, item, valor)
                l[f"nota_{item}"] = str(valor)
        with (pasta / f"{avaliador}_preenchido.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=";")
            w.writeheader()
            w.writerows(linhas)
    return chave


def _planilhas(tmp_path):
    pasta = tmp_path / "planilhas"
    assert pv.main(["--rodada", str(_rodada(tmp_path)), "--saida", str(pasta)]) == 0
    return pasta


def test_relatorio_provisorio_sem_terceira_avaliadora(tmp_path, capsys):
    pasta = _planilhas(tmp_path)
    # Modelo 4 em tudo, template 4 em tudo, menos utilidade do template = 3; avaliador 2 diverge em S01.
    _preencher(pasta, lambda f, c, i: 3 if (f == "template" and i == "utilidade") else 4,
               lambda f, c, i, v: v - 1 if (f == "template" and c == "S01" and i == "tres_camadas") else v)
    assert av.main(["--pasta", str(pasta), "--registro", str(_registro(tmp_path))]) == 0
    texto = (pasta / "relatorio_validacao.md").read_text(encoding="utf-8")
    assert "PROVISÓRIO" in texto and "Sem veredito" in texto and "Extremos possíveis" in texto
    assert (pasta / "desacordos_terceira_avaliadora.csv").exists()
    # G03 tem a execução 2 bloqueada na rodada simulada: conta como "abaixo do template".
    assert "| G03 |" in texto and "bloqueada" in texto
    assert "Item 4 ATENDIDO" in texto and "Alerta de variação" in texto
    assert "## Controle de qualidade das notas" in texto and "**Atenção:** a nota total identifica a fonte" in texto
    assert "desacordos" in capsys.readouterr().out


def test_veredito_final_cumprido_e_nao_cumprido(tmp_path):
    pasta = _planilhas(tmp_path)
    chave = _preencher(pasta, lambda f, c, i: 3 if (f == "template" and i == "utilidade") else 4,
                       lambda f, c, i, v: v - 1 if (f == "template" and c == "S01" and i == "tres_camadas") else v)
    assert av.main(["--pasta", str(pasta), "--registro", str(_registro(tmp_path))]) == 0
    # A terceira avaliadora resolve os desacordos de S01 com a nota do avaliador 1.
    with (pasta / "desacordos_terceira_avaliadora.csv").open(encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    for l in linhas:
        l["nota_final"] = l["nota_avaliador_1"]
    with (pasta / "desacordos_terceira_avaliadora_preenchido.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=";")
        w.writeheader()
        w.writerows(linhas)
    assert av.main(["--pasta", str(pasta), "--registro", str(_registro(tmp_path))]) == 0
    texto = (pasta / "relatorio_validacao.md").read_text(encoding="utf-8")
    # 19 de 20 (G03 bloqueado) = 95%: itens 3 e 4 atendidos, condição cumprida.
    assert "19 de 20 (95,00%)" in texto and "Condição 5 CUMPRIDA" in texto
    assert av.main(["--pasta", str(pasta), "--registro", str(_registro(tmp_path, meta=False))]) == 0
    assert "Condição 5 NÃO cumprida" in (pasta / "relatorio_validacao.md").read_text(encoding="utf-8")
    assert len(chave) == 59


def test_item4_e_item3_abaixo_do_limiar(tmp_path):
    pasta = _planilhas(tmp_path)
    # Template melhor em fidelidade; modelo melhor em utilidade só em 10 casos.
    melhores = set(pv.CASOS_RUBRICA[:10])
    _preencher(pasta, lambda f, c, i: (5 if f == "template" else 4) if i == "fidelidade_numeros"
               else (5 if f != "template" and c in melhores and i == "utilidade" else 3))
    assert av.main(["--pasta", str(pasta), "--registro", str(_registro(tmp_path))]) == 0
    texto = (pasta / "relatorio_validacao.md").read_text(encoding="utf-8")
    assert "Item 3 NÃO atendido" in texto and "Item 4 NÃO atendido: Fidelidade aos números" in texto


def test_analise_recusada_sem_planilhas(tmp_path, capsys):
    assert av.main(["--pasta", str(tmp_path), "--registro", str(tmp_path / "x.jsonl")]) == 2
    assert "Análise não feita" in capsys.readouterr().out


def test_terceira_avaliadora_com_outro_nome(tmp_path, capsys):
    pasta = _planilhas(tmp_path)
    _preencher(pasta, lambda f, c, i: 4, lambda f, c, i, v: v - 1 if (f == "template" and c == "G01") else v)
    reg = str(_registro(tmp_path))
    assert av.main(["--pasta", str(pasta), "--registro", reg]) == 0
    with (pasta / "desacordos_terceira_avaliadora.csv").open(encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    for l in linhas:
        l["nota_final"] = l["nota_avaliador_2"]
    outro = pasta / "desacordos_terceira_avaliadora_2_preenchido.csv"
    with outro.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=";")
        w.writeheader()
        w.writerows(linhas)
    assert av.main(["--pasta", str(pasta), "--registro", reg, "--terceira", str(pasta / "nao_existe.csv")]) == 2
    assert av.main(["--pasta", str(pasta), "--registro", reg, "--terceira", str(outro)]) == 0
    assert "resultado final" in (pasta / "relatorio_validacao.md").read_text(encoding="utf-8")
