# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   app.py
# Objetivo:  Escucha ordenes MQTT de cajones, acciona servomotores y lee sensores.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

from network_manager import NetworkManager
from mqtt_manager import MQQTTManager
import constants
from servo_manager import ServoManager
from gps_manager import GpsManager 
from humidity_manager import HumidityManager
import time

class App:
    def __init__(self):
        self._network_manager = NetworkManager(constants.wifi_ssid, constants.wifi_password)
        self._servo1 = ServoManager(12)
        self._servo2 = ServoManager(13)
        self._servo3 = ServoManager(27)
        self._servo4 = ServoManager(26)
        self._humidity = HumidityManager(4)
        #self._gps = GpsManager(2, 17, 16)

    def _init_mqtt(self):
        self._mqtt = MQQTTManager("esp-buckets", constants.mqtt_broker, self._network_manager)
        self._mqtt.connect()
        self._mqtt.set_callback(self._mqtt_callback)
        self._mqtt.suscribe(b"/buckets")

    def _init_components(self):
        self._network_manager.connect()
        self._init_mqtt()

    def _mqtt_callback(self, topic, msg):
        print(msg)
        if(topic == b"/buckets"):
            if msg == b"/1/open":
                self._servo1.rotate_turns(12, direction=-1, sec_per_turn=2)
            elif msg == b"/1/close":
                self._servo1.rotate_turns(11, direction=1, sec_per_turn=2)
            elif msg == b"/2/open":
                self._servo2.rotate_turns(12, direction=-1, sec_per_turn=2)
            elif msg == b"/2/close":
                self._servo2.rotate_turns(11, direction=1, sec_per_turn=2)
            elif msg == b"/3/open":
                self._servo3.rotate_turns(12, direction=-1, sec_per_turn=2)
            elif msg == b"/3/close":
                self._servo3.rotate_turns(11, direction=1, sec_per_turn=2)
            elif msg == b"/4/open":
                self._servo4.rotate_turns(12, direction=-1, sec_per_turn=2)
            elif msg == b"/4/close":
                self._servo4.rotate_turns(11, direction=1, sec_per_turn=2)

    def start(self):
        try:
            self._init_components()
        except Exception as e:
            raise e

        while True:
            self._mqtt.check_msg()
            print(f"Humedad: {self._humidity.read_humidity()} %")
           #self._gps.read()
            time.sleep(0.1)
