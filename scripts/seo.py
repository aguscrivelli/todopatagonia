"""SEO técnico del sitio publicado (corre dentro de preparar_publicacion.py).

- Agrega canonical, hreflang y meta description donde falten.
- Agrega datos estructurados (JSON-LD) a los artículos del blog y a la portada.
- Acorta el <title> para que Google no lo corte y agrega las etiquetas de Twitter/X.
- Genera sitemap.xml (con las versiones de cada idioma) y robots.txt.
"""
import json
import re
from datetime import date
from html import escape, unescape
from pathlib import Path

SITIO = "https://todopatagonia.com"
# Nombre de cada página fija en cada idioma (la clave es el nombre en español).
EQUIVALENTES = {
    "actividades.html": {"en": "activities.html", "pt": "atividades.html"},
    "como-llegar.html": {"en": "how-to-get-there.html", "pt": "como-chegar.html"},
    "privacidad.html": {"en": "privacy.html", "pt": "privacidade.html"},
    "afiliados.html": {"en": "affiliates.html", "pt": "afiliados.html"},
    "contacto.html": {"en": "contact.html", "pt": "contato.html"},
}
CONTACTO = {
    "/privacidad.html": ("/contacto.html", "Contacto"),
    "/en/privacy.html": ("/en/contact.html", "Contact"),
    "/pt/privacidade.html": ("/pt/contato.html", "Contato"),
}


def link_contacto(html):
    """Suma el link a la página de contacto al lado del de privacidad en el pie."""
    for priv, (destino, texto) in CONTACTO.items():
        if destino in html:
            continue
        for q in ("'", '"'):
            ancla = re.search(rf"<a href={q}{re.escape(priv)}{q}>[^<]*</a>", html)
            if ancla:
                link = f"<a href={q}{destino}{q}>{texto}</a>"
                fin = ancla.end()
                if html[fin:fin + 1] == "\n":
                    # Lista vertical (un link por renglón): va en su propio renglón, sin separador.
                    inicio_linea = html.rfind("\n", 0, ancla.start()) + 1
                    sangria = html[inicio_linea:ancla.start()]
                    return html[:fin] + "\n" + sangria + link + html[fin:]
                return html[:fin] + " · " + link + html[fin:]
    return html
DESCRIPCIONES = {
    "es": "TodoPatagonia: guías de viaje para la Patagonia argentina y chilena.",
    "en": "TodoPatagonia: travel guides to Argentine and Chilean Patagonia.",
    "pt": "TodoPatagonia: guias de viagem para a Patagônia argentina e chilena.",
}
EXCLUIR = ("ig.html", "ig/", "google")
# Verificación de Google Search Console (va en la portada).
GSC = '<meta name="google-site-verification" content="5TKB8u_pCKPpnMqXJNifmhv5zk_yJ3HHZf1ut4_BH18" />'


def idioma_y_clave(ruta):
    """'en/activities.html' -> ('en', 'actividades.html')."""
    lang = ruta.split("/", 1)[0] if ruta.startswith(("en/", "pt/")) else "es"
    resto = ruta[3:] if lang != "es" else ruta
    for es, otros in EQUIVALENTES.items():
        if otros.get(lang) == resto and lang != "es":
            return lang, es
    return lang, resto


def ruta_en(lang, clave):
    nombre = EQUIVALENTES.get(clave, {}).get(lang, clave) if lang != "es" else clave
    return nombre if lang == "es" else f"{lang}/{nombre}"


def url(ruta):
    return f"{SITIO}/{ruta[:-len('index.html')] if ruta.endswith('index.html') else ruta}"


def json_ld(datos):
    return '<script type="application/ld+json">' + json.dumps(datos, ensure_ascii=False) + "</script>"


def meta(html, nombre, atributo="name"):
    m = re.search(rf'<meta {atributo}="{nombre}" content="([^"]*)"', html)
    return unescape(m.group(1)) if m else ""


MESES = {m: i + 1 for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())}
MESES.update({m: i + 1 for i, m in enumerate(
    "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split())})
MESES.update({m.lower(): i + 1 for i, m in enumerate(
    "January February March April May June July August September October November December".split())})
ARTICULO = re.compile(r"^(?:(en|pt)/)?blog/([^/]+)\.html$")
DESTINO = re.compile(r"^(?:(en|pt)/)?destinos/([^/]+)\.html$")
NOMBRE_INICIO = {"es": "Inicio", "en": "Home", "pt": "Início"}
NOMBRE_BLOG = {"es": "Guías", "en": "Guides", "pt": "Guias"}
NOMBRE_DESTINOS = {"es": "Destinos", "en": "Destinations", "pt": "Destinos"}
EDITOR = {"@type": "Organization", "name": "TodoPatagonia", "url": SITIO,
          "logo": f"{SITIO}/apple-touch-icon.png"}


def fecha_actualizada(html):
    """Fecha de 'Última actualización: 4 de diciembre de 2026' (ES/PT) o 'December 04, 2026' (EN)."""
    m = re.search(r'class="dest-updated"><small>[^:<]*:\s*([^<]+)</small>', html)
    if not m:
        return None
    t = m.group(1).strip().lower()
    a = re.match(r"(\d{1,2}) de (\w+) de (\d{4})", t) or None
    b = re.match(r"(\w+) (\d{1,2}), (\d{4})", t)
    try:
        if a:
            return date(int(a.group(3)), MESES[a.group(2)], int(a.group(1))).isoformat()
        if b:
            return date(int(b.group(3)), MESES[b.group(1)], int(b.group(2))).isoformat()
    except (KeyError, ValueError):
        return None
    return None


def migas(lang, pasos):
    """BreadcrumbList: pasos = [(nombre, url), ...]."""
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(pasos)]}


TITULO = re.compile(r"<title>(.*?)</title>", re.S)
MAX_TITULO = 60  # lo que Google suele mostrar antes de cortar
SUFIJO = " | TodoPatagonia.com"
# Destinos cuyo nombre + bajada no entra en 60 caracteres (el título visible de la página no cambia).
TITULOS_CORTOS = {
    "destinos/cueva-de-las-manos.html": "Cueva de las Manos: arte rupestre en el río Pinturas",
    "destinos/esquel.html": "Esquel y Trevelin: La Trochita y Los Alerces",
    "destinos/trelew-gaiman.html": "Trelew y Gaiman: dinosaurios y té galés en Chubut",
    "en/destinos/el-bolson.html": "El Bolsón: mountains, rivers and a craft fair",
    "en/destinos/esquel.html": "Esquel and Trevelin: La Trochita and Los Alerces",
    "en/destinos/trelew-gaiman.html": "Trelew and Gaiman: dinosaurs and Welsh tea in Chubut",
}


def titulo_corto(ruta, actual, info):
    """Título para Google: el corto si hay uno; si no, el de siempre, sin el nombre del sitio cuando no entra."""
    base = info.get("seo_title") or TITULOS_CORTOS.get(ruta)
    if base:
        return base + SUFIJO if len(base + SUFIJO) <= MAX_TITULO else base
    if len(actual) > MAX_TITULO and actual.endswith(SUFIJO):
        return actual[:-len(SUFIJO)]
    return actual


def etiquetas_twitter(html, titulo):
    """Tarjeta de Twitter/X con los mismos datos que ya se comparten en otras redes."""
    imagen = meta(html, "og:image", "property")
    datos = {
        "card": "summary_large_image" if imagen else "summary",
        "title": meta(html, "og:title", "property") or titulo,
        "description": meta(html, "og:description", "property") or meta(html, "description"),
        "image": imagen,
    }
    return [f'<meta name="twitter:{k}" content="{escape(v)}">' for k, v in datos.items() if v]


def _articulos():
    salida = {}
    for lang, carpeta in (("es", "blog"), ("en", "en/blog"), ("pt", "pt/blog")):
        ruta = Path(carpeta) / "articles.json"
        if ruta.exists():
            for a in json.loads(ruta.read_text(encoding="utf-8")):
                salida[(lang, a["slug"])] = a
    return salida


def _destinos():
    ruta = Path("data/destinos.json")
    return {d["slug"]: d for d in json.loads(ruta.read_text(encoding="utf-8"))["activos"]} if ruta.exists() else {}


def procesar(salida):
    paginas = sorted(
        p.relative_to(salida).as_posix() for p in salida.rglob("*.html")
        if not p.relative_to(salida).as_posix().startswith(EXCLUIR)
    )
    existentes = set(paginas)
    articulos, destinos = _articulos(), _destinos()
    grupos, largos = {}, []
    for ruta in paginas:
        lang, clave = idioma_y_clave(ruta)
        grupos.setdefault(clave, {})[lang] = ruta

    for ruta in paginas:
        archivo = salida / ruta
        html = archivo.read_text(encoding="utf-8")
        if 'name="robots" content="noindex' in html:
            continue
        lang, clave = idioma_y_clave(ruta)
        con_link = link_contacto(html)
        if con_link != html:
            html = con_link
            archivo.write_text(html, encoding="utf-8")
        extra = []
        m_art = ARTICULO.match(ruta)
        info_art = articulos.get((lang, m_art.group(2)), {}) if m_art else {}
        # El título completo (el que se lee en la página) queda en los datos estructurados.
        m_tit = TITULO.search(html)
        titulo = unescape(m_tit.group(1)).split(" | ")[0].strip() if m_tit else "TodoPatagonia"
        if m_tit:
            nuevo = titulo_corto(ruta, unescape(m_tit.group(1)).strip(), info_art)
            if len(nuevo) > MAX_TITULO:
                largos.append((len(nuevo), ruta))
            html_nuevo = html[:m_tit.start()] + f"<title>{escape(nuevo, quote=False)}</title>" + html[m_tit.end():]
            if html_nuevo != html:
                html = html_nuevo
                archivo.write_text(html, encoding="utf-8")
        if ruta == "index.html" and "google-site-verification" not in html:
            extra.append(GSC)
        if 'rel="canonical"' not in html:
            extra.append(f'<link rel="canonical" href="{url(ruta)}">')
        if "hreflang" not in html and len(grupos[clave]) > 1:
            for l, r in sorted(grupos[clave].items()):
                extra.append(f'<link rel="alternate" hreflang="{l}" href="{url(r)}">')
            if "es" in grupos[clave]:
                extra.append(f'<link rel="alternate" hreflang="x-default" href="{url(grupos[clave]["es"])}">')
        elif "hreflang" in html and 'hreflang="x-default"' not in html and "es" in grupos[clave] and len(grupos[clave]) > 1:
            # Páginas escritas a mano con sus idiomas pero sin la versión por defecto (como la portada en inglés).
            extra.append(f'<link rel="alternate" hreflang="x-default" href="{url(grupos[clave]["es"])}">')
        if 'name="description"' not in html:
            extra.append(f'<meta name="description" content="{escape(DESCRIPCIONES[lang])}">')
        if "application/ld+json" not in html:
            es_articulo = re.match(r"(en/|pt/)?blog/[^/]+\.html$", ruta) and not ruta.endswith("index.html")
            pref = "" if lang == "es" else f"/{lang}"
            if es_articulo:
                info = articulos.get((lang, ARTICULO.match(ruta).group(2)), {})
                datos = {
                    "@context": "https://schema.org", "@type": "Article", "headline": titulo,
                    "description": meta(html, "description"), "inLanguage": lang,
                    "mainEntityOfPage": url(ruta), "author": EDITOR, "publisher": EDITOR,
                }
                if info.get("date"):
                    datos["datePublished"] = info["date"]
                    datos["dateModified"] = info.get("updated", info["date"])
                imagen = meta(html, "og:image", "property")
                if imagen:
                    datos["image"] = imagen
                if info.get("destination"):
                    datos["about"] = {"@type": "Place", "name": info["destination"]}
                extra.append(json_ld(datos))
                extra.append(json_ld(migas(lang, [
                    (NOMBRE_INICIO[lang], f"{SITIO}{pref}/"), (NOMBRE_BLOG[lang], f"{SITIO}{pref}/blog/"),
                    (titulo, url(ruta))])))
            elif DESTINO.match(ruta):
                d = destinos.get(DESTINO.match(ruta).group(2), {})
                datos = {
                    "@context": "https://schema.org", "@type": "TouristDestination", "name": d.get("nombre", titulo),
                    "description": meta(html, "description"), "url": url(ruta), "inLanguage": lang,
                    "publisher": EDITOR,
                }
                if d.get("lat") is not None:
                    datos["geo"] = {"@type": "GeoCoordinates", "latitude": d["lat"], "longitude": d["lng"]}
                imagen = meta(html, "og:image", "property")
                if imagen:
                    datos["image"] = imagen
                extra.append(json_ld(datos))
                extra.append(json_ld(migas(lang, [
                    (NOMBRE_INICIO[lang], f"{SITIO}{pref}/"),
                    (NOMBRE_DESTINOS[lang], f"{SITIO}{pref}/destinos.html"),
                    (d.get("nombre", titulo), url(ruta))])))
            elif clave == "index.html":
                extra.append(json_ld({
                    "@context": "https://schema.org", "@type": "WebSite", "name": "TodoPatagonia",
                    "url": url(ruta), "inLanguage": lang,
                }))
        if 'name="twitter:card"' not in html:
            # La descripción puede haberse sumado recién en `extra`.
            extra += etiquetas_twitter(html + "".join(extra), titulo)
        if extra:
            html = html.replace("</head>", "  " + "\n  ".join(extra) + "\n</head>", 1)
            archivo.write_text(html, encoding="utf-8")

    # sitemap.xml con alternativas por idioma
    # lastmod: solo cuando se conoce la fecha real de la última modificación del contenido.
    # Una fecha que cambia en cada publicación hace que Google deje de tenerla en cuenta.
    entradas = []
    for ruta in paginas:
        html = (salida / ruta).read_text(encoding="utf-8")
        if 'name="robots" content="noindex' in html:
            continue
        lang, clave = idioma_y_clave(ruta)
        alternas = "".join(
            f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{url(r)}"/>'
            for l, r in sorted(grupos[clave].items())
        ) if len(grupos[clave]) > 1 else ""
        fecha = None
        m = ARTICULO.match(ruta)
        if m and m.group(2) != "index":
            info = articulos.get((lang, m.group(2)), {})
            fecha = info.get("updated", info.get("date"))
        elif DESTINO.match(ruta):
            fecha = fecha_actualizada(html)
        ultima = f"\n    <lastmod>{fecha}</lastmod>" if fecha else ""
        entradas.append(f"  <url>\n    <loc>{url(ruta)}</loc>{ultima}{alternas}\n  </url>")
    (salida / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(entradas) + "\n</urlset>\n",
        encoding="utf-8",
    )
    (salida / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\n"
        f"Sitemap: {SITIO}/sitemap.xml\n", encoding="utf-8",
    )
    for largo, ruta in largos:
        print(f"⚠️ Título de {largo} caracteres (máximo {MAX_TITULO}): {ruta}")
    print(f"SEO: {len(entradas)} páginas en sitemap.xml")
    return existentes
