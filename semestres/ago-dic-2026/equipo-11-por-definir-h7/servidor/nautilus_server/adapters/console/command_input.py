# NAUTILUS-V6 | ENCABEZADO ACADEMICO
# Institucion: Tecnologico Nacional de Mexico, Campus Leon
# Materia: Sistemas Programables
# Periodo: Agosto - Diciembre 2026
# Proyecto: NAUTILUS-V6
# Equipo: 11
# Integrantes:
#   Gonzalez Valderrama Carla Navil
#   Torres Juarez Fabian
#   Campos Govea Johan Yohed
# Archivo: servidor/nautilus_server/adapters/console/command_input.py

"""Comandos manuales; sin instrucciones automáticas de movimiento."""
import shlex

HELP = """Comandos (dispositivo configurado por MQTT_DEVICE_ID):
  propulsion LEFT RIGHT MS   (0..100 %, 100..1000 ms)
  stop                       (parar propulsión)
  pump on MS                 (100..5000 ms)
  pump off
  servo ANGLE                (0..180 nominales; requiere bypass en firmware)
  servo off                  (quitar pulsos PWM)
  servo open|closed          (rechazo: posiciones aún sin calibrar)
  help | quit
"""


class CommandInput:
    def __init__(self, service, device_id, output):
        self.service, self.device_id, self.output = service, device_id, output

    def execute(self, line):
        args = shlex.split(line)
        if not args:
            return True
        if args == ["quit"]:
            return False
        if args == ["help"]:
            print(HELP)
            return True
        if args[0] == "propulsion" and len(args) == 4:
            actuator = "propulsion"
            fields = dict(left_pct=float(args[1]), right_pct=float(args[2]), duration_ms=int(args[3]))
        elif args == ["stop"]:
            actuator, fields = "propulsion", dict(left_pct=0, right_pct=0)
        elif args[:2] == ["pump", "on"] and len(args) == 3:
            actuator, fields = "pump", dict(enabled=True, duration_ms=int(args[2]))
        elif args == ["pump", "off"]:
            actuator, fields = "pump", dict(enabled=False)
        elif len(args) == 2 and args[0] == "servo":
            actuator = "servo"
            if args[1] == "off":
                fields = dict(enabled=False)
            elif args[1] in ("open", "closed"):
                fields = dict(position=args[1])
            else:
                fields = dict(angle_deg=float(args[1]))
        else:
            raise ValueError("Comando desconocido; escribe help")
        identifier = self.service.send(self.device_id, actuator, **fields)
        print("Enviado " + identifier, flush=True)
        return True

    def run(self):
        print(HELP)
        while True:
            try:
                if not self.execute(input("nautilus> ")):
                    break
            except (EOFError, KeyboardInterrupt):
                break
            except (ValueError, ConnectionError) as error:
                self.output.error("console", str(error))
