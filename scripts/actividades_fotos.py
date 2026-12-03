"""Fotos de las tarjetas de la página de actividades (Wikimedia Commons, licencias libres).

Corre en GitHub Actions (necesita internet).

  python scripts/actividades_fotos.py buscar     -> baja candidatas a _candidatas/ (para elegir a mano)
  python scripts/actividades_fotos.py descargar  -> baja las elegidas (ELEGIDAS) a img/actividades/
                                                    y guarda créditos en data/actividades-fotos.json

La clave de cada actividad es su "gyg_query" en contenido/paginas/actividades.*.json,
que es igual en los tres idiomas.
"""
import io
import json
import re
import sys
from html import unescape
from pathlib import Path

import requests
from PIL import Image, ImageDraw

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "TodoPatagoniaBot/1.0 (https://todopatagonia.com; contacto@todopatagonia.com)"}
CARPETA = Path("img/actividades")
DATOS = Path("data/actividades-fotos.json")

BUSQUEDAS = {
    "Patagonia hiking": ["hikers El Chalten trail", "trekking Fitz Roy", "hiking Torres del Paine trail",
                         "senderismo Patagonia", "Laguna Torre trail hikers"],
    "Perito Moreno glacier": ["Perito Moreno glacier walkways", "Perito Moreno pasarelas",
                              "minitrekking Perito Moreno", "Perito Moreno glacier boat"],
    "Peninsula Valdes": ["Southern right whale Peninsula Valdes", "ballena franca austral Puerto Madryn",
                         "Magellanic penguins Punta Tombo", "sea lions Peninsula Valdes"],
    "Beagle Channel": ["kayak Patagonia lake", "kayak Nahuel Huapi", "Beagle Channel boat lighthouse",
                       "catamaran Beagle Channel", "kayak Ushuaia"],
    "Bariloche ski": ["Cerro Catedral ski", "Cerro Catedral esqui", "Cerro Chapelco ski", "Cerro Castor ski"],
    "Seven Lakes Road": ["Ruta 40 Patagonia road", "Camino de los Siete Lagos", "Ruta 40 Santa Cruz Fitz Roy",
                         "Ruta Nacional 40 Patagonia"],
    # Fondos de los banners de reserva (no son actividades)
    "banner-tours": ["catamaran Lago Argentino glacier", "boat Perito Moreno glacier tourists",
                     "Beagle Channel tour boat", "Upsala glacier boat"],
    "banner-alojamiento": ["Llao Llao hotel", "Hotel Llao Llao Bariloche", "lodge Patagonia lake",
                           "cabañas Villa La Angostura", "El Chalten village Fitz Roy"],
}

# Elegidas tras revisar las candidatas: clave -> (archivo en Commons, epígrafe es, en, pt)
ELEGIDAS = {
    "Patagonia hiking": ("Trekking in Chaltén - Argentina.jpg",
                         "Trekking en El Chaltén", "Trekking in El Chaltén", "Trekking em El Chaltén"),
    "Perito Moreno glacier": ("Perito Moreno Glacier (5470396234).jpg",
                              "Pasarelas del glaciar Perito Moreno", "Perito Moreno Glacier walkways",
                              "Passarelas do glaciar Perito Moreno"),
    "Peninsula Valdes": ("Southern Right Whale - Golfo Nuevo.jpg",
                         "Ballena franca austral en el golfo Nuevo", "Southern right whale in Golfo Nuevo",
                         "Baleia-franca-austral no golfo Nuevo"),
    "Beagle Channel": ("Man kayaking on a lake (50950891107).jpg",
                       "Kayak en un lago de montaña", "Kayaking on a mountain lake", "Caiaque em um lago de montanha"),
    "Bariloche ski": ("Cerro Catedral1.jpg",
                      "Pistas del Cerro Catedral, Bariloche", "Cerro Catedral slopes, Bariloche",
                      "Pistas do Cerro Catedral, Bariloche"),
    "Seven Lakes Road": ("Rumbo a El Chaltén.jpg",
                         "Ruta hacia El Chaltén y el Fitz Roy", "Road to El Chaltén and Mount Fitz Roy",
                         "Estrada para El Chaltén e o Fitz Roy"),
    "banner-tours": ("Upsala Glacier 2.jpg",
                     "Navegación frente al glaciar", "Boat trip by the glacier", "Navegação diante do glaciar"),
    "banner-alojamiento": ("Hotel Llao Llao, Bariloche.jpg",
                           "Hotel Llao Llao y cerro López, Bariloche", "Llao Llao Hotel and Cerro López, Bariloche",
                           "Hotel Llao Llao e cerro López, Bariloche"),
}

LICENCIAS_OK = ("cc by", "cc-by", "cc0", "public domain", "dominio público", "pd")


def limpiar(texto):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", texto or ""))).strip()


def slug(texto):
    return re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-")


def info_archivos(**params):
    base = {"action": "query", "format": "json", "prop": "imageinfo",
            "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1600}
    base.update(params)
    r = requests.get(API, headers=UA, timeout=30, params=base)
    return list(r.json().get("query", {}).get("pages", {}).values())


def datos_foto(pagina):
    info = pagina["imageinfo"][0]
    meta = info.get("extmetadata", {})
    return {
        "titulo": pagina["title"],
        "ancho": info["width"], "alto": info["height"], "mime": info.get("mime", ""),
        "thumb": info["thumburl"], "fuente": info["descriptionurl"],
        "autor": limpiar(meta.get("Artist", {}).get("value"))[:60] or "Wikimedia Commons",
        "licencia": limpiar(meta.get("LicenseShortName", {}).get("value")) or "",
    }


def bajar(url):
    return Image.open(io.BytesIO(requests.get(url, headers=UA, timeout=60).content)).convert("RGB")


def buscar():
    salida = Path("_candidatas")
    salida.mkdir(exist_ok=True)
    resumen = {}
    for clave, consultas in BUSQUEDAS.items():
        vistos, lista = set(), []
        for q in consultas:
            for p in info_archivos(generator="search", gsrsearch=f"filetype:bitmap {q}", gsrnamespace=6, gsrlimit=6):
                if p["title"] in vistos or "imageinfo" not in p:
                    continue
                vistos.add(p["title"])
                d = datos_foto(p)
                if d["ancho"] < d["alto"] * 1.15 or d["ancho"] < 1200:
                    continue
                if not d["licencia"].lower().startswith(LICENCIAS_OK):
                    continue
                lista.append(d)
        lista = lista[:16]
        resumen[clave] = lista
        # Hoja de contactos numerada
        W, H = 400, 260
        hoja = Image.new("RGB", (W * 4, H * ((len(lista) + 3) // 4 or 1)), "white")
        for i, d in enumerate(lista):
            try:
                im = bajar(d["thumb"])
            except Exception as e:  # noqa: BLE001
                print("  falla", d["titulo"], e)
                continue
            im.thumbnail((W, H))
            hoja.paste(im, ((i % 4) * W, (i // 4) * H))
            ImageDraw.Draw(hoja).rectangle(((i % 4) * W, (i // 4) * H, (i % 4) * W + 34, (i // 4) * H + 22), fill="black")
            ImageDraw.Draw(hoja).text(((i % 4) * W + 6, (i // 4) * H + 5), str(i), fill="white")
        hoja.save(salida / f"{slug(clave)}.jpg", quality=80)
        print(clave, len(lista))
    (salida / "candidatas.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")


def descargar():
    CARPETA.mkdir(parents=True, exist_ok=True)
    datos = {}
    for clave, (archivo, es, en, pt) in ELEGIDAS.items():
        paginas = info_archivos(titles="File:" + archivo)
        d = datos_foto(paginas[0])
        foto = bajar(d["thumb"])
        foto.thumbnail((1600, 1600) if clave.startswith("banner") else (1000, 1000))
        ruta = CARPETA / f"{slug(clave)}.jpg"
        foto.save(ruta, quality=72 if clave.startswith("banner") else 82, optimize=True, progressive=True)
        datos[clave] = {
            "imagen": "/" + ruta.as_posix(),
            "credito": f"{d['autor']} · {d['licencia']}",
            "fuente": d["fuente"],
            "es": es, "en": en, "pt": pt,
        }
        print("ok", clave, ruta, foto.size)
    DATOS.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    {"buscar": buscar, "descargar": descargar}[sys.argv[1] if len(sys.argv) > 1 else "descargar"]()
