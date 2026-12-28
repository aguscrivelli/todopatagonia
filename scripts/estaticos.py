"""Listados en HTML fijo (corre dentro de preparar_publicacion.py).

El listado de destinos, el índice del blog y las "Últimas guías" de la portada se
armaban solo con JavaScript: un buscador que no ejecuta JS veía la grilla vacía, y
en inglés y portugués el índice del blog mostraba apenas tres artículos. Acá se
escriben las tarjetas directo en el HTML publicado y se marca la grilla con
data-estatico, así el JavaScript no las vuelve a armar.
"""
import json
import re
from html import escape
from pathlib import Path

TEXTOS = {
    "es": {"guia": "Ver guía de {n} →", "leer": "Leer más →", "creditos": "Créditos de fotos",
           "desc": "descripcion_es", "pref": ""},
    "en": {"guia": "See the {n} guide →", "leer": "Read more →", "creditos": "Photo credits",
           "desc": "descripcion_en", "pref": "/en"},
    "pt": {"guia": "Ver guia de {n} →", "leer": "Ler mais →", "creditos": "Créditos das fotos",
           "desc": "descripcion_pt", "pref": "/pt"},
}


def idioma(path):
    primero = path.split("/")[0]
    return primero if primero in ("en", "pt") else "es"


def _datos():
    activos = json.loads(Path("data/destinos.json").read_text(encoding="utf-8"))["activos"]
    fotos = json.loads(Path("contenido/destinos/fotos.json").read_text(encoding="utf-8"))
    articulos = {}
    for lang, carpeta in (("es", "blog"), ("en", "en/blog"), ("pt", "pt/blog")):
        ruta = Path(carpeta) / "articles.json"
        lista = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
        # Más nuevos primero (el índice guarda el orden de carga, no el de publicación).
        articulos[lang] = sorted(lista, key=lambda a: a.get("date", ""), reverse=True)
    return activos, fotos, articulos


def tarjeta_articulo(a, lang, titulo_tag="h3"):
    t = TEXTOS[lang]
    href = a.get("url") or f"{t['pref']}/blog/{a['slug']}.html"
    titulo = escape(a["title"])
    img = (f'<img src="{escape(a["image_url"])}" alt="{titulo}" class="blog-card-photo" loading="lazy">'
           if a.get("image_url") else f'<div class="blog-card-emoji">{a.get("emoji", "🏔️")}</div>')
    licencia = (f' · <a href="{escape(a["image_license_url"])}">{escape(a["image_license"])}</a>'
                if a.get("image_license") and a.get("image_license_url") else "")
    credito = (f'<small class="blog-card-credit"><a href="{escape(a["image_source"])}">'
               f'{escape(a.get("image_author", ""))}</a>{licencia}</small>' if a.get("image_source") else "")
    return f"""
        <article class="blog-card">
          <div class="blog-card-img">{img}</div>
          <div class="blog-card-body">
            <div class="blog-card-category">{escape(a.get("category", ""))}</div>
            <{titulo_tag}><a href="{href}">{titulo}</a></{titulo_tag}>
            <p class="blog-card-excerpt">{escape(a.get("excerpt", ""))}</p>
            <a href="{href}" class="blog-card-link" aria-label="{titulo}">{t['leer']}</a>
            {credito}
          </div>
        </article>"""


def tarjetas_destinos(activos, fotos, lang):
    t = TEXTOS[lang]
    salida, creditos = [], []
    for d in activos:
        foto = fotos.get(d["slug"])
        nombre = escape(d["nombre"])
        img = (f'<img src="{escape(foto["url"])}" alt="{nombre}" loading="lazy" decoding="async">'
               if foto else f'<span class="emoji-fallback">{d["emoji"]}</span>')
        if foto and foto.get("author_url") and foto.get("author_name"):
            creditos.append(f'<li><a href="{escape(foto["author_url"])}">{nombre} — '
                            f'{escape(foto["author_name"])}</a></li>')
        salida.append(f"""
        <a href="{t['pref']}/destinos/{d['slug']}.html" class="destino-card">
          <div class="destino-card-img">{img}</div>
          <div class="destino-card-body">
            <h2>{d['emoji']} {nombre}</h2>
            <p>{escape(d.get(t['desc'], ''))}</p>
            <span class="destino-card-link">{t['guia'].format(n=nombre)}</span>
          </div>
        </a>""")
    extra = (f'<details><summary>{t["creditos"]}</summary><ul>{"".join(creditos)}</ul></details>'
             if creditos else "")
    return "".join(salida), extra


def _llenar(html, grid_id, contenido, despues=""):
    patron = re.compile(rf'(<div[^>]*id="{grid_id}"[^>]*)>(.*?)</div>', re.S)
    m = patron.search(html)
    if not m:
        return html
    return html[:m.start()] + f'{m.group(1)} data-estatico="1">{contenido}\n      </div>{despues}' + html[m.end():]


# Guías para planificar destacadas en la portada (en este orden). Sirven de puerta de
# entrada a las búsquedas más amplias y les pasan enlaces desde la página principal.
ESENCIALES = [
    "cuando-viajar-a-la-patagonia", "patagonia-en-10-dias", "que-llevar-a-la-patagonia",
    "circuito-w-torres-del-paine", "camino-de-los-siete-lagos", "pinguinos-en-la-patagonia",
]
TITULO_ESENCIALES = {"es": "Planificá tu viaje", "en": "Plan your trip", "pt": "Planeje sua viagem"}


def esenciales(articulos, lang):
    por_slug = {a["slug"]: a for a in articulos[lang]}
    pref = TEXTOS[lang]["pref"]
    items = "".join(
        f'<li><a href="{pref}/blog/{s}.html">{escape(por_slug[s]["title"])}</a>'
        f'<span>{escape(por_slug[s].get("excerpt", ""))}</span></li>'
        for s in ESENCIALES if s in por_slug)
    if not items:
        return ""
    return (f'<section class="section guias-esenciales">\n    <div class="container">\n'
            f'      <h2 class="section-title">{TITULO_ESENCIALES[lang]}</h2>\n'
            f'      <ul class="enlaces-relacionados">{items}</ul>\n    </div>\n  </section>\n\n  ')


TITULO_FAQ = {"es": "Preguntas frecuentes", "en": "Frequently asked questions", "pt": "Perguntas frequentes"}
_FAQ = None


def faq_destino(slug, lang):
    """Sección de preguntas frecuentes de una guía de destino (contenido/destinos/faq.json)."""
    global _FAQ
    if _FAQ is None:
        ruta = Path("contenido/destinos/faq.json")
        _FAQ = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    preguntas = _FAQ.get(slug, {}).get(lang)
    if not preguntas:
        return ""
    cuerpo = "".join(f"\n        <h3>{escape(q)}</h3>\n        <p>{escape(a)}</p>" for q, a in preguntas)
    return (f'<section class="dest-section dest-faq">\n        <h2>{TITULO_FAQ[lang]}</h2>{cuerpo}\n'
            f'      </section>\n\n      ')


def aplicar_estaticos(path, html, datos=None):
    activos, fotos, articulos = datos or _datos()
    lang = idioma(path)
    resto = path[3:] if lang != "es" else path
    if resto == "destinos.html" and 'id="destinos-grid"' in html:
        tarjetas, creditos = tarjetas_destinos(activos, fotos, lang)
        html = _llenar(html, "destinos-grid", tarjetas, creditos)
        html = html.replace("cargarDestinos();\n", "if (!document.getElementById('destinos-grid').dataset.estatico) cargarDestinos();\n", 1)
    elif resto.startswith("destinos/") and "dest-faq" not in html:
        seccion = faq_destino(resto[len("destinos/"):-len(".html")], lang)
        marca = '<section class="dest-section dest-cercanos">'
        if seccion and marca in html:
            html = html.replace(marca, seccion + marca, 1)
    elif resto == "blog/index.html":
        lista = "".join(tarjeta_articulo(a, lang, "h2") for a in articulos[lang])
        for grid in ("all-articles", "blog-grid"):
            if f'id="{grid}"' in html:
                html = _llenar(html, grid, lista)
        html = html.replace("loadAll();\n", "if (!document.getElementById('all-articles').dataset.estatico) loadAll();\n", 1)
    elif resto == "index.html" and 'id="blog-grid"' in html:
        html = _llenar(html, "blog-grid", "".join(tarjeta_articulo(a, lang) for a in articulos[lang][:3]))
        if "guias-esenciales" not in html and "<!-- BLOG RECIENTE -->" in html:
            html = html.replace("<!-- BLOG RECIENTE -->", esenciales(articulos, lang) + "<!-- BLOG RECIENTE -->", 1)
    return html
