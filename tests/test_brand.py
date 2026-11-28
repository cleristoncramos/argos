"""Marca Argo Navis (app/ui/brand.py e app/assets/marca/)."""

import re
import tomllib
from pathlib import Path

import pytest
from PIL import Image

from app.ui import brand
from app.ui.brand import (
    BRAND_DIR,
    CRIMSON,
    FAVICON_PATH,
    ICON_PATH,
    INK,
    LOGO_PATH,
    PAPER,
    SYMBOL_CONCEPT,
    brand_files,
    logotype_svg,
    page_icon,
    svg_data_uri,
    symbol_svg,
)
from core.disclaimers import contains_forbidden_phrase

ROOT = Path(__file__).resolve().parents[1]


def test_niveis_de_detalhe_do_simbolo():
    full = symbol_svg(240, detail="full")
    medium = symbol_svg(72, detail="medium")
    icon = symbol_svg(16, detail="icon")
    # Três traços (as pernas do A e o horizonte) e a estrela-guia em todos.
    for svg in (full, medium, icon):
        assert svg.count("<line") == 3 and svg.count("<path") == 1 and 'viewBox="0 0 120 120"' in svg
    assert full.count("<circle") == 6 and medium.count("<circle") == 2 and icon.count("<circle") == 0
    assert 'stroke-width="2.2"' in full and 'stroke-width="4"' in medium and 'stroke-width="11"' in icon
    assert f'fill="{CRIMSON}"' in full and f'stroke="{INK}"' in full


def test_variantes_tamanho_e_acessibilidade():
    dark = symbol_svg(120, variant="dark")
    assert f'stroke="{PAPER}"' in dark and INK not in dark
    mono = symbol_svg(120, detail="medium", variant="mono")
    assert set(re.findall(r'(?:fill|stroke)="(#[0-9A-F]{6})"', mono)) == {INK}
    assert 'width="100%"' in symbol_svg(None)
    assert 'aria-label="Argo Navis"' in symbol_svg() and 'aria-hidden="true"' in symbol_svg(title=None)
    with pytest.raises(ValueError, match="detalhe"):
        symbol_svg(detail="enorme")
    with pytest.raises(ValueError, match="Variante"):
        symbol_svg(variant="neon")
    assert svg_data_uri("<svg/>").startswith("data:image/svg+xml;base64,")


def test_logotipo():
    light, dark = logotype_svg(), logotype_svg("dark")
    assert "ARGOS" in light and brand.TAGLINE in light and 'viewBox="0 0 560 80"' in light
    assert light.count("<svg") == 2 and PAPER in dark


def test_arquivos_da_marca_iguais_ao_gerador():
    """scripts/gerar_marca.py grava estes arquivos; mudou o desenho, rode o script de novo."""
    for name, svg in brand_files().items():
        saved = (BRAND_DIR / name).read_text(encoding="utf-8")
        assert saved.strip() == svg, name
    assert LOGO_PATH.name in brand_files() and ICON_PATH.name in brand_files()
    with Image.open(FAVICON_PATH) as img:
        assert img.size == (64, 64) and img.mode == "RGBA"
        assert img.getpixel((0, 63))[3] == 0                       # fundo transparente


def test_icone_da_aba(monkeypatch, tmp_path):
    assert page_icon() == str(FAVICON_PATH)
    monkeypatch.setattr(brand, "FAVICON_PATH", tmp_path / "nao_existe.png")
    assert page_icon() == "📊"


def test_cores_da_marca_sao_as_do_tema():
    theme = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))["theme"]
    assert theme["primaryColor"] == CRIMSON and theme["textColor"] == INK and theme["backgroundColor"] == PAPER


def test_conceito_sem_promessa():
    assert "Argo Navis" in SYMBOL_CONCEPT and "estrela-guia" in SYMBOL_CONCEPT
    assert contains_forbidden_phrase(SYMBOL_CONCEPT) is None


def test_marca_aplicada_nas_telas():
    from app.ui.about import build_hero_html, build_name_html
    from app.ui.landing import build_academic_header_html

    assert 'class="ab-mark"' in build_hero_html({"assets": 1, "groups": 1, "classes": 1})
    assert "O símbolo: Argo Navis" in build_name_html()
    assert 'class="ac-mark"' in build_academic_header_html({})
    # Todas as páginas usam o ícone da marca na aba, sem emoji próprio.
    for view in (ROOT / "app" / "views").glob("*.py"):
        text = view.read_text(encoding="utf-8")
        assert not re.search(r'page_icon="', text), view.name
    main = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    assert "page_icon=page_icon()" in main and "st.logo(" in main
