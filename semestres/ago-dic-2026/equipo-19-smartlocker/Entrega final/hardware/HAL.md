# HAL — SmartLocker

El código está separado por destino: el controlador ESP32 S1 está en `firmware/`, la ESP32-CAM en `firmware/cam/` y el servidor IA de Windows en `servidor/ia/`. El ESP32 S1 integra sensores, tres actuadores independientes y el teclado. Los actuadores son buzzer, relevador y solenoide; el relevador conmuta la potencia del solenoide.

| Tipo | Componente | Conexión ESP32 S1 | Señal o comportamiento |
|---|---|---|---|
| Sensor | DHT11 | GPIO 4 | Temperatura/humedad; publica `/temp` y `/hum` cada 10 s. |
| Sensor | HC-SR04 | TRIG GPIO 5, ECHO GPIO 18 | Distancia; publica `/dist` y `/ocupado` cada 15 s. Ocupado si la distancia es menor a 9 cm. |
| Sensor | LDR | GPIO 34 (entrada digital) | Nivel lógico de luz; participa en alarma y cierre local y publica el estado en el tópico `/alarma`. |
| Entrada | Teclado matricial 4x4 | Filas GPIO 13, 12, 14, 27; columnas GPIO 26, 33, 32, 15 | `#` confirma, `*` borra, `A` inicia reconocimiento facial y `D` cierra. |
| Actuador 1 | Buzzer activo/PWM | GPIO 25 | Tonos de aviso y alarma. |
| Actuador 2 | Módulo relevador con control de 5 V y contactos nominales de hasta 120 V CA | GPIO 23, activo en LOW | El ESP32 controla la entrada lógica de 5 V; los contactos conmutan la carga. En el montaje, conmuta la alimentación de 12 V del solenoide. |
| Actuador 3 | Solenoide de 12 V | Sin GPIO dedicado; alimentado a través del relevador GPIO 23 | Acciona el cerrojo durante 1500 ms por defecto (`SOLENOIDE_MS`). |

El solenoide y el relevador tienen funciones distintas y se registran como actuadores separados. El solenoide no tiene un GPIO propio porque su potencia se conmuta mediante el relevador. La especificación de 120 V CA corresponde a la capacidad nominal de los contactos; el módulo debe tener entrada de control compatible con 5 V para el circuito existente. La OLED se usó solo en las pruebas iniciales de sensores y no forma parte del montaje final.


