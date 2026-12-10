# Servidor Python — Cuchara estabilizadora

Proyecto del Equipo 26: Jorge Juan Antonio Flores Rodríguez (23241113) y Brandon Imanol Ramírez López (23241111). Objetivo: servir el tablero, comunicar la ESP32 por USB serial, identificar rostros y persistir telemetría con consentimiento.

## Instalación

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe configurar_modelos.py
Copy-Item config.example.json config.json
```

Editar únicamente `config.json` local: puerto de la ESP32 normal, URL y token de ESP32-CAM, URL Firebase, contraseña administrativa. Configurar la ruta local de la cuenta de servicio por `GOOGLE_APPLICATION_CREDENTIALS`. No subir claves, config.json, modelos ni datos privados. El servidor se inicia con `.\.venv\Scripts\python.exe -u main.py` y se abre `http://127.0.0.1:8000`.

`main.py` recibe `TC_DATA,{JSON}` y envía `TC,ARM` y `TC,END` por pyserial. `rostros.py` utiliza YuNet y SFace, `historial.py` registra muestras asociadas al usuario con consentimiento, y `configurar_modelos.py` descarga los modelos. `database.rules.json` contiene reglas restrictivas para clientes directos. El equipo confirma que las reglas de seguridad se encuentran activas en su base de datos. El servidor usa el SDK Admin y protege el tablero con autorización de administrador; no se afirma una política Firebase por usuario individual que no conste en el código.

**Estado de la copia:** corresponde a los cuatro archivos fuente del ZIP del Sprint 3 proporcionado por el equipo, con encabezados y nombre actualizado. Se comprobó la sintaxis y el HTTP local sin placas conectadas (401 sin autorización, 200 para interfaz y `/api/estado` con autorización). No se publicó `config.json`, ni entorno virtual, modelos descargados, respaldos ni datos biométricos. El archivo de ejemplo conserva los campos requeridos por el servidor; se mantienen las reglas restrictivas y las dependencias de ejecución, sin MQTT ni mpremote. La comunicación serial, cámara y Firebase deben comprobarse en el equipo real.
