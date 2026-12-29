"""Compara lo que sirve el sitio con lo que se acaba de entregar y distingue tres resultados.

- verificado: el sitio sirve la entrega nueva (salida 0).
- sin conexión: Hostinger no le respondió nunca a esta máquina de GitHub. No prueba que haya
  un problema: la rama ya se actualizó. Deja una advertencia y sale con 0.
- error: el sitio respondió, pero con otra versión o con una falla (salida 1).
"""
import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MARCADOR = "deployment-todopatagonia.json"
RUTAS = ("index.html", "en/index.html", "pt/index.html", "sitemap.xml", "js/affiliate-clicks.js")
# Códigos de curl en los que nadie contestó. El resto (dominio, certificado) son fallas del sitio.
SIN_RESPUESTA = {7, 28, 35, 52, 55, 56}


def pedir(url, conexion=10, total=20):
    """Devuelve ('ok', contenido), ('sin_conexion', detalle) o ('falla', detalle)."""
    with tempfile.TemporaryDirectory() as d:
        cuerpo = Path(d) / "cuerpo"
        r = subprocess.run(["curl", "-4", "--silent", "--show-error", "--connect-timeout", str(conexion),
                            "--max-time", str(total), "-o", str(cuerpo), "-w", "%{http_code}", url],
                           capture_output=True, text=True)
        if r.returncode in SIN_RESPUESTA:
            return "sin_conexion", (r.stderr.strip().splitlines() or [f"curl {r.returncode}"])[0]
        if r.returncode:
            return "falla", (r.stderr.strip().splitlines() or [f"curl {r.returncode}"])[0]
        if r.stdout != "200":
            return "falla", f"HTTP {r.stdout}"
        return "ok", cuerpo.read_bytes() if cuerpo.exists() else b""


def comprobar(sitio, base, commit, pedir=pedir):
    """Una pasada: 'verificado', 'sin_conexion' o 'falla', con su detalle."""
    for ruta in (MARCADOR, *RUTAS):
        url = ruta[:-len("index.html")] if ruta.endswith("index.html") else ruta
        estado, dato = pedir(f"{base}/{url}?commit={commit}&check={time.time_ns()}")
        if estado != "ok":
            return estado, f"{ruta}: {dato}"
        if dato != (Path(sitio) / ruta).read_bytes():
            return "falla", f"{ruta}: el sitio todavía sirve otra versión"
    return "verificado", ""


def verificar(sitio, base, commit, limite=300, limite_sin_conexion=180, pausa=6,
              pedir=pedir, reloj=time.monotonic, dormir=time.sleep):
    inicio = reloj()
    falla = ""
    while True:
        estado, detalle = comprobar(sitio, base, commit, pedir)
        if estado == "verificado":
            return estado, ""
        print(f"{estado}: {detalle}", flush=True)
        if estado == "falla":
            falla = detalle
        # Si alguna vez respondió mal, ya no se puede atribuir a la conexión.
        if reloj() - inicio >= (limite if falla else limite_sin_conexion):
            return ("falla", falla) if falla else ("sin_conexion", detalle)
        dormir(pausa)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("sitio")
    p.add_argument("commit")
    p.add_argument("--base", default="https://todopatagonia.com")
    p.add_argument("--limite", type=float, default=300)
    p.add_argument("--limite-sin-conexion", type=float, default=180)
    a = p.parse_args()
    estado, detalle = verificar(a.sitio, a.base, a.commit, a.limite, a.limite_sin_conexion)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"resultado={estado}\n")
    if estado == "verificado":
        print("Publicación verificada por HTTPS: marcador, tres portadas, sitemap y JS.")
    elif estado == "sin_conexion":
        print("::warning title=Publicación sin comprobar::La entrega se subió, pero Hostinger no le respondió "
              f"a esta máquina de GitHub y no se pudo comprobar el sitio. Versión esperada: {a.commit}. ({detalle})")
    else:
        print("::error title=El sitio no muestra la versión nueva::El sitio respondió, pero no con lo que se "
              f"publicó. Revisar el historial de Git en Hostinger. ({detalle})")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
