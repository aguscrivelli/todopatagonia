"""Publica en Instagram el siguiente post pendiente de instagram/cola.json.

Necesita las variables de entorno IG_ACCESS_TOKEN e IG_USER_ID.
Las imágenes tienen que estar ya publicadas en el sitio (las genera
instagram_render.py y las sube el deploy).

Uso: python scripts/instagram_publicar.py [--prueba]
  --prueba  muestra qué publicaría, sin publicar nada.
"""
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
COLA = RAIZ / "instagram" / "cola.json"
MEDIOS = RAIZ / "instagram" / "medios.json"
ESTADO = RAIZ / "instagram" / "publicados.json"
SITIO = "https://todopatagonia.com"
GRAPH = "https://graph.facebook.com/v23.0"
MAX_INTENTOS = 3
BA = timezone(timedelta(hours=-3))


def turno(momento):
    """Turno de publicación según la hora de Buenos Aires: mañana (8 a 17) o tarde (17 a 24).
    Entre las 0 y las 8 no hay turno: así una ejecución demorada de GitHub no publica de madrugada."""
    local = momento.astimezone(BA)
    if local.hour < 8:
        return None
    return (local.date(), "mañana" if local.hour < 17 else "tarde")


def cargar(ruta, defecto):
    return json.loads(ruta.read_text()) if ruta.exists() else defecto


def armar_texto(post, medio):
    partes = [post["texto"].strip()]
    if post.get("hashtags"):
        partes.append(" ".join("#" + h.lstrip("#") for h in post["hashtags"][:15]))
    partes.append(f"📷 {medio['credito']}")
    texto = "\n\n".join(partes)
    if len(texto) > 2200:
        raise ValueError(f"El texto de {post['id']} supera los 2200 caracteres")
    return texto


def llamar(metodo, ruta, token, **datos):
    # El token va en el encabezado, nunca en la URL, para que no aparezca en ningún log.
    r = requests.request(metodo, f"{GRAPH}/{ruta}", data=datos if metodo == "POST" else None,
                         params=datos if metodo == "GET" else None,
                         headers={"Authorization": f"Bearer {token}"}, timeout=60)
    cuerpo = r.json()
    if "error" in cuerpo:  # el mensaje de error de Meta no incluye el token
        err = cuerpo["error"]
        raise RuntimeError(f"API de Meta: {err.get('message')} (código {err.get('code')})")
    return cuerpo


def esperar_listo(contenedor, token):
    for _ in range(30):
        estado = llamar("GET", contenedor, token, fields="status_code").get("status_code")
        if estado == "FINISHED":
            return
        if estado in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram rechazó el contenido (estado {estado})")
        time.sleep(5)
    raise RuntimeError("Instagram tardó demasiado en procesar las imágenes")


def publicar_contenedor(contenedor, token, ig_id):
    """media_publish con reintentos: a veces Meta tarda unos segundos más (error 9007)."""
    for intento in range(6):
        try:
            return llamar("POST", f"{ig_id}/media_publish", token, creation_id=contenedor)["id"]
        except RuntimeError as e:
            if "9007" not in str(e) or intento == 5:
                raise
            time.sleep(10)


def publicar(post, medio, token, ig_id):
    urls = [f"{SITIO}/{r}" for r in medio["imagenes"]]
    texto = armar_texto(post, medio)
    if len(urls) == 1:
        contenedor = llamar("POST", f"{ig_id}/media", token, image_url=urls[0], caption=texto)["id"]
    else:
        hijos = []
        for url in urls[:10]:
            hijo = llamar("POST", f"{ig_id}/media", token, image_url=url, is_carousel_item="true")["id"]
            esperar_listo(hijo, token)
            hijos.append(hijo)
        contenedor = llamar("POST", f"{ig_id}/media", token, media_type="CAROUSEL",
                            children=",".join(hijos), caption=texto)["id"]
    esperar_listo(contenedor, token)
    return publicar_contenedor(contenedor, token, ig_id)


def publicar_historia(medio, token, ig_id):
    url = f"{SITIO}/{medio['historia']}"
    contenedor = llamar("POST", f"{ig_id}/media", token, image_url=url, media_type="STORIES")["id"]
    esperar_listo(contenedor, token)
    return publicar_contenedor(contenedor, token, ig_id)


def main():
    prueba = "--prueba" in sys.argv
    cola, medios, estado = cargar(COLA, []), cargar(MEDIOS, {}), cargar(ESTADO, {})
    pendientes = [
        p for p in cola
        if not estado.get(p["id"], {}).get("media_id")
        and estado.get(p["id"], {}).get("intentos", 0) < MAX_INTENTOS
        and p["id"] in medios
        # Solo posts con fotos elegidas a mano y revisadas (sin caras, una por filmina).
        and medios[p["id"]].get("curado")
    ]
    # Un post por turno (mañana y tarde, hora de Buenos Aires). Los turnos de respaldo
    # no publican si ya salió el post de ese turno. La historia va con el post de la tarde.
    ahora = turno(datetime.now(timezone.utc))
    forzar = "--forzar" in sys.argv
    if not prueba and not forzar:
        if ahora is None:
            print("Fuera de horario (0 a 8 de Buenos Aires). Nada que hacer.")
            return
        for pid, r in estado.items():
            if r.get("fecha") and turno(datetime.fromisoformat(r["fecha"])) == ahora:
                medio = medios.get(pid, {})
                if ahora[1] == "tarde" and not r.get("historia_id") and medio.get("historia"):
                    token, ig_id = os.environ.get("IG_ACCESS_TOKEN"), os.environ.get("IG_USER_ID")
                    try:
                        r["historia_id"] = publicar_historia(medio, token, ig_id)
                        print(f"✅ Historia publicada (post {pid}, que había salido sin historia)")
                        ESTADO.write_text(json.dumps(estado, ensure_ascii=False, indent=2) + "\n")
                    except Exception as e:
                        print(f"⚠️  No se pudo publicar la historia: {e}")
                print("Ya se publicó un post en este turno. Nada que hacer.")
                return
    if not pendientes:
        print("No hay posts pendientes con imágenes listas. Hay que cargar más en la cola.")
        return
    post = pendientes[0]
    medio = medios[post["id"]]
    print(f"Siguiente: {post['id']} ({post['tipo']}, {len(medio['imagenes'])} imagen/es). "
          f"Quedan {len(pendientes) - 1} más en la cola.")

    for r in medio["imagenes"]:
        resp = requests.head(f"{SITIO}/{r}", timeout=30, allow_redirects=True)
        if resp.status_code != 200:
            print(f"La imagen {r} todavía no está en el sitio ({resp.status_code}). Reintento en el próximo turno.")
            sys.exit(1)

    token, ig_id = os.environ.get("IG_ACCESS_TOKEN"), os.environ.get("IG_USER_ID")
    if not token or not ig_id:
        sys.exit("Faltan los secretos IG_ACCESS_TOKEN o IG_USER_ID en GitHub.")

    if prueba:
        cuenta = llamar("GET", ig_id, token, fields="username")
        print(f"--- MODO PRUEBA: conexión OK con @{cuenta.get('username')}. No se publica nada ---")
        print(armar_texto(post, medio))
        return

    registro = estado.setdefault(post["id"], {})
    try:
        registro["media_id"] = publicar(post, medio, token, ig_id)
        registro["fecha"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        print(f"✅ Publicado {post['id']} (media {registro['media_id']})")
        tarde = ahora is not None and ahora[1] == "tarde"
        if (tarde or os.environ.get("HISTORIA") == "true") and medio.get("historia"):
            try:
                registro["historia_id"] = publicar_historia(medio, token, ig_id)
                print("✅ Historia publicada")
            except Exception as e:  # si falla la historia, el post ya salió igual
                print(f"⚠️  No se pudo publicar la historia: {e}")
    except Exception as e:
        registro["intentos"] = registro.get("intentos", 0) + 1
        registro["ultimo_error"] = str(e)[:300]
        print(f"❌ No se pudo publicar {post['id']}: {e}")
    finally:
        ESTADO.write_text(json.dumps(estado, ensure_ascii=False, indent=2) + "\n")
    if not registro.get("media_id"):
        sys.exit(1)


if __name__ == "__main__":
    main()
