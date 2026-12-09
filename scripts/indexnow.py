"""Avisa a Bing, Yandex y otros buscadores (protocolo IndexNow) que el sitio se actualizó.

Corre después de cada publicación. Manda todas las direcciones del sitemap; los
buscadores vuelven a leer solo las que cambiaron. Google no usa IndexNow: para Google
alcanza con el sitemap declarado en Search Console.
"""
import json
import re
import urllib.request
from pathlib import Path

CLAVE = "d439a2dc7a60ccfedb1d438a8bd4c693"
SITIO = "todopatagonia.com"


def main():
    urls = re.findall(r"<loc>([^<]+)</loc>", Path("_public/sitemap.xml").read_text(encoding="utf-8"))
    cuerpo = json.dumps({"host": SITIO, "key": CLAVE, "keyLocation": f"https://{SITIO}/{CLAVE}.txt",
                         "urlList": urls}).encode()
    pedido = urllib.request.Request("https://api.indexnow.org/indexnow", data=cuerpo, method="POST",
                                    headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(pedido, timeout=30) as r:
            print(f"IndexNow: {len(urls)} direcciones enviadas (HTTP {r.status})")
    except Exception as e:  # un aviso fallido no debe frenar la publicación
        print(f"IndexNow: no se pudo avisar ({e})")


if __name__ == "__main__":
    main()
