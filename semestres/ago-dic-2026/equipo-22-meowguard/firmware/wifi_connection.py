# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: wifi_connection.py
# Objetivo: Gestionar el punto de acceso, conexión de estación y reintentos Wi-Fi.

"""Non-blocking STA connection attempts, with cooldown after every failure."""
import gc
import time

WIFI_RETRY_MS = 15000
WIFI_CONNECT_TIMEOUT_MS = 10000
_BOOT_STATION = None


def wifi_diff(a, b):
    return time.ticks_diff(a, b) if hasattr(time, 'ticks_diff') else a - b


def wifi_now():
    return time.ticks_ms() if hasattr(time, 'ticks_ms') else int(time.monotonic() * 1000)


def wifi_configured(config):
    return bool(config.WIFI_SSID and config.WIFI_SSID != 'NOMBRE_DE_TU_RED_WIFI')


def start_access_point(network_module, ssid='MEOWGUARD', password='CAMBIA_ESTA_CONTRASENA_8_CHARS'):
    ap = network_module.WLAN(network_module.AP_IF)
    if not ap.active():
        gc.collect()
        ap.active(True)
        ap.config(essid=ssid, password=password, authmode=network_module.AUTH_WPA_WPA2_PSK)
    return ap


class StationConnection:
    def __init__(self, network_module, config):
        self.network = network_module
        self.ssid, self.password = config.WIFI_SSID, config.WIFI_PASSWORD
        self.station = None
        self.last_attempt = None
        self.connecting_since = None
        self.reset_needed = False
        self.info = {'state': 'connecting_wifi', 'connected': False, 'error': None}

    def fail(self, now, message):
        self.last_attempt = now  # Record before the next attempt, even on exception.
        self.connecting_since = None
        self.reset_needed = True
        self.info = {'state': 'wifi_error', 'connected': False, 'error': message}
        return self.info

    def poll(self, now):
        try:
            if self.station is not None and self.station.isconnected():
                self.connecting_since = None
                self.reset_needed = False
                self.info = {'state': 'connected', 'connected': True, 'error': None,
                             'station_ip': self.station.ifconfig()[0]}
                return self.info
            if self.info['connected']:
                self.last_attempt = None
                self.reset_needed = True
                self.info = {'state': 'connecting_wifi', 'connected': False,
                             'error': 'Conexion WiFi perdida; reconectando'}
            if self.connecting_since is not None:
                status = self.station.status()
                messages = (
                    (getattr(self.network, 'STAT_WRONG_PASSWORD', -3), 'Contrasena WiFi incorrecta'),
                    (getattr(self.network, 'STAT_NO_AP_FOUND', -2), 'No se encontro la red WiFi'),
                    (getattr(self.network, 'STAT_CONNECT_FAIL', -1), 'Fallo de conexion WiFi'),
                )
                for value, message in messages:
                    if status == value:
                        return self.fail(now, message + '; reintento en 15 s')
                if wifi_diff(now, self.connecting_since) < WIFI_CONNECT_TIMEOUT_MS:
                    return self.info
                return self.fail(now, 'Tiempo de conexion agotado; reintento en 15 s')
            if self.last_attempt is not None and wifi_diff(now, self.last_attempt) < WIFI_RETRY_MS:
                return self.info
            self.last_attempt = now
            if self.station is None:
                self.station = self.network.WLAN(self.network.STA_IF)
            # A soft reboot can leave the interface already connected.
            if self.station.isconnected():
                return self.poll(now)
            if self.reset_needed:
                try:
                    self.station.disconnect()
                except OSError:
                    pass
                self.station.active(False)  # Reset only STA; keep the local AP alive.
            gc.collect()
            self.station.active(True)
            try:
                self.station.config(reconnects=0)
            except (AttributeError, ValueError, OSError):
                pass
            try:
                self.station.disconnect()
            except OSError:
                pass
            self.station.connect(self.ssid, self.password)
            self.connecting_since = now
            self.reset_needed = False
            self.info = {'state': 'connecting_wifi', 'connected': False, 'error': None}
            return self.info
        except Exception as exc:
            return self.fail(now, str(exc) + '; reintento en 15 s')


def get_station_connection(network_module, config):
    global _BOOT_STATION
    if (_BOOT_STATION is None or _BOOT_STATION.network is not network_module or
            _BOOT_STATION.ssid != config.WIFI_SSID or _BOOT_STATION.password != config.WIFI_PASSWORD):
        _BOOT_STATION = StationConnection(network_module, config)
    return _BOOT_STATION


def prepare_network(config):
    import network
    # Allocate the WiFi driver before importing application code, TLS or a thread.
    ap = start_access_point(network)
    if config.FIREBASE_ENABLED and wifi_configured(config):
        get_station_connection(network, config).poll(wifi_now())
    return ap
