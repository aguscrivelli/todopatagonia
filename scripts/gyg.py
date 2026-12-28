"""Enlaces de afiliado a GetYourGuide, en un solo lugar.

Antes los enlaces apuntaban a la búsqueda de GetYourGuide (/s/?q=...) o a una
página de "Patagonia" con un código de ubicación inexistente (l97178). Ahora cada
destino o tema lleva a la página de su ubicación en GetYourGuide, verificada a mano
(diciembre de 2026), con el partner_id del sitio.

- url(destino_o_tema): arma el enlace.
- corregir(html): reescribe cualquier enlace de GetYourGuide de una página al formato bueno.
  Corre al publicar, así ninguna página sale con un enlace roto aunque la haya generado
  un script viejo.

Para sumar un destino: agregá su ubicación en UBICACIONES (la parte de la dirección de
getyourguide.com que termina en -l<número>).
"""
import re
import unicodedata
from html import unescape
from urllib.parse import parse_qs, unquote_plus, urlsplit

PARTNER_ID = "FCJ97KZ"
# Versión de GetYourGuide según el idioma de la página (inglés: la principal, en dólares).
# Para español se usa es-es (precios en euros): es-mx muestra pesos mexicanos, que se
# confunden con los argentinos. El visitante puede cambiar la moneda en GetYourGuide.
PREFIJO_IDIOMA = {"es": "/es-es", "en": "", "pt": "/pt-br"}
GENERAL = "patagonia-argentina-l1983"

UBICACIONES = {
    "patagonia": GENERAL,
    "patagonia argentina": GENERAL,
    "patagonia chile": "patagonia-chile-l2794",
    "el calafate": "el-calafate-l544",
    "perito moreno glacier": "perito-moreno-glacier-l95231",
    "glaciar perito moreno": "perito-moreno-glacier-l95231",
    "bariloche": "san-carlos-de-bariloche-l531",
    "san carlos de bariloche": "san-carlos-de-bariloche-l531",
    "bariloche ski": "san-carlos-de-bariloche-l531",
    "ushuaia": "ushuaia-department-l137178",
    "beagle channel": "ushuaia-department-l137178",
    "canal beagle": "ushuaia-department-l137178",
    "el chalten": "el-chalten-l2367",
    "patagonia hiking": "el-chalten-l2367",
    "fitz roy": "el-chalten-l2367",
    "torres del paine": "torres-del-paine-l177394",
    "puerto natales": "puerto-natales-l32145",
    "puerto madryn": "puerto-madryn-l1143",
    "peninsula valdes": "valdes-peninsula-l149565",
    "trelew": "trelew-l101826",
    "gaiman": "trelew-l101826",
    "villa la angostura": "villa-la-angostura-l146050",
    "san martin de los andes": "san-martin-de-los-andes-l32585",
    "seven lakes road": "san-martin-de-los-andes-l32585",
    "camino de los siete lagos": "san-martin-de-los-andes-l32585",
    "el bolson": "el-bolson-l220717",
    "puerto rio tranquilo": "puerto-rio-tranquilo-l176240",
    "esquel": "chubut-province-l1142",
    "comodoro rivadavia": "chubut-province-l1142",
    "cueva de las manos": "santa-cruz-province-l2366",
}
# Ubicaciones viejas o mal escritas que se usaron en el sitio.
REEMPLAZOS = {
    "patagonia-l97178": None,  # código inexistente: se decide por la búsqueda, o la general
    "departamento-ushuaia-l137178": "ushuaia-department-l137178",
}


def _clave(texto):
    texto = unicodedata.normalize("NFKD", unquote_plus(texto or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", texto.lower().replace("-", " ")).strip()


def ubicacion(destino_o_tema):
    clave = _clave(destino_o_tema)
    if clave in UBICACIONES:
        return UBICACIONES[clave]
    # "Glaciar Perito Moreno desde El Calafate" → el nombre más largo que aparezca
    for nombre in sorted(UBICACIONES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(nombre)}\b", clave):
            return UBICACIONES[nombre]
    return GENERAL


def _armar(lugar, idioma="en", campania=""):
    cmp = f"&cmp={campania}" if campania else ""
    return f"https://www.getyourguide.com{PREFIJO_IDIOMA.get(idioma, '')}/{lugar}/?partner_id={PARTNER_ID}{cmp}"


def url(destino_o_tema=None, idioma="en", campania=""):
    lugar = ubicacion(destino_o_tema) if destino_o_tema else GENERAL
    return _armar(lugar, idioma, campania)


ENLACE = re.compile(r"https?://(?:www\.)?getyourguide\.[a-z.]+/[^\"'\s<>]*")


def _arreglar(viejo, idioma, campania):
    partes = urlsplit(unescape(viejo))
    q = parse_qs(partes.query).get("q", [""])[0]
    segmentos = [x for x in partes.path.split("/") if x]
    if segmentos and re.fullmatch(r"[a-z]{2}-[a-z]{2}", segmentos[0]):
        segmentos = segmentos[1:]  # se saca el idioma que tuviera: se pone el de la página
    ruta = segmentos[0] if segmentos else ""
    if ruta in ("", "s") or REEMPLAZOS.get(ruta, ruta) is None:
        return url(q or None, idioma, campania)
    ruta = REEMPLAZOS.get(ruta, ruta)
    # Ubicación válida: se respeta; se asegura el partner_id, el idioma y la campaña.
    if not re.search(r"-l\d+$", ruta):
        return url(q or None, idioma, campania)
    return _armar(ruta, idioma, campania)


def corregir(html, idioma="en", campania=""):
    return ENLACE.sub(lambda m: _arreglar(m.group(0), idioma, campania), html)


if __name__ == "__main__":
    # python scripts/gyg.py archivo.html ...  → corrige los archivos en el lugar
    import sys
    from pathlib import Path
    for ruta in sys.argv[1:]:
        p = Path(ruta)
        viejo = p.read_text(encoding="utf-8")
        nuevo = corregir(viejo)  # en los archivos fuente: versión sin idioma; el idioma se pone al publicar
        if nuevo != viejo:
            p.write_text(nuevo, encoding="utf-8")
            print(f"✅ {ruta}")
