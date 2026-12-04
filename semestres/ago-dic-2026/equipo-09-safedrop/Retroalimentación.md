Hola equipo SafeDrop:

Hice la revisión física del prototipo. Estas son mis observaciones para que las corrijan antes del **3 de diciembre**:

### Observaciones del prototipo

1. **No es "safe".** Por los materiales (cartón) parece una maqueta. Necesitan una estructura rígida (MDF, acrílico o lámina) que realmente proteja lo que se entrega.
2. **El repartidor puede meter la mano y sacar las cosas.** La caja debe quedar cerrada. Una opción es hacer una ranura tipo buzón, estrecha, con tapa abatible hacia adentro y una rampa interior para que una mano no alcance el fondo. La puerta del dueño debe permanecer cerrada.
3. **Mecanismo de cierre.** Para accionar el pestillo rápido y sin forzar el motor, propongo este diseño por gravedad:
   * **Pestillo por gravedad:** Una varilla o tornillo ligero se desliza en vertical por dos guías y cae por su propio peso en la ranura de la puerta.
   * **Tiro y suelta con nailon:** El hilo ata el pestillo al brazo (corneta) del servo SG90. Al girar hasta ~180°, el brazo sube y jala el hilo para abrir; al volver a 0°, destensa el hilo y el pestillo cae solo para cerrar.
   * **Sin fuerza en el servo:** Cerrado, el hilo queda ligeramente flojo. Si jalan la puerta, la fuerza la aguantan el pestillo y las guías, no los engranajes del SG90. Si se va la luz, queda cerrado.
   * **Recorrido exacto:** El SG90 no da vueltas completas, solo barre 180° (unos 2–3 cm de tiro según el largo del brazo). Ajusten la medida del hilo en posición de reposo.
   * **Antipalanqueo:** Usen guías ajustadas al grosor del pestillo y pongan la lámina cubriendo la rendija de la puerta.
   * **Prueba antes de entregar:** Con el sistema apagado, jalen la puerta con fuerza y verifiquen que no abra ni tense el hilo; desde el dashboard, confirmen que el servo levante bien el pestillo y que al soltar caiga solo sin atorarse.
4. **No toma varias fotos ni video.** Al detectar presencia, el sistema debe tomar una ráfaga de fotos (3 a 5, con 1 o 2 segundos de separación) o un clip corto, y guardarlas en Firebase o mandarlas por Telegram.
5. **No es automático.** Hoy requiere intervención manual. El flujo debe ser completamente automático: presencia -> ráfaga de fotos -> IA -> decisión -> actuador, sin que nadie toque el sistema. Los botones del dashboard pueden quedar solo como control adicional del dueño.

**Priorización por el poco tiempo:**
1. Automatización y ráfaga de fotos (puro software).
2. Ranura tipo buzón y lámina antipalanqueo.
3. Pasador con el servo.

Además verifiquen: encabezado en todos los archivos de código, `README.md` con la plantilla y tabla HAL, `requirements.txt`, reglas de Firebase cerradas, reporte PDF con rol y conclusión individual de cada integrante, y video de máximo 6 minutos, en horizontal, mostrando el flujo automático funcionando.

Cuando lo corrijan, lo vuelvo a revisar para aprobarlo.



### Cómo hacer su Pull Request (Windows, CMD)

Un Pull Request (PR) es la forma de entregar su proyecto: copian su trabajo al repositorio de la materia. Si solo suben su código a un repo aparte, **no cuenta como entrega**. 

**Fecha límite:** 3 de diciembre.

1. **Fork.** Entren a https://github.com/vetapia/SistemasProgramables y pulsen **Fork** (arriba a la derecha) y luego **Create fork**. Esto crea una copia en su cuenta.
2. **Clonar su fork.** Abran CMD y ejecuten:
   ```cmd
   git clone [https://github.com/SU_USUARIO/SistemasProgramables.git](https://github.com/SU_USUARIO/SistemasProgramables.git)
   cd SistemasProgramables
