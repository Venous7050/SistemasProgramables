# Tabla HAL — MEOWGUARD

## 1. Microcontrolador principal

ESP32 con MicroPython.

## 2. Asignación de pines

| Componente | Señal | GPIO | Función |
|---|---|---:|---|
| L298N | Motor 1 | 13 | Control de motor |
| L298N | Motor 2 | 33 | Control de motor |
| L298N | Motor 3 | 27 | Control de motor |
| L298N | Motor 4 | 32 | Control de motor |
| HC-SR04 | TRIG | 25 | Envío de pulso ultrasónico |
| HC-SR04 | ECHO | 26 | Recepción del pulso ultrasónico |
| Batería Li-ion 2S | ADC | 34 | Medición de voltaje mediante divisor resistivo |

## 3. Conexiones

- El puente H L298N controla los dos canales de tracción del carrito.
- El sensor HC-SR04 mide la distancia frontal para apoyar la navegación autónoma.
- El divisor resistivo de 100 kΩ y 22 kΩ permite medir el voltaje de la batería mediante GPIO34.
- El sistema utiliza una conexión GND común entre los componentes que comparten señales.

## 4. Componentes no integrados

Los sensores infrarrojos, el giroscopio, los encoders y el sistema de atomización no forman parte de la implementación funcional documentada en esta versión del firmware.

La ESP32-CAM funciona como un módulo independiente para obtener imágenes mediante Wi-Fi.
