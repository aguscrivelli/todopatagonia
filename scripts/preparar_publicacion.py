"""Build the public checkout and add affiliate tracking to each HTML page."""
import hashlib
import re
import shutil
from pathlib import Path

from booking import corregir as corregir_booking
from gyg import corregir as corregir_gyg
from imagenes_webp import envolver as envolver_webp
from enlazado import _datos as datos_enlaces, aplicar_enlaces
from estaticos import _datos as datos_estaticos, aplicar_estaticos
from mapa import agregar_mapa
from pie_destinos import pie_destinos
from seo import procesar as aplicar_seo
from traslados import agregar_traslados
from verificar_idiomas import revisar as revisar_idiomas
from visuales_editoriales import aplicar_visuales

# Favicon: se agrega a todas las páginas al publicar, así las que generan los scripts también lo tienen.
FAVICON = (
    '<link rel="icon" href="/favicon.ico" sizes="48x48">\n'
    '  <link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
    '  <link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
    '  <link rel="manifest" href="/site.webmanifest">\n'
    '  <meta name="theme-color" content="#1a3a5c">\n'
)


# Páginas que cambiaron de dirección: en la vieja queda una página mínima que lleva a la nueva
# (redirección inmediata + canonical), para no perder visitas ni enlaces.
REDIRECCIONES = {
    f"{carpeta}alojamiento-en-{destino}-guia-completa-2024.html": f"/{carpeta}alojamiento-en-{destino}-guia-completa.html"
    for carpeta in ("blog/", "en/blog/", "pt/blog/")
    for destino in ("san-martin-de-los-andes", "torres-del-paine")
}


def redirecciones(output):
    for vieja, nueva in REDIRECCIONES.items():
        destino = f"https://todopatagonia.com{nueva}"
        (output / vieja).write_text(
            '<!DOCTYPE html>\n<html><head><meta charset="UTF-8">\n'
            f'<meta http-equiv="refresh" content="0; url={nueva}">\n'
            f'<link rel="canonical" href="{destino}">\n'
            '<meta name="robots" content="noindex, follow">\n'
            f'<title>TodoPatagonia</title></head>\n<body><p><a href="{nueva}">→</a></p>\n'
            f'<script>location.replace("{nueva}")</script>\n</body></html>\n', encoding="utf-8")

# Analytics de GetYourGuide (integration analyzer del panel de socios): va en el <head> de cada página.
GYG_ANALYTICS = (
    '<!-- GetYourGuide Analytics -->\n'
    '  <script async defer src="https://widget.getyourguide.com/dist/pa.umd.production.min.js" '
    'data-gyg-partner-id="FCJ97KZ"></script>\n'
)

# Contador de visitas de Rampify (sin cookies) y conversiones: va en el <head> de cada página.
# El primer script deja en cola las conversiones que ocurran antes de que cargue el contador;
# js/affiliate-clicks.js marca cada clic de afiliado como conversión (afiliado_booking, etc.).
RAMPIFY_SITE_ID = "ea992020-2c30-4bfa-ae06-7a908c4b7006"
RAMPIFY = (
    '<!-- Rampify -->\n'
    '  <script>window.rampify=window.rampify||{q:[]};["trackConversion","ready"].forEach(function(m){'
    'window.rampify[m]=window.rampify[m]||function(){(window.rampify.q=window.rampify.q||[]).push([m,arguments]);};});'
    'window.rampify.decorateUrl=window.rampify.decorateUrl||function(u){return u;};</script>\n'
    f'  <script defer src="https://www.rampify.dev/tracker.js" data-site-id="{RAMPIFY_SITE_ID}"></script>\n'
)


# Versión de CSS y JS según su contenido: cuando un archivo cambia, cambia el ?v= y el navegador
# lo baja de nuevo (el servidor permite guardarlos 7 días en caché).
RECURSO = re.compile(r'((?:href|src)="(?:\.\./|/)*(?:(?:en|pt)/)?)((css|js)/[\w.-]+\.(?:css|js))(?:\?v=[\w.-]*)?"')


def versionar_recursos(html, output, versiones):
    def poner(m):
        ruta = m.group(2)
        if ruta not in versiones:
            archivo = output / ruta
            versiones[ruta] = hashlib.md5(archivo.read_bytes()).hexdigest()[:10] if archivo.exists() else None
        if not versiones[ruta]:
            return m.group(0)
        return f'{m.group(1)}{ruta}?v={versiones[ruta]}"'
    return RECURSO.sub(poner, html)


def main():
    output = Path("_public")
    shutil.copytree(
        ".", output, dirs_exist_ok=True,
        ignore=shutil.ignore_patterns(".git", ".github", "_public", "scripts", "instagram", "docs", "AGENTS.md", "CLAUDE.md", "README.md"),
    )
    # Fotos de las guías para el listado de destinos, en /data/ (carpeta pública ya probada)
    shutil.copyfile("contenido/destinos/fotos.json", output / "data" / "destinos-fotos.json")
    d_enlaces, d_estaticos = datos_enlaces(), datos_estaticos()
    versiones = {}
    for page in output.rglob("*.html"):
        if page.name.startswith("google") and page.parent == output:
            continue  # archivo de verificación de Search Console: va tal cual
        html = page.read_bytes()
        if b"</body>" not in html:
            raise ValueError(f"Falta el cierre de body en {page}")
        path = page.relative_to(output).as_posix()
        html = aplicar_visuales(path, html.decode())
        html = agregar_mapa(path, agregar_traslados(path, html))
        html = pie_destinos(path, html)
        html = aplicar_estaticos(path, html, d_estaticos)
        html = aplicar_enlaces(path, html, d_enlaces)
        idioma = path.split("/")[0] if path.split("/")[0] in ("en", "pt") else "es"
        etiqueta = "tp-" + path.removesuffix(".html").replace("/", "-").replace("index", "inicio")
        html = corregir_gyg(html, idioma, etiqueta)
        html = corregir_booking(html, idioma, etiqueta)
        if "data-gyg-partner-id" not in html and "</head>" in html:
            html = html.replace("</head>", "  " + GYG_ANALYTICS + "</head>", 1)
        if RAMPIFY_SITE_ID not in html and "</head>" in html:
            html = html.replace("</head>", "  " + RAMPIFY + "</head>", 1)
        if 'rel="icon"' not in html and "</head>" in html:
            html = html.replace("</head>", "  " + FAVICON + "</head>", 1)
        html = html.replace("</body>", '<script src="/js/affiliate-clicks.js" defer></script>\n</body>', 1)
        html = envolver_webp(html, output)
        html = versionar_recursos(html, output, versiones)
        page.write_bytes(html.encode())
    aplicar_seo(output)
    redirecciones(output)

    # Regla de idiomas: si alguna página mezcla idiomas, no se publica.
    problemas = revisar_idiomas(output)
    if problemas:
        for ruta, otro, texto in problemas:
            print(f"  {ruta} [{otro}] {texto}")
        raise SystemExit(f"❌ {len(problemas)} textos en otro idioma: corregilos antes de publicar "
                         "(o agregá la excepción en contenido/idiomas_permitidos.txt).")
    print("Idiomas: sin mezclas.")


if __name__ == "__main__":
    main()
