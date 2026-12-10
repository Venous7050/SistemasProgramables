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
# Archivo: servidor/nautilus_server/adapters/mqtt/client.py

"""Paho 2.x: callbacks v2 y un cliente nuevo por cada sesión limpia.

Se descarta la instancia al perder enlace: Paho puede reenviar QoS1 pendientes
al reconectar la misma instancia incluso con clean_session=True. No se accede
a sus atributos privados ni se conserva una cola de comandos entre sesiones.
"""
from threading import Event, RLock, Thread


class MQTTClient:
    def __init__(self, settings, output, client_factory=None):
        import paho.mqtt.client as mqtt
        self.mqtt = mqtt
        self.settings, self.output = settings, output
        self.factory = client_factory or mqtt.Client
        self.connected = Event()
        self.stopping = Event()
        self.lock = RLock()
        self.worker = None
        self.receiver = lambda *args: None
        self.client = self._new_client()

    def _new_client(self):
        client = self.factory(callback_api_version=self.mqtt.CallbackAPIVersion.VERSION2,
                              client_id=self.settings.client_id, clean_session=True,
                              protocol=self.mqtt.MQTTv311, reconnect_on_failure=False)
        client.connect_timeout = 3
        if self.settings.user:
            client.username_pw_set(self.settings.user, self.settings.password)
        client.max_queued_messages_set(24)
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message
        client.on_subscribe = self._on_subscribe
        return client

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        self.connected.clear()
        if reason_code.is_failure:
            self.output.error("mqtt", "Conexión rechazada: " + str(reason_code))
            client.disconnect()
            return
        topics = [("nautilus/v1/+/" + suffix, 1) for suffix in
                  ("telemetry/#", "ack", "state/#", "status")]
        result, _ = client.subscribe(topics)
        if result:
            self.output.error("mqtt", "No se pudieron solicitar suscripciones")
            client.disconnect()

    def _on_subscribe(self, client, userdata, mid, reason_codes, properties):
        if not reason_codes or any(code.is_failure for code in reason_codes):
            self.output.error("mqtt", "Suscripción rechazada por ACL")
            client.disconnect()
        else:
            self.connected.set()

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        self.connected.clear()
        if not self.stopping.is_set():
            self.output.error("mqtt", "Desconectado: " + str(reason_code))

    def _on_message(self, client, userdata, message):
        try:
            self.receiver(message.topic, message.payload)
        except Exception as error:
            self.output.error(message.topic, "Error de recepción: " + str(error))

    def _run(self):
        delay = 1
        first = True
        while not self.stopping.is_set():
            with self.lock:
                self.connected.clear()
                if not first:
                    self.client = self._new_client()
                first = False
                client = self.client
            try:
                client.connect(self.settings.host, self.settings.port, self.settings.keepalive)
                while not self.stopping.is_set():
                    if client.loop(timeout=0.1) != self.mqtt.MQTT_ERR_SUCCESS:
                        break
                    if self.connected.is_set():
                        delay = 1
            except (OSError, ValueError) as error:
                self.output.error("mqtt", "Conexión fallida: " + str(error))
            finally:
                with self.lock:
                    self.connected.clear()
                    client.disconnect()
            if self.stopping.wait(delay):
                break
            delay = min(delay * 2, 15)

    def start(self):
        if self.worker is not None:
            raise RuntimeError("Transporte de un solo uso")
        self.worker = Thread(target=self._run, name="nautilus-mqtt", daemon=True)
        self.worker.start()

    def stop(self):
        self.stopping.set()
        with self.lock:
            self.connected.clear()
            self.client.disconnect()
        if self.worker is not None:
            self.worker.join(timeout=5)
