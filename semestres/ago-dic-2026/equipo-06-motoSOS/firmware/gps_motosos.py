# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Analizar GGA/RMC con checksum y diagnosticar fix GPS.
"""GPS no bloqueante para MicroPython/ESP32. NMEA GGA/RMC/GSA/GSV GP y GN.
No acelera físicamente satélites; diagnostica recepción y calidad de fix.
Uso: gps = GPSNMEA(); gps.feed(datos_uart, time.ticks_ms()); gps.estado(time.ticks_ms()).
"""
try:
    import utime as time
except ImportError:
    import time


def _diff(a, b):
    if hasattr(time, 'ticks_diff'):
        return time.ticks_diff(a, b)
    return a - b


def _coords(valor, hemisferio, latitud):
    if not valor or hemisferio not in (('N', 'S') if latitud else ('E', 'W')):
        return None
    grados = 2 if latitud else 3
    try:
        deg = int(valor[:grados])
        minutos = float(valor[grados:])
        if deg < 0 or not 0 <= minutos < 60:
            return None
        dec = deg + minutos / 60.0
        if dec > (90 if latitud else 180):
            return None
        return -dec if hemisferio in ('S', 'W') else dec
    except (ValueError, TypeError):
        return None


def _fecha_hora_utc(fecha, hora):
    """Convierte ddmmyy + hhmmss.s a ISO UTC sin depender de datetime."""
    if not fecha or len(fecha) != 6 or not hora or len(hora) < 6:
        return None
    try:
        dia, mes, anio = int(fecha[:2]), int(fecha[2:4]), int(fecha[4:6])
        hh, mm, ss = int(hora[:2]), int(hora[2:4]), int(float(hora[4:]))
        if not (1 <= dia <= 31 and 1 <= mes <= 12 and 0 <= hh <= 23 and
                0 <= mm <= 59 and 0 <= ss <= 60):
            return None
        anio += 2000 if anio < 80 else 1900
        dias = (31, 29 if anio % 4 == 0 and (anio % 100 != 0 or anio % 400 == 0) else 28,
                31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
        if dia > dias[mes - 1]:
            return None
        return '%04d-%02d-%02dT%02d:%02d:%02dZ' % (anio, mes, dia, hh, mm, ss)
    except (ValueError, TypeError):
        return None


class GPSNMEA:
    def __init__(self, vencimiento_ms=30000):
        self.buffer = b''
        self.vencimiento_ms = vencimiento_ms
        self.latitud = None
        self.longitud = None
        self.ultimo_fix = None
        self.ultimo_nmea = None
        self.ultimo_byte = None
        self.bytes_recibidos = 0
        self.satelites = None
        self.hdop = None
        self.calidad = 0
        self.tipo_fix = None
        self.satelites_visibles = None
        self.satelites_en_uso = None
        self.pdop = None
        self.vdop = None
        self.fecha_hora_utc = None
        self.fecha_hora_fix_utc = None
        self.hora_utc = None
        self.tramas = 0
        self.checksum_invalidos = 0
        self.fix_reportado = False

    def feed(self, datos, ahora_ms):
        """Acepta fragmentos de UART, incluso lineas divididas entre lecturas."""
        if not datos:
            return
        self.ultimo_byte = ahora_ms
        self.bytes_recibidos += len(datos)
        self.buffer += datos
        # Evita consumir RAM con bytes ilegibles o sin fin de linea
        if len(self.buffer) > 1024 and b'\n' not in self.buffer:
            self.buffer = b''
            return
        while b'\n' in self.buffer:
            linea, self.buffer = self.buffer.split(b'\n', 1)
            if len(linea) <= 160:
                self._parsear(linea.strip(), ahora_ms)
        if len(self.buffer) > 1024:
            self.buffer = self.buffer[-160:]

    def _parsear(self, linea, ahora_ms):
        if not linea.startswith(b'$') or b'*' not in linea:
            return
        cuerpo, checksum = linea[1:].split(b'*', 1)
        if len(checksum) != 2 or any(c not in b'0123456789abcdefABCDEF' for c in checksum):
            self.checksum_invalidos += 1
            return
        try:
            esperado = int(checksum[:2], 16)
        except ValueError:
            return
        real = 0
        for byte in cuerpo:
            real ^= byte
        if real != esperado:
            self.checksum_invalidos += 1
            return
        # NMEA es ASCII. decode() sin argumentos tambien funciona en MicroPython.
        if any(c < 32 or c > 126 for c in cuerpo):
            return
        campos = cuerpo.decode().split(',')
        tipo = campos[0]
        if len(tipo) < 5 or tipo[:2] not in ('GP', 'GN'):
            return
        tipo = tipo[-3:]
        if tipo not in ('GGA', 'RMC', 'GSA', 'GSV'):
            return
        self.tramas += 1
        self.ultimo_nmea = ahora_ms
        if tipo in ('GGA', 'RMC'):
            # Una trama actual mal formada nunca debe rehabilitar el fix anterior.
            self.fix_reportado = False
        try:
            fecha_fix = None
            if tipo == 'GGA' and len(campos) > 8:
                self.hora_utc = campos[1] or self.hora_utc
                self.calidad = int(campos[6] or 0)
                self.satelites = int(campos[7] or 0)
                self.hdop = float(campos[8]) if campos[8] else None
                valido = self.calidad > 0
                lat = _coords(campos[2], campos[3], True)
                lon = _coords(campos[4], campos[5], False)
            elif tipo == 'RMC' and len(campos) > 6:
                self.hora_utc = campos[1] or self.hora_utc
                if len(campos) > 9:
                    fecha = _fecha_hora_utc(campos[9], campos[1])
                    if fecha:
                        self.fecha_hora_utc = fecha
                        fecha_fix = fecha
                valido = campos[2] == 'A'
                lat = _coords(campos[3], campos[4], True)
                lon = _coords(campos[5], campos[6], False)
            elif tipo == 'GSA' and len(campos) > 2:
                self.tipo_fix = int(campos[2] or 1)
                usados = [sat for sat in campos[3:15] if sat]
                self.satelites_en_uso = len(usados)
                self.pdop = float(campos[15]) if len(campos) > 15 and campos[15] else None
                if len(campos) > 16 and campos[16]:
                    self.hdop = float(campos[16])
                self.vdop = float(campos[17]) if len(campos) > 17 and campos[17] else None
                if self.tipo_fix <= 1:
                    self.fix_reportado = False
                return
            elif tipo == 'GSV' and len(campos) > 3:
                self.satelites_visibles = int(campos[3] or 0)
                return
            else:
                return
            self.fix_reportado = bool(valido and lat is not None and lon is not None)
            if self.fix_reportado:
                self.latitud = lat
                self.longitud = lon
                self.ultimo_fix = ahora_ms
                self.fecha_hora_fix_utc = fecha_fix
        except (ValueError, TypeError, IndexError):
            return

    def estado(self, ahora_ms):
        edad = _diff(ahora_ms, self.ultimo_fix) if self.ultimo_fix is not None else None
        nmea_edad = _diff(ahora_ms, self.ultimo_nmea) if self.ultimo_nmea is not None else None
        byte_edad = _diff(ahora_ms, self.ultimo_byte) if self.ultimo_byte is not None else None
        recibe_uart = byte_edad is not None and 0 <= byte_edad < 5000
        recibe_nmea = nmea_edad is not None and 0 <= nmea_edad < 5000
        # Un RMC valido anterior no debe convertirse en posicion presente indefinidamente
        fix = bool(edad is not None and 0 <= edad <= self.vencimiento_ms
                   and recibe_nmea
                   and self.fix_reportado)
        if fix:
            nombre_estado = 'VALIDO'
        elif edad is not None and edad > self.vencimiento_ms:
            nombre_estado = 'CADUCADO'
        elif recibe_nmea:
            nombre_estado = 'SIN_FIX'
        else:
            nombre_estado = 'SIN_NMEA'
        return {
            'fix': fix,
            'estado': nombre_estado,
            'latitud': round(self.latitud, 6) if fix else None,
            'longitud': round(self.longitud, 6) if fix else None,
            'ultima_latitud': round(self.latitud, 6) if self.latitud is not None else None,
            'ultima_longitud': round(self.longitud, 6) if self.longitud is not None else None,
            'satelites': self.satelites,
            'hdop': self.hdop,
            'calidad': self.calidad,
            'tipo_fix': self.tipo_fix,
            'satelites_visibles': self.satelites_visibles,
            'satelites_en_uso': self.satelites_en_uso,
            'pdop': self.pdop,
            'vdop': self.vdop,
            'fecha_hora_utc': self.fecha_hora_utc,
            'fecha_hora_fix_utc': self.fecha_hora_fix_utc,
            'hora_utc': self.hora_utc,
            'edad_fix_seg': round(edad / 1000, 1) if edad is not None and edad >= 0 else None,
            'recibe_nmea': recibe_nmea,
            'recibe_uart': recibe_uart,
            'bytes_recibidos': self.bytes_recibidos,
            'estado_receptor': ('UART_SIN_DATOS' if not recibe_uart else
                                'UART_DATOS_SIN_NMEA' if not recibe_nmea else
                                'FIX_VALIDO' if nombre_estado == 'VALIDO' else
                                'FIX_CADUCADO' if nombre_estado == 'CADUCADO' else
                                'BUSCANDO_SATELITES'),
            'tramas': self.tramas,
            'checksum_invalidos': self.checksum_invalidos,
        }

    def ubicacion(self, ahora_ms):
        estado = self.estado(ahora_ms)
        if estado['fix']:
            return '{:.6f}, {:.6f}'.format(estado['latitud'], estado['longitud'])
        return 'Esperando fix GPS...'
