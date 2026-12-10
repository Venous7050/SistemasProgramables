# SafeDrop IA — Manual de instalación e integración

El modo de validación sin apertura se conserva como alternativa técnica mediante PowerShell (ver la guía del servidor). La recepción automática utiliza pases SD-V50
independientes, de un solo uso y 30 minutos; se almacenan por hash en
SafeDrop_privado. El modo integrado requiere una red privada de prueba,
supervisión presencial, autorización de las personas y manos fuera del
mecanismo. No usar la red compartida del campus para accionar el seguro.
MQTT y las imágenes no tienen cifrado extremo a extremo; el reto HMAC protege
la orden y respuesta del servo, no el transporte de cámara ni el resto de
telemetría. No es un sistema de seguridad de producción.

0. Preparar el broker con la [configuración de referencia y política de acceso](../servidor/README.md#broker-mqtt-de-laboratorio-windows). Copiar las plantillas [HAL](../firmware/hal/config.example.py) y [cámara](../firmware/cam/config.example.py) como config.py privados en sus placas, completar Wi-Fi e IP local y conservar MQTT_USER y MQTT_PASS en None para el modo de laboratorio. No sustituir una clave del servo existente. No exponer TCP 1883 fuera de la red aislada.

1. Detener las cuatro ventanas anteriores. Desalimentar el SG90 durante
   actualización. Guardar copia privada del main.py actual de la ESP32 control.
2. Actualizar Git. Desde servidor, ejecutar:
   .\.venv_ia\Scripts\python.exe -m unittest pruebas.test_pases_ensayo pruebas.test_evidencias pruebas.test_dashboard pruebas.test_pases_validacion pruebas.test_vista_qr pruebas.test_historial pruebas.test_rendimiento pruebas.test_actividad pruebas.test_seguro -v
3. Solo PC del prototipo:
   .\.venv_ia\Scripts\python.exe .\preparar_clave.py
   El valor se guarda en SafeDrop_privado/servo_v50.key. Copiar únicamente
   la línea SERVO_KEY_HEX al config.py privado de la ESP32 de control. No
   publicar la salida, la clave o config.py. No duplicar claves en Git.
4. Desde Thonny, con el servo desalimentado, cargar juntos firmware/seguro.py como seguro.py y
   firmware/main.py como main.py en la ESP32 de control. Si la placa funciona con el firmware anterior no hace falta actualizarla solo para iniciar el servidor. Para reinstalar, copiar ambos archivos juntos. Mantener config.py,
   hx711.py y umqtt. La ESP32-S3 cámara no cambia. Con el servo sin alimentación,
   comprobar que arranca SafeDrop y MQTT/HX711 funcionan. Si hay error, no continuar.
5. Con alimentación desconectada, conectar SG90 a 5 V independiente y GND
   compartida; señal GPIO23. Cerrar el seguro físicamente, plataforma vacía
   durante tara. Probar diez ciclos supervisados; no forzar la puerta.
6. Ejecutar INICIAR_SAFEDROP.cmd, opción 1. Introducir IP de cámara y
   confirmar INTEGRAR solo si las condiciones se cumplen. Generar un QR integrado
   nuevo y mostrarlo frente a cámara. El capturador consume el pase antes
   de enviar una orden. La ESP32 requiere una referencia de peso estable,
   un reto fresco y HMAC correcto; no acepta ABRIR/CERRAR del tópico anterior.
   Si el QR se consume pero no hay respuesta, no reintentar: revisar seguro
   y generar otro pase solo cuando sea seguro hacerlo.
7. Verificar APERTURA_ORDENADA y el movimiento real. Depositar paquete de
   peso conocido superior a 20 g, cerrar manualmente la puerta, manos fuera.
   Tras dos lecturas estables, el firmware reporta depósito y espera diez
   segundos antes de ordenar cierre (1400 us, 700 ms). Apertura 1600 us,
   700 ms. PWM a cero después de cada movimiento.
8. Durante los diez segundos de espera, el HX711 debe mantener un incremento de al menos 20 g y una lectura reciente (máximo 6 s) dentro de 5 g del peso candidato. Si se retira el paquete, cambia el peso o falta una lectura válida, se cancela el bloqueo automático, se registra BLOQUEO_CANCELADO_PESO y no se rearma por sí solo. El peso no detecta manos ni posición de puerta. Si no se detecta depósito, no se programa cierre automático. Si falla
   la conexión, se cancela la espera de bloqueo. Revisar físicamente y
   cerrar mediante procedimiento local supervisado (programa de prueba
   SG90 ya calibrado, con el programa principal detenido). No repetir
   orden ni dar por cerrada la puerta por el estado de software.
9. Comprobar Firebase y Actividad, respaldo local y rechazo de QR reutilizado.
   Los estados son órdenes, no mediciones de posición. El controlador conserva el ID de
   visita de la orden autenticada hasta el depósito, aunque ya finalicen las
   fotos. El monitor registra el vínculo informado por el controlador en la
   misma sesión; la telemetría no está autenticada extremo a extremo.

El archivo firmware/main.py es el programa definitivo que se copia como main.py en la placa. No instalar firmware histórico recuperado de Git, pues usa pulsos diferentes. No se añadió sensor
magnético. La prueba de retención sin PWM fue reportada por el equipo.
Validación reportada por el equipo el 3 de diciembre de 2026: firmware en MicroPython, apertura y cierre por QR, diez ciclos de recepción, rechazo de pases caducados y reutilizados, registro en Firebase, galería, respaldo privado y arranque autónomo. La captura de consola documenta 66 pruebas aprobadas en 2.863 s.

Pruebas ejecutadas y aprobadas: 66 (53 de V4.5, siete iniciales V5 y seis adicionales).
En una prueba supervisada de cancelación, retirar el objeto antes de que
transcurran los diez segundos, mantener manos alejadas y comprobar el mensaje
BLOQUEO_CANCELADO y que no haya movimiento. Resolver localmente con el programa
de prueba calibrado y el programa principal detenido. No publicar eventos
simulados en el broker del prototipo.
