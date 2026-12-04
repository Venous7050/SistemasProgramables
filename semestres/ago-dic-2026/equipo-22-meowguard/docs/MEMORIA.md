# Corregir MemoryError al cargar MEOWGUARD

El mensaje `MemoryError: memory allocation failed` indica que una reserva de RAM falló. El tamaño solicitado, por ejemplo750bytes, no representa la memoria total necesaria. Sin una traza con línea de ejecución no se puede afirmar si falló la compilación, una importación o el inicio de TLS. El antiguo firmware unificado supera los59000bytes y MicroPython necesita RAM temporal para compilarlo.

## Versión recomendada

Extraer **MEOWGUARD_firmware_ligero.zip**. Editar **WIFI_SSID** y **WIFI_PASSWORD** al principio de su main.py. Copiar todos los .py e index.html a la raíz del ESP32, reemplazando los archivos del mismo nombre. Mantener los valores de WiFi que ya se hubieran configurado en la placa; las copias generadas del PC incluyen marcadores de ejemplo.

El main.py del paquete es un cargador pequeño y necesita el resto de los archivos. No copiar solo ese archivo, ni ejecutar el antiguo main.py unificado desde el editor. Guardar el paquete en la placa y reiniciar con Ctrl+D. Después de actualizar desde la versión que produjo errores WiFi, apagar y encender completamente la placa para limpiar el estado previo del controlador. El ZIP no es firmware binario: se extrae y se suben sus archivos; no se flashea directamente.

Se conservan el automático a20cm, la recuperación por giros, manual sin bloqueo por obstáculos, batería, MQTT local, página web y Firebase. Los GPIO siguen en13/33/27/32 para el puente, TRIG25/ECHO26 y batería34 con divisor100kΩ/22kΩ.

## Cambios de memoria

- El cargador tiene aproximadamente1.1KB, inicializa el WiFi antes de cargar la aplicación e importa app.py desde flash; no compila todo el firmware en una única unidad grande.
- app.py conserva los bucles de control pero no contiene la cadena HTML.
- index.html se lee y transmite en bloques de512bytes, evitando mantener la página completa y su copia codificada en RAM.
- Se ejecuta gc.collect entre importaciones y antes de iniciar la aplicación, y alrededor de las operaciones de red.
- TLS, binascii y la CA de Firebase se cargan cuando se construye el cliente HTTPS, no al importar el puente de Firebase. La verificación de certificado permanece activada.
- La conexión STA se reutiliza entre el cargador y la aplicación. Una llamada a connect que falle registra igualmente el intento; se esperan15s antes de volver a intentarlo. No se reinicia una conexión todavía en curso. Después de un fallo se restablece únicamente STA y se conserva el AP local. El hilo de Firebase no se inicia hasta tener IP en la red externa.
- Se eliminan docstrings y comentarios de los módulos distribuidos. Las fuentes editables siguen en la raíz del proyecto.

Esto reduce la presión de memoria, pero no demuestra que un ESP32 concreto tenga RAM suficiente durante el handshakeTLS. WiFi, TLS y el hilo de red aún requieren memoria. La placa y la versión de MicroPython deben comprobarse físicamente; no se ha reducido la pila del hilo a ciegas ni se ha desactivado la verificaciónTLS.

## Si el error continúa

Detener el programa con Ctrl+C y ejecutar **diagnostico_memoria.py** desde Thonny. Compartir la salida de MicroPython, modelo/placa, RAM libre/usada, heap nativoWiFi si está disponible y formatoMPY, junto con el mensaje completo y la última línea de arranque que apareció. La prueba no imprime contraseñas ni tokens. Los mensajes «Preparando WiFi», «Cargando modulos» e «Iniciando MEOWGUARD» permiten distinguir reserva de red, carga e inicio de la aplicación.

`OSError: WiFi Out of Memory` proviene de la reserva del controlador WiFi, que comparte memoria con la aplicación; no equivale a un fallo de permisos de Firebase. `Wifi Internal State Error` también aparece antes de la peticiónREST. La actualización corrige reintentos demasiado frecuentes y cambia el orden de carga, pero no confirma memoria o credenciales suficientes en una placa concreta. Si la red está ausente o la contraseña es incorrecta, ahora se informa ese estado cuando el firmware lo expone y se respeta la espera de15s.

Con esa versión y formatoMPY se puede preparar bytecode .mpy compatible para reducir todavía más la memoria de compilación. No se entrega bytecode de una versión adivinada, porque los formatos pueden ser incompatibles. Si el arranque funciona y solo Firebase muestra MemoryError, desactivar temporalmente FIREBASE_ENABLED en firebase_config.py permite aislar el consumo deTLS sin cambiar motores ni navegación; el resto del control queda disponible.

## Generación en PC

Ejecutar `python build_light_firmware.py` para regenerar carpeta y ZIP, `python build_firmware.py` para regenerar también el formato unificado de compatibilidad y después `python -m unittest -v`. Los tests incluyen el control del main modular, el unificado y app.py ligero, el cargador y la transmisión parcial del HTML. Las pruebas de memoria libre en el cargador son simuladas en PC, no mediciones de la placa.

Referencia: [MicroPython en dispositivos con memoria limitada](https://docs.micropython.org/en/latest/reference/constrained.html).
