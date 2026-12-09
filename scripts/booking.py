"""Enlaces de afiliado a Booking.com, en un solo lugar.

- Todos llevan el aid del sitio y el idioma de la página: español de Argentina
  (es-ar, precios en pesos), inglés (en-us) o portugués de Brasil (pt-br, en reales).
- La búsqueda (ss=) queda codificada de forma uniforme.
- label= identifica la página de origen en los informes de Booking.

corregir(html, idioma, etiqueta) corre al publicar sobre cada página.
"""
import re
from html import unescape
from urllib.parse import parse_qsl, quote, urlsplit

AID = "101940420"
IDIOMAS = {"es": "es-ar", "en": "en-us", "pt": "pt-br"}
ENLACE = re.compile(r"https?://(?:www\.)?booking\.com/[^\"'\s<>]*")
# Búsquedas que Booking resuelve mejor con otro nombre.
BUSQUEDAS = {
    "Perito Moreno, Santa Cruz, Argentina": "Perito Moreno, Santa Cruz",
}


def url_busqueda(destino, idioma="es", etiqueta=""):
    return _armar("/searchresults.html", {"ss": destino}, idioma, etiqueta)


def _armar(ruta, params, idioma, etiqueta):
    params = dict(params)
    params["aid"] = AID
    params["lang"] = IDIOMAS.get(idioma, "es-ar")
    if etiqueta:
        params["label"] = etiqueta
    params.pop("selected_currency", None)
    orden = [k for k in ("ss", "aid", "label", "lang") if k in params] + \
            [k for k in params if k not in ("ss", "aid", "label", "lang")]
    return "https://www.booking.com" + ruta + "?" + "&".join(f"{k}={quote(str(params[k]), safe='')}" for k in orden)


def _arreglar(viejo, idioma, etiqueta):
    partes = urlsplit(unescape(viejo))
    params = dict(parse_qsl(partes.query, keep_blank_values=True))
    if "ss" in params:
        params["ss"] = BUSQUEDAS.get(params["ss"], params["ss"])
    # Páginas localizadas tipo /region/ar/patagonia.es.html → la versión base con lang=
    ruta = re.sub(r"\.[a-z]{2}(?:-[a-z]{2})?\.html$", ".html", partes.path or "/")
    return _armar(ruta, params, idioma, etiqueta)


def corregir(html, idioma="es", etiqueta=""):
    return ENLACE.sub(lambda m: _arreglar(m.group(0), idioma, etiqueta), html)
