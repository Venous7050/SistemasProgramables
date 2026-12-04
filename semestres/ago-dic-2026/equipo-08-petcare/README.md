# PetCare · Equipo 08

Dispensador supervisado de alimento y agua para perros. Integra ESP32 DevKit, ESP32-CAM, visión artificial en PC, MQTT, un panel web local y Cloud Firestore.

**Video:** [Demostración del proyecto](https://youtu.be/n1oa04Dzscc)
**Repositorio:** [SistemasProgramables](https://github.com/BrandonCruz09/SistemasProgramables) · rama `ago-dic-2026/equipo-08`

## Integrantes

| Integrante | Matrícula | Responsabilidad principal | GitHub |
|---|---:|---|---|
| Brandon Leonel Padilla De la Cruz | 22240293 | Firmware ESP32, conexiones, MQTT, servidor y panel | [@BrandonCruz09](https://github.com/BrandonCruz09) |
| Isaac Eliseo Flores Valencia | 22240324 | Metrología HX711, QA, seguridad y documentación | [@Elifloval04](https://github.com/Elifloval04) |
| Lidia Verenice Padilla López | 22240312 | Diseño mecánico, carcasa, depósitos y compuerta | [@lipa2016](https://github.com/lipa2016) |

## Roles y conclusiones individuales

**Brandon Leonel Padilla De la Cruz — firmware e integración.** Se encargó del firmware de la ESP32, el cableado e integración de módulos, la comunicación MQTT, el servidor local y el panel web. Su conclusión individual está en el [documento de Brandon](docs/PetCare_Conclusion_Individual_Brandon_23nov2026.docx).

**Isaac Eliseo Flores Valencia — metrología, calidad y seguridad.** Se encargó de la calibración de la celda HX711, las pruebas automatizadas de software y firmware, la revisión de seguridad operacional y la documentación técnica. Un reto concreto fue la deriva del cero cuando cambiaba la tensión de la base o se movía el cableado; también existía el riesgo de perder la referencia si el firmware aplicaba tara automática al reiniciar con carga. En el reporte describe cómo caracterizó el HX711 con una masa patrón de 163 g, guardó el factor y la tara, y evitó sobrescribir la calibración al arrancar. De ese trabajo aprendió que la estabilidad de una medición depende tanto del montaje mecánico como del código, y que la referencia debe conservarse y verificarse para obtener lecturas consistentes. En su reflexión personal añade: “Para mí, la reflexión que me deja este proyecto es que resulta muy impresionante ver cómo todo lo que estudiamos a lo largo del curso, que en algún momento llegamos a preguntarnos para qué nos podía servir, pudimos ir implementando al planificar un proyecto y llevarlo a la realidad. Es muy gratificante ver cómo todos esos conocimientos se integran en un proyecto que realmente funciona.” La conclusión y el reto aparecen en el [reporte final](docs/PetCare_Reporte_Final_v2.pdf), apartados 9.2 y 9.3.

**Lidia Verenice Padilla López — diseño mecánico y construcción.** Se encargó de diseñar y construir la base y carcasa, acomodar los depósitos y tazones, y ajustar mecánicamente la compuerta. Su conclusión individual está en el [documento de Lidia](docs/PetCare_Conclusion_Individual_Lidia_23nov2026.docx).

## Funciones

- Mide el peso del tazón de alimento con celda de carga y HX711; el objetivo de servido configurado es 300 g.
- Acciona la compuerta con un servo MG995; el panel ofrece abrir, cerrar y posición mediante deslizador.
- Controla la bomba por relevador K1, con un máximo configurado de 5 segundos por orden y opción de paro manual.
- Publica lecturas de peso, DHT22 y PIR; el buzzer pasivo emite avisos.
- La ESP32-CAM envía video por HTTP a la computadora local. El video se procesa en la PC y no se almacena en Firestore.
- Permite control desde PC o teléfono en la misma red local. La automatización visual queda desarmada tras reiniciar y debe activarse desde el panel.

## Arquitectura

```text
ESP32-CAM ──video HTTP/Wi-Fi──> PC: OpenCV + MobileNet-SSD ──> panel web
ESP32 DevKit <──MQTT──> PC: telemetría, órdenes y ACK
PC ──REST autenticado──> Cloud Firestore: estado, lecturas y eventos
Teléfono ──HTTP local──> panel servido por la PC
```

La DevKit y la ESP32-CAM son placas distintas. Consulta [arquitectura](hardware/arquitectura.png), [diagrama de conexiones](hardware/diagrama.png) y [tabla HAL](hardware/HAL.md).

La tabla HAL documenta los GPIO usados, función, condición de validación y alimentación. La pantalla OLED SSD1306 está configurada en el firmware por I²C; no se incluyen flotador ni LED RGB en la versión final.

## Tópicos MQTT

Prefijo: `petcare/equipo8`. El transporte de cuadros por MQTT es opcional; la configuración actual documentada usa HTTP para el video.

| Tópico | Dirección | Contenido/uso |
|---|---|---|
| `petcare/equipo8/telemetry` | ESP32 → servidor | Peso, sensores, estado de salidas y datos de telemetría |
| `petcare/equipo8/commands` | Panel/servidor → ESP32 | `feed`, `water`, `stop_water`, `gate_open`, `gate_close`, `gate_position`, `tone`, `auto_enable`, `auto_disable` |
| `petcare/equipo8/ack` | ESP32 → servidor | Resultado lógico asociado a la orden |
| `petcare/equipo8/vision` | Visión en PC → integración | Clase, confianza, hora del cuadro y señal de presencia |
| `petcare/equipo8/cam/frame` | Cámara → servidor, opcional | JPEG; no es el transporte actual del flujo de cámara |

Un ACK informa que el software aceptó/procesó una orden; por sí solo no confirma movimiento físico.

## Visión artificial

El servidor de PC procesa cuadros de la ESP32-CAM con OpenCV DNN y MobileNet-SSD. Identifica las clases disponibles del modelo, entre ellas perro y persona. La política de presencia de perro exige confianza mínima `0.60`, un cuadro de hasta 3 segundos y ausencia de detecciones inciertas; de lo contrario no emite señal válida. La detección indica presencia, no confirma que el animal haya comido o bebido. El controlador verifica además el estado del modo automático y las reglas de servido.

## Materiales y costo

Componentes integrados: ESP32 DevKit, ESP32-CAM OV2640, celda de carga/HX711, DHT22, PIR, servo MG995, relevador HW-383 K1, bomba DC de 3–5 V, diodo 1N4007, buzzer pasivo, pantalla OLED SSD1306, fuente regulada de 5 V, protoboard, cableado, depósitos, manguera, tazones y carcasa. El prototipo final no incluye LED RGB ni flotador.

**Costo total aproximado del prototipo: $1,000–$1,400 MXN**, según la estimación retrospectiva del equipo; no se cuenta con desglose por comprobantes. El cálculo considera materiales y consumibles, entre ellos dos servos MG995 (uno se dañó). Cloud Firestore se configuró en el plan Spark; ese costo de servicio no equivale al costo de materiales.

## Reglas de Firebase y protección

Las reglas activas de Cloud Firestore se revisaron en la consola el 30 de noviembre de 2026: requieren autenticación y restringen lectura/escritura a un UID propietario; no son públicas. El UID se mantiene fuera del repositorio. El archivo [firestore.rules](firebase/firestore.rules) conserva una plantilla segura con el marcador `OWNER_UID`, que debe sustituirse solo en el archivo privado antes de desplegar. Las reglas de Realtime Database niegan acceso global y muestran únicamente una ruta de ejemplo restringida. No se publican claves, tokens ni UID privados. La revisión de la consola confirma el estado observado en esa fecha; la política de Firestore puede consultarse también en el [archivo versionado](firebase/firestore.rules).

## Retos técnicos y soluciones

- El módulo IRF520N no accionó la bomba de forma confiable con la señal de 3.3 V; se sustituyó por el relevador K1 y se ordenó el cableado en protoboard.
- Para reducir fallas de alimentación y ruido inductivo se documentó el retorno V− como GND común de baja tensión y el diodo de protección en paralelo con la bomba.
- El servo inicial y el recorrido de la compuerta presentaron problemas mecánicos. Se cambió al MG995 y se ajustaron los extremos a 850 µs abierto y 1500 µs cerrado para evitar forzar la tapa.
- La lectura de peso depende de que el tazón y la plataforma queden libres de apoyos externos. El firmware conserva una referencia nominal de 163 g; su exactitud absoluta requiere contrastarse con una masa medida independientemente.
- La IP de la PC cambia al cambiar de red; los perfiles locales del broker, la cámara y el panel deben apuntar a la dirección vigente.

## Evidencia visual del prototipo terminado

<p><img src="media/petcare_frontal_montaje.jpg" alt="Vista frontal del dispensador PetCare" width="440"></p>
<p><img src="media/petcare_cableado_trasero_01.jpg" alt="Vista posterior del cableado y los módulos" width="440"></p>
<p><img src="media/petcare_esp32cam_detalle.jpg" alt="Detalle de la ESP32-CAM OV2640" width="260"></p>

La [galería de montaje y cableado](media/README.md) contiene las vistas adicionales.

## Firmware y ejecución

El firmware integrado de la DevKit está en `firmware/esp32_v2/`; el de cámara, en `firmware/esp32cam/`. Los perfiles con Wi-Fi, broker y credenciales se mantienen locales y no se publican en GitHub.

```powershell
python -m pip install -r servidor/requirements.txt
cd servidor
python iniciar_integracion.py
```

Panel en PC: `http://127.0.0.1:8766/`. En el teléfono, usar `http://IP_DE_LA_PC:8766/` conectado a la misma red. El visor de cámara utiliza el puerto `8765`.

## Entrega

- [Reporte técnico final v2 (PDF)](docs/PetCare_Reporte_Final_v2.pdf) — incluye portada, roles y reflexiones individuales; la reflexión de Isaac también queda transcrita arriba.
- [Conclusión individual de Brandon](docs/PetCare_Conclusion_Individual_Brandon_23nov2026.docx)
- [Conclusión individual de Isaac](#roles-y-conclusiones-individuales) — reflexión personal transcrita del apartado 9.3 del reporte final.
- [Conclusión individual de Lidia](docs/PetCare_Conclusion_Individual_Lidia_23nov2026.docx)
- [HAL y pines](hardware/HAL.md)
- [Esquema de Cloud Firestore](firebase/esquema.md)
- [Video](https://youtu.be/n1oa04Dzscc)
- [Guías, pruebas y reportes intermedios archivados](docs/archivo_intermedio/ARCHIVO_INTERMEDIO.md)

Equipo 08 · Sistemas Programables · ISC · TecNM León

> El código anterior de firmware/esp32/ se conserva solo como archivo histórico en docs/archivo_intermedio/firmware_esp32_obsoleto/; el firmware vigente está en firmware/esp32_v2/.
