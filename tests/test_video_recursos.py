"""Animação do vídeo da página inicial (scripts/video_recursos/animacao.html), refeita em 03/12/2026."""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ANIMACAO = (RAIZ / "scripts/video_recursos/animacao.html").read_text(encoding="utf-8")


def test_uma_duracao_por_cena_e_explicacao_assistida_no_roteiro():
    cenas = re.findall(r'<section class="scene[^"]*" data-name="([^"]+)"', ANIMACAO)
    duracoes = re.search(r"const DURATIONS = \[([^\]]+)\]", ANIMACAO).group(1).split(",")
    assert len(cenas) == len(duracoes) == 12
    assert "Explicação ✨" in cenas and "Transparência" in cenas
    assert 60 <= sum(float(d) for d in duracoes) <= 90          # vídeo curto, de 30 a 90 s (Plano 3)
    # a cena da explicação mostra o que o sistema mostra: 17 verificações, Argo Navis girando, origem no "i"
    assert 'data-count="17"' in ANIMACAO and "Gerando a explicação..." in ANIMACAO
    assert "conferido nas 17 verificações" in ANIMACAO and 'class="giro"' in ANIMACAO
    assert "--negfg: #991b1b" in ANIMACAO                          # mesma cor dos negativos da tela


def test_eventos_da_cena_individual_estao_na_base_de_eventos():
    base = (RAIZ / "data/eventos_historicos.csv").read_text(encoding="utf-8")
    for titulo in ("Falência da FTX", "Halving do bitcoin"):
        assert titulo in ANIMACAO and titulo in base
    assert "Aprovação dos ETFs de bitcoin à vista" in base and "ETFs de bitcoin à vista" in ANIMACAO
