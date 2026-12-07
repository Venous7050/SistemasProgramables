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
# Archivo: firmware/core/mqtt/runtime.py

"""Componente de App: supervisor prioritario, adquisición aislada y red acotada."""
import config
from core.log import log
from core.command_supervisor import CommandSupervisor
from core.command_service import CommandService
from core.mqtt.command_subscriber import CommandSubscriber
from core.mqtt.telemetry_publisher import TelemetryPublisher


class OptionalComponent:
    """Fallo local degrada disponibilidad; no termina las demás fuentes."""
    def __init__(self, component):
        self.component = component
        self.ready = False

    def setup(self):
        try:
            self.component.setup()
            self.ready = True
        except Exception as error:
            log("ERROR", "Componente no disponible: {}".format(error))
            self.shutdown()

    def update(self):
        if self.ready:
            try:
                self.component.update()
            except Exception as error:
                log("ERROR", "Componente falló: {}".format(error))
                self.shutdown()

    def shutdown(self):
        self.ready = False
        try:
            self.component.shutdown()
        except Exception as error:
            log("ERROR", "Cierre de componente falló: {}".format(error))
            raise  # App/runtime aún debe intentar los otros cortes.


class DegradedUltrasonics:
    """Conservar la alternancia HAL sólo entre sensores inicializados."""
    def __init__(self, coordinator):
        self.original = coordinator
        self.front_sensor = coordinator.front_sensor
        self.tank_sensor = coordinator.tank_sensor
        self.coordinator = None

    def setup(self):
        from hal.ultrasonic import UltrasonicCoordinator
        live = []
        for sensor in (self.front_sensor, self.tank_sensor):
            if sensor is not None:
                try:
                    sensor.setup()
                except Exception as error:
                    log("ERROR", "Ultrasónico no disponible: {}".format(error))
                    sensor.shutdown()
                    sensor = None
            live.append(sensor)
        # Transferir la coordinación una sola vez, sin cambiar su frecuencia.
        for sensor in live:
            if sensor is not None:
                sensor._coordinator = None
        self.coordinator = UltrasonicCoordinator(
            live[0], live[1], self.original._gap, self.original._clock,
            self.original._empty_distance, self.original._full_distance)
        self.coordinator.setup()

    def update(self):
        self.coordinator.update()

    def shutdown(self):
        if self.coordinator is not None:
            self.coordinator.shutdown()
        else:
            error = None
            for sensor in (self.front_sensor, self.tank_sensor):
                if sensor is not None:
                    try:
                        sensor.shutdown()
                    except Exception as caught:
                        error = error or caught
            if error is not None:
                raise error


class MQTTRuntime:
    def __init__(self, motors=None, pump=None, ultrasonics=None, imu=None,
                 client=None, wifi=None, clock=None, pump_safe=None, servo=None, gps=None, optical_level=None):
        if clock is None:
            import time
            clock = time
        self.clock = clock
        self.client, self.wifi = client, wifi
        self.motors, self.pump = motors, pump
        self.servo = servo
        self.ultrasonics = DegradedUltrasonics(ultrasonics) if ultrasonics is not None else None
        self.imu = imu
        self.gps = gps
        self.optical_level = optical_level
        self.parts = [OptionalComponent(part) for part in (motors, pump, servo, self.ultrasonics, imu, gps, optical_level)
                      if part is not None]
        self.supervisor = CommandSupervisor(motors, pump, clock, servo=servo)
        self.service = CommandService(
            self.supervisor, self.available,
            config.MOTOR_INDEPENDENT_PWM_VERIFIED,
            pump_safe or (lambda: config.PUMP_REMOTE_AUTHORIZED),
            config.MOTOR_MAX_SPEED, emit=self.ack,
            servo_bypass=config.SERVO_CALIBRATION_BYPASS,
            servo_min_angle=config.SERVO_MIN_ANGLE,
            servo_max_angle=config.SERVO_MAX_ANGLE)
        self.subscriber = CommandSubscriber(config.MQTT_DEVICE_ID, self.service, config.MQTT_MAX_JSON_BYTES)
        sources = {"ultrasonic/front": (getattr(ultrasonics, "front_sensor", None), config.MQTT_FRONT_PUBLISH_MS),
                   "ultrasonic/tank": (getattr(ultrasonics, "tank_sensor", None), config.MQTT_TANK_PUBLISH_MS),
                   "imu": (imu, config.MQTT_IMU_PUBLISH_MS),
                   "gps": (gps, config.GPS_MQTT_PUBLISH_MS),
                   "optical/tank": (optical_level, config.OPTICAL_LEVEL_MQTT_PUBLISH_MS)}
        self.telemetry = TelemetryPublisher(self.publish, sources, clock)
        self.last_attempt = None
        self.wifi_started = None
        self.last_wifi_attempt = None
        self.wifi_was_connected = False
        self.wifi_connecting_status = None
        self.secrets = None
        self.started = []
        self.online_announced = False
        self.last_state = None
        self.closing = False

    def available(self, actuator):
        if actuator == "servo":
            component = self.servo
            authorized = config.SERVO_REMOTE_AUTHORIZED and config.SERVO_CALIBRATION_BYPASS
        else:
            component = self.motors if actuator == "propulsion" else self.pump
            authorized = config.MOTOR_REMOTE_AUTHORIZED if actuator == "propulsion" else config.PUMP_REMOTE_AUTHORIZED
        return (authorized and not self.supervisor.faults
                and any(part.component is component and part.ready for part in self.parts))

    def publish(self, suffix, payload, qos=1, retain=False):
        if self.client.connected:
            self.client.publish("nautilus/v1/" + config.MQTT_DEVICE_ID + "/" + suffix,
                                payload, qos=qos, retain=retain)

    def ack(self, identifier, actuator, result, reason):
        # Error de transporte no debe impedir el corte ni cambiar el resultado HAL.
        try:
            self.publish("ack", {"schema": 1, "command_id": identifier,
                                 "actuator": actuator, "result": result, "reason": reason})
        except Exception:
            self.client.close()
            self.supervisor.connected = False
            self.supervisor.safe_stop()

    def setup(self):
        # Todas las salidas se inicializan antes de iniciar la red.
        for part in self.parts:
            self.started.append(part)
            part.setup()
        self.supervisor.setup()
        if self.client is None:
            import secrets
            import network
            from core.mqtt.client import MQTTClient
            self.secrets = secrets
            self.wifi = network.WLAN(network.STA_IF)
            self.wifi.active(True)
            self.wifi_connecting_status = network.STAT_CONNECTING
            self.client = MQTTClient(
                secrets.MQTT_HOST, secrets.MQTT_PORT, config.MQTT_CLIENT_ID,
                config.MQTT_DEVICE_ID, secrets.MQTT_USER, secrets.MQTT_PASSWORD,
                self.clock, config.MQTT_KEEPALIVE_S, config.MQTT_MAX_JSON_BYTES,
                config.MQTT_IO_TIMEOUT_MS, config.MQTT_MAX_PENDING)
        self.client.on_message = self._receive

    def _receive(self, *args):
        if self.closing:
            return
        self.supervisor.set_connected(self.client.connected and self.wifi.isconnected())
        self.supervisor.update()
        self.subscriber.receive(*args)

    def _maintain_wifi(self, now):
        """Un intento en curso; ceder el ciclo mientras asocia/obtiene DHCP."""
        if self.wifi.isconnected():
            self.wifi_started = None
            self.last_wifi_attempt = None
            if not self.wifi_was_connected:
                # ifconfig() es diagnóstico; fallar aquí no invalida el enlace.
                try:
                    address = self.wifi.ifconfig()[0]
                except (AttributeError, OSError):
                    address = "desconocida"
                log("INFO", "WiFi conectado; IP={}".format(address))
            self.wifi_was_connected = True
            return True
        if self.wifi_was_connected:
            log("WARN", "WiFi desconectado")
        self.wifi_was_connected = False
        self.last_attempt = None  # El próximo MQTT requiere un enlace WiFi nuevo.
        if self.secrets is None:
            return False  # Enlace inyectado; su dueño gestiona la asociación.
        if self.wifi_started is not None:
            age = self.clock.ticks_diff(now, self.wifi_started)
            if 0 <= age < config.WIFI_CONNECT_TIMEOUT_MS:
                return False
            # Cancelar el intento antes de habilitar otra configuración WiFi.
            # Actualizar el reloj incluso si disconnect() falla, sin bucle rápido.
            self.wifi_started = None
            self.last_wifi_attempt = now
            self.wifi.disconnect()
            log("WARN", "WiFi: plazo de conexión agotado; reintento en {} ms".format(
                config.WIFI_RECONNECT_MS))
            return False
        if self.last_wifi_attempt is not None:
            age = self.clock.ticks_diff(now, self.last_wifi_attempt)
            if 0 <= age < config.WIFI_RECONNECT_MS:
                return False
        # Puede existir un intento iniciado por el driver antes del runtime.
        if (self.wifi_connecting_status is not None
                and self.wifi.status() == self.wifi_connecting_status):
            self.wifi_started = now
            log("INFO", "WiFi: esperando conexión en curso")
            return False
        self.wifi_started = now
        self.last_wifi_attempt = now
        log("INFO", "WiFi: iniciando conexión")
        try:
            self.wifi.connect(self.secrets.WIFI_SSID, self.secrets.WIFI_PASSWORD)
        except Exception:
            self.wifi_started = None
            self.wifi.disconnect()
            raise
        return False

    def update(self):
        linked = self.wifi.isconnected() and self.client.connected
        if not linked:
            self.online_announced = False
        self.supervisor.set_connected(linked)
        self.supervisor.update()
        for part in self.started:
            was_ready = part.ready
            part.update()
            if was_ready and not part.ready:
                self.supervisor.safe_stop("internal_error")
        # Atender plazos entre adquisición bloqueante acotada y transporte.
        self.supervisor.update()
        now = self.clock.ticks_ms()
        try:
            wifi_ready = self._maintain_wifi(now)
        except Exception as error:
            log("WARN", "WiFi: fallo de conexión: {}".format(error))
            self.last_wifi_attempt = now
            self.client.close()
            self.supervisor.set_connected(False)
            return
        if not wifi_ready:
            self.client.close()
            self.supervisor.set_connected(False)
            return
        try:
            if self.client.phase == "DISCONNECTED":
                if self.last_attempt is None or self.clock.ticks_diff(now, self.last_attempt) >= config.MQTT_RECONNECT_MS:
                    self.last_attempt = now
                    log("INFO", "MQTT: conectando a {}:{}".format(
                        getattr(self.client, "host", "broker"),
                        getattr(self.client, "port", 1883)))
                    self.client.connect()
            if self.client.phase != "DISCONNECTED":
                self.client.poll()
            self.supervisor.set_connected(self.wifi.isconnected() and self.client.connected)
            self.supervisor.update()
            if self.client.connected:
                if not self.online_announced:
                    self.publish("status", {"schema": 1, "online": True}, retain=True)
                    log("INFO", "MQTT conectado; suscripción de comandos confirmada")
                    self.online_announced = True
                state = self.service.snapshot()
                if self.supervisor.dirty or state != self.last_state:
                    self.publish("state/actuators", state)
                    self.last_state = state
                    self.supervisor.dirty = False
                self.telemetry.update()
        except Exception as error:
            log("WARN", "MQTT desconectado: {}".format(error))
            self.client.close()
            self.supervisor.set_connected(False)
            self.last_attempt = now

    def shutdown(self):
        self.closing = True
        self.supervisor.shutdown()
        if self.client is not None:
            try:
                self.publish("status", {"schema": 1, "online": False}, retain=True)
                self.client.poll()  # Intento no bloqueante; al cerrar queda el LWT.
            except Exception:
                pass
            self.client.close()
        error = None
        for part in reversed(self.started):
            try:
                part.shutdown()
            except Exception as caught:
                error = error or caught
        if error is not None:
            raise error
