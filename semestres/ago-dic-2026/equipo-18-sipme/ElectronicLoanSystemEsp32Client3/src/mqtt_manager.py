# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   mqtt_manager.py
# Objetivo:  Encapsula conexion, suscripcion y publicacion MQTT en ESP32 Cliente 3.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

"""Proporciona una interfaz sencilla para la comunicación mediante MQTT."""

from mqtt_lib import MQTTClient
from network_manager import NetworkManager

class MQQTTManager:
    """Gestiona un cliente MQTT que depende de una conexión Wi-Fi activa."""

    def __init__(self, client: str, broker: str, nm: NetworkManager):
        """Configura el cliente para conectarse al broker por el puerto 1883.

        La construcción se detiene con OSError si el administrador de red
        informa que el ESP32 todavía no está conectado.
        """
        if not nm.isConnected():
            raise OSError("Not connected to wifi is necesaraly for connect to pull")

        self._client = client
        self._broker = broker
        self._mqqt_client = MQTTClient(client, broker, 1883)
        self._mqqt_client.set_callback(self._dispatch)
        self._handlers = {} 

    def _dispatch(self,topic, msg):
        hanlder = self._handlers.get(topic)
        if hanlder:
            hanlder(msg)

    def suscribe(self, topic: bytes, callback, qos = 1):
        """Suscribe el cliente al tema MQTT recibido en formato bytes."""
        self._handlers[topic] = callback
        self._mqqt_client.subscribe(topic, qos)

    def publish(self, topic, msg, retain=False, qos=0):
        self._mqqt_client.sock.setblocking(True)
        self._mqqt_client.publish(topic, msg, retain, qos)

    def connect(self):
        """Abre la conexión con el broker configurado."""
        self._mqqt_client.connect()

    def check_msg(self):
        """Comprueba de forma no bloqueante si existe un mensaje pendiente."""
        self._mqqt_client.check_msg()
