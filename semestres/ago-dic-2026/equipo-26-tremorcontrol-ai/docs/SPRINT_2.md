# Sprint 2 — Integración de ESP32-CAM y ESP32 de control

**Equipo 26 · Cuchara estabilizadora · ago-dic-2026**

**Estado:** versión histórica del Sprint 2; el cierre y los avances posteriores se documentan en [Sprint 3](SPRINT_3.md) y [ENTREGA_FINAL](ENTREGA_FINAL.md). Las pruebas físicas corresponden al equipo de trabajo.

## Objetivo

Separar la adquisición del MPU-6050 de la gestión de actuadores y sensores, incorporando dos placas comunicadas por UART. Mejorar la respuesta de ambos ejes e implementar detección de agarre, alerta y reposo.

## Firmware entregado

- [ESP32-CAM: adquisición del MPU-6050](../firmware/sprint_2/esp32_cam.py)
- [ESP32: control e integración de componentes](../firmware/sprint_2/esp32_control.py)
- [Prueba histórica del Sprint 1](../firmware/prueba_estabilizacion_xy.py)

La ESP32-CAM se utiliza en este sprint como nodo de adquisición inercial. No se inicializa el sensor de imagen ni se ejecuta un modelo de IA en estos dos programas.

## Arquitectura y conexiones (según el firmware entregado)

| Placa | Componente | Señal | GPIO / configuración |
|---|---|---|---|
| ESP32-CAM | MPU-6050 | SDA | 13 |
| ESP32-CAM | MPU-6050 | SCL | 14 |
| ESP32-CAM | Enlace serial | U0T (GPIO1) | UART0 TX confirmado hacia GPIO16 de la DevKit |
| ESP32 normal | Enlace serial UART2 | RX | 16 |
| ESP32 normal | Enlace serial UART2 | TX | 17 (configurado; no se envían comandos en este firmware) |
| ESP32 normal | Servo X | PWM | 14 |
| ESP32 normal | Servo Y | PWM | 13 |
| ESP32 normal | HC-SR04 | TRIG | 27 |
| ESP32 normal | HC-SR04 | ECHO | 26 |
| ESP32 normal | PIR | OUT | 25 |
| ESP32 normal | Buzzer | PWM | 23 |
| ESP32 normal | LED RGB | R | 18 |
| ESP32 normal | LED RGB | G | 19 |
| ESP32 normal | LED RGB | B | 21 |

El enlace es unidireccional en el código: la ESP32-CAM emite texto mediante `print()`; la ESP32 normal recibe por RX16 a 115200 baudios. La salida de consola de la CAM debe estar configurada a la misma velocidad y conectada al receptor con tierra común. No confundir los GPIO13/14 de una placa con los de la otra. Conservar las conexiones y alimentación ya probadas; verificar adaptación del nivel de ECHO, resistencias del LED y alimentación de los servos antes de cualquier cambio. No hay motor vibrador en esta versión.

## Parámetros mantenidos

| Parámetro | Valor |
|---|---|
| MPU6050 | I2C 0, dirección 0x68, 100 kHz |
| Calibración | 100 muestras, separación de 10 ms |
| Filtro | 0.85 (peso de la muestra nueva) |
| Pausa del nodo MPU | 5 ms |
| UART | 115200 baudios |
| Caducidad del último dato | 500 ms |
| Centro X/Y | 90° |
| Signos X/Y | -1 / +1 |
| Ganancias X/Y | 1.0 / 1.0 |
| Intercambio de ejes | Activado |
| Zona muerta | 1° |
| Paso máximo X/Y | 6° / 8° por actualización |
| Intervalo de corrección | 10 ms nominal |
| PWM de servos | 50 Hz, pulsos de 1000 a 2000 µs |
| Límites lógicos de servos | 0°–180° |
| HC-SR04 | Muestreo nominal cada 65 ms; agarre ≤ 7 cm, alerta ≥ 10 cm |
| PIR | Estabilización de 60 s; reposo después de 15 s de inactividad bajo las condiciones del firmware |

Los intervalos son configuraciones, no mediciones de latencia real. Los límites lógicos no garantizan el recorrido mecánico seguro del prototipo.

## Protocolo de comunicación

```text
MPU,12.34,-4.56,8.90
ERROR_MPU,detalle
```

Campos: inclinación X (grados), inclinación Y (grados), magnitud de velocidad angular (grados/s). El controlador filtra tramas incompletas o inválidas y desactiva el PWM de los servos ante pérdida de comunicación. El nodo MPU intenta reconectarse si hay un error de I2C.

## Estados e indicadores

| Estado | LED | Buzzer | Condición |
|---|---|---|---|
| ACTIVO | Verde | Apagado | Mano detectada por proximidad |
| ALERTA | Rojo | Intermitente | Uso iniciado y mano ya no detectada, salvo condición de reposo |
| ESPERA | Azul | Apagado | Sin uso iniciado |
| REPOSO | Azul | Apagado | PIR listo, comunicación válida, distancia lejana e inactividad |
| SIN LECTURA HC | Amarillo | Apagado | Sin eco válido y sin uso iniciado |

El firmware inhibe nuevas correcciones en REPOSO, pero no desactiva explícitamente los pulsos PWM ya activos al entrar en dicho estado. Queda como punto de revisión si se requiere apagar los servos en reposo. El PIR detecta movimiento en su zona; no identifica personas ni diagnostica temblores.

## Avances y verificación al cierre del Sprint 2 (histórico)

- [x] Adquisición, calibración y filtrado del MPU-6050 en ESP32-CAM.
- [x] Comunicación serial entre las placas.
- [x] Control progresivo X/Y y ajuste de signos y ejes.
- [x] Integración ultrasónica, PIR, LED RGB y buzzer.
- [x] Estados de operación y validación de tramas implementados.
- [x] Recuperación de I2C y corte de PWM ante pérdida de datos implementados.

### Continuidad y cierre del proyecto

- Se incorporaron evidencias de pruebas funcionales en [media/](../media/README.md); no constituyen una verificación independiente de todos los estados históricos.
- La cámara, IA, servicios web y Firebase se integraron en el [Sprint 3](SPRINT_3.md). UART sustituyó a MQTT conforme a la excepción aceptada por la docente.
- El esquemático, fotografías, reporte PDF definitivo y video se encuentran en la [entrega final](ENTREGA_FINAL.md).

## Puesta en marcha

En Thonny, guardar el firmware de cada placa como `main.py` **en su dispositivo correspondiente**, no ambos en una misma placa. Mantener el mango quieto y nivelado durante la calibración inicial. Verificar el estado de comunicación y las lecturas en la ESP32 normal. Realizar primero pruebas en banco, sin alimentos ni personas cerca del mecanismo.

Se sube el código que el equipo proporcionó como funcional, conservando la configuración; solamente se agrega el encabezado obligatorio de la materia.

## Evolución respecto al Sprint 1

La prueba histórica de una sola ESP32 utiliza SDA32 y SCL33. Con la segunda ESP32, el MPU migró a la CAM con SDA13 y SCL14; la DevKit quedó a cargo del PWM. Los GPIO que coinciden pertenecen a dos placas diferentes.
