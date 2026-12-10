# Servidor SafeDrop IA

## Inicio
Desde esta carpeta abrir **INICIAR_SAFEDROP.cmd**. Opción 1 para recepción automática supervisada; 2 para pruebas automatizadas; 3 para consultar respaldo QR. Ver [manual de instalación](../docs/manual_instalacion.md).

## Dependencias en Windows
Usar Python compatible con las dependencias (el equipo utilizó Python 3.12 y 3.14 según la PC). Mantener el entorno existente si ya funciona. Crear el entorno solo para una instalación nueva:

```powershell
py -3.12 -m venv .venv_ia
.\.venv_ia\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.\.venv_ia\Scripts\python.exe -m pip install -r requirements.txt
.\.venv_ia\Scripts\python.exe -c "from ultralytics import YOLO; YOLO('yolo11n.pt')"
```

Instalar Mosquitto y disponer de sus permisos locales. Guardar firebase_key.json en %USERPROFILE%\SafeDrop_privado; no publicarlo. Generar la clave del servo una sola vez con preparar_clave.py y configurar las placas conforme al manual. No reemplazar claves existentes ni borrar las bases locales.

## Broker MQTT de laboratorio (Windows)

La configuración de referencia [mosquitto.conf](mosquitto.conf) reproduce el modo de conexión del prototipo: TCP 1883 en la PC, clientes ESP32 por Wi-Fi y procesos Python por 127.0.0.1, sin usuario ni contraseña MQTT. No es una copia verificada del archivo local original. Las plantillas de ambas placas declaran MQTT_USER = None y MQTT_PASS = None; el firmware de cámara utiliza ambas variables, mientras que el de control y los clientes Python actuales no envían credenciales MQTT.

Usar únicamente una red privada y aislada del prototipo, con dispositivos autorizados. Antes de iniciar, limitar el firewall de Windows para TCP 1883 a las direcciones de las dos ESP32 (perfil privado); conservar el acceso local de la PC. No crear reglas abiertas a cualquier origen, no usar la red compartida del campus, no reenviar el puerto en el router ni exponerlo a Internet. El listener escucha en interfaces IPv4; allow_anonymous true no autentica a los clientes. MQTT y HTTP no están cifrados y HMAC protege solamente las órdenes y respuestas del seguro, no todo el tráfico. Esta configuración es para demostraciones supervisadas, no producción.

Desde la carpeta servidor/, si no hay otro broker activo:

```powershell
mosquitto -c ".\mosquitto.conf" -v
```

Si Mosquitto no está en PATH, utilizar su ejecutable instalado. Si se usa el servicio de Windows, verificar su archivo de configuración efectivo y no iniciar una segunda instancia. El lanzador comprueba el puerto e intenta iniciar el servicio; no sustituye automáticamente su configuración.

Comprobar el listener con `netstat -ano | findstr :1883`. Configurar BROKER_IP en cada config.py privado con la IPv4 de la PC en la red aislada. Comprobar la conectividad con el servo desalimentado y observar la telemetría real. No publicar mensajes de prueba en tópicos de actuadores del prototipo.

Una futura instalación con autenticación MQTT o TLS requiere configurar coherentemente todos los clientes, incluido el servidor Python; no basta cambiar los valores de la cámara ni la política del broker. Referencias: [Mosquitto: configuración](https://mosquitto.org/man/mosquitto-conf-5.html) y [migración a 2.0](https://mosquitto.org/documentation/migrating-to-2-0/).

## Módulos
- iniciar_safedrop.ps1: coordinación de los cuatro procesos.
- mqtt_bridge.py y ia/captura_visitas.py: MQTT, capturas, YOLO y autorización QR.
- monitor_firebase.py: telemetría, estados y entregas.
- evidencias_firebase.py: sincronización de visitas y fotografías.
- control_servo.py, autorizacion_qr.py, qr_validacion.py, qr_ensayo.py y qr_autorizacion_http.py: autorización, seguridad y persistencia compatible.
- historial.py, vista_qr.py, rendimiento.py y actividad.py: módulos auxiliares de historial, encuadre, rendimiento y panel.
- [pruebas/](pruebas/README.md): pruebas automatizadas por funcionalidad (66 de la batería principal y tres adicionales de la base QR).

No iniciar procesos por separado además del lanzador. Los módulos tienen nombres definitivos; los identificadores técnicos del protocolo y las rutas de datos privados se conservan para no romper la integración. Los programas experimentales anteriores quedan en el historial de Git.

## Validación técnica sin apertura
Con el servo desalimentado y consentimiento de captura, desde servidor/ ejecutar `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\iniciar_safedrop.ps1` (opcionalmente `-Rapido`). No ejecutar junto con el modo integrado. Las bases de ensayo permanecen independientes.
