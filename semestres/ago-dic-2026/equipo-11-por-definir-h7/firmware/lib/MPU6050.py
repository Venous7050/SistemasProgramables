"""Biblioteca MPU6050 de referencia, con errores explícitos y bus compartible.

Las APIs de ejes, rangos, temperatura y read_angle se conservan. Los errores
I2C ahora se propagan en vez de fabricar NaN. read_angle devuelve radianes.
"""

from math import sqrt, atan2

_GRAVITY_MS2 = 9.80665


# =========================================================
# ESCALAS DEL ACELEROMETRO
# =========================================================

_ACC_SCLR_2G = 16384.0
_ACC_SCLR_4G = 8192.0
_ACC_SCLR_8G = 4096.0
_ACC_SCLR_16G = 2048.0


# =========================================================
# ESCALAS DEL GIROSCOPIO
# =========================================================

_GYR_SCLR_250DEG = 131.0
_GYR_SCLR_500DEG = 65.5
_GYR_SCLR_1000DEG = 32.8
_GYR_SCLR_2000DEG = 16.4


# =========================================================
# RANGOS DEL ACELEROMETRO
# =========================================================

_ACC_RNG_2G = 0x00
_ACC_RNG_4G = 0x08
_ACC_RNG_8G = 0x10
_ACC_RNG_16G = 0x18


# =========================================================
# RANGOS DEL GIROSCOPIO
# =========================================================

_GYR_RNG_250DEG = 0x00
_GYR_RNG_500DEG = 0x08
_GYR_RNG_1000DEG = 0x10
_GYR_RNG_2000DEG = 0x18


# =========================================================
# REGISTROS MPU6050
# =========================================================

_PWR_MGMT_1 = 0x6B

_ACCEL_XOUT0 = 0x3B

_TEMP_OUT0 = 0x41

_GYRO_XOUT0 = 0x43

_ACCEL_CONFIG = 0x1C

_GYRO_CONFIG = 0x1B


_WHO_AM_I = 0x75
_MPU6050_ADDRESS = 0x68
_maxFails = 3
ACCEL_RANGES = {
    2: (_ACC_RNG_2G, _ACC_SCLR_2G), 4: (_ACC_RNG_4G, _ACC_SCLR_4G),
    8: (_ACC_RNG_8G, _ACC_SCLR_8G), 16: (_ACC_RNG_16G, _ACC_SCLR_16G),
}
GYRO_RANGES = {
    250: (_GYR_RNG_250DEG, _GYR_SCLR_250DEG),
    500: (_GYR_RNG_500DEG, _GYR_SCLR_500DEG),
    1000: (_GYR_RNG_1000DEG, _GYR_SCLR_1000DEG),
    2000: (_GYR_RNG_2000DEG, _GYR_SCLR_2000DEG),
}


def signedIntFromBytes(x, endian="big"):
    if len(x) != 2 or endian not in ("big", "little"):
        raise ValueError("Se requieren dos bytes y endian big/little")
    y = (x[0] << 8 | x[1]) if endian == "big" else (x[1] << 8 | x[0])
    return y - 65536 if y >= 32768 else y


class MPU6050:
    def __init__(self, bus=None, freq=400000, sda=None, scl=None,
                 addr=_MPU6050_ADDRESS, attempts=_maxFails, sleep_ms=None,
                 bus_factory=None, pin_factory=None, timeout_us=10000, expected_who_am_i=0x68):
        if type(addr) is not int or addr not in (0x68, 0x69):
            raise ValueError("Dirección MPU6050 debe ser 0x68 o 0x69")
        if type(attempts) is not int or not 1 <= attempts <= 3:
            raise ValueError("Usar entre 1 y 3 intentos I2C")
        if type(expected_who_am_i) is not int or not 0 <= expected_who_am_i <= 255:
            raise ValueError("Identificador WHO_AM_I debe ser un byte")
        self.addr = addr
        self._attempts = attempts
        self._failCount = 0
        self._terminatingFailCount = 0
        self._owns_bus = bus is None
        self.i2c = bus
        if sleep_ms is None:
            from core.clock import sleep_ms
        try:
            if self.i2c is None:
                if sda is None or scl is None:
                    raise ValueError("Proporcionar bus o SDA/SCL")
                if bus_factory is None or pin_factory is None:
                    from machine import Pin, SoftI2C
                    pin_factory = pin_factory or Pin
                    bus_factory = bus_factory or SoftI2C
                sda = pin_factory(sda) if isinstance(sda, int) else sda
                scl = pin_factory(scl) if isinstance(scl, int) else scl
                self.i2c = bus_factory(sda=sda, scl=scl, freq=freq, timeout=timeout_us)
            self.detected_addresses = tuple(self._call(self.i2c.scan))
            if self.addr not in self.detected_addresses:
                addresses = ["0x{:02X}".format(value) for value in self.detected_addresses]
                raise OSError("MPU6050 no detectado en 0x{:02X}. Escaneo I2C = {}"
                              .format(addr, addresses))
            self.who_am_i = self._read_bytes(_WHO_AM_I, 1)[0]
            # AD0 cambia la dirección del bus, no el valor WHO_AM_I.
            if self.who_am_i != expected_who_am_i:
                raise ValueError("WHO_AM_I inesperado: 0x{:02X}".format(self.who_am_i))
            self._write_byte(_PWR_MGMT_1, 0x00)
            sleep_ms(100)  # Solo arranque; estabilización conservada de la referencia.
            if self._read_bytes(_PWR_MGMT_1, 1)[0] & 0x40:
                raise OSError("MPU6050 permanece en sleep")
            self._accel_range = self.get_accel_range(raw=True) & 0x18
            self._gyro_range = self.get_gyro_range(raw=True) & 0x18
        except BaseException:
            try:
                self.deinit()
            except BaseException:
                pass
            raise

    def _call(self, operation, *args):
        for attempt in range(self._attempts):
            try:
                return operation(*args)
            except OSError:
                self._failCount += 1
                if attempt + 1 == self._attempts:
                    self._terminatingFailCount += 1
                    raise
        # No sleeps entre intentos; cada transferencia sigue siendo bloqueante.

    def _read_bytes(self, register, count):
        data = self._call(self.i2c.readfrom_mem, self.addr, register, count)
        if len(data) != count:
            raise OSError("Lectura I2C incompleta")
        return data

    def _write_byte(self, register, value):
        self._call(self.i2c.writeto_mem, self.addr, register, bytes([value]))

    def _readData(self, register):
        data = self._read_bytes(register, 6)
        return {axis: signedIntFromBytes(data[index:index + 2])
                for axis, index in (("x", 0), ("y", 2), ("z", 4))}

    def _range(self, register, ranges, raw):
        value = self._read_bytes(register, 1)[0]
        if raw:
            return value
        code = value & 0x18
        for magnitude, (bits, scale) in ranges.items():
            if code == bits:
                return magnitude
        raise ValueError("Rango desconocido")

    def _set_range(self, register, code):
        if type(code) is not int or code not in (0, 8, 16, 24):
            raise ValueError("Usar código de rango 0x00/08/10/18")
        current = self._read_bytes(register, 1)[0]
        self._write_byte(register, (current & ~0x18) | code)
        if self._read_bytes(register, 1)[0] & 0x18 != code:
            raise OSError("Rango I2C no coincide con lo escrito")
        return code

    def set_accel_range(self, accel_range):
        self._accel_range = self._set_range(_ACCEL_CONFIG, accel_range)

    def get_accel_range(self, raw=False):
        return self._range(_ACCEL_CONFIG, ACCEL_RANGES, raw)

    def set_gyro_range(self, gyro_range):
        self._gyro_range = self._set_range(_GYRO_CONFIG, gyro_range)

    def get_gyro_range(self, raw=False):
        return self._range(_GYRO_CONFIG, GYRO_RANGES, raw)

    def _scale(self, code, ranges):
        for bits, scale in ranges.values():
            if code == bits:
                return scale
        raise ValueError("Código de escala inválido")

    def read_accel_data(self, g=False):
        data = self._readData(_ACCEL_XOUT0)
        scale = self._scale(self._accel_range, ACCEL_RANGES)
        factor = 1 if g else _GRAVITY_MS2
        return {axis: value / scale * factor for axis, value in data.items()}

    def read_accel_abs(self, g=False):
        data = self.read_accel_data(g)
        return sqrt(sum(value * value for value in data.values()))

    def read_gyro_data(self):
        data = self._readData(_GYRO_XOUT0)
        scale = self._scale(self._gyro_range, GYRO_RANGES)
        return {axis: value / scale for axis, value in data.items()}

    def read_temperature(self):
        return signedIntFromBytes(self._read_bytes(_TEMP_OUT0, 2)) / 340.0 + 36.53

    def read_angle(self):
        a = self.read_accel_data(g=True)
        return {"x": atan2(a["y"], a["z"]),
                "y": atan2(-a["x"], sqrt(a["y"] ** 2 + a["z"] ** 2))}

    def read_sample(self):
        """Una ráfaga de 14 bytes: accel (g), temperatura (C), gyro (deg/s)."""
        data = self._read_bytes(_ACCEL_XOUT0, 14)
        accel_scale = self._scale(self._accel_range, ACCEL_RANGES)
        gyro_scale = self._scale(self._gyro_range, GYRO_RANGES)
        accel = {axis: signedIntFromBytes(data[index:index + 2]) / accel_scale
                 for axis, index in (("x", 0), ("y", 2), ("z", 4))}
        gyro = {axis: signedIntFromBytes(data[index:index + 2]) / gyro_scale
                for axis, index in (("x", 8), ("y", 10), ("z", 12))}
        return {"accel": accel, "gyro": gyro,
                "temperature": signedIntFromBytes(data[6:8]) / 340.0 + 36.53}

    def deinit(self):
        # No escribir sleep: un bus/dispositivo externo puede tener otros usuarios.
        if self._owns_bus and self.i2c is not None:
            release = getattr(self.i2c, "deinit", None)
            if release is not None:
                release()
            self.i2c = None
