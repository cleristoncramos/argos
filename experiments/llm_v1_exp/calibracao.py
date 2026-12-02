"""
Calibração da rodada 2 (DL3, decisões do orientador de 01/12/2026; desenho em docs/llm_rodada2_plano.md).

- Provedor: Gemini (`core/llm_provider.GEMINI`). Prompt: v1.1-experimental (`PROMPT_VERSION_V1_1`).
- Casos: os 28 já conhecidos do conjunto fase1-v2 (S01–S12, G01–G08, M01–M08), uma execução por caso.
- No máximo 3 iterações registradas. Cada iteração grava, antes da primeira chamada, uma linha em
  `calibracao_r2.jsonl` (versionado) com o hash do prompt, o que mudou e o motivo; ao fim, outra linha
  com as métricas. Duas iterações com o mesmo texto de prompt são recusadas.
- Medidas automáticas: aprovação nas 17 verificações (no total e por grupo, com a meta de 7 de 8 nos
  casos de média), verificações reprovadas e indicadores de didática (heurísticos, só para leitura do
  desenvolvedor). Sem notas de rubrica, para não antecipar a avaliação cega.
- Custo no contador próprio (`logs/llm_custos_calibracao_r2.jsonl`, teto de US$ 2 e 180 tentativas
  para as 3 iterações), dentro do limite da DL1-D. A chave vem de GEMINI_API_KEY e nunca é impressa.
- Rodada de avaliação: nada é exibido; as respostas ficam em `resultados/` (fora do Git).

Uso, a partir da raiz:
    python -m experiments.llm_v1_exp.calibracao --plano
    python -m experiments.llm_v1_exp.calibracao --mudanca "..." --motivo "..."
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from core import llm_exp_prompts as ep
from core import llm_provider as lp
from experiments.llm_v1_exp import gemini, rodada

VERSAO = ep.PROMPT_VERSION_V1_1
ITERACOES_MAX = 3
REGISTRO = Path(__file__).resolve().parent / "calibracao_r2.jsonl"
LEDGER = lp.LEDGER_FILE.with_name("llm_custos_calibracao_r2.jsonl")
# Rodada 3 (decisões do orientador de 02/12/2026): prompt v1.2, registro e contador próprios. A rodada 2
# continua o padrão (o registro dela está encerrado); a 3 se escolhe com --rodada r3.
RODADAS = {
    "r2": {"versao": ep.PROMPT_VERSION_V1_1, "registro": REGISTRO, "ledger": LEDGER},
    "r3": {"versao": ep.PROMPT_VERSION_V1_2,
           "registro": Path(__file__).resolve().parent / "calibracao_r3.jsonl",
           "ledger": lp.LEDGER_FILE.with_name("llm_custos_calibracao_r3.jsonl")},
}
CAP_USD = 2.0
MAX_TENTATIVAS = 180
META_MEDIA = 7
CASOS = re.compile(r"^[SGM]\d\d$")
PRIMEIRA_MUDANCA = "Prompt v1.1 como proposto em docs/prompt_v1.1_proposta.md, sem mudanças."
PRIMEIRO_MOTIVO = "Primeira iteração da calibração (DL3, 01/12/2026)."

_IDENTIFICADOR = re.compile(r"\b[a-z0-9]+(?:_[a-z0-9]+)+\b")
_DRAWDOWN_EXPLICADO = re.compile(r"queda máxima|a partir de (um|uma|o|a) (pico|máxima|topo)")
_FUTURO = re.compile(r"\bisso (sugere|indica)\b", re.IGNORECASE)
_SEM_TEXTO = {"id", "rotulo", "unidade", "tratamento_do_pedido", "filtros_aplicados", "situacao", "codigo"}


class CalibracaoRecusada(Exception):
    """A iteração não pode rodar (limite de iterações ou prompt repetido)."""


def itens(dados: dict) -> list:
    return [item for item in rodada.plano(dados) if CASOS.match(item[0])]


def ler_registro(arquivo: Path = REGISTRO) -> list:
    if not arquivo.exists():
        return []
    return [json.loads(l) for l in arquivo.read_text(encoding="utf-8").splitlines() if l.strip()]


def proxima_iteracao(registro: list, prompt_hash: str) -> int:
    if any(l["situacao"] == "encerrada" for l in registro):
        raise CalibracaoRecusada("a calibração foi encerrada; o prompt está congelado")
    iniciadas = [l for l in registro if l["situacao"] == "iniciada"]
    if len(iniciadas) >= ITERACOES_MAX:
        raise CalibracaoRecusada(f"limite de {ITERACOES_MAX} iterações atingido; o resultado volta ao orientador")
    if any(l["prompt_hash"] == prompt_hash for l in iniciadas):
        raise CalibracaoRecusada(f"o prompt {prompt_hash} já rodou numa iteração; mude o texto antes")
    return len(iniciadas) + 1


def encerrar(registro_arq: Path, iteracao: int, decisao: str, agora: Callable, versao: str = VERSAO) -> dict:
    """Grava o encerramento da calibração, com o prompt congelado (o da iteração escolhida)."""
    registro = ler_registro(registro_arq)
    alvo = [l for l in registro if l["situacao"] == "concluida" and l["iteracao"] == iteracao]
    if not alvo or any(l["situacao"] == "encerrada" for l in registro):
        raise CalibracaoRecusada("só se encerra uma vez, numa iteração concluída")
    if alvo[-1]["prompt_hash"] != ep.prompt_hash(versao):
        raise CalibracaoRecusada("o prompt do código não é o da iteração escolhida")
    linha = {"situacao": "encerrada", "iteracao": iteracao, "prompt_version": versao,
             "prompt_hash": alvo[-1]["prompt_hash"], "prompt_fingerprint": alvo[-1]["prompt_fingerprint"],
             "decisao": decisao, "horario": agora().isoformat(timespec="seconds")}
    _gravar(registro_arq, linha)
    return linha


def iteracao_aberta(registro: list) -> Optional[dict]:
    """A última iteração iniciada sem linha de conclusão (interrompida), se houver."""
    iniciadas = [l for l in registro if l["situacao"] == "iniciada"]
    if not iniciadas:
        return None
    ultima = iniciadas[-1]
    concluida = any(l["situacao"] == "concluida" and l["iteracao"] == ultima["iteracao"] for l in registro)
    return None if concluida else ultima


def _textos(no, chave: str = "") -> list:
    if chave in _SEM_TEXTO:
        return []
    if isinstance(no, str):
        return [no]
    if isinstance(no, dict):
        return [t for k, v in no.items() for t in _textos(v, k)]
    if isinstance(no, list):
        return [t for v in no for t in _textos(v, chave)]
    return []


def didatica(bruto: Optional[str], contexto: dict) -> Optional[dict]:
    """Indicadores heurísticos de uma resposta (None se ela não for um JSON legível)."""
    try:
        dados = json.loads(bruto or "")
    except ValueError:
        return None
    if not isinstance(dados, dict):
        return None
    textos = " ".join(_textos(dados))
    resumo = str(dados.get("resumo", ""))
    leituras = [str(m.get("leitura", "")) for m in (dados.get("observacao_historica") or {}).get("metricas_relevantes") or []
                if isinstance(m, dict)]
    codigo = str(contexto.get("asset", "")).split(".")[0]
    usa_drawdown = "drawdown" in textos.lower()
    return {
        "ativo_no_resumo": bool(codigo) and codigo in resumo and str(contexto.get("asset_name", "")) in resumo,
        "identificadores_internos": sorted(set(_IDENTIFICADOR.findall(textos))),
        "drawdown_sem_explicacao": usa_drawdown and not _DRAWDOWN_EXPLICADO.search(textos.lower()),
        "leituras": len(leituras),
        "leituras_com_numero": sum(bool(re.search(r"\d", l)) for l in leituras),
        "leituras_acima_de_20_palavras": sum(len(l.split()) > 20 for l in leituras),
        "futuro_com_sugere_ou_indica": len(_FUTURO.findall(textos)),
    }


def metricas(linhas: list, contextos: dict) -> dict:
    aprovados = {l["caso"] for l in linhas if l["status"] == "avaliacao"}
    grupos = {g: [l["caso"] for l in linhas if l["caso"][0] == g] for g in "SGM"}
    media = sum(c in aprovados for c in grupos["M"])
    leituras = [d for l in linhas if (d := didatica(l.get("resposta"), contextos[l["caso"]])) is not None]
    return {
        "casos": len(linhas),
        "aprovados": len(aprovados),
        "aprovados_por_grupo": {g: f"{sum(c in aprovados for c in casos)} de {len(casos)}" for g, casos in grupos.items()},
        "media_aprovados": media,
        "meta_media_atingida": media >= META_MEDIA,
        "verificacoes_reprovadas": dict(Counter(v for l in linhas for v in l["verificacoes_reprovadas"])),
        "situacoes": dict(Counter(f"{l['status']}:{l['motivo'].split(':')[0]}" for l in linhas)),
        "regeneracoes": sum(l["regeneracoes"] for l in linhas),
        "didatica": {
            "respostas_legiveis": len(leituras),
            "sem_ativo_no_resumo": sorted(l["caso"] for l in linhas
                                          if (d := didatica(l.get("resposta"), contextos[l["caso"]])) and not d["ativo_no_resumo"]),
            "com_identificador_interno": sum(bool(d["identificadores_internos"]) for d in leituras),
            "identificadores": sorted({i for d in leituras for i in d["identificadores_internos"]}),
            "drawdown_sem_explicacao": sum(d["drawdown_sem_explicacao"] for d in leituras),
            "leituras": sum(d["leituras"] for d in leituras),
            "leituras_com_numero": sum(d["leituras_com_numero"] for d in leituras),
            "leituras_acima_de_20_palavras": sum(d["leituras_acima_de_20_palavras"] for d in leituras),
            "futuro_com_sugere_ou_indica": sum(d["futuro_com_sugere_ou_indica"] for d in leituras),
        },
        "versoes_devolvidas": sorted({v for l in linhas for v in l["versoes_devolvidas"]}),
    }


def _gravar(arquivo: Path, linha: dict) -> None:
    with arquivo.open("a", encoding="utf-8") as saida:
        saida.write(json.dumps(linha, ensure_ascii=False) + "\n")


def main(argv: Optional[list] = None, transport: Callable = lp.http_transport,
         ler_chave: Optional[Callable] = None, agora: Callable = lambda: datetime.now(timezone.utc)) -> int:
    args = argparse.ArgumentParser(description="Calibração da rodada 2 (DL3): Gemini, prompt v1.1, 28 casos.")
    args.add_argument("--plano", action="store_true", help="só mostra o plano, sem chamar")
    args.add_argument("--mudanca", help="o que mudou no prompt desde a iteração anterior")
    args.add_argument("--motivo", help="por que mudou (falha observada na iteração anterior)")
    args.add_argument("--retomar", action="store_true",
                      help="conclui a iteração interrompida, só nos casos que faltam, com o mesmo prompt")
    args.add_argument("--rodada", choices=sorted(RODADAS), default="r2")
    args.add_argument("--registro", help="registro das iterações (padrão: o da rodada)")
    args.add_argument("--ledger", help="contador de custo (padrão: o da rodada)")
    args.add_argument("--saida", default=str(rodada.PASTA))
    opts = args.parse_args(argv)
    rodada_cfg = RODADAS[opts.rodada]
    versao = rodada_cfg["versao"]
    registro_arq = Path(opts.registro or rodada_cfg["registro"])
    ledger_arq = opts.ledger or rodada_cfg["ledger"]
    hash_atual = ep.prompt_hash(versao)
    try:
        dados = rodada.carregar_conjunto()
        rodada.conferir_protocolo()
        registro = ler_registro(registro_arq)
        aberta = iteracao_aberta(registro)
        if opts.retomar:
            if not aberta:
                raise CalibracaoRecusada("não há iteração interrompida para retomar")
            if aberta["prompt_hash"] != hash_atual:
                raise CalibracaoRecusada("o prompt mudou desde o início da iteração; não dá para retomar")
            n = aberta["iteracao"]
        elif aberta:
            raise CalibracaoRecusada(f"a iteração {aberta['iteracao']} foi interrompida; conclua-a com --retomar")
        else:
            n = proxima_iteracao(registro, hash_atual)
        if n > 1 and not opts.retomar and not (opts.mudanca and opts.motivo):
            raise CalibracaoRecusada("da segunda iteração em diante, --mudanca e --motivo são obrigatórios")
    except (rodada.RodadaRecusada, CalibracaoRecusada, ValueError) as erro:
        print(f"Calibração recusada: {erro}")
        return 2
    lista = todos = itens(dados)
    feitas: list = []
    if opts.retomar:
        saida = Path(opts.saida) / aberta["respostas"]
        if saida.exists():
            feitas = [json.loads(l) for l in saida.read_text(encoding="utf-8").splitlines() if l.strip()]
        lista = [item for item in todos if item[0] not in {l["caso"] for l in feitas}]
    print(f"Plano: iteração {n} de {ITERACOES_MAX}{' (retomada)' if opts.retomar else ''}, {len(lista)} casos x 1 execução, {lp.GEMINI.model}, "
          f"prompt {versao} ({hash_atual})")
    if opts.plano:
        return 0
    chave = (ler_chave or gemini.chave_do_usuario)(lp.GEMINI)
    if not chave:
        print(f"Calibração recusada: {lp.GEMINI.key_env} ausente.")
        return 2
    carimbo = agora()
    if not opts.retomar:
        saida = Path(opts.saida) / f"calibracao_{opts.rodada}_it{n}_{carimbo:%Y%m%dT%H%M%SZ}.jsonl"
    base = {"iteracao": n, "prompt_version": versao, "prompt_hash": hash_atual,
            "prompt_fingerprint": ep.prompt_fingerprint(versao), "provedor": lp.GEMINI.name,
            "modelo": lp.GEMINI.model, "respostas": saida.name}
    if opts.retomar:
        _gravar(registro_arq, {**base, "situacao": "retomada", "horario": carimbo.isoformat(timespec="seconds"),
                               "casos_ja_feitos": len(feitas), "casos_restantes": [c for c, _ in lista]})
    else:
        _gravar(registro_arq, {**base, "situacao": "iniciada", "horario": carimbo.isoformat(timespec="seconds"),
                               "mudanca": opts.mudanca or PRIMEIRA_MUDANCA, "motivo": opts.motivo or PRIMEIRO_MOTIVO})
    ledger = lp.BudgetLedger(ledger_arq, cap_usd=CAP_USD, max_calls=MAX_TENTATIVAS)
    erros: list = []
    linhas = rodada.executar(lista, 1, chave, ledger, saida, transport=gemini.transporte_com_erros(erros, transport),
                             provider=lp.GEMINI, agora=agora, prompt_version=versao)
    del chave
    resultado = {**metricas(feitas + linhas, dict(todos)), "erros_da_api": erros,
                 "gasto_no_contador_usd": round(ledger.spent(), 6), "tentativas_no_contador": len(ledger.entries())}
    _gravar(registro_arq, {**base, "situacao": "concluida", "horario": agora().isoformat(timespec="seconds"),
                           "metricas": resultado})
    for l in linhas:
        print(f"{l['caso']} {l['status']} ({l['motivo']}) reprovadas={l['verificacoes_reprovadas']} "
              f"regeneracoes={l['regeneracoes']}")
    print(json.dumps(resultado, ensure_ascii=False))
    print(f"Respostas: {saida}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
