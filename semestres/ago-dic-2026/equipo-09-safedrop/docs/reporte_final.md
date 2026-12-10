# SafeDrop IA — Buzón inteligente para recepción de paquetes

**Tecnológico Nacional de México · Instituto Tecnológico de León**
**Ingeniería en Sistemas Computacionales**
**Materia:** Sistemas Programables
**Docente:** Mtra. María Verónica Tapia Ibarra
**Equipo 09**
**Alan Medina Rivas — 23240426**
**Víctor Hugo Ojeda Cabrera — 23240390**
**Semestre:** agosto–diciembre 2026
**Fecha de corte:** 3 de diciembre de 2026

> Informe del proyecto final SafeDrop IA. El desarrollo y las pruebas V3 del 28 de noviembre se conservan como antecedente histórico. Los costos son estimaciones, no gastos reales.

## Entrega final — SafeDrop IA

Fecha de corte: **3 de diciembre de 2026**. El código funcional corresponde al sistema integrado validado por el equipo.

**Resultados:** 66/66 pruebas automatizadas en Windows (2.863 s, código de salida 0); 10 ciclos consecutivos de recepción exitosos reportados; apertura QR, rechazo de pases reutilizados y caducados, depósito, bloqueo automático, Firebase, galería, respaldo local y arranque sin Thonny comprobados según el equipo.

- [Reporte técnico actualizado](reporte_final.md) · [Resultados y arquitectura](resultados.md)
- [Manual de integración](manual_instalacion.md) · [Manual del dashboard](manual_usuario.md)
- [Firmware actual](../firmware/main.py) y [módulo del seguro](../firmware/seguro.py)
- [Tabla HAL](../hardware/tabla_hal.md) · [Esquema electrónico](../hardware/esquematico_control.svg)
- [Índice de evidencias finales](../media/evidencias_finales/README.md)

**Arranque:** abrir `servidor/INICIAR_SAFEDROP.cmd`, opción 1 para recepción automática supervisada; opción 2 para pruebas. Panel local: http://127.0.0.1:8083/. La validación sin apertura se conserva como alternativa técnica mediante PowerShell. Usar solamente el firmware definitivo del repositorio.

SG90: GPIO23, 50 Hz, 1600 µs apertura, 1400 µs cierre, 700 ms de movimiento y PWM a cero; fuente independiente de 5 V y GND común. La autorización requiere QR V5 de un uso y una orden autenticada mediante HMAC. El cierre de la puerta es manual y el seguro se acciona automáticamente después del depósito estable y la espera de diez segundos. El software registra órdenes del seguro, no posición medida. No se utiliza sensor magnético.



**Relación entre antecedentes V3 y arquitectura V5 vigente.** Las secciones históricas V3 describen las primeras integraciones de sensores, MQTT, cámara, detección de personas, almacenamiento e interfaz; se mantienen como evidencia del proceso de desarrollo, no como instrucciones de instalación actuales. La integración V5 conserva esa base de hardware y la cámara V3.7, incorpora el consumo de pases QR de un solo uso en SQLite, la autorización de apertura con reto fresco y HMAC-SHA256, la confirmación del depósito con peso estable y la cancelación del bloqueo si el paquete se retira. También integra el registro de visitas, evidencias y entregas en Firestore y el dashboard local del puerto 8083. Para reproducir la entrega se debe utilizar la arquitectura vigente de [resultados.md](resultados.md) y el [manual de instalación](manual_instalacion.md), no los comandos, puertos o firmware de las versiones históricas. Los resultados de V3 y V5 corresponden a sus respectivas etapas de validación.

**Comprobación de Firebase (9 de diciembre de 2026):** el equipo compartió una captura de la base (default) en Firebase Console. Las reglas visibles coinciden con [firestore.rules](../firebase/firestore.rules), sin considerar comentarios. La evidencia permite confirmar la equivalencia del contenido, no la fecha ni el estado de publicación de la versión activa. Véase [registro de verificación](../firebase/esquema.md#comprobación-visual-de-reglas-en-firebase-console--9-de-diciembre-de-2026). No se modificaron ni desplegaron reglas durante esta revisión.

## Índice

1. Portada e índice
2. Objetivo general y específicos
3. Materiales y equipos
4. Marco teórico
5. Diagrama del sistema
6. Roles del equipo
7. Desarrollo
8. Resultados
9. Conclusiones
10. Referencias

## 2. Objetivo general

Desarrollar un buzón inteligente para facilitar la recepción de paquetes cuando el destinatario no pueda atender presencialmente una entrega, mediante un sistema IoT que integre sensores, actuadores, autorización temporal por QR, detección de personas mediante inteligencia artificial y consulta del historial en una interfaz local conectada a Cloud Firestore.

### Objetivos específicos

- Integrar dos microcontroladores con MicroPython y comunicación Wi-Fi/MQTT.
- Medir movimiento, iluminación, proximidad y peso mediante sensores, y accionar iluminación, señal sonora y seguro.
- Implementar pases QR temporales de un solo uso para autorizar la apertura del seguro.
- Detectar personas en fotografías mediante YOLO11n y emitir un aviso sonoro independiente de la autorización.
- Detectar el incremento de peso de un paquete y ordenar el bloqueo del seguro.
- Registrar telemetría y eventos en Cloud Firestore, y visualizar los datos en un dashboard local.
- Documentar las conexiones, el software y los resultados obtenidos.



## 3. Materiales y equipos

| Componente | Cantidad | Estimado (MXN) |
|---|---:|---:|
| ESP32 DevKit | 1 | $135 |
| ESP32-S3 CAM OV3660 | 1 | $360 |
| PIR HC-SR501 | 1 | $29 |
| LDR LM393 | 1 | $24 |
| HC-SR04 | 1 | $29 |
| HX711 y celda de carga 5 kg | 1 conjunto | $101 |
| Módulo relé de dos canales | 1 | $45 |
| Buzzer | 1 | $15 |
| Servo SG90 | 1 | $39 |
| Resistencias 2 kΩ y 3 kΩ | 2 | $6 |
| Fuentes USB de 5 V | 3 | $240 |
| Cables y consumibles | 1 lote | $100 |
| Iluminación y accesorios | 1 lote | $60 |
| **Total estimado** | | **$1,183** |

Presupuesto de referencia en pesos mexicanos, no gasto real ni cotización definitiva. PC disponible, sin costo imputado; envío no incluido. Los valores de placas y sensores se redondearon a partir de catálogos mexicanos; fuentes, buzzer, resistencias, cables y accesorios son asignaciones orientativas. Referencias consultadas el 28/11/2026: [Geek Factory, módulos](https://www.geekfactory.mx/categoria-de-producto/modulos/), [productos destacados](https://www.geekfactory.mx/productos-destacados/), [sensores](https://www.geekfactory.mx/categoria-de-producto/sensores/), [Lionchip, sensores](https://www.lionchipmexico.com/sensores), [Bodega Aurrera, paquete comparable de dos ESP32-S3 CAM OV3660](https://www.bodegaaurrera.com.mx/ip/Placa-de-Desarrollo-ESP32-Modulo-ESP32-S3-CAM-N16R8-Camara-OV3660-USB-C-Dual-WiFi-y-Bluetooth-Paquete-de-2/00694134447076).

La [tabla HAL](../hardware/tabla_hal.md) contiene pines, tópicos, unidades y rangos de operación.

## 4. Marco teórico

### 4.1 Sistemas programables y HAL

Un microcontrolador ejecuta instrucciones para adquirir señales físicas y controlar salidas. La capa de abstracción de hardware (HAL) permite identificar los sensores y actuadores mediante interfaces definidas: GPIO, ADC, PWM y mensajes MQTT. En SafeDrop se documentaron los pines y la relación entre componentes y tópicos, con rutinas de lectura, filtrado y control escritas en MicroPython.

### 4.2 Sensores y actuadores

El PIR detecta variaciones de radiación infrarroja asociadas al movimiento. El LDR cambia su resistencia con la luz y se lee por ADC. El HC-SR04 calcula la distancia a partir del tiempo de vuelo de un pulso ultrasónico. La celda de carga transforma la deformación mecánica en una señal eléctrica de pequeña amplitud; el HX711 digitaliza esa señal. La tara establece el punto de referencia y el factor de calibración permite estimar gramos.

El relé conmuta la iluminación; el buzzer comunica eventos mediante patrones temporales, y el SG90 recibe pulsos PWM para accionar el seguro. El estado publicado del seguro corresponde a una orden, no a una medición de su posición.

### 4.3 Comunicación IoT

MQTT emplea un modelo publicación/suscripción. Los dispositivos publican mensajes en tópicos y Mosquitto los distribuye a los clientes suscritos. El sistema utiliza Wi-Fi local, MQTT para telemetría y órdenes, y HTTP para descargar fotografías desde la ESP32-S3. Esta separación evita transportar el BMP completo como mensaje MQTT.

### 4.4 Visión artificial e inteligencia artificial

La cámara OV3660 produce fotogramas RGB565. El firmware los convierte a BMP de 24 bits. OpenCV y pyzbar permiten preparar las imágenes y reconocer códigos QR. El reconocimiento de un QR no es por sí mismo aprendizaje automático. La parte de IA utiliza YOLO11n preentrenado, ejecutado en la computadora, para detectar la clase person y producir resultados con una puntuación de confianza. No identifica a una persona ni determina si es un repartidor autorizado.

### 4.5 Autorización y persistencia

SQLite almacena los pases QR y su vigencia de 30 minutos, con un solo uso. El servidor valida y consume el pase antes de publicar la orden de apertura. Cloud Firestore es una base documental que conserva lecturas, estados y eventos. El dashboard consulta Firestore por medio de Python y genera los pases localmente; no publica directamente comandos MQTT.

## 5. Diagrama del sistema — antecedente V3

La arquitectura vigente se describe en [resultados finales](resultados.md). El diagrama siguiente documenta el desarrollo previo.

![Arquitectura de SafeDrop](../hardware/arquitectura.svg)

**Figura 1.** Arquitectura funcional del sistema.

Consultar [diagrama eléctrico de control](../hardware/diagrama_electrico.md) y [tabla HAL](../hardware/tabla_hal.md). El [esquema vectorial de conexiones](../hardware/esquematico_control.svg) representa la baja tensión con GPIO y redes etiquetadas. El dibujo utiliza redes eléctricas etiquetadas y un divisor resistivo explícito.

```mermaid
flowchart TD
  P[PIR detecta movimiento] --> C[Captura IA independiente]
  C --> Y[YOLO11n en Python]
  Y --> D{Persona detectada}
  D -->|Sí| B[Cuatro pitidos]
  D -->|No| E[Registrar resultado]
  B --> E
  Q[Generar pase QR] --> F[Captura QR]
  F --> V{Pase válido y no usado}
  V -->|No| R[Rechazar o informar ausencia QR]
  V -->|Sí| A[Consumir pase y publicar ABRIR]
  A --> H{Referencia HX711 válida}
  H -->|No| N[No abrir]
  H -->|Sí| S[Desbloquear seguro]
  S --> W[Confirmar incremento de peso estable]
  W --> T[Pitido largo y espera de 10 s]
  T --> L[Orden de bloqueo]
  E --> DB[(Firestore)]
  R --> DB
  W --> DB
  L --> DB
  DB --> UI[Dashboard V2]
```

**Figura 2.** Flujos lógicos de IA y autorización. Los eventos de QR y entrega se almacenan por separado; no existe un identificador común que demuestre su correlación.

## 6. Roles del equipo

| Integrante | Rol principal | Aportes |
|---|---|---|
| Alan Medina Rivas | Desarrollo de software e integración IoT | Programación y ajustes del firmware de control; comunicación Wi-Fi/MQTT; procesamiento QR y YOLO11n en Python; integración de Firestore, desarrollo y corrección del Dashboard V2; arranque automático, diagnóstico de conectividad, lógica de depósito y bloqueo, pruebas integrales y organización de GitHub. |
| Víctor Hugo Ojeda Cabrera | Diseño de la propuesta, hardware e integración electrónica | Idea inicial del buzón inteligente; selección y obtención de materiales, sensores y cables; montaje y soldadura de los circuitos, incluido HX711; puesta en funcionamiento de la ESP32-S3 CAM y del sistema de iluminación; pruebas de calibración, comunicación y actuadores; apoyo en la integración y validación física. |

Ambos integrantes colaboraron en las pruebas, resolución de problemas y puesta en marcha del sistema. La división de responsabilidades es complementaria: el desarrollo de software depende del montaje electrónico funcional, y el hardware depende de la lógica de control y comunicación.

## 7. Desarrollo — etapas históricas V1–V3

### 7.1 Sprint 1 — Hardware, MQTT y HAL

Se realizaron pruebas individuales de movimiento, iluminación, distancia, peso, iluminación con relé, buzzer y servo. Posteriormente se integraron en el programa principal de la ESP32. Se configuró Mosquitto en la computadora, el puerto 1883 y la red inalámbrica local.

El firmware de control V3.6 utiliza GPIO27 para PIR, GPIO34 para LDR, GPIO18/19 para ultrasonido, GPIO26 para relé, GPIO25 para buzzer, GPIO23 para PWM de servo y GPIO32/33 para HX711. Se aplicó un divisor de tensión en ECHO con resistencias confirmadas de 2 kΩ y 3 kΩ. El orden representado corresponde al diseño nominal; no se registró una medición independiente del nodo.

El HX711 efectúa tara inicial con la plataforma vacía, toma cinco lecturas, descarta valores no válidos y obtiene la mediana de al menos tres. El factor provisional es 385.56 cuentas/g. En una prueba anterior, una masa de referencia de 597 g produjo 600.7 g; la diferencia fue 3.7 g (aproximadamente 0.62 % de esa referencia). No representa la exactitud de toda la escala.

### 7.2 Sprint 2 — Cámara, QR e IA

Se utilizó la ESP32-S3 con OV3660 y firmware MicroPython compatible con camera. La resolución pasó de 160 × 120 a 320 × 240. Se corrigió la interpretación RGB565 mediante operaciones de bits y se creó la conversión a BMP para visualizar imágenes y analizarlas en Python.

La versión V3.7 utiliza una copia del fotograma para liberar pronto el búfer de cámara y convierte la imagen en RAM antes de guardarla. El fotograma completo ocupa 230454 bytes en BMP; la vista previa de 96 × 72 ocupa 20790 bytes. Se conservan dos capturas independientes: QR e IA.

En Python, YOLO11n analiza fotografías solicitadas al detectar un nuevo flanco PIR. Se espera 3 s para la iluminación y se limita la frecuencia de solicitudes a un mínimo de 30 s. La confianza mínima provisional es 0.25. Una detección positiva produce cuatro pitidos mediante el tópico de buzzer. Este flujo no interviene en la autorización QR.

La página de cámara permite encuadrar el QR y tomar la fotografía. El puente descarga la imagen por HTTP, valida su formato, busca el código y comprueba la vigencia y consumo del pase en SQLite. Si resulta válido publica ABRIR; el firmware de control solo desbloquea si dispone de una referencia de peso reciente y estable.

### 7.3 Sprint 3 — Firestore, interfaz e integración

Se incorporó un monitor MQTT independiente que guarda las lecturas de sensores y los resultados de IA, QR y entregas. Su intervalo nominal de registro histórico es 60 s. Si una lectura supera los 30 s de vigencia puede aparecer como nula. El dashboard consulta estados cada 30 s e historial cada 120 s; estos intervalos no constituyen transmisión instantánea.

| Colección Firestore | Contenido |
|---|---|
| sensores | Historial de PIR, LDR, distancia y peso |
| estado_actual | Últimas lecturas y estados de los dispositivos |
| eventos_ia | Resultado, personas, confianza, tiempo o error |
| autorizaciones | Estado QR |
| entregas | Depósito, estimación de peso y orden de bloqueo |

El dashboard V2 incorpora tarjetas de sensores y dispositivos, gráfica histórica, entregas, detecciones IA, autorizaciones y generación de pases QR. Se ejecuta localmente en el puerto 8080. Las credenciales, pases activos, fotografías de eventos y bases locales no se incluyen en el repositorio.

### 7.4 Lógica del depósito y seguro

La versión V3.6 requiere dos mediciones recientes y estables para tomar la referencia inicial de peso. Amplió la tolerancia inferior provisional del filtro a -15 g para admitir cierta deriva de tara. La detección de depósito requiere incremento mínimo de 20 g y dos muestras estables con tolerancia de 5 g. Tras confirmar el depósito se emite un pitido largo, comienza un temporizador no bloqueante de 10 s y posteriormente se ordena bajar el seguro. Sin depósito confirmado, no se ejecuta el bloqueo automático.

Valores clave del firmware:

```python
HX711_FACTOR = 385.56
HX711_MIN_G = -15.0
PAQUETE_MIN_G = 20.0
PAQUETE_ESTABILIDAD_G = 5.0
PAQUETE_CONFIRMACIONES = 2
TIEMPO_BLOQUEO_MS = 10000
```

El servo utiliza PWM de 50 Hz con pulsos de 2200 µs para apertura y 1500 µs para cierre. El seguro es accionado por el servo, pero la puerta se mueve manualmente. El software no mide si el seguro ha encajado.

### 7.5 Problemas y soluciones

| Problema observado | Solución aplicada |
|---|---|
| Saturación y bloqueos de HX711 | Revisar conexiones, aplicar timeout, descartar lecturas inválidas y filtrar por mediana. |
| Peso negativo después de tara | Tolerancia provisional a deriva y exigencia de referencia reciente antes de abrir. |
| Comandos MQTT con saltos de línea | Normalizar los mensajes mediante strip y upper. |
| Colores incorrectos de la cámara | Interpretación de RGB565 con máscaras y conversión a BGR para BMP. |
| Transferencias HTTP lentas y fotogramas incompletos | Reducir tamaño de vista previa, liberar búfer temprano y separar capturas; persisten fallos ocasionales. |
| Seguro no descendía | Identificar ausencia de referencia inicial válida; exigirla antes de la apertura y conservar el temporizador de depósito. |

### 7.6 Sprint 4 — Documentación y ejecución

El repositorio se organizó con firmware/hal, firmware/cam, servidor/ia, interfaz, firebase, hardware, media y docs. Se conservaron puntos de entrada compatibles con el script de arranque. Las placas ejecutan sus respectivos main.py. La computadora requiere Mosquitto, Python y el entorno de dependencias; INICIAR_SAFEDROP.cmd inicia monitor, servidor y dashboard. La guía completa está en el [README](../README.md).

## 8. Resultados históricos V3

Los resultados de la versión definitiva se presentan en el resumen inicial y en [resultados finales](resultados.md).

El equipo comprobó el funcionamiento del montaje integrado, incluyendo pruebas de detección de personas reales mediante YOLO11n, y verificó las siguientes seis funciones: dashboard corregido, generación y validación QR, detección de persona, apertura del servo, detección del paquete y cierre automático del seguro.

| Prueba | Resultado documentado | Alcance |
|---|---|---|
| IA independiente | 6 de 6 aprobadas | Reporte de integración del equipo |
| Entrega con IA | 11 de 11 aprobadas | Reporte de integración del equipo |
| Bloqueo automático | 7 de 7 aprobadas | Reporte de pruebas físicas del equipo |
| Firestore V2 | 10 de 10 funciones | Reporte de integración |
| Ejemplo de entrega V3 | Base 2.6 g, total 124.7 g, paquete estimado 122.1 g | Registro de prueba; orden de bloqueo aproximadamente 11 s después |
| Foto completa | 320 × 240 BMP | Registro de captura |
| Optimización de cámara | Aproximadamente 5.1 s a 3.4–3.6 s | Conversión/guardado reportados; no tiempo total de transferencia |
| QR reutilizado | Rechazado | Prueba reportada; caducado/desconocido comprobados en pruebas unitarias |

Los grupos de pruebas se solapan y no deben sumarse como ensayos independientes. Las confianzas de YOLO son resultados de inferencia, no una medición de precisión estadística del modelo.

**Evidencias disponibles:** [galería de construcción y montaje](../media/evidencias_montaje/README.md).

La galería conserva fotografías del proceso de construcción y del montaje funcional. Las capturas de pruebas y los registros de Firestore documentan los resultados del sistema; no se publican pases QR utilizables ni credenciales.

### Limitaciones

Se observaron retrasos de red y errores de captura ocasionales, deriva de peso, ausencia de sensor de posición y dependencia de la PC y la red local. MQTT QoS 0 y la cola de eventos volátil no garantizan la conservación de todos los eventos. No hay autenticación fuerte en la LAN de pruebas. La confianza de YOLO corresponde a cada inferencia y no a una métrica global de precisión.

**Video demostrativo E8:** https://youtu.be/F2PtX9Z8NW0

**Confirmación del equipo (8 de diciembre de 2026):** la cancelación del bloqueo al retirar el paquete antes de los diez segundos funciona físicamente.

## 9. Conclusiones

### Conclusión grupal

El proyecto permitió integrar conocimientos de sistemas programables, electrónica de baja tensión, comunicación IoT, visión artificial y persistencia de datos en un sistema funcional. La integración de sensores y actuadores con MQTT mostró la importancia de definir interfaces, interpretar correctamente los valores y diseñar mecanismos de recuperación ante fallos. La separación de la IA y el QR permitió distinguir la detección de personas de la autorización de acceso. Las pruebas reportadas muestran la viabilidad del flujo de recepción y registro de paquetes, dentro del alcance del prototipo académico.

### Conclusión individual — Alan Medina Rivas

Durante el desarrollo de SafeDrop IA aprendí a integrar los conocimientos de programación con la electrónica y la comunicación entre dispositivos. Mi principal participación fue desarrollar e integrar el software del sistema: trabajé con MicroPython, MQTT, el servidor Python, la validación de códigos QR, la detección de personas mediante YOLO, Firebase y el dashboard. También realicé pruebas para que los sensores, la cámara y el seguro funcionaran en conjunto y preparé el arranque del sistema sin depender de Thonny.

Uno de los retos más importantes fue resolver los problemas de conexión Wi-Fi y los tiempos de respuesta de la cámara. También tuve dificultades con el cierre automático del seguro porque, aunque el HX711 registraba el peso del paquete, el programa no contaba con una referencia válida antes de abrir. Aprendí que no basta con que un componente funcione por separado: es necesario comprobar los estados, validar los datos, manejar errores y probar toda la secuencia real. Al corregir estos problemas comprendí mejor el funcionamiento de los sistemas IoT y la importancia de documentar las versiones que sí funcionan.

Finalmente, considero que el proyecto me permitió aplicar lo aprendido en Sistemas Programables a una necesidad real. El trabajo de mi compañero en la idea, los materiales, la soldadura y la puesta en marcha de los circuitos fue fundamental para que mi parte de programación pudiera integrarse correctamente. Me quedo con una experiencia valiosa de trabajo en equipo, resolución de problemas y desarrollo de un sistema que reúne hardware, software e inteligencia artificial.

### Conclusión individual — Víctor Hugo Ojeda Cabrera

En este proyecto participé desde la propuesta inicial de SafeDrop hasta la construcción e integración del prototipo. Me encargué principalmente de la selección de materiales, la elaboración de la carcasa, la soldadura y conexión de los componentes, así como de la integración de la cámara, la iluminación y el módulo HX711 con la celda de carga.

Uno de los mayores retos que enfrenté fue la seguridad del compartimento, especialmente el diseño y funcionamiento del mecanismo de bloqueo mediante el servomotor. Fue necesario realizar diferentes ajustes y pruebas físicas hasta conseguir que la apertura y el cierre funcionaran correctamente. Otro problema importante fueron las lecturas del HX711, ya que lograr mediciones estables y confiables requirió realizar pruebas y ajustes en la calibración. Resolver estas dificultades me permitió comprender la importancia de la integración entre los componentes físicos y la lógica de programación.

Este proyecto me permitió mejorar mis habilidades en electrónica, soldadura e integración de hardware y software, además de reconocer la importancia del trabajo en equipo y las pruebas constantes. Como mejora a futuro, propondría reforzar la seguridad del compartimento, utilizar materiales más resistentes y perfeccionar el mecanismo de bloqueo. Me resultó satisfactorio ver cómo conseguimos transformar nuestra idea inicial en un prototipo funcional que integra sensores, actuadores, inteligencia artificial y servicios en la nube para resolver una problemática cotidiana.

### Síntesis técnica final

La integración final permitió automatizar el reconocimiento QR sin captura manual, conservar evidencias de las visitas, relacionar depósitos con autorizaciones y accionar el SG90 con los pulsos calibrados para el mecanismo instalado. Se incorporaron filtros, exportación CSV, diagnóstico y arranque unificado. Las 66 pruebas automatizadas y los diez ciclos de recepción reportados respaldan el funcionamiento del prototipo académico. La colaboración entre el desarrollo de software, la electrónica y el montaje permitió completar la secuencia de recepción de paquetes.

## 10. Referencias

Referencias del proyecto:

- Equipo 09. (2026). *SafeDrop: buzón inteligente* [Repositorio de software]. GitHub. https://github.com/Medrivs/SistemasProgramables/tree/safedrop-desarrollo/semestres/ago-dic-2026/equipo-09-safedrop
- Tapia Ibarra, M. V. (2026, 20 de octubre). *Calendario de sprints: proyecto final, Sistemas Programables* [Material del curso]. Instituto Tecnológico de León.

Referencias técnicas:

- MicroPython. (s. f.). *MicroPython documentation*. https://docs.micropython.org/
- Eclipse Foundation. (s. f.). *Eclipse Mosquitto*. https://mosquitto.org/
- cnadler86. (s. f.). *micropython-camera-API* [Repositorio de software]. https://github.com/cnadler86/micropython-camera-API
- OpenCV. (s. f.). *OpenCV documentation*. https://docs.opencv.org/
- Ultralytics. (s. f.). *Ultralytics YOLO documentation*. https://docs.ultralytics.com/
- Google. (s. f.). *Cloud Firestore*. https://firebase.google.com/docs/firestore
- SQLite. (s. f.). *SQLite documentation*. https://sqlite.org/docs.html
