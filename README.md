# TodoPatagonia.com

Sitio turístico sobre la Patagonia, generado automáticamente con IA.

## Stack

- **Sitio:** HTML/CSS estático (sin frameworks)
- **Deploy:** GitHub Actions → FTP → Hostinger
- **Contenido:** Generado automáticamente por Claude AI (cada lunes)
- **Monetización:** Booking.com afiliados + GetYourGuide + Google AdSense

## Estructura

```
├── index.html              # Página principal
├── blog/
│   ├── index.html          # Listado de artículos
│   ├── articles.json       # Base de datos de artículos
│   └── [slug].html         # Artículos generados automáticamente
├── css/
│   ├── style.css           # Estilos principales
│   └── article.css         # Estilos de artículos
├── js/main.js              # JavaScript
├── scripts/
│   └── generar_articulo.py # Generador automático de contenido
└── .github/workflows/
    ├── deploy.yml           # Deploy automático a Hostinger
    └── generar-contenido.yml # Generación semanal de artículos
```

## Secrets necesarios en GitHub

Ir a Settings → Secrets and variables → Actions y crear:

| Secret | Valor |
|--------|-------|
| `FTP_HOST` | IP del servidor Hostinger |
| `FTP_USERNAME` | Usuario FTP |
| `FTP_PASSWORD` | Contraseña FTP |
| `FTP_PATH` | `public_html` |
| `ANTHROPIC_API_KEY` | API key de Anthropic (para generación de contenido) |

## Personalización pendiente

Antes de lanzar, reemplazar en `scripts/generar_articulo.py`:
- `BOOKING_AFFILIATE = "TUAFILIADO"` → tu ID de Booking.com
- `GYG_AFFILIATE = "TUPARTNER"` → tu ID de GetYourGuide

Y en `index.html`, los links de afiliado con `aid=TUAFILIADO` y `partner_id=TUPARTNER`.

## Cómo funciona

1. Cada push a `main` dispara el workflow `deploy.yml` → sube archivos a Hostinger vía FTP
2. Cada lunes a las 9am UTC, `generar-contenido.yml` → llama a Claude AI → genera artículo → hace commit → dispara deploy
3. El resultado: artículos nuevos se publican solos cada semana sin intervención manual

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
