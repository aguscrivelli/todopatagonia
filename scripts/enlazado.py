"""Enlaces internos (corre dentro de preparar_publicacion.py).

- En cada artículo: la primera mención de cada destino con guía en el texto pasa a
  ser un enlace a esa guía, y al final se suma un bloque "Seguí planificando" con la
  guía del destino y artículos relacionados.
- En cada guía de destino: menciones de otros destinos enlazadas y una sección con
  los artículos del blog sobre ese destino y los cercanos.

Así ninguna página queda aislada y Google entiende cómo se relacionan.
"""
import json
import math
import re
from html import escape
from pathlib import Path

MAX_EN_TEXTO = 4
MAX_RELACIONADOS = 4
MAX_EN_DESTINO = 6
RADIO_KM = 300

TEXTOS = {
    "es": {"pref": "", "seguir": "Seguí planificando", "guia": "Guía completa de {n}",
           "sobre": "Artículos sobre {n} y alrededores", "rel": "También te puede servir"},
    "en": {"pref": "/en", "seguir": "Keep planning", "guia": "Complete guide to {n}",
           "sobre": "Articles about {n} and nearby", "rel": "You may also like"},
    "pt": {"pref": "/pt", "seguir": "Continue planejando", "guia": "Guia completo de {n}",
           "sobre": "Artigos sobre {n} e arredores", "rel": "Também pode ser útil"},
}
ARTICULO = re.compile(r"^(?:(en|pt)/)?blog/([^/]+)\.html$")
DESTINO = re.compile(r"^(?:(en|pt)/)?destinos/([^/]+)\.html$")


def _datos():
    activos = json.loads(Path("data/destinos.json").read_text(encoding="utf-8"))["activos"]
    articulos = {}
    for lang, carpeta in (("es", "blog"), ("en", "en/blog"), ("pt", "pt/blog")):
        ruta = Path(carpeta) / "articles.json"
        articulos[lang] = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    return activos, articulos


def distancia(a, b):
    if None in (a.get("lat"), a.get("lng"), b.get("lat"), b.get("lng")):
        return math.inf
    la1, lo1, la2, lo2 = map(math.radians, (a["lat"], a["lng"], b["lat"], b["lng"]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def cercanos(destino, activos):
    """Nombres de destinos a menos de RADIO_KM, del más cercano al más lejano (incluye el propio)."""
    orden = sorted(activos, key=lambda d: distancia(destino, d))
    return [d["nombre"] for d in orden if d is destino or distancia(destino, d) <= RADIO_KM]


def enlazar_menciones(cuerpo, activos, pref, excluir=(), maximo=MAX_EN_TEXTO):
    """Convierte la primera mención de cada destino (en párrafos o ítems, fuera de enlaces y
    títulos) en un enlace a su guía."""
    nombres = sorted((d for d in activos if d["slug"] not in excluir), key=lambda d: -len(d["nombre"]))
    hechos, partes, pila = set(), re.split(r"(<[^>]+>)", cuerpo), []
    for i, parte in enumerate(partes):
        if parte.startswith("<"):
            m = re.match(r"<(/?)([a-zA-Z0-9]+)", parte)
            if m and not parte.endswith("/>"):
                tag = m.group(2).lower()
                if m.group(1):
                    if tag in pila:
                        del pila[len(pila) - 1 - pila[::-1].index(tag):]
                elif tag not in ("br", "img", "hr", "meta", "link", "input", "source"):
                    pila.append(tag)
            continue
        if len(hechos) >= maximo or not parte.strip():
            continue
        if not ({"p", "li"} & set(pila)) or ({"a", "h1", "h2", "h3", "h4", "figcaption", "button"} & set(pila)):
            continue
        for d in nombres:
            if d["slug"] in hechos or len(hechos) >= maximo:
                continue
            m = re.search(rf"(?<![\wÀ-ÿ]){re.escape(d['nombre'])}(?![\wÀ-ÿ])", parte)
            if m:
                enlace = f'<a href="{pref}/destinos/{d["slug"]}.html">{m.group(0)}</a>'
                parte = parte[:m.start()] + enlace + parte[m.end():]
                hechos.add(d["slug"])
                # Lo ya enlazado no se vuelve a revisar: se sigue con el resto del texto.
                break
        partes[i] = parte
    return "".join(partes)


def _lista(items):
    return '<ul class="enlaces-relacionados">' + "".join(items) + "</ul>"


def _item_articulo(a, pref):
    return (f'<li><a href="{pref}/blog/{a["slug"]}.html">{escape(a["title"])}</a>'
            f'<span>{escape(a.get("excerpt", ""))}</span></li>')


def en_articulo(html, lang, slug, activos, articulos):
    t = TEXTOS[lang]
    lista = articulos[lang]
    actual = next((a for a in lista if a["slug"] == slug), None)
    if not actual or "enlaces-relacionados" in html:
        return html
    destino = next((d for d in activos if d["nombre"] == actual.get("destination")), None)

    # 1) Menciones en el cuerpo del artículo
    m = re.search(r'(<div class="article-body">)(.*?)(\n        </div>\n\n        <div class="article-booking-cta">)',
                  html, re.S)
    if m:
        cuerpo = enlazar_menciones(m.group(2), activos, t["pref"])
        html = html[:m.start(2)] + cuerpo + html[m.end(2):]

    # 2) Bloque "Seguí planificando"
    zona = cercanos(destino, activos) if destino else [actual.get("destination")]
    candidatos = [a for a in lista if a["slug"] != slug]
    candidatos.sort(key=lambda a: (zona.index(a["destination"]) if a.get("destination") in zona else 99,
                                   a.get("category") != actual.get("category")))
    relacionados = candidatos[:MAX_RELACIONADOS]
    items = []
    if destino:
        items.append(f'<li class="enlace-guia"><a href="{t["pref"]}/destinos/{destino["slug"]}.html">'
                     f'{t["guia"].format(n=escape(destino["nombre"]))}</a></li>')
    items += [_item_articulo(a, t["pref"]) for a in relacionados]
    if not items:
        return html
    bloque = (f'\n        <nav class="article-relacionados" aria-label="{t["seguir"]}">\n'
              f'          <h2>{t["seguir"]}</h2>\n          {_lista(items)}\n        </nav>\n')
    marca = '        <div class="article-booking-cta">'
    if marca in html:
        return html.replace(marca, bloque + "\n" + marca, 1)
    return html.replace("</article>", bloque + "</article>", 1)


def en_destino(html, lang, slug, activos, articulos):
    t = TEXTOS[lang]
    destino = next((d for d in activos if d["slug"] == slug), None)
    if not destino or "enlaces-relacionados" in html:
        return html
    # Menciones de otros destinos dentro de las secciones de la guía (no en "Destinos cercanos")
    m = re.search(r'(<section class="dest-section dest-why">)(.*?)(<section class="dest-section dest-cercanos">)',
                  html, re.S)
    if m:
        cuerpo = enlazar_menciones(m.group(2), activos, t["pref"], excluir=(slug,), maximo=3)
        html = html[:m.start(2)] + cuerpo + html[m.end(2):]

    zona = cercanos(destino, activos)
    propios = [a for a in articulos[lang] if a.get("destination") in zona]
    propios.sort(key=lambda a: zona.index(a["destination"]))
    propios = propios[:MAX_EN_DESTINO]
    if not propios:
        return html
    seccion = (f'<section class="dest-section dest-articulos">\n        <h2>{t["sobre"].format(n=escape(destino["nombre"]))}</h2>\n'
               f'        {_lista([_item_articulo(a, t["pref"]) for a in propios])}\n      </section>\n\n      ')
    marca = '<section class="dest-section dest-cercanos">'
    if marca in html:
        return html.replace(marca, seccion + marca, 1)
    return html.replace("</main>", seccion + "</main>", 1)


def aplicar_enlaces(path, html, datos=None):
    activos, articulos = datos or _datos()
    m = ARTICULO.match(path)
    if m and m.group(2) != "index":
        return en_articulo(html, m.group(1) or "es", m.group(2), activos, articulos)
    m = DESTINO.match(path)
    if m:
        return en_destino(html, m.group(1) or "es", m.group(2), activos, articulos)
    return html
