"""Genera las imágenes de Instagram a partir de instagram/cola.json.

- Busca fotos libres en Wikimedia Commons (por nombre de archivo o por búsqueda).
- Arma carruseles de 1080x1350 con una foto visible en cada filmina (texto sobre
  un degradado oscuro), o fotos sueltas con marca.
- Reglas de fotos (para que lo que se ve coincida con lo que se dice):
  * En un carrusel, cada filmina interior y el cierre llevan su "foto" elegida a
    mano en la cola: {"archivo": "<nombre exacto en Commons>"} que muestre lo que
    dice esa filmina, o "portada" para repetir la foto de tapa cuando la filmina
    es un consejo general (ropa, reservas, clima). Nunca se completa con una
    búsqueda automática: si falta una, el post no se genera y no se publica.
  * Ninguna foto puede mostrar caras de personas en primer plano (se detectan
    con el modelo YuNet de OpenCV, en scripts/modelos/).
- Guarda las imágenes en ig/<id>/N.jpg (se publican en el sitio con el deploy).
- Registra créditos y rutas en instagram/medios.json.
- Regenera ig.html, la página del link de la bio.

Uso: python scripts/instagram_render.py [--forzar ID]
"""
import io
import json
import re
import sys
import textwrap
from html import escape, unescape
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

RAIZ = Path(__file__).resolve().parent.parent
COLA = RAIZ / "instagram" / "cola.json"
MEDIOS = RAIZ / "instagram" / "medios.json"
ESTADO = RAIZ / "instagram" / "publicados.json"
SALIDA = RAIZ / "ig"
ANCHO, ALTO = 1080, 1350
API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "TodoPatagoniaBot/1.0 (https://todopatagonia.com; bot@todopatagonia.com)"}

FUENTES_BOLD = [
    "/tmp/fuentes/Montserrat-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FUENTES_REG = [
    "/tmp/fuentes/Montserrat-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
CELESTE = (125, 196, 230)
BLANCO = (255, 255, 255)
OSCURO = (8, 18, 28)
# Versión del diseño de los carruseles. Si cambia, los carruseles que todavía
# no se publicaron se vuelven a generar con el diseño nuevo.
ESTILO_CARRUSEL = 5
MODELO_CARAS = RAIZ / "scripts" / "modelos" / "face_detection_yunet_2023mar.onnx"
_detector = None


def cara_visible(img):
    """True si la foto muestra una cara de persona en primer plano (más del 4 % del ancho)."""
    global _detector
    import cv2
    import numpy as np
    if _detector is None:
        _detector = cv2.FaceDetectorYN.create(str(MODELO_CARAS), "", (320, 320), 0.8)
    chica = img.copy()
    chica.thumbnail((1280, 1280))
    a = cv2.cvtColor(np.array(chica), cv2.COLOR_RGB2BGR)
    _detector.setInputSize((a.shape[1], a.shape[0]))
    _, caras = _detector.detect(a)
    return caras is not None and any(c[2] > a.shape[1] * 0.04 for c in caras)
# Fotos que no sirven de fondo (mapas, satelitales, logos, etc.).
DESCARTAR = re.compile(r"satellite|satelital|seen by|terra|landsat|sentinel|\bmap\b|mapa|karte|"
                       r"logo|diagram|plano|escudo|flag|bandera|svg|banner|drawing|dibujo|"
                       r"incendio|wildfire|marcha|protest|museo|museum|vitrina|r[eé]plica|"
                       r"esqueleto|skeleton|cartel|\biss\d|edificio|building", re.I)
VACIAS = {"with", "from", "near", "para", "desde", "chicks", "panoramio", "argentina", "chile",
          "argentinien", "patagonia", "janvier", "photo", "view", "vista", "entre"}


def normalizar(texto):
    import unicodedata
    t = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def palabras(q):
    """Palabras significativas de una búsqueda (para exigir que estén en el título)."""
    return {w for w in re.findall(r"[a-z]+", normalizar(q)) if len(w) >= 4 and w not in VACIAS}


def fuente(tamano, negrita=False):
    for ruta in FUENTES_BOLD if negrita else FUENTES_REG:
        if Path(ruta).exists():
            return ImageFont.truetype(ruta, tamano)
    return ImageFont.load_default(tamano)


def limpiar_html(texto):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", texto or ""))).strip()


def info_commons(params):
    base = {
        "action": "query", "format": "json", "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1920,
    }
    r = pedir(API, params={**base, **params})
    paginas = r.json().get("query", {}).get("pages", {})
    return sorted(paginas.values(), key=lambda p: p.get("index", 0))


def candidatos(foto, usadas, exige=None):
    """Fotos de Commons aptas para la spec (archivo o búsqueda), sin las ya usadas.

    Con `exige`, el título de la foto tiene que contener alguna de esas palabras."""
    if foto.get("archivo"):
        paginas = info_commons({"titles": "File:" + foto["archivo"]})
    else:
        paginas = info_commons({
            "generator": "search", "gsrnamespace": 6, "gsrlimit": 20,
            "gsrsearch": f"filetype:bitmap {foto['buscar']}",
        })
    for p in paginas:
        ii = (p.get("imageinfo") or [{}])[0]
        if not ii or (p["title"] in usadas and not foto.get("archivo")):
            continue
        if not foto.get("archivo"):
            if DESCARTAR.search(p["title"]):
                continue
            if exige and not exige & set(re.findall(r"[a-z]+", normalizar(p["title"]))):
                continue
        minimo = 900 if foto.get("archivo") else 1200
        if ii.get("mime") != "image/jpeg" or ii.get("width", 0) < minimo:
            continue
        if not foto.get("archivo") and ii["width"] < ii["height"] * 0.7:
            continue
        meta = ii.get("extmetadata", {})
        autor = limpiar_html(meta.get("Artist", {}).get("value")) or "Autor desconocido"
        licencia = limpiar_html(meta.get("LicenseShortName", {}).get("value")) or "licencia libre"
        yield {
            "titulo": p["title"],
            "url": ii.get("thumburl") or ii["url"],
            "fuente": ii.get("descriptionurl", ""),
            "credito": f"{autor[:80]} / Wikimedia Commons ({licencia})",
        }


def elegir_foto(foto, usadas):
    """Devuelve dict con url, credito, fuente, titulo e imagen de una foto de Commons
    sin caras en primer plano."""
    for c in candidatos(foto, usadas):
        img = bajar(c["url"])
        if cara_visible(img):
            print(f"   (descartada por mostrar una cara: {c['titulo']})")
            if foto.get("archivo"):
                raise RuntimeError(f"{c['titulo']} muestra una cara: elegí otra foto")
            continue
        return {**c, "img": img}
    raise RuntimeError(f"No encontré foto apta para {foto}")


def fotos_carrusel(post, libres):
    """Una foto por filmina: portada, interiores y cierre.

    Cada filmina interior y el cierre tienen que traer su "foto" en la cola:
    un archivo de Commons elegido a mano o "portada". No hay búsquedas de relleno."""
    specs = [post["foto"]] + [s.get("foto") for s in post["slides"][1:]]
    specs.append(post.get("cierre", {}).get("foto"))
    faltan = [i for i, spec in enumerate(specs) if not spec]
    if faltan:
        raise RuntimeError(f"faltan fotos elegidas para las filminas {[i + 1 for i in faltan]} "
                           "(poné un archivo de Commons que muestre lo que dice cada una, o \"portada\")")
    portada_foto = elegir_foto(specs[0], libres)
    libres.add(portada_foto["titulo"])
    elegidas = [portada_foto]
    for spec in specs[1:]:
        if spec == "portada":
            elegidas.append(portada_foto)
            continue
        e = elegir_foto(spec, libres)
        libres.add(e["titulo"])
        elegidas.append(e)
    return elegidas


def pedir(url, params=None):
    """GET con reintentos: Wikimedia responde 429 cuando se le piden muchas cosas seguidas."""
    import time
    for intento in range(5):
        r = requests.get(url, params=params, headers=UA, timeout=60)
        if r.status_code != 429:
            break
        time.sleep(15 * (intento + 1))
    r.raise_for_status()
    return r


def bajar(url):
    r = pedir(url)
    return Image.open(io.BytesIO(r.content)).convert("RGB")


def recorte(img):
    return ImageOps.fit(img, (ANCHO, ALTO), Image.LANCZOS, centering=(0.5, 0.45))


def degradado(img, desde=0.35, opacidad=235, arriba=0):
    """Oscurece la parte de abajo desde `desde` (fracción del alto). Con `arriba`
    agrega una franja suave arriba para que se lean los textos chicos."""
    capa = Image.new("L", (1, ALTO))
    for y in range(ALTO):
        t = max(0.0, (y / ALTO - desde) / (1 - desde))
        v = opacidad * min(1.0, t * 1.3)
        if arriba:
            v = max(v, arriba * max(0.0, 1 - y / (ALTO * 0.16)))
        capa.putpixel((0, y), int(v))
    capa = capa.resize((ANCHO, ALTO))
    negro = Image.new("RGB", (ANCHO, ALTO), OSCURO)
    return Image.composite(negro, img, capa)


def escribir(d, texto, x, y, tam, negrita, ancho_chars, color=BLANCO, interlineado=1.25, sombra=False):
    f = fuente(tam, negrita)
    for linea in textwrap.wrap(texto, ancho_chars):
        if sombra:  # para que se lea sobre fotos claras (nieve, cielo)
            d.text((x + 2, y + 3), linea, font=f, fill=OSCURO)
        d.text((x, y), linea, font=f, fill=color)
        y += int(tam * interlineado)
    return y


def pie(d, n=None, total=None):
    d.text((70, ALTO - 95), "TODOPATAGONIA.COM", font=fuente(30, True), fill=BLANCO)
    if n and total:
        txt = f"{n}/{total}"
        f = fuente(30, True)
        w = d.textlength(txt, font=f)
        d.text((ANCHO - 70 - w, ALTO - 95), txt, font=f, fill=BLANCO)


def alto_texto(texto, tam, ancho_chars, interlineado=1.25):
    return len(textwrap.wrap(texto, ancho_chars)) * int(tam * interlineado)


def portada(foto, slide, total):
    img = degradado(recorte(foto), 0.3)
    d = ImageDraw.Draw(img)
    titulo_h = alto_texto(slide["titulo"], 86, 18, 1.12)
    y = ALTO - 230 - titulo_h - (alto_texto(slide.get("texto", ""), 40, 40) if slide.get("texto") else 0)
    if slide.get("antetitulo"):
        d.text((70, y - 70), slide["antetitulo"].upper(), font=fuente(34, True), fill=CELESTE)
    y = escribir(d, slide["titulo"], 70, y, 86, True, 18, interlineado=1.12)
    if slide.get("texto"):
        escribir(d, slide["texto"], 70, y + 20, 40, False, 40)
    if total > 1:
        f = fuente(30, True)
        txt = "Deslizá →"
        d.text((ANCHO - 70 - d.textlength(txt, font=f), 80), txt, font=f, fill=BLANCO)
    pie(d)
    return img


def interior(foto, slide, n, total):
    """Foto nítida arriba; número, título y texto abajo, sobre un degradado."""
    alto = alto_texto(slide["titulo"], 64, 25, 1.15) + 70
    alto += alto_texto(slide.get("texto", ""), 42, 40, 1.35)
    if slide.get("numero"):
        alto += 150
    y = ALTO - 160 - alto
    desde = max(0.12, (y - 260) / ALTO)
    img = degradado(recorte(foto), desde, 245, arriba=90)
    d = ImageDraw.Draw(img)
    if slide.get("numero"):
        d.text((72, y - 17), str(slide["numero"]), font=fuente(120, True), fill=OSCURO)
        d.text((70, y - 20), str(slide["numero"]), font=fuente(120, True), fill=CELESTE)
        y += 150
    y = escribir(d, slide["titulo"], 70, y, 64, True, 25, interlineado=1.15, sombra=True)
    d.rectangle((70, y + 22, 190, y + 30), fill=CELESTE)
    escribir(d, slide.get("texto", ""), 70, y + 60, 42, False, 40, interlineado=1.35)
    pie(d, n, total)
    return img


def cierre(foto, slide, n, total):
    """Foto visible, levemente oscurecida, con el llamado al sitio abajo."""
    titulo = slide.get("titulo", "La guía completa está en el sitio")
    texto = slide.get("texto", "todopatagonia.com")
    pie_txt = "Link en la bio · Guardá este post para tu viaje"
    alto = alto_texto(titulo, 72, 22, 1.15) + 40 + alto_texto(texto, 46, 36) + 60
    alto += alto_texto(pie_txt, 38, 40)
    y = ALTO - 170 - alto
    img = Image.blend(recorte(foto), Image.new("RGB", (ANCHO, ALTO), OSCURO), 0.2)
    img = degradado(img, max(0.1, (y - 300) / ALTO), 240)
    d = ImageDraw.Draw(img)
    y = escribir(d, titulo, 70, y, 72, True, 22, interlineado=1.15, sombra=True)
    y = escribir(d, texto, 70, y + 40, 46, False, 36, color=CELESTE)
    escribir(d, pie_txt, 70, y + 60, 38, False, 40)
    pie(d, n, total)
    return img


def foto_suelta(foto, post):
    img = recorte(foto)
    if post.get("rotulo"):
        img = degradado(img, 0.6, 200)
    d = ImageDraw.Draw(img)
    if post.get("rotulo"):
        d.text((70, ALTO - 170), post["rotulo"].upper(), font=fuente(40, True), fill=BLANCO)
        d.text((70, ALTO - 95), "TODOPATAGONIA.COM", font=fuente(28, True), fill=BLANCO)
    else:
        marca(img)
    return img


def marca(img):
    """Firma chica y discreta para fotos limpias (sin texto encima)."""
    d = ImageDraw.Draw(img)
    f = fuente(22, True)
    txt = "todopatagonia.com"
    w = d.textlength(txt, font=f)
    x, y = ANCHO - 50 - w, ALTO - 62
    d.text((x + 2, y + 2), txt, font=f, fill=(0, 0, 0))
    d.text((x, y), txt, font=f, fill=BLANCO)
    return img


def renderizar(post, foto):
    if post["tipo"] == "galeria":
        # foto es una lista: fotos limpias, la firma va solo en la primera.
        return [marca(recorte(f)) if i == 0 else recorte(f) for i, f in enumerate(foto)]
    if post["tipo"] == "foto":
        return [foto_suelta(foto, post)]
    # Carrusel: foto es una lista con una foto por filmina (portada, interiores, cierre).
    fotos = foto if isinstance(foto, list) else [foto] * (len(post["slides"]) + 1)
    slides = post["slides"]
    total = len(slides) + 1
    imgs = [portada(fotos[0], slides[0], total)]
    for i, s in enumerate(slides[1:], start=2):
        imgs.append(interior(fotos[i - 1], s, i, total))
    imgs.append(cierre(fotos[-1], post.get("cierre", {}), total, total))
    return imgs


def pagina_bio():
    """ig.html: página del link de la bio, con UTM para medir el tráfico."""
    utm = "utm_source=instagram&utm_medium=bio"
    destinos = json.loads((RAIZ / "data" / "destinos.json").read_text())["activos"]
    links = [(f"{d['emoji']} {d['nombre']}", f"/destinos/{d['slug']}.html") for d in destinos]
    links += [("✈️ Cómo llegar", "/como-llegar.html"), ("🥾 Actividades", "/actividades.html")]
    articulos = json.loads((RAIZ / "blog" / "articles.json").read_text())
    for a in articulos[:8]:
        if (RAIZ / "blog" / f"{a['slug']}.html").exists():
            links.append((f"{a['emoji']} {a['title']}", f"/blog/{a['slug']}.html"))
    botones = "\n".join(
        f'    <a class="b" href="{escape(url)}?{utm}">{escape(txt)}</a>' for txt, url in links
    )
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TodoPatagonia · Guías para tu viaje</title>
<meta name="robots" content="noindex">
<style>
body{{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#08121c;color:#fff}}
main{{max-width:520px;margin:0 auto;padding:40px 20px 60px}}
h1{{font-size:26px;margin:0 0 6px}} p{{color:#9fb3c4;margin:0 0 28px}}
.b{{display:block;padding:16px 18px;margin:0 0 12px;border-radius:12px;background:#132636;color:#fff;
text-decoration:none;font-weight:600;border:1px solid #1f3a50}}
.b:hover{{background:#1b3448}} .home{{background:#7dc4e6;color:#08121c;border-color:#7dc4e6}}
</style>
</head>
<body>
<main>
  <h1>TodoPatagonia</h1>
  <p>Guías para planificar tu viaje a la Patagonia argentina y chilena.</p>
    <a class="b home" href="/?{utm}">🏔️ Ir al sitio</a>
{botones}
</main>
</body>
</html>
"""
    (RAIZ / "ig.html").write_text(html)


def main():
    forzar = sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == "--forzar" else None
    cola = json.loads(COLA.read_text())
    medios = json.loads(MEDIOS.read_text()) if MEDIOS.exists() else {}
    estado = json.loads(ESTADO.read_text()) if ESTADO.exists() else {}
    usadas = {t for m in medios.values() for t in m.get("titulos", [m["titulo"]])}
    errores = 0
    for post in cola:
        pid = post["id"]
        hecho = pid in medios and all((RAIZ / r).exists() for r in medios[pid]["imagenes"])
        # Carruseles todavía sin publicar con un diseño viejo: se regeneran.
        if (hecho and post["tipo"] == "carrusel"
                and medios[pid].get("estilo", 1) < ESTILO_CARRUSEL
                and not estado.get(pid, {}).get("media_id")):
            hecho = False
        if hecho and pid != forzar:
            continue
        try:
            previas = set(medios[pid].get("titulos", [medios[pid]["titulo"]])) if pid in medios else set()
            if post["tipo"] == "galeria":
                elegidas, libres = [], usadas - previas
                for spec in post["fotos"]:
                    e = elegir_foto(spec, libres)
                    libres.add(e["titulo"])
                    elegidas.append(e)
                creditos = list(dict.fromkeys(e["credito"] for e in elegidas))
                elegida = {**elegidas[0], "credito": " · ".join(creditos),
                           "titulos": [e["titulo"] for e in elegidas]}
                imgs = renderizar(post, [e["img"] for e in elegidas])
            elif post["tipo"] == "carrusel":
                elegidas = fotos_carrusel(post, usadas - previas)
                creditos = list(dict.fromkeys(e["credito"] for e in elegidas))
                titulos = list(dict.fromkeys(e["titulo"] for e in elegidas))
                elegida = {**elegidas[0], "credito": " · ".join(creditos), "titulos": titulos,
                           "estilo": ESTILO_CARRUSEL}
                imgs = renderizar(post, [e["img"] for e in elegidas])
            else:
                elegida = elegir_foto(post["foto"], usadas - previas)
                imgs = renderizar(post, elegida["img"])
        except Exception as e:  # sigue con los demás posts
            print(f"⚠️  {pid}: {e}")
            errores += 1
            continue
        carpeta = SALIDA / pid
        carpeta.mkdir(parents=True, exist_ok=True)
        rutas = []
        for i, img in enumerate(imgs, start=1):
            ruta = carpeta / f"{i}.jpg"
            img.save(ruta, "JPEG", quality=86, optimize=True, progressive=True)
            rutas.append(ruta.relative_to(RAIZ).as_posix())
        # La historia se rehace con las fotos nuevas (instagram_historias.py la genera si falta).
        (carpeta / "historia.jpg").unlink(missing_ok=True)
        elegida = {k: v for k, v in elegida.items() if k != "img"}
        medios[pid] = {**elegida, "imagenes": rutas, "curado": True}
        usadas.update(elegida.get("titulos", [elegida["titulo"]]))
        n_fotos = len(elegida.get("titulos", [1]))
        print(f"✅ {pid}: {len(rutas)} imagen(es), {n_fotos} foto(s) · {elegida['titulo']}")
    MEDIOS.write_text(json.dumps(medios, ensure_ascii=False, indent=2) + "\n")
    pagina_bio()
    print(f"Listo. {len(medios)} posts con imágenes, {errores} con problemas.")


if __name__ == "__main__":
    main()
