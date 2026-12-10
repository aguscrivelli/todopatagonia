# Guía editorial de TodoPatagonia

Reglas para escribir artículos del blog y posts de Instagram.

## Sin datos inventados
- No nombrar hoteles, restaurantes, agencias ni operadores salvo que estén verificados.
- Precios, tarifas y horarios exactos, solo si están verificados en una fuente oficial o del operador, y con fecha:
  la nota abre con un recuadro `<p class="article-updated">Datos actualizados en [mes de año]...</p>`, cierra con
  una sección "Fuentes" (`<p class="article-sources">`) y lleva `updated:` en la cabecera. Es lo que trae tráfico
  ("cuánto cuesta…", "horarios…"), pero obliga a revisarlos cada temporada. Sin fuente verificable, decir
  "consultá la tarifa vigente". Los artículos generados automáticamente siguen sin llevar precios.
- Tablas de precios o circuitos: `<div class="table-wrap"><table>…</table></div>`.
- Distancias y tiempos, solo aproximados y conocidos ("unos 80 km", "alrededor de tres horas").
- Temporadas de fauna, siempre como períodos aproximados.
- Ante la duda, generalizar o sacar el dato.

## Un idioma por página
- Cada página va entera en su idioma: títulos, botones, etiquetas, fechas y pie. Nada de textos en español en
  las páginas en inglés o portugués, ni al revés, ni etiquetas tipo "Fácil / Easy / Fácil".
- Las plantillas no pueden tener textos escritos en un solo idioma: van en el diccionario de textos por idioma.
- Al publicar corre `scripts/verificar_idiomas.py`: si detecta una mezcla, la publicación se frena.
  Los nombres propios (lugares, empresas) no cuentan. Una excepción válida se agrega en
  `contenido/idiomas_permitidos.txt`.

## Formato de un artículo
Un archivo por artículo en `contenido/blog/<slug>.txt`, con una sección por idioma:

```
destination: El Calafate

=== es
title: ...
meta: ... (máx. 155 caracteres)
excerpt: ... (dos oraciones)
category: Destinos | Alojamiento | Fauna | Gastronomía | Consejos prácticos
read_time: 5
---
<h2>...</h2><p>...</p>

=== en
(category: Destinations | Accommodation | Wildlife | Food | Practical tips)

=== pt
(category: Destinos | Hospedagem | Fauna | Gastronomia | Dicas práticas)
```

- La foto, el emoji y la fecha se toman del índice del blog si el artículo ya existía. Para uno nuevo, agregar en la cabecera
  `image:`, `image_author:`, `image_source:` (Wikimedia Commons), `emoji:` y `date:`.
- Al subir el archivo, el workflow "Blog · construir artículos" arma las tres páginas y las publica.

## Tono
- Español rioplatense con voseo; inglés natural para viajeros; portugués de Brasil.
- Práctico, cálido y sin exageraciones. Cerrar con una sección de consejos prácticos.

## Destinos nuevos
Un destino nuevo lleva cuatro cosas, todas en el mismo commit:
1. `contenido/destinos/<slug>.es.json`, `.en.json` y `.pt.json`, con la misma estructura que los existentes
   (title, meta_description, hero_subtitle, photo_alt, why_visit, activities, how_to_get_there, where_to_stay,
   practical_tips, closing). Mismas reglas: datos verificados, sin hoteles ni precios, un idioma por archivo.
2. Una entrada en `data/destinos.json` → `activos`: nombre, slug, emoji, descripcion_es/en/pt (una oración),
   fecha_agregado, lat y lng (verificadas) y `foto_buscar` (términos para Wikimedia Commons) o `foto_archivo`.
3. Marcar el destino con [x] en `contenido/destinos_pendientes.md`.
Al subirlo, el workflow "Destinos · construir páginas" baja la foto, arma las páginas, actualiza los
"destinos cercanos" de todos y publica. El mapa, la página de destinos y el sitemap se actualizan solos.
Revisar la foto descargada (img/destinos/<slug>.jpg): si tiene personas en primer plano o no muestra el
lugar, cambiar `foto_buscar`/`foto_archivo`, poner `"foto_rehacer": true` y volver a subir.

## Posts de Instagram
La cola está en `instagram/cola.json`. Para que el feed no se vea armado en serie, se mezclan formatos:
- **Regla de la mezcla:** cada dos carruseles va un post liviano (`foto` o `galeria`). Al agregar posts nuevos,
  intercalarlos respetando ese ritmo; nunca más de dos carruseles seguidos.
- `carrusel`: guía con portada, slides numeradas y cierre con texto encima.
- `foto`: una foto linda, sin texto encima (solo la firma chica). Campos: `foto` (`buscar` o `archivo`) y
  `lugar` (título para la historia). `rotulo` es opcional y agrega un título sobre la foto.
- `galeria`: 3 fotos limpias del mismo lugar. Campos: `fotos` (lista de `buscar`/`archivo`) y `lugar`.
- Los textos de fotos y galerías son cortos (una o dos oraciones), naturales, sin la fórmula de siempre:
  no todos llevan "link en la bio"; alternar con una pregunta o nada.
- En Wikimedia Commons, las búsquedas cortas funcionan mejor ("Lago Lácar" mejor que "Lácar lake Neuquén view").
- Revisar las imágenes generadas en `ig/<id>/`. Si una no muestra el lugar (estatuas, carteles, ilustraciones),
  cambiar la búsqueda, borrar `ig/<id>/` y la entrada de `instagram/medios.json`, y volver a subir. Si la foto
  elegida es de otro lugar del que dice el texto, ajustar el texto.

## Lo que se arma solo al publicar
- **Enlaces internos** (`scripts/enlazado.py`): la primera mención de un destino con guía se enlaza, y cada artículo
  suma "Seguí planificando". No hace falta poner esos enlaces a mano.
- **Afiliados** (`scripts/gyg.py`, `scripts/booking.py`): todos los enlaces de GetYourGuide y Booking se corrigen al
  idioma de la página, con el ID de socio y una etiqueta de la página de origen. Para un destino nuevo en GetYourGuide,
  agregá su ubicación en `UBICACIONES` de `gyg.py`.
- **Portada "Planificá tu viaje"**: la lista `ESENCIALES` de `scripts/estaticos.py`.
- **Preguntas frecuentes de destinos**: `contenido/destinos/faq.json` (por slug y por idioma).
- **Artículo actualizado**: si se revisa un artículo viejo, agregar `updated: AAAA-MM-DD` en la cabecera; se usa en el
  sitemap y en los datos estructurados.
