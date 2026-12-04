# Visión de MEOWGUARD

YOLO11n localiza ratas, cucarachas, estanterías y humanos con cajas y niveles de confianza. El módulo AI-Thinker ESP32-CAM captura JPEG por Wi-Fi. La computadora consulta `/capture`, ejecuta YOLO y entrega las detecciones como JSON por la salida estándar. Se puede abrir una vista previa con las cajas dibujadas.

## Entrenamiento en Windows

Desde la carpeta `servidor/`, con Python 3.13 y PowerShell 7:

```powershell
python -m venv vision/.venv
vision/.venv/Scripts/python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
vision/.venv/Scripts/python.exe -m pip install -r requirements.txt
pwsh -NoProfile -File vision/ejecutar.ps1
```

El script prepara al menos 3,000 imágenes distintas por clase en entrenamiento y reserva conjuntos de validación y prueba. Cada imagen puede aportar a varias clases. Las imágenes y anotaciones procesadas se guardan en `vision/data/meowguard`. El manifiesto registra la fuente, URL, grupo, clases y SHA-256 por imagen. Las descargas válidas se reutilizan al repetir la preparación. Si se agotan los candidatos antes de cumplir una cuota, el proceso termina con error. La carpeta final y su `dataset.yaml` aparecen al completar las tres particiones.

`ejecutar.ps1` ejecuta 12 épocas en CPU por defecto. En un equipo con PyTorch para CUDA se puede usar `-Device 0`. El tamaño de entrada predeterminado del modelo completo es 416 px. El mejor checkpoint se guarda en `vision/runs/meowguard/weights/best.pt` y se exporta a `best.onnx` junto a él. El entrenamiento evalúa el mejor checkpoint sobre `test` y escribe `metricas_test.json` en la carpeta de la corrida. Si se interrumpe durante una época, se puede recuperar el checkpoint de la última época guardada:

```powershell
vision/.venv/Scripts/python.exe vision/entrenar.py --resume vision/runs/meowguard/weights/last.pt
```

### Origen de las imágenes

- **Estantería y humano.** Se usan las cajas `Shelf`, `Bookcase` y `Person` de Open Images. La clase estantería incluye repisas y libreros. Para entrenamiento se consultan el índice por clase y rangos del índice oficial. Validación y prueba usan las particiones oficiales de Open Images. Las imágenes tienen sus propias atribuciones. [Open Images](https://storage.googleapis.com/openimages/web/download_v7.html)
- **Rata y cucaracha.** Se descargan fotogramas sintéticos con cajas del dataset de adR6x. Se muestrean primero secuencias distintas y se asignan fondos de cocina completos a una sola partición. El conjunto incluye también imágenes de fondo y ratones como negativos de la clase rata. El rendimiento de prueba para ambas plagas corresponde a datos sintéticos. [Pest Detection Dataset](https://huggingface.co/datasets/adR6x/pest_detection_dataset)
- **Modelo inicial.** YOLO11n preentrenado por Ultralytics. [YOLO11](https://docs.ultralytics.com/models/yolo11/)

## ESP32-CAM

1. Copia `firmware/esp32_cam/wifi.example.h` a `firmware/esp32_cam/wifi.local.h` y escribe las credenciales de la misma red Wi-Fi que usa la computadora.
2. Abre `firmware/esp32_cam/esp32_cam.ino` en Arduino IDE, elige **AI Thinker ESP32-CAM** y carga el programa.
3. Abre el monitor serie a 115200 baudios. Usa la URL `/capture` que imprima la placa. [Controlador de cámara de Espressif](https://github.com/espressif/esp32-camera)

```powershell
vision/.venv/Scripts/python.exe vision/detectar.py --camera http://192.168.1.50/capture --preview
vision/.venv/Scripts/python.exe vision/detectar.py --image C:/ruta/foto.jpg
```

Sustituye la dirección del ejemplo por la de la placa. Pulsa `q` o Escape en la vista previa para salir. `--once` toma una captura y termina. `--model` permite seleccionar un archivo `.pt` u `.onnx`. El modelo de visión emite detecciones informativas en píxeles de la imagen original. El ESP32 de navegación sigue ejecutando su propio firmware.

## Piloto entrenado en este equipo

La corrida piloto usó 231 imágenes de entrenamiento, 60 de validación y 64 de prueba. El entrenamiento duró ocho épocas a 320 px. Su mAP50 de prueba fue 24.1% y su mAP50–95 fue 10.7%. Se verificó la inferencia con una foto y con un servidor JPEG local que reproduce el endpoint de la cámara. La prueba con la ESP32-CAM física sigue pendiente. Las ratas y cucarachas del piloto proceden del dataset sintético y el resultado mide el rendimiento en ese conjunto reducido.

Para probar en vivo con la webcam de la laptop, ejecuta desde la carpeta `servidor/`:

```powershell
vision/.venv/Scripts/python.exe vision/detectar.py --webcam 0 --model vision/runs/piloto/weights/best.pt --confidence 0.15 --interval 0 --preview
```

Pulsa `q` o Escape con la ventana de video activa para salir. Si tienes varias cámaras, prueba `--webcam 1`. Para probar con una foto:

```powershell
$foto = (Get-ChildItem vision/data/piloto64/images/test -Filter '*.jpg' | Select-Object -First 1).FullName
vision/.venv/Scripts/python.exe vision/detectar.py --image $foto --model vision/runs/piloto/weights/best.onnx --preview
```

### Refuerzo para cucarachas

Agrega `--refuerzo-cucarachas` para usar el YOLO26n de Roach Blocker con la webcam, una foto o la ESP32-CAM. El archivo local es `vision/runs/cucarachas/roachblocker.onnx`. El modelo especializado aporta las cajas de cucaracha a partir de 0.30 de confianza. El modelo indicado en `--model` aporta las otras tres clases. [Entrenamiento de Roach Blocker](https://github.com/tsaiwilly/roachblocker-training) · [Publicación de la extensión](https://chromewebstore.google.com/detail/eolckcifdebfcnhneocjnbkfolhcclmp)

Si la preparación completa está ejecutándose en segundo plano, su avance se escribe en `vision/cache/completo.out.log`. Los errores del proceso se escriben en `vision/cache/completo.err.log`.
