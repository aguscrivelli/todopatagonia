"""Columna "Destinos" del pie de página, armada al publicar desde data/destinos.json.

Muestra los destinos destacados y un enlace al listado completo con la cantidad
actual, así el pie no queda desactualizado cuando se suman destinos.
"""
import json
import re
from pathlib import Path

DESTACADOS = 5
TEXTOS = {
    "es": ("Destinos", "Ver los {n} destinos →", "/destinos.html", "/destinos/"),
    "en": ("Destinations", "See all {n} destinations →", "/en/destinos.html", "/en/destinos/"),
    "pt": ("Destinos", "Ver os {n} destinos →", "/pt/destinos.html", "/pt/destinos/"),
}
COLUMNA = re.compile(r'<div class="footer-links">\s*<h4>(?:Destinos|Destinations)</h4>.*?</div>', re.S)


def _activos():
    return json.loads(Path("data/destinos.json").read_text(encoding="utf-8"))["activos"]


def pie_destinos(path, html, activos=None):
    if '<h4>Destin' not in html:
        return html
    activos = activos or _activos()
    idioma = path.split("/")[0] if path.split("/")[0] in ("en", "pt") else "es"
    titulo, ver_todos, listado, base = TEXTOS[idioma]
    enlaces = "\n".join(
        f'          <a href="{base}{d["slug"]}.html">{d["nombre"]}</a>' for d in activos[:DESTACADOS]
    )
    columna = (
        f'<div class="footer-links">\n          <h4>{titulo}</h4>\n{enlaces}\n'
        f'          <a href="{listado}" class="footer-ver-todos">{ver_todos.format(n=len(activos))}</a>\n'
        f'        </div>'
    )
    return COLUMNA.sub(lambda _: columna, html, count=1)
