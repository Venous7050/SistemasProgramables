# Tarjetas de sensores

- Nivel del tanque: muestra `fill_percent` cuando está calibrado. Mientras los
  límites vacío/lleno no estén definidos, muestra `distance_cm` en cm y señala
  que falta calibrar. El voltaje recibido se conserva como `voltajeNivelV`.
- Velocidad: proviene de la velocidad sobre el suelo de NMEA RMC (`speed_knots`).
  Un cero medido se muestra como cero; la ausencia de lectura permanece vacía.
- Curso GPS: proviene del campo RMC `course_deg`. Describe la dirección del
  desplazamiento respecto al norte real; no mide la orientación de la proa.
  A baja velocidad la tarjeta lo identifica, y sin curso no inventa un ángulo.
- Distancia frontal y escora/cabeceo conservan sus fuentes actuales.

El parser conserva GGA y agrega RMC con checksum obligatorio. No utiliza
sentencias de simulación/manuales/estima como fijaciones GNSS. Los datos RMC
caducan a los 2500 ms en la ESP32; GGA no los borra si aún están vigentes ni
los renueva si dejaron de llegar. Node descarta velocidad/curso a los 3 s sin
paquetes GPS nuevos y la posición a los 10 s. Una pérdida de fijación vacía
las mediciones. No se calcula velocidad desde PWM ni desde diferencias de
coordenadas sucesivas.

Firmware actualizado: `core/gps.py`, `hal/gps.py`, `core/mqtt/serializer.py`.
Se conservaron GPIO, baudrate, permisos de actuadores y configuración WiFi/MQTT.

Pruebas: `python -m unittest discover -s tests/unit -p 'test_gps*.py'` en firmware
y `node --test tests/telemetry-cards.test.js` en Servidor. Se probó también la
presentación de las tarjetas y los controles en vistas PC y móvil.
