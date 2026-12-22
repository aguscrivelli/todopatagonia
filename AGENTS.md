# Operación de TodoPatagonia (Claude, Codex y colaboradores)

- Este repositorio publica únicamente TodoPatagonia. No mezclar cuentas, configuraciones, claves ni planes de otros proyectos.
- Trabajar en ramas de código y revisar el estado de main, las PR y los despliegues ya abiertos antes de duplicar trabajo. No escribir directamente en la rama generada `release/hostinger`.
- Para cambios de contenido, conservar los generadores, las tres versiones (ES/EN/PT), enlaces canónicos y medición de afiliados. No tocar la publicación en Instagram ni reactivar generadores pagos al corregir hosting.
- La cocina del sitio está en `scripts/preparar_publicacion.py`; la salida es `_public`. No subir el repositorio fuente entero al hosting.
- `TODOPATAGONIA_DEPLOY_METHOD` vacío o `ftp` deja el publicador vigente; `git` selecciona la acción común de entrega. No cambiar el selector, conectar la raíz ni activar un despliegue en producción sin aprobación específica. No reintentar automáticamente por otro protocolo.
- Nunca publicar archivos locales de configuración, credenciales, respaldos ni estadísticas privadas. Validar en una carpeta de prueba con un HTML inerte, no con el PHP de métricas. No tomar un job verde como prueba de publicación: cotejar commit, marcador y contenido HTTPS.
- Procedimiento, controles y reversión: [migración Git de Hostinger](docs/hostinger-git-cutover.md).
