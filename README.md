# TodoPatagonia.com

Sitio turístico sobre la Patagonia, generado automáticamente con IA.

## Stack

- **Sitio:** HTML/CSS estático (sin frameworks)
- **Deploy:** GitHub Actions → rama `release/hostinger` → Git de Hostinger (desde el 22/12/2026; ya no se usa FTP)
- **Contenido:** artículos en `contenido/blog/` y destinos en `contenido/destinos/`, según `contenido/GUIA_EDITORIAL.md`
- **Monetización:** Booking.com afiliados + GetYourGuide + Google AdSense

## Estructura

```
├── index.html              # Página principal
├── blog/
│   ├── index.html          # Listado de artículos
│   ├── articles.json       # Base de datos de artículos
│   └── [slug].html         # Artículos armados desde contenido/blog/
├── css/
│   ├── style.css           # Estilos principales
│   └── article.css         # Estilos de artículos
├── js/main.js              # JavaScript
├── scripts/
│   ├── construir_blog.py   # Arma los artículos en ES, EN y PT
│   ├── preparar_publicacion.py      # Arma el sitio público en _public
│   └── empaquetar_hostinger_git.py  # Prepara la entrega para release/hostinger
└── .github/
    ├── actions/publicar-hostinger-git/  # Publicación por Git, común a todos los flujos
    └── workflows/
        ├── deploy.yml           # Publica con cada push a main y los lunes
        ├── blog-construir.yml   # Arma y publica los artículos
        └── destinos-construir.yml # Arma y publica los destinos
```

## Configuración en GitHub

En Settings → Secrets and variables → Actions:

| Tipo | Nombre | Valor |
|------|--------|-------|
| Variable | `TODOPATAGONIA_DEPLOY_METHOD` | `git`. **No borrarla ni cambiarla:** con cualquier otro valor, los flujos fallan y no publican |
| Secret | `IG_ACCESS_TOKEN`, `IG_USER_ID` | Publicación en Instagram |
| Secret | `ANTHROPIC_API_KEY`, `UNSPLASH_ACCESS_KEY` | Solo para los generadores manuales, hoy pausados |

La publicación por Git no necesita credenciales de Hostinger. FTP se retiró el 29/12/2026: ningún flujo usa los secrets `FTP_*`.

## Cómo funciona

1. Cada push a `main` dispara `deploy.yml`. Los flujos de blog, destinos e imágenes de Instagram publican por la misma vía.
2. El flujo arma el sitio con `scripts/preparar_publicacion.py` y actualiza la rama `release/hostinger`. Esa rama es generada: no editarla a mano.
3. Hostinger toma esa rama por Git y actualiza el sitio.
4. El flujo comprueba por HTTPS el marcador `deployment-todopatagonia.json`, las tres portadas, el sitemap y un JS. Si el sitio responde con otra cosa, falla.
   Si Hostinger no le responde a la máquina de GitHub (pasa de a ratos), queda la advertencia «Publicación sin comprobar» y no falla.
5. Los lunes a las 9:07 UTC se republica el sitio y rota la foto de portada.

Si aparece «main cambió desde la compilación», entró otro cambio mientras se armaba el sitio: es una
protección para no publicar una versión vieja. Confirmar que haya publicado la corrida siguiente y, si no,
volver a lanzar `deploy.yml`.

Detalle y marcha atrás: [docs/hostinger-git-cutover.md](docs/hostinger-git-cutover.md).

### Verificación y clics de afiliados

La publicación semanal verifica en el dominio las tres guías recién generadas,
el idioma, las imágenes presentes y los enlaces etiquetados de Booking y
GetYourGuide. GitHub Actions registra los reintentos y marca el paso como
fallido si alguna versión sigue sin pasar.

Hostinger guarda el registro en `todo-patagonia-metrics/`, junto a
`public_html/`. En el administrador de archivos de hPanel se puede descargar el
CSV de cada día UTC. Las columnas son fecha, socio, idioma, página y ubicación
del enlace. El registro no guarda cookies, IP ni identificadores de visitantes.
Los paneles de afiliados informan las reservas y comisiones.

Además, cada página carga el contador de visitas de Rampify (sin cookies; guarda
un identificador de visita en `sessionStorage`), que agrega `preparar_publicacion.py`
en el `<head>`. `js/affiliate-clicks.js` marca cada clic de afiliado como conversión
en Rampify con las etiquetas `afiliado_booking`, `afiliado_getyourguide` y
`afiliado_bookaway`. Se ven en Rampify → Traffic → Conversions.

## Instagram: reglas de fotos

Los posts se cargan en `instagram/cola.json`, los genera `scripts/instagram_render.py` y los publica
`scripts/instagram_publicar.py` (dos por día). Para que lo que se ve coincida con lo que se dice:

- **Cada filmina lleva su foto elegida a mano.** En los carruseles, cada filmina interior y el cierre
  tienen `"foto": {"archivo": "<nombre exacto en Wikimedia Commons>"}` con una foto que muestre lo que
  dice esa filmina (el glaciar si habla del glaciar, un refugio si habla de refugios). Si la filmina es
  un consejo general (ropa, reservas, clima), va `"foto": "portada"` y repite la foto de tapa.
- **Nada de búsquedas de relleno.** Si a una filmina le falta la foto, el post no se genera y no se publica.
- **Sin caras de personas.** Cada foto pasa por un detector de caras (YuNet, `scripts/modelos/`); si
  muestra una cara en primer plano, se descarta.
- **Mirar antes de cargar.** Las fotos se eligen viéndolas, no por el nombre del archivo.
- El publicador solo publica posts marcados `"curado": true` en `instagram/medios.json`, que es lo que
  deja el render cuando se cumplieron estas reglas.
