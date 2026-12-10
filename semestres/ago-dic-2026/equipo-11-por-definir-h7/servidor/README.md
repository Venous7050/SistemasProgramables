# Terminal MQTT NAUTILUS

Desde la raíz del repositorio, seguir [la guía MQTT](../docs/mqtt/README.md)
para preparar el broker, el entorno y las credenciales. Punto de entrada:
`python3 servidor/mqtt_bridge.py`.

`nautilus_server/bootstrap.py:build()` compone servicios y adaptadores sin abrir
la red hasta `server.transport.start()`. Permite reutilizar `server.commands`
y `server.telemetry` en otro punto de entrada. La capa `application/` no importa
Paho ni la terminal; `ports/` declara los contratos de sus dependencias.
