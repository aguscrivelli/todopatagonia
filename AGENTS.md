# Operación de TodoPatagonia (Claude, Codex y colaboradores)

- Este repositorio publica únicamente TodoPatagonia. No mezclar cuentas, configuraciones, claves ni planes de otros proyectos.
- Trabajar en ramas de código y revisar el estado de main, las PR y los despliegues ya abiertos antes de duplicar trabajo. No escribir directamente en la rama generada `release/hostinger`.
- Para cambios de contenido, conservar los generadores, las tres versiones (ES/EN/PT), enlaces canónicos y medición de afiliados. No tocar la publicación en Instagram ni reactivar generadores pagos al corregir hosting.
- La cocina del sitio está en `scripts/preparar_publicacion.py`; la salida es `_public`. No subir el repositorio fuente entero al hosting.
- La publicación vigente es por Git de Hostinger desde el 22/12/2026: `TODOPATAGONIA_DEPLOY_METHOD` está en `git` y cada push a `main` publica a través de `release/hostinger`. FTP se retiró el 29/12/2026: con cualquier otro valor los flujos fallan sin publicar. No volver a agregar pasos FTP. No cambiar el selector ni la conexión de Hostinger con la raíz sin aprobación específica. No reintentar automáticamente por otro protocolo.
- Nunca publicar archivos locales de configuración, credenciales, respaldos ni estadísticas privadas. Validar en una carpeta de prueba con un HTML inerte, no con el PHP de métricas. No tomar un job verde como prueba de publicación: cotejar commit, marcador y contenido HTTPS. La advertencia «Publicación sin comprobar» significa que GitHub no pudo conectarse a Hostinger: abrir el sitio desde otro lugar antes de darla por buena.
- Procedimiento, controles y reversión: [publicación por Git de Hostinger](docs/hostinger-git-cutover.md).
