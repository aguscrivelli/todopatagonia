# Publicación de TodoPatagonia por Git de Hostinger

## Estado: vigente desde el 22/12/2026

- `TODOPATAGONIA_DEPLOY_METHOD` está en `git`. Los siete flujos publican con `.github/actions/publicar-hostinger-git`, su única vía.
- Primera publicación verificada: [corrida 51109793663](https://github.com/aguscrivelli/todopatagonia/actions/runs/51109793663), commit de origen `8d91c69`, entrega `cae9cfb` en `release/hostinger`. El marcador, las tres portadas, el sitemap y el JS coincidieron por HTTPS.
- FTP se retiró el 29/12/2026, después de comprobar por Git notas, destinos, imágenes de Instagram y la [publicación semanal](https://github.com/aguscrivelli/todopatagonia/actions/runs/52373700638). Con la variable vacía o en otro valor, los flujos fallan sin publicar.
- Marcha atrás de un cambio del sitio: revertir el commit en `main` y dejar que se publique de nuevo. FTP no es una alternativa.

Lo que sigue es el plan con el que se hizo la migración. Se conserva como referencia del diseño, los controles y la marcha atrás.

## Alcance

Los workflows de despliegue general, blog, destinos, preparación de Instagram y los tres generadores manuales contienen pasos FTP directos. Eliminar o sustituir sólo el primero dejaría seis caminos usando FTP. Mantener aparte la publicación en Instagram, las capturas de contenido y los generadores pausados.

## Diseño

1. Construir desde el último commit de main con scripts/preparar_publicacion.py y los controles de contenido vigentes. Mantener la corrida semanal y la rotación de portada.
2. Mantener una única rama de entrega, aparte de main, con el árbol publicable en su raíz. Registrar el commit de origen y la huella de los archivos publicados. Excluir scripts operativos, material interno y estado FTP. Operar sin force push, con escritura limitada al job que actualiza la rama; tratar fallos de actualización como fallo de despliegue.
3. Usar una sola acción local de publicación, llamada en el mismo job por los siete flujos al terminar sus pasos de construcción. Así no dependemos de que el push con GITHUB_TOKEN de un generador dispare otra Action. Sólo main puede publicar; la acción compara el HEAD construido con main remoto antes del push. Los siete flujos conservan el grupo de concurrencia común. Las PR y ramas de prueba sólo validan.
4. (Etapa previa al corte, ya cumplida.) Mantener FTP como opción inicial mientras la variable del repositorio TODOPATAGONIA_DEPLOY_METHOD esté vacía o sea ftp. El valor git habilita exclusivamente la vía nueva. No activar la variable en el PR. En el corte, bajo una única habilitación, sólo Git o sólo el método anterior puede escribir en producción; comprobar que no haya corridas de publicación activas o en cola. No pegar credenciales FTP o SSH del plan en la nueva cadena.
5. Ejecutar IndexNow después de verificar en HTTPS que el contenido que sirve producción corresponde a la entrega nueva. Un fallo de red se registra aparte; no equivale a sitio caído ni habilita notificar buscadores sin comprobar la actualización.

## Corte y marcha atrás

- Verificar que Hostinger esté autorizado sólo al repositorio de este sitio. Confirmar el directorio real de producción y el commit inicial que se va a conectar.
- Descargar/verificar respaldo e inventario del destino inmediatamente antes del cambio. Hostinger puede eliminar del destino los archivos que no estén en la rama. Preservar fuera de Git cualquier archivo necesario que sólo esté en el servidor, incluidas configuraciones ocultas; nunca copiar secretos a una rama de un repositorio público. El estado del publicador FTP y la subcarpeta descartable de prueba no forman parte del árbol publicado.
- Primera prueba: HTML inerte en subcarpeta del sitio, sin PHP, etiquetas de medición ni llamadas de prueba a afiliados. En producción, comprobar la raíz, tres idiomas, un recurso versionado, sitemap y el endpoint de afiliación sin generar eventos reales. Verificar el contenido efectivo además del estado del panel.
- No conectar la rama de entrega a la raíz sin autorización para el corte. Si falla, pausar Git antes de restaurar; recuperar sólo la carpeta de TodoPatagonia desde la copia privada o usando SFTP ya verificado. No restaurar el plan completo ni depender de que FTP siga habilitado después de su fecha de retiro.

Referencia: https://www.hostinger.com/support/1583302-how-to-deploy-a-git-repository-in-hostinger/
