# Versiones anteriores de la pagina y las reglas

Los archivos `interfaz/ver_accesos.html` y `firebase/reglas.json` de esta carpeta corresponden a versiones anteriores del panel y de las reglas de Firebase. Se conservan como registro del Sprint final.

La carpeta `linea_base_antes_ajuste_firebase/` conserva además una copia del firmware WROVER, las reglas y el esquema vigentes justo antes de ajustar las reglas para aceptar el `POST` de la WROVER a `/accesos.json`. El paquete actualizado está en `Entrega final/`.

La version vigente esta en `../../../Entrega final/`:

- `interfaz/ver_accesos.html`: usa Firebase Authentication con inicio anonimo y el SDK de Realtime Database.
- `firebase/reglas.json`: reglas actuales para la ruta `accesos`.

El reporte y las conclusiones finales se conservan únicamente en `Entrega final/docs/reporte_final.pdf` y `Entrega final/Conclusiones/Conclusiones_entrega_final.pdf`. Las copias redundantes se retiraron de `Sprints/Sprint final/` para mantener allí el histórico del código y los cambios.

El archivo JSON anterior se mantiene sin comentarios dentro del propio JSON para conservar su validez; esta nota identifica su estado historico.

