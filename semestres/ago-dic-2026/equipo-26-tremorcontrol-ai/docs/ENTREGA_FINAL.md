# Entrega final de los tres sprints — Equipo 26

**Cuchara estabilizadora** (antes TremorControl AI)  
Jorge Juan Antonio Flores Rodríguez (23241113) · Brandon Imanol Ramírez López (23241111)

## Avances incorporados al PR #19

- Sprint 1: HAL y pruebas históricas de estabilización X/Y, MPU en GPIO32/33.
- Sprint 2: integración de dos ESP32, cambio de pines y comunicación UART.
- Sprint 3: MPU en ESP32-CAM (SDA13/SCL14), U0T/GPIO1 → GPIO16 de DevKit, control local de servos, rango PWM 1200–1800 µs, estados y corte de PWM ante pérdida de comunicación.
- Servidor Python, IA facial YuNet/SFace, puente USB serial, tablero web y Firebase; configuración de ejemplo sin credenciales.
- Justificación de UART como excepción de diseño aceptada por la docente.
- Alcance académico, sin afirmaciones clínicas. Protección de datos, consentimiento, explicación Base64 y archivo de reglas de seguridad de cliente.
- [Esquemas](../hardware/), [reporte PDF definitivo](Reporte_Cuchara_Estabilizadora.pdf), conclusiones individuales, [fotografías del prototipo](../media/README.md).
- El equipo confirmó la verificación física de resistencias, la sustitución del soporte por MDF, la colocación de una tapa y que cuenta con evidencia del montaje final. Las fotos anteriores se conservan como evidencia histórica. Los valores nominales de resistencias y pin V+ de servos no quedaron registrados.
- El equipo confirma que las reglas de seguridad de Firebase se encuentran activas. La política publicada restringe el acceso directo de clientes; la identidad facial y la autenticación de Firebase son mecanismos distintos.

## Evidencia de funcionamiento

El 9 de diciembre de 2026 se documentó ESP32 conectada, gráfica X/Y, detección facial, acceso permitido, PWM activo a 50 Hz, registro de estado, histórico y almacenamiento de fotografías en Firebase. Se incorporaron nueve [capturas protegidas](../media/README.md) con datos personales ocultos. El reporte definitivo fue autorizado por el equipo y publicado en copia protegida con el enlace E8. No prueban una medición de estabilización clínica, latencia, recorrido mecánico ni sonido de buzzer.

## Video demostrativo

[Ver video del Equipo 26 en YouTube](https://www.youtube.com/watch?v=PGnnj_3bqhI).

## Estado de la entrega: lista para revisión docente

Los tres sprints y los entregables documentales E7 y E8 están incorporados al PR #19. Se cotejó el ZIP entregado: firmware e interfaz coinciden salvo documentación, nombre y marcadores privados; el servidor se actualizó con los archivos fuente del ZIP. El equipo reportó las pruebas funcionales y se verificaron la sintaxis y el HTTP local de la copia publicada.

**Nota de reproducibilidad:** una nueva instalación requiere la configuración privada y el prototipo físico. Los valores nominales de las resistencias y el pin V+ de los servos deberán consultarse en el montaje antes de reproducirlo; no se registraron en el material recibido. No se realizó una repetición independiente de las pruebas físicas con la copia publicada.

PR: https://github.com/vetapia/SistemasProgramables/pull/19
