/* Mapa de destinos de TodoPatagonia.
   Base cartográfica oficial del Instituto Geográfico Nacional (Argenmap),
   que representa a las Islas Malvinas como territorio argentino.

   Para que no se encimen los destinos:
   - los puntos que quedan muy cerca se agrupan en un círculo con el número de destinos;
     al tocarlo, el mapa se acerca hasta separarlos;
   - cada etiqueta se ubica a la derecha, izquierda, arriba o abajo del punto, donde no choque
     con otra; si no entra en ningún lado, el nombre aparece al pasar el mouse.
   Todo se recalcula al acercar o alejar, así que escala aunque se sumen decenas de destinos. */
(function () {
  const caja = document.getElementById('mapa-patagonia');
  if (!caja || typeof L === 'undefined') return;

  const lang = (document.documentElement.lang || 'es').slice(0, 2);
  const base = { es: '/destinos/', en: '/en/destinos/', pt: '/pt/destinos/' }[lang] || '/destinos/';
  const verGuia = { es: 'Ver guía →', en: 'View guide →', pt: 'Ver guia →' }[lang] || 'Ver guía →';
  const destinosTxt = { es: 'destinos', en: 'destinations', pt: 'destinos' }[lang] || 'destinos';
  const acercarTxt = { es: 'Tocá para acercar', en: 'Tap to zoom in', pt: 'Toque para aproximar' }[lang] || 'Tocá para acercar';

  const mapa = L.map(caja, { scrollWheelZoom: false, minZoom: 3, maxZoom: 12 });
  mapa.attributionControl.setPrefix('<a href="https://leafletjs.com" target="_blank" rel="noopener">Leaflet</a>');
  L.tileLayer('https://wms.ign.gob.ar/geoserver/gwc/service/tms/1.0.0/capabaseargenmap@EPSG%3A3857@png/{z}/{x}/{y}.png', {
    tms: true,
    attribution: '<a href="https://www.ign.gob.ar" target="_blank" rel="noopener">Instituto Geográfico Nacional</a>',
  }).addTo(mapa);

  // Patagonia continental, Tierra del Fuego e Islas Malvinas.
  mapa.fitBounds([[-55.3, -77.5], [-38.5, -57.0]], { padding: [10, 10] });

  const capa = L.layerGroup().addTo(mapa);
  const AGRUPAR = 20;    // px: puntos más cerca que esto se agrupan
  const R_PUNTO = 8;     // radio del punto de un destino (px)
  const R_GRUPO = 14;    // radio del círculo de un grupo (px)
  const SEP = 5;         // separación entre punto y etiqueta (px)
  const ALTO = 22;       // alto de la etiqueta (px)
  const regla = document.createElement('canvas').getContext('2d');
  let destinos = [];

  const escapar = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  function ancho(texto) {
    regla.font = '600 12.8px Inter, system-ui, sans-serif';
    return Math.ceil(regla.measureText(texto).width) + 18;
  }
  const chocan = (a, b) => a.x1 < b.x2 && a.x2 > b.x1 && a.y1 < b.y2 && a.y2 > b.y1;

  function agrupar(zoom) {
    const grupos = [];
    destinos.forEach((d) => {
      const p = mapa.project([d.lat, d.lng], zoom);
      const g = grupos.find((g) => g.p.distanceTo(p) < AGRUPAR);
      if (g) {
        g.items.push(d);
        const n = g.items.length;
        g.p = L.point((g.p.x * (n - 1) + p.x) / n, (g.p.y * (n - 1) + p.y) / n);
      } else {
        grupos.push({ p, items: [d] });
      }
    });
    return grupos;
  }

  function dibujar() {
    capa.clearLayers();
    if (!destinos.length) return;
    const zoom = mapa.getZoom();
    const vista = mapa.getPixelBounds();
    const grupos = agrupar(zoom);

    // Primero se reserva el lugar de todos los puntos, después se buscan huecos para las etiquetas.
    const ocupado = grupos.map((g) => {
      const r = (g.items.length > 1 ? R_GRUPO : R_PUNTO) + 2;
      return { x1: g.p.x - r, x2: g.p.x + r, y1: g.p.y - r, y2: g.p.y + r };
    });

    grupos.forEach((g) => {
      const multiple = g.items.length > 1;
      const r = multiple ? R_GRUPO : R_PUNTO;
      const texto = multiple ? `${g.items[0].nombre} +${g.items.length - 1}` : g.items[0].nombre;
      const w = ancho(texto);
      const { x, y } = g.p;
      const opciones = {
        der: { x1: x + r + SEP, x2: x + r + SEP + w, y1: y - ALTO / 2, y2: y + ALTO / 2 },
        izq: { x1: x - r - SEP - w, x2: x - r - SEP, y1: y - ALTO / 2, y2: y + ALTO / 2 },
        arr: { x1: x - w / 2, x2: x + w / 2, y1: y - r - SEP - ALTO, y2: y - r - SEP },
        aba: { x1: x - w / 2, x2: x + w / 2, y1: y + r + SEP, y2: y + r + SEP + ALTO },
      };
      let lado = null;
      for (const [nombre, caja] of Object.entries(opciones)) {
        const adentro = caja.x1 >= vista.min.x + 4 && caja.x2 <= vista.max.x - 4 &&
          caja.y1 >= vista.min.y + 4 && caja.y2 <= vista.max.y - 4;
        if (adentro && !ocupado.some((o) => chocan(o, caja))) {
          lado = nombre;
          ocupado.push(caja);
          break;
        }
      }

      const punto = multiple
        ? `<span class="mp-grupo">${g.items.length}</span>`
        : `<span class="mp-punto"></span>`;
      const etiqueta = lado ? `<span class="mp-etiqueta mp-${lado}" style="--mp-r:${r}px">${escapar(texto)}</span>` : '';
      const marcador = L.marker(mapa.unproject(g.p, zoom), {
        icon: L.divIcon({ className: 'mp-marcador', html: punto + etiqueta, iconSize: [0, 0] }),
        keyboard: true,
        title: g.items.map((d) => d.nombre).join(', '),
        riseOnHover: true,
      }).addTo(capa);

      if (multiple) {
        marcador.bindTooltip(
          `<strong>${g.items.length} ${destinosTxt}:</strong><br>${g.items.map((d) => escapar(d.nombre)).join('<br>')}<br><small>${acercarTxt}</small>`,
          { direction: 'top', offset: [0, -r], className: 'mp-tip' }
        );
        marcador.on('click', () => {
          const limites = L.latLngBounds(g.items.map((d) => [d.lat, d.lng]));
          const z = Math.min(mapa.getBoundsZoom(limites.pad(0.6)), 12);
          mapa.flyTo(limites.getCenter(), Math.max(z, zoom + 1), { duration: 0.6 });
        });
      } else {
        const d = g.items[0];
        const desc = d['descripcion_' + lang] || d.descripcion_es;
        if (!lado) marcador.bindTooltip(escapar(d.nombre), { direction: 'top', offset: [0, -r], className: 'mp-tip' });
        marcador.bindPopup(
          `<strong>${d.emoji || ''} ${escapar(d.nombre)}</strong><p>${escapar(desc)}</p><a href="${base}${d.slug}.html">${verGuia}</a>`,
          { offset: [0, -4] }
        );
      }
    });
  }

  mapa.on('zoomend moveend resize', dibujar);

  fetch('/data/destinos.json')
    .then((r) => r.json())
    .then((datos) => {
      destinos = datos.activos.filter((d) => d.lat && d.lng);
      // Las medidas de las etiquetas dependen de la tipografía: se espera a que cargue.
      (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(dibujar);
    })
    .catch(() => {});
})();
