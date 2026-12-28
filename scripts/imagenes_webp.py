"""Fotos más livianas: versión WebP de cada JPG/PNG de img/ y <picture> en las páginas publicadas.

- `python3 scripts/imagenes_webp.py` (necesita Pillow) crea o actualiza img/**/*.webp junto a cada foto.
  Correrlo cuando se agregan fotos nuevas; las .webp quedan guardadas en el repo.
- Al publicar, `envolver()` (sin dependencias) cambia cada <img> de /img/ que tenga su .webp por un
  <picture>: el navegador baja la WebP y, si no la entiende, la foto original de siempre.
"""
import re
import sys
from pathlib import Path

CALIDAD = 76
ANCHO_MAXIMO = {"portadas": 1920}  # las portadas ocupan toda la pantalla; el resto, 1600 px
IMG = re.compile(r'<img\b[^>]*?\bsrc="((?:https://todopatagonia\.com)?/img/[^"?#]+\.(?:jpe?g|png))"[^>]*>', re.I)


def generar(carpeta=Path("img")):
    from PIL import Image  # solo al generar; publicar no lo necesita

    antes = despues = 0
    for foto in sorted(carpeta.rglob("*")):
        if foto.suffix.lower() not in (".jpg", ".jpeg", ".png") or foto.parent.name == "icons":
            continue
        webp = foto.with_suffix(".webp")
        if webp.exists() and webp.stat().st_mtime >= foto.stat().st_mtime:
            continue
        im = Image.open(foto)
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") and foto.suffix.lower() == ".png" else "RGB")
        ancho = ANCHO_MAXIMO.get(foto.parent.name, 1600)
        if im.width > ancho:
            im = im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)
        im.save(webp, "WEBP", quality=CALIDAD, method=6)
        if webp.stat().st_size >= foto.stat().st_size:
            webp.unlink()  # no conviene: se queda la original
            continue
        antes += foto.stat().st_size
        despues += webp.stat().st_size
    print(f"WebP: {antes // 1024} KB de originales -> {despues // 1024} KB")


def envolver(html, salida):
    """<img src="/img/x.jpg"> -> <picture><source srcset="/img/x.webp" type="image/webp"><img ...></picture>."""

    def cambiar(m):
        inicio = m.start()
        if 'type="image/webp"' in html[max(0, inicio - 300):inicio]:
            return m.group(0)  # ya está envuelta
        src = m.group(1)
        local = src.removeprefix("https://todopatagonia.com")
        webp = re.sub(r"\.(jpe?g|png)$", ".webp", local, flags=re.I)
        if not (salida / webp.lstrip("/")).exists():
            return m.group(0)
        nuevo = src[: len(src) - len(local)] + webp
        return f'<picture><source srcset="{nuevo}" type="image/webp">{m.group(0)}</picture>'

    return IMG.sub(cambiar, html)


if __name__ == "__main__":
    generar(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("img"))
