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
# Archivo: firmware/core/mqtt/telemetry_publisher.py

"""Frecuencia de publicación independiente del round-robin de adquisición."""
from core.mqtt.serializer import telemetry


class TelemetryPublisher:
    def __init__(self, publish, sources, clock):
        self.publish = publish
        self.sources = sources  # {recurso: (HAL, intervalo_ms)}
        self.clock = clock
        self.consumed = {}
        self.last_sent = {}
        self.seq = {}

    def update(self):
        now = self.clock.ticks_ms()
        for source, (sensor, interval) in self.sources.items():
            if sensor is None or not sensor.is_initialized or not sensor.measurement_count:
                continue
            count = sensor.measurement_count
            if count == self.consumed.get(source):
                continue
            last = self.last_sent.get(source)
            if last is not None and 0 <= self.clock.ticks_diff(now, last) < interval:
                continue
            seq = self.seq.get(source, 0)
            payload = telemetry(sensor, source, seq)
            self.publish("telemetry/" + source, payload, qos=0, retain=False)
            self.consumed[source] = count
            self.last_sent[source] = now
            self.seq[source] = seq + 1
