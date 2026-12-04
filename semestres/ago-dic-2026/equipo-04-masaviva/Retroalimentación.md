Hola equipo MasaViva (@usuario1 @usuario2):

Hice la revisión física de su prototipo y todavía no veo su Pull Request en el repositorio. Tienen hasta el 3 de diciembre para corregir y entregar.

*RETROALIMENTACIÓN DEL PROTOTIPO*

1. Pruebas del sistema. No han probado el sistema completo. Deben probar el flujo de punta a punta (sensor, MQTT, IA, actuador, Firebase) y dejar evidencia con fotos y video.

2. Proceso de fermentación. No han probado el proceso de fermentación real. Hagan una prueba completa con masa madre real y registren: temperatura y humedad inicial y final, tiempo de fermentación, cuándo actúa el sistema y qué decide la IA. Esa evidencia va en el reporte y en el video.

3. Código de la IA. Revisen la codificación de la IA. Expliquen en el README qué detecta, con qué modelo y umbral, y qué decisión toma el sistema. Cada integrante debe poder explicar el código.

4. Video. Debe mostrar el sistema funcionando con masa madre real. Máximo 6 minutos, horizontal, buena luz y audio claro.

5. Actuador faltante. El LDR indica si la puerta está abierta (cuando no hay luz). Implementen un control para encender una luz (LED o relé) dentro de la incubadora. Esa luz puede ser el actuador que falta. Documenten el cambio en la tabla HAL.

* CÓMO HACER SU PULL REQUEST (Windows, CMD) *

Un Pull Request (PR) es la forma de entregar su proyecto: copian su trabajo al repositorio de la maestra. Si solo suben su código a un repo aparte, no cuenta como entrega.

Paso 1. Fork. Entren a https://github.com/vetapia/SistemasProgramables y pulsen "Fork" (arriba a la derecha) y "Create fork". Esto crea su copia en su cuenta.

Paso 2. Clonar su fork. En CMD:
   git clone https://github.com/SU_USUARIO/SistemasProgramables.git
   cd SistemasProgramables

Paso 3. Crear su rama:
   git checkout -b ago-dic-2026/equipo-04

Paso 4. Copiar su proyecto a su carpeta (ya existe una carpeta del equipo en el repo):
   semestres\ago-dic-2026\equipo-04-masaviva
Dentro respeten la estructura: firmware\ (con hal\), servidor\ (con ia\), interfaz\, docs\ y media\, más README.md y requirements.txt. Pueden copiar con el Explorador de archivos o con xcopy.

Paso 5. Quitar secretos. NO suban contraseñas de WiFi, llaves de Firebase ni .env. Usen un config_ejemplo.py y pongan los archivos con secretos en .gitignore.

Paso 6. Subir los cambios:
   git add .
   git commit -m "Entrega equipo 04 MasaViva"
   git push -u origin ago-dic-2026/equipo-04
Si Git pide usuario y contraseña, la contraseña es un Personal Access Token (GitHub > Settings > Developer settings > Personal access tokens).

Paso 7. Abrir el Pull Request. Entren a su fork en GitHub y pulsen "Compare & pull request". Verifiquen que diga base repository: vetapia/SistemasProgramables, base: main. Título: "Entrega equipo 04 - MasaViva". Pulsen "Create pull request" (NO como borrador / Draft, porque no me llega aviso).

Si no pueden usar Git, pueden subir los archivos desde la página de GitHub con "Add file > Upload files" en su fork y abrir el PR
