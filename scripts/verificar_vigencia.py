"""Controla la vigencia de los datos de los artículos del blog.

Regla editorial: los precios, tarifas y horarios se revisan cada 4 meses (120 días).
Cada artículo lleva `updated: AAAA-MM-DD` en la cabecera, que se cambia cuando se
vuelven a verificar los datos contra sus fuentes. Este script lista:

- VENCIDOS: artículos cuya última revisión tiene más de 120 días.
- SIN FECHA: artículos sin `updated:` (nunca se revisaron con el criterio nuevo).
- SIN FUENTES: artículos sin recuadro de actualización o sin sección de fuentes.

Uso: python scripts/verificar_vigencia.py [--estricto]
Con --estricto termina con error si hay alguno vencido (para usar en un workflow).
"""
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CONTENIDO = RAIZ / "contenido" / "blog"
DIAS_VIGENCIA = 120


def cabecera(texto):
    cab = texto.split("\n=== ", 1)[0]
    return dict(l.split(": ", 1) for l in cab.strip().splitlines() if ": " in l)


def main():
    hoy = date.today()
    vencidos, sin_fecha, sin_fuentes = [], [], []
    for ruta in sorted(CONTENIDO.glob("*.txt")):
        texto = ruta.read_text(encoding="utf-8")
        meta = cabecera(texto)
        if "article-updated" not in texto or "article-sources" not in texto:
            sin_fuentes.append(ruta.stem)
        if not meta.get("updated"):
            sin_fecha.append(ruta.stem)
            continue
        dias = (hoy - date.fromisoformat(meta["updated"])).days
        if dias > DIAS_VIGENCIA:
            vencidos.append((ruta.stem, meta["updated"], dias))

    print(f"Vigencia de datos (revisión cada {DIAS_VIGENCIA} días) — {hoy.isoformat()}")
    for slug, upd, dias in vencidos:
        print(f"  VENCIDO     {slug} (revisado {upd}, hace {dias} días)")
    for slug in sin_fecha:
        print(f"  SIN FECHA   {slug}")
    for slug in sin_fuentes:
        print(f"  SIN FUENTES {slug}")
    if not (vencidos or sin_fecha or sin_fuentes):
        print("  Todo vigente.")
    if "--estricto" in sys.argv and vencidos:
        sys.exit(1)


if __name__ == "__main__":
    main()
