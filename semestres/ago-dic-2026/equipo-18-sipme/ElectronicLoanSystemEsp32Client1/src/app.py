# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   app.py
# Objetivo:  Orquesta la terminal principal ESP32 con pantalla, teclado, NFC y MQTT.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

from network_manager import NetworkManager
from auth_service import AuthService
from display_manager import DisplayManager
from spi_manager import SpiManager
from keypad_manager import KeyPadManager
from keypad_state import KeyPadState
from bucket_state import BucketState 
from nfc_manager import NfcManager
from i2c_manager import I2CManager
from mqtt_manager import MQQTTManager
from return_loan_state import ReturnLoanState
from activity_menu_state import ActivityMenuState
from faceid_state import FaceIdState
from exceptions import LogoutException
import asyncio
import constants

class App:
    def __init__(self):
        self._network = NetworkManager(constants.wifi_ssid, constants.wifi_password)
        self._auth_service = AuthService()
        self._spi = SpiManager(2, 18,23)
        self._display = DisplayManager(self._spi.get_spi(), 2, 4, 5)
        self._keypad = KeyPadManager([26,25,33,32], [13,12,14,27])
        self._i2c = I2CManager(22, 21)
        self._nfc = NfcManager(self._i2c.get_i2c())
        self._state = 0
        self._active_state = None

    def _init_mqtt(self):
        self._mqtt = MQQTTManager("esp-main", constants.mqtt_broker, self._network)
        self._mqtt.connect()
        self._mqtt.suscribe(FaceIdState.TOPIC_RESPONSE, self._on_mqtt_response)
        self._mqtt.suscribe(BucketState.TOPIC_QR_RESPONSE, self._on_mqtt_response)

    def _on_mqtt_response(self, msg):
        if self._active_state is not None and hasattr(self._active_state, "on_mqtt_response"):
            self._active_state.on_mqtt_response(msg)

    def _init_components(self):
        self._network.connect()
        self._display.init_display(3)
        self._display.clean()
        self._init_mqtt()

    def main(self):
        try:
            self._init_components()
            asyncio.run(self._main_async())            
        except Exception as e:
            raise e

    async def _main_async(self):
        asyncio.create_task(
            self._nfc.start(self._nfc_callback, self._nfc_error_callback)
        )

        try:
            while True:
                try:
                    if(self._state == 0):
                        self._keypad.set_logout_enabled(False)
                        await self._login_with_keypad()
                    elif(self._state == 1):
                        self._keypad.set_logout_enabled(False)
                        await self._login_with_faceid()
                    elif(self._state == 2):
                        self._keypad.set_logout_enabled(True)
                        self._select_activity_menu()
                    elif(self._state == 3):
                        self._keypad.set_logout_enabled(True)
                        await self._select_bucket()
                    elif(self._state == 4):
                        self._keypad.set_logout_enabled(True)
                        await self._return_loan()
                    else:
                        return
                except LogoutException:
                    self._keypad.set_logout_enabled(False)
                    self._auth_service.logout()
                    self._active_state = None
                    self._state = 0
        except Exception as e:
            raise e

    def _nfc_callback(self, contro_number, pin):
        if self._auth_service.isAuth():
            return
        self._display.draw_reading_card_screen()
        print(contro_number, pin)
        self._auth_service.loginWithNumberAndPin(contro_number, pin)
        if self._auth_service.isAuth():
            self._state = 1
        else:
            self._display.draw_invalid_card_screen()
            self._state = 0
            asyncio.create_task(self._restore_screen_after_error())

    def _nfc_error_callback(self, e):
        if self._auth_service.isAuth():
            return
        print(f"NFC error: {e}")
        self._display.draw_invalid_card_screen()
        asyncio.create_task(self._restore_screen_after_error())

    async def _restore_screen_after_error(self):
        await asyncio.sleep(2)
        if self._active_state is not None and hasattr(self._active_state, "redraw"):
            self._active_state.redraw()
        if not self._auth_service.isAuth():
            self._state = 0

    async def _select_bucket(self):
        self._display.clean()
        bucket_state = BucketState(self._auth_service, self._display, self._keypad, self._mqtt)
        self._active_state = bucket_state
        try:
            await bucket_state.start()
        finally:
            self._active_state = None
        self._state = 2

    async def _login_with_keypad(self):
        self._display.clean()
        keypad_state = KeyPadState(self._keypad, self._auth_service, self._display)
        self._active_state = keypad_state
        self._state = await keypad_state.start()
        self._active_state = None
        if self._state == 2:
            print(self._auth_service._user)

    async def _login_with_faceid(self):
        self._display.clean()
        faceid_state = FaceIdState(self._auth_service, self._display, self._keypad, self._mqtt)
        self._active_state = faceid_state
        self._state = await faceid_state.start()
        self._active_state = None

    def _select_activity_menu(self):
        self._display.clean()
        activity_menu_state = ActivityMenuState(self._auth_service, self._display, self._keypad)
        self._active_state = activity_menu_state
        self._state = activity_menu_state.start()
        self._active_state = None

    async def _return_loan(self):
        self._display.clean()
        return_loan_state = ReturnLoanState(self._auth_service, self._display, self._keypad, self._mqtt)
        self._active_state = return_loan_state
        try:
            await return_loan_state.start()
        finally:
            self._active_state = None
        self._state = 2
