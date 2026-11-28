"""
Marca do Argos: o símbolo Argo Navis (escolhido em 28/11/2026, proposta 1 das seis).

Argo Navis era a constelação do navio Argo. O símbolo forma a letra A com estrelas
ligadas por traços finos: a estrela do topo é a estrela-guia, e a travessa do A se
estende como a linha do horizonte. Orientar-se por pontos de referência, como os
navegadores com as estrelas e a plataforma com os dados históricos.

O símbolo tem três níveis de detalhe, como na prancha da proposta:
- "full": traço fino e todas as estrelas, para tamanhos grandes (a partir de ~120 px);
- "medium": traço médio, estrela-guia e as duas estrelas da base (logotipo, ~40–100 px);
- "icon": traço reforçado e só a estrela-guia (aba do navegador e ícones de até ~32 px).

Os arquivos de app/assets/marca/ são gerados daqui por scripts/gerar_marca.py; um teste
confere que continuam iguais ao que este módulo produz.
"""

from __future__ import annotations

import base64
from pathlib import Path

INK = "#111111"
PAPER = "#F7F6F2"
CRIMSON = "#C8102E"
CRIMSON_DARK = "#B50E29"
RUBY = "#E11D48"
ORANGE = "#F97316"
GRAPHITE = "#2A2A2A"

NAME = "Argos"
SYMBOL_NAME = "Argo Navis"
TAGLINE = "Plataforma de Análise Histórica de Ativos Financeiros"

SYMBOL_CONCEPT = (
    "Argo Navis era a grande constelação do navio Argo, usada pelos navegadores antigos para se "
    "orientar. O símbolo forma a letra A com estrelas ligadas por traços finos: a estrela do topo "
    "é a estrela-guia, e a travessa do A se estende como a linha do horizonte. Como os navegadores "
    "com as estrelas, a plataforma se orienta por pontos de referência: os dados históricos."
)

BRAND_DIR = Path(__file__).resolve().parents[1] / "assets" / "marca"
FAVICON_PATH = BRAND_DIR / "argos-favicon.png"
LOGO_PATH = BRAND_DIR / "argos-logotipo-barra.svg"
ICON_PATH = BRAND_DIR / "argos-navis-icone.svg"

# Estrela de quatro pontas (estrela-guia), por nível de detalhe.
_GUIDE_STAR = {
    "full": "M60 3 L64 12 L73 16 L64 20 L60 29 L56 20 L47 16 L56 12 Z",
    "medium": "M60 2 L65 11 L74 16 L65 21 L60 30 L55 21 L46 16 L55 11 Z",
    "icon": "M60 0 L68 9 L78 16 L68 23 L60 32 L52 23 L42 16 L52 9 Z",
}
_STROKE = {"full": 2.2, "medium": 4, "icon": 11}

# Cores por fundo: (traços, estrela-guia e base, estrelas da travessa, estrelas soltas)
_PALETTES = {
    "light": (INK, CRIMSON, RUBY, ORANGE, GRAPHITE),
    "dark": (PAPER, RUBY, ORANGE, ORANGE, "#9A9A9A"),
    "mono": (INK, INK, INK, INK, INK),
}


def symbol_svg(size: int | None = 120, *, detail: str = "full", variant: str = "light",
               title: str | None = SYMBOL_NAME) -> str:
    """SVG do símbolo. `size=None` deixa o tamanho para o CSS (largura e altura 100%)."""
    if detail not in _STROKE:
        raise ValueError(f"Nível de detalhe desconhecido: {detail}")
    if variant not in _PALETTES:
        raise ValueError(f"Variante desconhecida: {variant}")
    line, guide, cross, loose, faint = _PALETTES[variant]
    stroke = _STROKE[detail]
    parts = [
        f'<line x1="60" y1="16" x2="24" y2="102" stroke="{line}" stroke-width="{stroke}"/>',
        f'<line x1="60" y1="16" x2="96" y2="102" stroke="{line}" stroke-width="{stroke}"/>',
        f'<line x1="10" y1="70" x2="110" y2="70" stroke="{line}" stroke-width="{stroke}"/>',
        f'<path d="{_GUIDE_STAR[detail]}" fill="{guide}"/>',
    ]
    if detail in ("full", "medium"):
        radius = 5 if detail == "full" else 6
        parts += [
            f'<circle cx="24" cy="102" r="{radius}" fill="{guide}"/>',
            f'<circle cx="96" cy="102" r="{radius}" fill="{guide}"/>',
        ]
    if detail == "full":
        parts += [
            f'<circle cx="37.4" cy="70" r="4" fill="{cross}"/>',
            f'<circle cx="82.6" cy="70" r="4" fill="{cross}"/>',
            f'<circle cx="104" cy="30" r="2.6" fill="{loose}"/>',
            f'<circle cx="14" cy="40" r="1.8" fill="{faint}"/>',
        ]
    dims = f'width="{size}" height="{size}" ' if size else 'width="100%" height="100%" '
    label = f'role="img" aria-label="{title}"' if title else 'aria-hidden="true"'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" {dims}viewBox="0 0 120 120" {label}>'
        + "".join(parts) + "</svg>"
    )


# Aspas obrigatórias: sem elas, "Source Sans 3" invalida a lista e o SVG cai numa fonte serifada.
_FONT = "'Source Sans 3', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"


def sidebar_logo_svg() -> str:
    """Símbolo e ARGOS, sem a linha da plataforma: legível na altura do logo da barra lateral."""
    symbol = symbol_svg(56, detail="icon", title=None).replace("<svg ", '<svg x="0" y="4" ', 1)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="64" viewBox="0 0 240 64" '
        f'role="img" aria-label="{NAME}">'
        f"{symbol}"
        f'<text x="70" y="45" font-family="{_FONT}" font-size="36" font-weight="800" '
        f'letter-spacing="3" fill="{INK}">ARGOS</text>'
        "</svg>"
    )


def logotype_svg(variant: str = "light") -> str:
    """Logotipo horizontal: símbolo, ARGOS e a linha da plataforma (README e documentos)."""
    text, accent = (INK, CRIMSON_DARK) if variant == "light" else (PAPER, RUBY)
    symbol = symbol_svg(72, detail="medium", variant=variant, title=None)
    symbol = symbol.replace("<svg ", '<svg x="0" y="4" ', 1)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="560" height="80" viewBox="0 0 560 80" '
        f'role="img" aria-label="{NAME}, {TAGLINE}">'
        f"{symbol}"
        f'<text x="92" y="46" font-family="{_FONT}" font-size="44" '
        f'font-weight="800" letter-spacing="1.8" fill="{text}">ARGOS</text>'
        f'<text x="94" y="70" font-family="{_FONT}" font-size="15" '
        f'font-weight="600" fill="{accent}">{TAGLINE}</text>'
        "</svg>"
    )


def svg_data_uri(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def brand_files() -> dict[str, str]:
    """Arquivos SVG da marca, por nome (conteúdo gerado aqui)."""
    return {
        "argos-navis.svg": symbol_svg(480, detail="full"),
        "argos-navis-escuro.svg": symbol_svg(480, detail="full", variant="dark"),
        "argos-navis-monocromatico.svg": symbol_svg(480, detail="medium", variant="mono"),
        "argos-navis-icone.svg": symbol_svg(64, detail="icon"),
        "argos-logotipo.svg": logotype_svg(),
        "argos-logotipo-escuro.svg": logotype_svg("dark"),
        "argos-logotipo-barra.svg": sidebar_logo_svg(),
    }


def page_icon() -> str:
    """Ícone da aba do navegador: o PNG da marca, ou um emoji se o arquivo faltar."""
    return str(FAVICON_PATH) if FAVICON_PATH.exists() else "📊"
