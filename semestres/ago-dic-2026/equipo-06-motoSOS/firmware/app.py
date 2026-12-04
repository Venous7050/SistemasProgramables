# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Orquestar sensores, GPS, red, telemetria y FSM de impacto.
from machine import Pin, SoftI2C, UART
import ujson
try:
    import utime as time
except ImportError:
    import time

import config
from actuadores import Actuadores
from comunicaciones import EnlaceMQTT
from emergencias import GestorEmergencias
from gps_motosos import GPSNMEA
from sensores import MPU6050Sensor, SensorPulsoMAX30102, TemperaturaDHT
from telemetria import publicar_gps, publicar_telemetria


def _diff(a, b):
    return time.ticks_diff(a, b) if hasattr(time, 'ticks_diff') else a - b


class MotoSOSApp:
    def __init__(self):
        self.salida = Actuadores()
        i2c = SoftI2C(scl=Pin(config.SCL_I2C), sda=Pin(config.SDA_I2C),
                      freq=config.FRECUENCIA_I2C)
        self.mpu = MPU6050Sensor(i2c)
        self.max = SensorPulsoMAX30102(i2c)
        self.dht = TemperaturaDHT()
        try:
            self.uart = UART(2, baudrate=config.GPS_BAUDIOS,
                             tx=config.PIN_GPS_TX_ESP32,
                             rx=config.PIN_GPS_RX_ESP32,
                             timeout=0, rxbuf=1024)
        except TypeError:  # Variantes MicroPython sin rxbuf.
            self.uart = UART(2, baudrate=config.GPS_BAUDIOS,
                             tx=config.PIN_GPS_TX_ESP32,
                             rx=config.PIN_GPS_RX_ESP32, timeout=0)
        self.gps = GPSNMEA(vencimiento_ms=config.GPS_FIX_VIGENCIA_MS)
        self.emergencia = GestorEmergencias()
        self.mqtt = EnlaceMQTT(self._recibir_comando)
        self.ultimo_mpu = None
        self.ultimo_envio = None
        self.fuerza_g = None
        self.temperatura = None
        self._comandos_procesados = []

    def _confirmar_comando(self, nombre, valor, estado, ahora, motivo=None, request_id=None):
        mensaje = {
            'actuador': nombre,
            'valor': valor.decode('ascii') if isinstance(valor, bytes) else str(valor),
            'estado': estado,
            'marca_tiempo_ms': ahora,
            'confirmacion': ('MENSAJE_MQTT' if estado == 'RECIBIDO_ESP32' else
                             'LECTURA_SALIDA_GPIO' if estado == 'EJECUTADO' and
                             nombre != 'cancelar' else 'LOGICA_FIRMWARE'),
        }
        if request_id:
            mensaje['request_id'] = request_id
        if nombre != 'cancelar':
            mensaje['salida_gpio'] = self.salida.estado_logico(nombre)
            mensaje['modo'] = self.salida.modo(nombre)
        if motivo:
            mensaje['motivo'] = motivo
        self.mqtt.publicar(config.TOP_ACTUADORES_ESTADO, ujson.dumps(mensaje))

    def _parsear_comando(self, mensaje):
        try:
            texto = mensaje.decode('utf-8').strip() if isinstance(mensaje, bytes) else str(mensaje).strip()
        except Exception:
            return b'INVALIDO', None, False, None
        if texto.startswith('{'):
            try:
                datos = ujson.loads(texto)
                if not isinstance(datos, dict):
                    return b'INVALIDO', None, False, None
                valor_str = str(datos.get('valor') or '').strip().upper()
                req_id = datos.get('id') or datos.get('request_id')
                req_id = str(req_id).strip() if req_id else None
                vencido = bool(datos.get('vencido') is True)
                incidente_id = datos.get('incidente_id')
                return valor_str.encode('ascii'), req_id, vencido, incidente_id
            except Exception:
                return b'INVALIDO', None, False, None
        return texto.upper().encode('ascii'), None, False, None

    def _recibir_comando(self, topico, mensaje):
        ahora = time.ticks_ms()
        nombres = {
            config.TOP_BUZZER_CMD: 'buzzer',
            config.TOP_VIBRADOR_CMD: 'vibrador',
            config.TOP_VENTILADOR_CMD: 'ventilador',
            config.TOP_CANCELAR_CMD: 'cancelar',
        }
        nombre = nombres.get(topico)
        valor, request_id, vencido, incidente_id = self._parsear_comando(mensaje)
        if nombre is None or valor not in (b'ON', b'OFF'):
            if nombre:
                self._confirmar_comando(nombre, b'INVALIDO', 'RECHAZADO', ahora,
                                        'VALOR_INVALIDO', request_id=request_id)
            return
        self._confirmar_comando(nombre, valor, 'RECIBIDO_ESP32', ahora, request_id=request_id)
        if vencido:
            self._confirmar_comando(nombre, valor, 'RECHAZADO', ahora,
                                    'COMANDO_VENCIDO', request_id=request_id)
            return
        comandos_vistos = getattr(self, '_comandos_procesados', None)
        if comandos_vistos is None:
            comandos_vistos = []
            self._comandos_procesados = comandos_vistos
        if request_id:
            if request_id in comandos_vistos:
                self._confirmar_comando(nombre, valor, 'RECHAZADO', ahora,
                                        'COMANDO_DUPLICADO', request_id=request_id)
                return
            comandos_vistos.append(request_id)
            if len(comandos_vistos) > 16:
                comandos_vistos.pop(0)
        if topico == config.TOP_CANCELAR_CMD:
            if valor == b'ON':
                evento = self.emergencia.cancelar_remoto(ahora, incidente_id=incidente_id)
                if evento:
                    self._manejar_evento(evento, ahora)
                    self._confirmar_comando(nombre, valor, 'EJECUTADO', ahora,
                                            request_id=request_id)
                else:
                    self._confirmar_comando(nombre, valor, 'RECHAZADO', ahora,
                                            'SIN_ALERTA_PENDIENTE', request_id=request_id)
            else:
                self._confirmar_comando(nombre, valor, 'RECHAZADO', ahora,
                                        'CANCELAR_SOLO_ACEPTA_ON', request_id=request_id)
            return
        if self.salida.comando(topico, valor, ahora):
            print('Control remoto:', topico, valor)
            coincide = self.salida.estado_logico(nombre) == (valor == b'ON')
            self._confirmar_comando(nombre, valor,
                                    'EJECUTADO' if coincide else 'RECHAZADO', ahora,
                                    None if coincide else 'SALIDA_GPIO_NO_COINCIDE',
                                    request_id=request_id)
        else:
            self._confirmar_comando(nombre, valor, 'RECHAZADO', ahora,
                                    'PRIORIDAD_ALERTA_SEGURIDAD', request_id=request_id)

    def _poll_gps(self, ahora):
        try:
            # Lectura por fragmentos (readline con timeout puede esperar a \n).
            # Limitar procesamiento evita robar tiempo al MAX30102.
            for _ in range(8):
                disponibles = self.uart.any()
                if not disponibles:
                    break
                bloque = self.uart.read(min(disponibles, 256))
                if bloque:
                    self.gps.feed(bloque, ahora)
        except OSError as exc:
            print('GPS UART error:', repr(exc))

    def _publicar_estado_alerta_actuadores(self, detalle, ahora):
        self._confirmar_comando(
            'buzzer',
            'ON' if self.salida.buzzer_activo else 'OFF',
            'EJECUTADO',
            ahora,
            motivo=detalle,
        )
        self._confirmar_comando(
            'vibrador',
            'ON' if self.salida.vibrador_activo else 'OFF',
            'EJECUTADO',
            ahora,
            motivo=detalle,
        )

    def _manejar_evento(self, evento, ahora):
        if evento == 'IMPACTO_DETECTADO':
            self.salida.activar_alerta()
            self._publicar_estado_alerta_actuadores('PREALERTA_ACTIVA', ahora)
            self.mqtt.publicar(config.TOP_ACELERACION,
                               self.fuerza_g if self.fuerza_g is not None else 0)
            self.mqtt.publicar(config.TOP_ALERTA, 'IMPACTO_DETECTADO')
            print('IMPACTO: 5 segundos para cancelar')
        elif evento.startswith('FALSA ALARMA'):
            self.salida.detener_alerta()
            self._publicar_estado_alerta_actuadores('PREALERTA_CANCELADA', ahora)
            self.mqtt.publicar(config.TOP_ALERTA, evento)
            print(evento)
        elif evento == 'EMERGENCIA_CONFIRMADA':
            self.salida.detener_alerta()
            self._publicar_estado_alerta_actuadores('EMERGENCIA_CONFIRMADA', ahora)
            # Publicar ubicacion y datos disponibles antes del evento MQTT.
            # El servidor los guarda de manera asincrona; puede existir un
            # desfase y no garantiza consistencia atomica del historico.
            publicar_telemetria(self.mqtt, self.fuerza_g, self.temperatura,
                                self.max.bpm, self.gps, ahora,
                                salida=self.salida, emergencia=self.emergencia)
            self.mqtt.publicar(config.TOP_EMERGENCIA,
                               'EMERGENCIA REAL: ENVIAR FOTOS Y UBICACION')
            print('Emergencia confirmada y publicada a MQTT')

    def run(self):
        self.mpu.iniciar()
        self.max.iniciar()
        print('Moto-SOS firmware', config.VERSION_FIRMWARE,
              'iniciado. GPS: 9600 NMEA; sin comando UBX no verificado')
        print('GPS: prueba al aire libre, con antena orientada al cielo')
        try:
            while True:
                ahora = time.ticks_ms()
                self._poll_gps(ahora)
                self.max.actualizar(ahora)
                self.mqtt.actualizar(ahora)

                if self.ultimo_mpu is None or _diff(ahora, self.ultimo_mpu) >= config.LECTURA_MPU_MS:
                    self.ultimo_mpu = ahora
                    valor = self.mpu.leer(ahora)
                    if valor is not None:
                        self.fuerza_g = valor
                    # La FSM se actualiza incluso si falla el MPU para
                    # respetar temporizador de 5 s y boton cancelar.
                    # Se bloquea impacto falso durante la ventana de inmunidad
                    # tras un comando manual de actuadores o con vibrador manual activo.
                    evento = self.emergencia.actualizar(
                        valor,
                        self.salida.boton_presionado(),
                        ahora,
                        bloqueo_manual=self.salida.bloqueo_impacto_manual(ahora),
                    )
                    if evento:
                        self._manejar_evento(evento, ahora)

                if self.ultimo_envio is None or _diff(ahora, self.ultimo_envio) >= config.TELEMETRIA_MS:
                    self.ultimo_envio = ahora
                    self.temperatura = self.dht.actualizar()
                    self.salida.ajustar_ventilador(self.temperatura, ahora)
                    publicar_telemetria(self.mqtt, self.fuerza_g, self.temperatura,
                                        self.max.bpm, self.gps, ahora,
                                        salida=self.salida, emergencia=self.emergencia)
                # Pausa corta para reducir CPU; nunca 500 ms/5 s en el loop.
                time.sleep_ms(5)
        finally:
            self.salida.apagar_todo()
            self.mqtt.cerrar()
            print('Moto-SOS: salidas apagadas; enlace cerrado')
