# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   app.py
# Objetivo:  Coordina la captura de camara para FaceID y lectura QR via MQTT.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

import gc
import json
import time
from network_manager import NetworkManager
from mqtt_manager import MQQTTManager
from camera_manager import CamaraManager
from auth_service import AuthService
from qr_service import QrService
import constants


class App:
    TOPIC_REQUEST = b"/auth/faceid"
    TOPIC_RESPONSE = b"/auth/faceid/response"
    TOPIC_QR_REQUEST = b"/loans/qr"
    TOPIC_QR_RESPONSE = b"/loans/qr/response"
    QR_START_DELAY_MS = 3000
    QR_FRAME_DELAY_MS = 800

    def __init__(self) -> None:
        self._network = NetworkManager(constants.wifi_ssid, constants.wifi_password)
        self._camera = CamaraManager()
        self._auth_service = AuthService()
        self._qr_service = QrService()
        self._mqtt = None
        self._pending_face_login = False
        self._pending_qr_scan = False
        self._expected_material_uid = None

    def _init_mqtt(self):
        self._mqtt = MQQTTManager("esp-cam", constants.mqtt_broker, self._network)
        self._mqtt.connect()
        self._mqtt.suscribe(self.TOPIC_REQUEST, self._mqtt_handler)
        self._mqtt.suscribe(self.TOPIC_QR_REQUEST, self._qr_mqtt_handler)

    def _init_components(self):
        self._network.connect()
        self._init_mqtt()
        self._camera.init_cam()
        self._camera.deinit_cam()

    def _sleep_checking_mqtt(self, total_ms: int, is_active_fn, step_ms: int = 100) -> bool:
        """Espera en intervalos cortos revisando MQTT para reaccionar rápido a cancelaciones."""
        elapsed = 0
        while elapsed < total_ms:
            try:
                self._mqtt.check_msg()
            except Exception as e:
                print("MQTT check error:", e)

            if not is_active_fn():
                return False

            chunk = step_ms if (total_ms - elapsed) > step_ms else (total_ms - elapsed)
            time.sleep_ms(chunk)
            elapsed += chunk
        return is_active_fn()

    def _run_camera_loop(
        self,
        is_active_fn,
        on_frame_fn,
        start_delay_ms: int = 0,
        frame_delay_ms: int = 500,
    ):
        self._camera.init_cam()
        print("Camara lista")
        try:
            # Descarta capturas iniciales para estabilizar exposición automática del sensor.
            for _ in range(2):
                self._camera.capture()
                time.sleep_ms(100)

            if start_delay_ms > 0:
                print(f"Esperando {start_delay_ms} ms antes de verificar...")
                if not self._sleep_checking_mqtt(start_delay_ms, is_active_fn):
                    return

            while is_active_fn():
                try:
                    self._mqtt.check_msg()
                except Exception as e:
                    print("MQTT check error:", e)

                if not is_active_fn():
                    return

                img_bytes = self._camera.capture()
                print("Captura:", len(img_bytes) if img_bytes else img_bytes)
                if img_bytes and on_frame_fn(img_bytes):
                    return

                gc.collect()
                if not self._sleep_checking_mqtt(frame_delay_ms, is_active_fn):
                    return
        finally:
            self._camera.deinit_cam()

    def _process_face_frame(self, img_bytes):
        success, payload = self._auth_service.login_face_raw(img_bytes)
        if success and payload:
            print("FaceID OK, publicando respuesta MQTT")
            self._mqtt.publish(self.TOPIC_RESPONSE, payload)
            self._pending_face_login = False
            return True
        return False

    def _auth_face_id(self):
        print("Iniciando camara FaceID...")
        self._run_camera_loop(lambda: self._pending_face_login, self._process_face_frame)

    def _process_qr_frame(self, img_bytes):
        success, qr_text = self._qr_service.read_qr_raw(img_bytes)
        if not success or not qr_text:
            return False

        expected = self._expected_material_uid.strip() if isinstance(self._expected_material_uid, str) else None
        if expected is None or qr_text == expected:
            print("QR OK, publicando respuesta MQTT:", qr_text)
            payload = json.dumps({"ok": True, "materialUid": qr_text}).encode()
            self._mqtt.publish(self.TOPIC_QR_RESPONSE, payload)
            self._pending_qr_scan = False
            self._expected_material_uid = None
            return True

        print("QR no coincide. Esperado:", expected, "Leido:", qr_text)
        payload = json.dumps({"ok": False, "reason": "mismatch", "scanned": qr_text}).encode()
        self._mqtt.publish(self.TOPIC_QR_RESPONSE, payload)
        return False

    def _scan_material_qr(self):
        print("Iniciando camara QR...")
        self._run_camera_loop(
            lambda: self._pending_qr_scan,
            self._process_qr_frame,
            start_delay_ms=self.QR_START_DELAY_MS,
            frame_delay_ms=self.QR_FRAME_DELAY_MS,
        )

    def _mqtt_handler(self, message):
        print(message)
        if message == b"/login":
            self._pending_qr_scan = False
            self._expected_material_uid = None
            self._pending_face_login = True
        elif message == b"/cancel":
            self._pending_face_login = False

    def _qr_mqtt_handler(self, message):
        print("QR MQTT:", message)
        if message == b"/cancel":
            self._pending_qr_scan = False
            self._expected_material_uid = None
            return

        if message == b"/scan":
            self._pending_face_login = False
            self._expected_material_uid = None
            self._pending_qr_scan = True
            return

        try:
            data = json.loads(message)
        except Exception as e:
            print("Invalid QR MQTT payload:", e)
            return

        if not isinstance(data, dict):
            return

        action = data.get("action")
        if action == "cancel":
            self._pending_qr_scan = False
            self._expected_material_uid = None
        elif action == "scan" or "materialUid" in data:
            uid = data.get("materialUid")
            self._expected_material_uid = str(uid) if uid is not None else None
            self._pending_face_login = False
            self._pending_qr_scan = True

    def start(self):
        self._init_components()

        while True:
            self._mqtt.check_msg()
            if self._pending_face_login:
                self._auth_face_id()
            elif self._pending_qr_scan:
                self._scan_material_qr()
            time.sleep_ms(50)
