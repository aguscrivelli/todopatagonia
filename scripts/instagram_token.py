"""Revisa si el permiso (token) de Instagram está por vencer.

Corre una vez por semana en GitHub Actions. Si el token vence en menos de 14 días,
o ya no es válido, el paso falla: GitHub manda un correo al dueño del repositorio,
con tiempo para renovar el secreto IG_ACCESS_TOKEN antes de que se corten los posts.
"""
import os
import sys
import time

import requests

GRAPH = "https://graph.facebook.com/v23.0"
MARGEN_DIAS = 14


def fecha(ts):
    return time.strftime("%d/%m/%Y", time.gmtime(ts))


def main():
    token = os.environ.get("IG_ACCESS_TOKEN")
    if not token:
        sys.exit("Falta el secreto IG_ACCESS_TOKEN.")
    r = requests.get(f"{GRAPH}/debug_token", params={"input_token": token, "access_token": token}, timeout=30)
    datos = r.json().get("data") if r.ok else None
    if not datos:
        print(f"No se pudo consultar el token (HTTP {r.status_code}): {r.text[:300]}")
        # Si no se puede consultar, se prueba que al menos funcione.
        ig = requests.get(f"{GRAPH}/{os.environ.get('IG_USER_ID')}", params={"fields": "username", "access_token": token}, timeout=30)
        if not ig.ok:
            sys.exit(f"❌ El token de Instagram no funciona: {ig.text[:300]}")
        print(f"✅ El token funciona (cuenta @{ig.json().get('username')}), pero no se pudo saber cuándo vence.")
        return
    if not datos.get("is_valid"):
        sys.exit("❌ El token de Instagram ya no es válido: hay que renovarlo.")
    ahora, limite = time.time(), time.time() + MARGEN_DIAS * 86400
    problemas = []
    for campo, nombre in (("expires_at", "El token"), ("data_access_expires_at", "El acceso a los datos")):
        ts = datos.get(campo) or 0
        if ts == 0:
            print(f"✅ {nombre}: sin vencimiento.")
        elif ts < limite:
            problemas.append(f"{nombre} vence el {fecha(ts)} (faltan {int((ts - ahora) / 86400)} días).")
        else:
            print(f"✅ {nombre} vence el {fecha(ts)}.")
    if problemas:
        sys.exit("❌ " + " ".join(problemas) + " Renová IG_ACCESS_TOKEN en Settings → Secrets → Actions.")


if __name__ == "__main__":
    main()
