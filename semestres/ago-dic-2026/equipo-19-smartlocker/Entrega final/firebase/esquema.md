# Esquema de Realtime Database

La colección `/accesos` almacena un registro por hijo, con una clave generada por Firebase:

```text
/accesos/{id}/
  hora: texto con fecha y hora local
  formato: "RGB565"
  ancho: 160
  alto: 120
  foto: imagen codificada en Base64
  metodo: "acceso"
```

La ESP32-WROVER-E envía el registro mediante `POST` a `/accesos.json` cuando recibe el mensaje `1` en el tópico MQTT `/foto`. Firebase genera `{id}` para cada registro.

Las reglas permiten leer y borrar con una sesión autenticada (el panel usa autenticación anónima). La creación de registros se valida en `/accesos/{id}` y exige `hora` y `foto`; así el firmware puede registrar el acceso por REST sin iniciar sesión. La regla de la colección restringe el borrado completo a usuarios autenticados.
