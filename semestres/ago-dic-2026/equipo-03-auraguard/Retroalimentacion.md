Equipo AuraGuard:

Revisé su prototipo en físico y, en su estado actual, cae en la categoría de maqueta: un trozo de tela movido por un servo que gira un poco para tapar o dejar pasar la luz, y solo 2 actuadores. Con esto no cumplen el nivel de producto funcional que pide el proyecto (mínimo 3 sensores, 3 actuadores, cámara, MQTT, Firebase e IA) y su proyecto no aprobaría. Pero todavía están a tiempo de corregirlo, igual que hizo el equipo BikeSafe. La caja de madera es un buen primer paso.

*Qué deben cambiar:*
1. Mecanismo real: reemplacen la tela por una cortina o persiana funcional que suba y baje o abra y cierre de verdad (servo de mayor torque, motor con engranes o motor a pasos, con riel o cuerda), sin que alguien la ayude con la mano.
2. Tercer actuador (como mínimo): por ejemplo, una lámpara o tira LED con relé o PWM que complemente la luz cuando la cortina cierra, un buzzer o aviso sonoro, o un ventilador. Si añaden más, mejor.
3. Sistema menos básico:
   - Control proporcional con el sensor de luz (que la cortina se abra el porcentaje necesario, no solo todo o nada) y con histéresis para que no oscile.
   - Modo manual y automático, con control desde Telegram o la página web y un horario (hora local por internet).
   - Registro de luz y estado en Firebase, con una gráfica en la interfaz.
4. IA funcionando en vivo: muestren con la cámara un caso real (por ejemplo, detectar presencia de personas, o estimar la luminosidad de la escena) y documenten su precisión.
5. Repositorio y requisitos: README con la plantilla completa (tabla HAL, costos, arquitectura), código con encabezados, requirements.txt, enlace al video (máx. 6 min, horizontal) y PDF del reporte con conclusiones individuales.



*Cómo entregar:* aún no han hecho Pull Request. Sigan los pasos del manual (fork, rama ago-dic-2026/equipo-03, subir todo a su carpeta oficial semestres/ago-dic-2026/equipo-03-*/ y abrir el PR a vetapia/SistemasProgramables).

