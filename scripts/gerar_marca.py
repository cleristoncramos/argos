"""
Gera os arquivos da marca Argo Navis em app/assets/marca/ (SVGs e o favicon em PNG).

Uso: python scripts/gerar_marca.py

Os SVGs saem de app/ui/brand.py. O favicon é desenhado com Pillow na versão de
traço reforçado do símbolo ("icon"), em alta resolução e depois reduzido, para
ficar nítido na aba do navegador.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw  # noqa: E402

from app.ui.brand import BRAND_DIR, CRIMSON, FAVICON_PATH, INK, brand_files  # noqa: E402

GUIDE_STAR = [(60, 0), (68, 9), (78, 16), (68, 23), (60, 32), (52, 23), (42, 16), (52, 9)]


def draw_favicon(size: int = 64, scale: int = 8) -> Image.Image:
    """Símbolo de traço reforçado, em fundo transparente."""
    big = size * scale
    k = big / 120
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    width = round(11 * k)
    for (x1, y1), (x2, y2) in (((60, 16), (24, 102)), ((60, 16), (96, 102)), ((10, 70), (110, 70))):
        draw.line([(x1 * k, y1 * k), (x2 * k, y2 * k)], fill=INK, width=width)
    draw.polygon([(x * k, y * k) for x, y in GUIDE_STAR], fill=CRIMSON)
    return img.resize((size, size), Image.LANCZOS)


def main() -> None:
    BRAND_DIR.mkdir(parents=True, exist_ok=True)
    for name, svg in brand_files().items():
        (BRAND_DIR / name).write_text(svg + "\n", encoding="utf-8")
    draw_favicon().save(FAVICON_PATH)
    print(f"Marca gerada em {BRAND_DIR}")


if __name__ == "__main__":
    main()
