# Justificación del uso de UART en lugar de MQTT Dash y Mosquitto

Para el desarrollo del proyecto Cuchara estabilizadora (antes TremorControl AI) se eligió UART (Universal Asynchronous Receiver-Transmitter) para la comunicación interna entre la ESP32-CAM y la ESP32 DevKit V1. La ESP32-CAM obtiene las lecturas del MPU-6050 y las transmite a la placa encargada de controlar los servomotores.

El objetivo principal es mantener la estabilidad de la cuchara. Por ello, conviene que el lazo de control sea local y que la transmisión entre las placas no dependa de una red Wi-Fi, una aplicación móvil o un servidor intermediario. Se configuró UART a 115200 baudios. La reducción de dependencias favorece una respuesta directa; no se presenta como una medición cuantitativa de latencia.

MQTT y UART cumplen funciones diferentes: MQTT es un protocolo de mensajería que requiere un cliente y normalmente un broker, mientras UART es un enlace serial físico. MQTT Dash es una aplicación cliente y Mosquitto es un broker. No se implementaron en este proyecto porque la comunicación crítica se resuelve por UART y las funciones complementarias ya se cubren con el servidor Python, HTTP sobre Wi-Fi para la cámara, USB serial y Firebase Realtime Database para el monitoreo e historial.

La estabilización se ejecuta en la ESP32 tras la autorización y con lecturas válidas del MPU, sin requerir una consulta a Firebase en cada corrección. La identificación facial, cámara y tablero sí dependen del servidor y, según la función, de la red. La escritura en Firebase requiere conexión a internet.

En conclusión, esta arquitectura mantiene la separación entre el control físico y las funciones de monitoreo. MQTT permanece como una posible extensión futura, no como una funcionalidad implementada. Se registra esta decisión para su revisión por la docente conforme a los requisitos del curso.

**Revisión docente:** La justificación de UART en lugar de MQTT fue aceptada como excepción de diseño.
