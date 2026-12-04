Equipo CineSphere4D (equipo 01):

¡Felicidades! Revisé su proyecto en físico y su trabajo merece muy buena calificación

Importante: esta calificación queda sujeta a que suban su proyecto al repositorio de GitHub antes del 3 de diciembre. Sin el enlace y los archivos en el repositorio, el proyecto se considera no entregado y la calificación no se puede registrar. Es lo único que les falta y toma unos minutos.

Pasos (Windows, CMD o Git Bash):

1. Entren a su cuenta de GitHub (si no tienen, créenla en github.com y avísenme su usuario).
2. Abran https://github.com/vetapia/SistemasProgramables y pulsen "Fork" (arriba a la derecha). Si ya lo hicieron, pulsen "Sync fork" > "Update branch".
3. En su fork pulsen el botón verde "Code", copien la dirección HTTPS y en CMD ejecuten:
   git clone https://github.com/SU-USUARIO/SistemasProgramables.git
   cd SistemasProgramables
4. Creen su rama:
   git checkout -b ago-dic-2026/equipo-01
5. Copien sus archivos dentro de su carpeta de equipo, que ya existe:
   semestres/ago-dic-2026/equipo-01-<nombre-del-proyecto>/
   (si no la encuentran, revisen la carpeta con "equipo-01" en el nombre; no creen otra)
   Deben incluir:
   - README.md completo con la plantilla (descripción, arquitectura, tabla de componentes con costos y tabla HAL con pines, tópicos MQTT, unidades y rangos)
   - Código con encabezados (proyecto, materia, integrantes, objetivo)
   - requirements.txt
   - Fotos del prototipo final y diagrama de conexiones
   - Enlace al video en YouTube en el README (máx. 6 min, horizontal)
   - PDF del reporte con las conclusiones individuales de cada integrante
6. Suban los cambios:
   git add .
   git commit -m "Entrega final equipo 01 CineSphere4D"
   git push origin ago-dic-2026/equipo-01
7. En GitHub pulsen "Compare & pull request" hacia vetapia/SistemasProgramables (rama main). Título: Equipo 01 – CineSphere4D – Entrega final.
8. Muy importante: no suban contraseñas de WiFi, llaves de Firebase, tokens ni fotos de personas. Usen un archivo config_ejemplo.py con marcadores y agreguen el archivo real al .gitignore.

Cuando abran el PR, escríbanme un comentario para confirmarlo. 
