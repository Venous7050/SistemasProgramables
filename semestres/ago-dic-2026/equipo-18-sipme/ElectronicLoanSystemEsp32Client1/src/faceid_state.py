# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   faceid_state.py
# Objetivo:  Coordina la autenticacion facial FaceID por MQTT con el nodo de camara.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

import asyncio
import json


class FaceIdState:
    TOPIC_REQUEST = b"/auth/faceid"
    TOPIC_RESPONSE = b"/auth/faceid/response"

    def __init__(self, auth_service, display, keypad, mqtt):
        self._auth_service = auth_service
        self._display = display
        self._keypad = keypad
        self._mqtt = mqtt
        self._faceid_response = None

    def redraw(self):
        self._display.draw_faceid_screen()

    def on_mqtt_response(self, msg):
        try:
            data = json.loads(msg)
            if isinstance(data, dict) and "token" in data and "user" in data:
                self._faceid_response = data
        except Exception as e:
            print("Invalid FaceID MQTT response:", e)

    async def start(self) -> int:
        self._faceid_response = None
        self.redraw()
        self._mqtt.publish(self.TOPIC_REQUEST, b"/login")

        while True:
            try:
                self._mqtt.check_msg()
            except Exception as e:
                print("MQTT check error:", e)

            if self._faceid_response is not None:
                self._auth_service.login_with_faceid_data(self._faceid_response)
                user = self._auth_service.get_user()
                user_name = f"{user.get('name', '')} {user.get('lastName', '')}".strip() if isinstance(user, dict) else ""
                self._display.show_faceid_success(user_name)
                await asyncio.sleep(1)
                return 2

            key = self._keypad.get_key()
            if key == "D":
                self._mqtt.publish(self.TOPIC_REQUEST, b"/cancel")
                return 0

            await asyncio.sleep_ms(50)
