# Sprint 3 — Integración de IA, interfaz web y Firebase

**Proyecto:** Cuchara estabilizadora  
**Equipo 26:** Jorge Juan Antonio Flores Rodríguez (23241113) y Brandon Imanol Ramírez López (23241111).  
**Fecha:** 9 de diciembre de 2026.

## Objetivo

Integrar reconocimiento facial, cámara en vivo, autorización y persistencia de datos con el sistema de estabilización desarrollado en los Sprints 1 y 2, evitando que la comunicación con la nube interfiera con el control físico.

## Resultados reportados por el equipo

| Función | Resultado |
|---|---|
| Estabilización X/Y | Funcionamiento confirmado por el equipo |
| MPU6050 y enlace UART | Lecturas y comunicación funcionales |
| HC-SR04, PIR, LED rojo/verde y buzzer | Integrados |
| Cámara ESP32-CAM | Vista previa Wi-Fi antes de autorizar |
| IA | Registro facial y reconocimiento en el servidor |
| Autorización | Manual y mediante reconocimiento facial |
| Interfaz web | Telemetría, estados y gráfica de movimiento |
| Firebase Realtime Database | Guardado confirmado por el equipo |
| Historial personalizado | Registro durante sesiones con consentimiento |

Los resultados son reportes de prueba física del equipo, no mediciones independientes de precisión clínica o latencia. Se incorporaron los dos firmwares proporcionados por el equipo, sin cambios de lógica: [ESP32 DevKit](../firmware/sprint_3/esp32_control.py) y [ESP32-CAM](../firmware/sprint_3/esp32_cam.py). Se ocultaron las claves Wi-Fi y el token de cámara en la copia pública. Se incorporó también el [tablero web](../interfaz/index.html), con el nombre visible actualizado. Se incorporó el [servidor Python](../servidor/README.md), con IA y telemetría, a partir del ZIP entregado por el equipo.

## Integración y protocolo

- ESP32-CAM → ESP32 DevKit: tramas `MPU,x,y,movimiento`, UART a 115200 baudios.
- DevKit → servidor: telemetría `TC_DATA,{...}` por USB serial.
- Servidor → DevKit: comandos `TC,ARM` y `TC,END`.
- ESP32-CAM → servidor: imágenes JPEG por HTTP/Wi-Fi.
- Servidor → Firebase: registros y estado actual mediante SDK Admin.
- Navegador → servidor: tablero web local.

No se configura MQTT Dash ni un broker Mosquitto; consultar [justificación técnica](JUSTIFICACION_UART.md).

## Flujo de operación

1. Calibrar el mango y esperar comunicación válida.
2. Abrir la cámara para registrar o reconocer un usuario con consentimiento, o elegir autorización manual.
3. Cerrar la cámara antes de iniciar la estabilización.
4. Confirmar activación de PWM y visualizar el estado.
5. Registrar datos de sensores y eventos en Firebase; guardar fotografías únicamente con consentimiento.
6. Finalizar la sesión y desactivar los servos.

## Pruebas y entregables al cierre

- Firmware de ambas placas: incorporado con encabezados de autoría y configuración privada sustituida por marcadores.
- Tablero web: incorporado a partir del archivo proporcionado.
- Servidor Python: archivos fuente del ZIP entregado incorporados; sintaxis y HTTP local verificados; las pruebas en el prototipo fueron reportadas por el equipo.
- Esquemático exportado, fotografías autorizadas y capturas protegidas: incorporados en hardware/ y media/.
- Reporte PDF: [versión definitiva autorizada](Reporte_Cuchara_Estabilizadora.pdf), incorporada con conclusiones individuales y enlace E8.
- Video de demostración: [E8 en YouTube](https://www.youtube.com/watch?v=PGnnj_3bqhI).
- El corte ante pérdida de comunicación y los límites PWM se documentan en el firmware y esquemático. Las pruebas físicas corresponden al equipo; no se afirma certificación médica ni una validación independiente del montaje.

## Cambios de cableado y revisión final

El Sprint 1 fue una prueba histórica SDA32/SCL33. Desde la incorporación de la ESP32-CAM, MPU SDA13/SCL14 en CAM; los servos permanecen en la DevKit GPIO14/13. UART físico confirmado: U0T (GPIO1) de la CAM hacia GPIO16 de la DevKit, GND común. La docente aceptó UART en lugar de MQTT. El equipo confirma la sustitución del soporte por MDF, la colocación de una tapa para ocultar la electrónica y la disponibilidad de evidencia del montaje final. También confirma que las reglas de seguridad de Firebase están activas. Las fotografías de pruebas previas permanecen como registro histórico. El PDF definitivo y el enlace del video ya están incorporados; véase [el estado de entrega](ENTREGA_FINAL.md).
