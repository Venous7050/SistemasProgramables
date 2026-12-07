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
# Archivo: firmware/tests/unit/test_imu.py

"""MPU6050 local con registros I2C simulados, sin importar machine."""

import math
import runpy
from pathlib import Path
import unittest
from unittest.mock import patch

import config
from app import App
from core import states
from core.components import create_imu, register_imu, register_components
from hal.imu import IMUSensor
from lib.MPU6050 import MPU6050, signedIntFromBytes, ACCEL_RANGES, GYRO_RANGES


class Clock:
    PERIOD = 65536

    def __init__(self):
        self.now = 0
        self.sleeps = []

    def ticks_ms(self):
        return self.now % self.PERIOD

    def ticks_add(self, value, delta):
        return (value + delta) % self.PERIOD

    def ticks_diff(self, a, b):
        half = self.PERIOD // 2
        return (a - b + half) % self.PERIOD - half

    def sleep_ms(self, duration):
        self.sleeps.append(duration)
        self.now += duration


class Bus:
    def __init__(self, address=0x68):
        self.address = address
        self.registers = bytearray(128)
        self.registers[0x75] = 0x68
        self.registers[0x6B] = 0x40
        self.reads = []
        self.writes = []
        self.fail_reads = 0
        self.fail_writes = 0
        self.ignore_ranges = False
        self.closed = False
        self.scan_addresses = [address]
        self.short_read = False
        self.set_sample()

    def scan(self):
        return self.scan_addresses

    def set_sample(self, values=(0, 0, 16384, 340, 131, -262, 0)):
        data = bytearray()
        for value in values:
            data.extend((value & 65535).to_bytes(2, "big"))
        self.registers[0x3B:0x49] = data

    def readfrom_mem(self, address, register, count):
        self.reads.append((address, register, count))
        if self.fail_reads:
            self.fail_reads -= 1
            raise OSError("I2C read")
        if address != self.address:
            raise OSError("NACK")
        data = bytes(self.registers[register:register + count])
        return data[:-1] if self.short_read else data

    def writeto_mem(self, address, register, data):
        self.writes.append((address, register, bytes(data)))
        if self.fail_writes:
            self.fail_writes -= 1
            raise OSError("I2C write")
        if not (self.ignore_ranges and register in (0x1B, 0x1C)):
            self.registers[register:register + len(data)] = data

    def deinit(self):
        self.closed = True


class IMUTests(unittest.TestCase):
    def setUp(self):
        self.bus = Bus()
        self.clock = Clock()
        self.created = []
        self.pins = []

        def pins(number):
            self.pins.append(number)
            return number

        def factory(**kwargs):
            self.created.append(kwargs)
            return self.bus
        self.pin_factory = pins
        self.bus_factory = factory
        for module in ("app.log", "hal.imu.log"):
            logging = patch(module)
            logging.start()
            self.addCleanup(logging.stop)

    def imu(self, **overrides):
        args = dict(bus=self.bus, clock=self.clock, sleep=self.clock.sleep_ms)
        args.update(overrides)
        return IMUSensor(**args)

    def library(self, **overrides):
        args = dict(bus=self.bus, sleep_ms=self.clock.sleep_ms)
        args.update(overrides)
        return MPU6050(**args)

    def test_signed_16_bit_edges_and_endianness(self):
        for raw, expected in ((b'\x00\x00', 0), (b'\x7f\xff', 32767),
                              (b'\x80\x00', -32768), (b'\xff\xff', -1)):
            self.assertEqual(signedIntFromBytes(raw), expected)
            self.assertEqual(signedIntFromBytes(raw[::-1], "little"), expected)
        with self.assertRaises(ValueError):
            signedIntFromBytes(b'\x00')

    def test_initialization_address_identity_and_no_automatic_calibration(self):
        imu = self.imu()
        self.assertEqual(self.bus.reads, [])
        imu.init()
        imu.init()
        self.assertEqual(imu.detected_addresses, (0x68,))
        self.assertEqual(imu.who_am_i, 0x68)
        self.assertEqual(self.bus.registers[0x6B], 0)
        self.assertEqual(imu.gyro_offsets, dict(x=0, y=0, z=0))
        self.assertFalse(any(count == 14 for _, _, count in self.bus.reads))
        self.assertEqual(self.clock.sleeps, [100])

    def test_configured_identity_72_uses_i2c_address_68(self):
        self.bus.registers[0x75] = 0x72
        imu = self.imu(expected_who_am_i=0x72)
        imu.init()
        self.assertEqual(imu.who_am_i, 0x72)
        self.assertTrue(all(address == 0x68 for address, _, _ in self.bus.reads))
        self.assertIsNotNone(imu.read())

    def test_composition_passes_configured_identity(self):
        with patch("hal.imu.IMUSensor") as factory:
            create_imu(bus=self.bus)
            self.assertEqual(factory.call_args.kwargs["expected_who_am_i"], config.IMU_WHO_AM_I)
            self.assertEqual(factory.call_args.kwargs["address"], 0x68)

    def test_ad0_high_changes_bus_address_not_who_am_i(self):
        self.bus.address = 0x69
        self.bus.scan_addresses = [0x69]
        imu = self.imu(address=0x69)
        imu.init()
        self.assertEqual(imu.who_am_i, 0x68)
        self.assertTrue(all(address == 0x69 for address, _, _ in self.bus.reads))

    def test_absent_and_wrong_identity_are_clear_errors(self):
        self.bus.scan_addresses = []
        with self.assertRaisesRegex(OSError, r"Escaneo I2C = \[\]"):
            self.imu().init()
        self.bus.scan_addresses = [0x69]
        with self.assertRaisesRegex(OSError, r"Escaneo I2C = \['0x69'\]"):
            self.imu().init()
        self.assertEqual(self.bus.reads, [])
        self.bus.scan_addresses = [0x68]
        self.bus.registers[0x75] = 0x70
        with self.assertRaises(ValueError):
            self.imu().init()
        self.assertFalse(self.bus.closed)  # Externo, incluso tras fallo.

    def test_config_register_masks_preserve_unrelated_bits_and_verify(self):
        self.bus.registers[0x1C] = 0xE7
        self.bus.registers[0x1B] = 0xA5
        driver = self.library()
        driver.set_accel_range(0x10)
        driver.set_gyro_range(0x08)
        self.assertEqual(self.bus.registers[0x1C], 0xF7)
        self.assertEqual(self.bus.registers[0x1B], 0xAD)
        self.assertEqual(driver.get_accel_range(), 8)
        self.assertEqual(driver.get_gyro_range(), 500)
        self.bus.ignore_ranges = True
        with self.assertRaises(OSError):
            driver.set_accel_range(0)
        with self.assertRaises(ValueError):
            driver.set_gyro_range(250)

    def test_accelerometer_and_gyro_all_scales_and_legacy_units(self):
        driver = self.library()
        self.bus.set_sample((16384, -8192, 4096, 0, 1310, -1310, 0))
        for magnitude, (bits, scale) in ACCEL_RANGES.items():
            driver.set_accel_range(bits)
            self.assertEqual(driver.get_accel_range(), magnitude)
            self.assertAlmostEqual(driver.read_accel_data(g=True)["x"], 16384 / scale)
            self.assertAlmostEqual(driver.read_accel_data()["x"], 16384 / scale * 9.80665)
        for magnitude, (bits, scale) in GYRO_RANGES.items():
            driver.set_gyro_range(bits)
            self.assertEqual(driver.get_gyro_range(), magnitude)
            self.assertAlmostEqual(driver.read_gyro_data()["y"], -1310 / scale)

    def test_burst_temperature_and_angles_in_degrees(self):
        imu = self.imu()
        imu.init()
        self.bus.reads.clear()
        sample = imu.read()
        self.assertEqual(self.bus.reads, [(0x68, 0x3B, 14)])
        self.assertEqual(sample["accel"], dict(x=0, y=0, z=1))
        self.assertEqual(sample["gyro"], dict(x=1, y=-2, z=0))
        self.assertAlmostEqual(sample["temperature"], 37.53)
        self.assertEqual(sample["roll"], 0)
        self.assertEqual(sample["pitch"], 0)
        self.bus.set_sample((0, 8192, 8192, -340, 0, 0, 0))
        sample = imu.read()
        self.assertAlmostEqual(sample["roll"], 45)
        self.assertAlmostEqual(sample["temperature"], 35.53)
        self.bus.set_sample((-8192, 0, 8192, 0, 0, 0, 0))
        self.assertAlmostEqual(imu.read()["pitch"], 45)

    def test_legacy_angle_radians_and_correct_pitch_denominator(self):
        self.bus.set_sample((8192, 8192, 8192, 0, 0, 0, 0))
        driver = self.library()
        angles = driver.read_angle()
        self.assertAlmostEqual(angles["x"], math.pi / 4)
        self.assertAlmostEqual(angles["y"], math.atan2(-1, math.sqrt(2)))
        self.assertAlmostEqual(driver.read_accel_abs(g=True), math.sqrt(0.75))

    def test_transient_read_and_write_retries_have_no_sleep(self):
        driver = self.library()
        self.clock.sleeps.clear()
        self.bus.fail_reads = 2
        sample = driver.read_sample()
        self.assertEqual(sample["accel"]["z"], 1)
        self.assertEqual(driver._failCount, 2)
        self.bus.fail_writes = 2
        driver.set_gyro_range(0x08)
        self.assertEqual(driver._failCount, 4)
        self.assertEqual(self.clock.sleeps, [])

    def test_exhausted_retries_and_short_read_are_errors_not_nan(self):
        driver = self.library()
        self.bus.reads.clear()
        self.bus.fail_reads = 3
        with self.assertRaises(OSError):
            driver.read_sample()
        self.assertEqual(len(self.bus.reads), 3)
        self.assertEqual(driver._terminatingFailCount, 1)
        self.bus.short_read = True
        with self.assertRaises(OSError):
            driver.read_sample()

    def test_read_failure_keeps_last_valid_with_age_and_status(self):
        imu = self.imu()
        imu.init()
        sample = imu.read()
        timestamp = imu.last_valid_ms
        self.clock.now += 50
        self.bus.fail_reads = 3
        self.assertIsNone(imu.read())
        self.assertIs(imu.last_sample, sample)
        self.assertEqual(imu.last_valid_ms, timestamp)
        self.assertEqual(imu.age_ms(), 50)
        self.assertEqual(imu.last_status, imu.READ_ERROR)
        self.assertIn("I2C", imu.last_error)

    def test_periodic_update_and_wraparound(self):
        self.clock.now = 65400
        imu = self.imu()
        imu.init()  # +100 ms.
        imu.update()
        self.clock.now += 99
        self.assertIsNone(imu.update())
        self.assertEqual(imu.measurement_count, 1)
        self.assertEqual(imu.age_ms(), 99)
        self.clock.now += 1
        self.assertIsNotNone(imu.update())
        self.assertEqual(imu.measurement_count, 2)

    def test_axis_mapping_applies_to_both_vectors(self):
        self.bus.set_sample((8192, 4096, 16384, 0, 131, 262, 393))
        imu = self.imu(axis_map=(-2, 1, 3))
        imu.init()
        sample = imu.read()
        self.assertEqual(sample["accel"], dict(x=-0.25, y=0.5, z=1))
        self.assertEqual(sample["gyro"], dict(x=-2, y=1, z=3))

    def test_invalid_data_is_not_exposed_as_measurement(self):
        imu = self.imu()
        imu.init()
        for sample in ({"accel": {"x": float("nan"), "y": 0, "z": 1},
                        "gyro": dict(x=0, y=0, z=0), "temperature": 20},
                       {"accel": dict(x=0, y=0, z=0), "gyro": dict(x=0, y=0, z=0)},
                       {"accel": dict(x=0, y=0, z=1), "gyro": dict(x=0, y=0, z=0),
                        "temperature": float("inf")}, {}):
            with patch.object(imu._driver, "read_sample", return_value=sample):
                self.assertIsNone(imu.read())
                self.assertEqual(imu.last_status, imu.INVALID_DATA)
        self.assertIsNone(imu.last_sample)

    def test_configuration_validation_before_bus_creation(self):
        for changes in (dict(sda_pin=None), dict(scl_pin=21), dict(sda_pin=34),
                        dict(address=0x67), dict(frequency_hz=0), dict(i2c_attempts=4),
                        dict(accel_range_g=3), dict(gyro_range_dps=251),
                        dict(sample_interval_ms=32768), dict(axis_map=(1, 1, 3)),
                        dict(axis_map=(-1, 2, 3)), dict(axis_map=(0, 2, 3)),
                        dict(calibration_samples=0), dict(calibration_min_valid_percent=0)):
            args = dict(bus=None, sda_pin=21, scl_pin=22, pin_factory=self.pin_factory,
                        bus_factory=self.bus_factory)
            args.update(changes)
            with self.assertRaises(ValueError):
                self.imu(**args).init()
        self.assertEqual(self.created, [])

    def test_calibration_uses_raw_gyro_and_applies_offsets_only_after_success(self):
        imu = self.imu(calibration_samples=5)
        imu.init()
        offsets = imu.calibrate_gyro()
        self.assertEqual(offsets, dict(x=1, y=-2, z=0))
        self.assertEqual(imu.calibration_valid_samples, 5)
        self.assertEqual(imu.read()["gyro"], dict(x=0, y=0, z=0))
        self.assertEqual(imu.calibrate_gyro(samples=3), offsets)  # No suma offsets dos veces.
        self.assertIsNone(imu.last_sample)
        self.assertEqual(imu.last_status, imu.NEVER_READ)
        self.assertEqual(imu.gyro_offsets, offsets)

    def test_calibration_rejects_too_many_failures_and_preserves_old_offsets(self):
        imu = self.imu()
        imu.init()
        original = imu.calibrate_gyro(2)
        self.bus.fail_reads = 6
        with self.assertRaises(ValueError):
            imu.calibrate_gyro(5)
        self.assertEqual(imu.gyro_offsets, original)
        self.assertEqual(imu.calibration_valid_samples, 3)
        for invalid in (0, -1, True):
            with self.assertRaises(ValueError):
                imu.calibrate_gyro(invalid)

    def test_calibration_accepts_at_least_ninety_percent_valid(self):
        imu = self.imu()
        imu.init()
        self.bus.fail_reads = 3  # Un intento de muestra agotado, 9/10 válidos.
        self.assertEqual(imu.calibrate_gyro(10), dict(x=1, y=-2, z=0))
        self.assertEqual(imu.calibration_valid_samples, 9)

    def test_shared_bus_is_never_closed(self):
        imu = self.imu()
        imu.init()
        imu.deinit()
        imu.deinit()
        self.assertFalse(self.bus.closed)
        self.assertFalse(imu.is_initialized)
        with self.assertRaises(RuntimeError):
            imu.read()

    def test_owned_bus_constructed_once_and_released_even_after_init_failure(self):
        imu = self.imu(bus=None, sda_pin=21, scl_pin=22,
                       pin_factory=self.pin_factory, bus_factory=self.bus_factory)
        imu.init()
        imu.init()
        self.assertEqual(len(self.created), 1)
        self.assertEqual(self.created[0], dict(sda=21, scl=22, freq=100000, timeout=10000))
        imu.deinit()
        self.assertTrue(self.bus.closed)
        self.bus = Bus()
        self.bus.scan_addresses = []
        failed = self.imu(bus=None, sda_pin=21, scl_pin=22,
                          pin_factory=self.pin_factory, bus_factory=self.bus_factory)
        with self.assertRaises(OSError):
            failed.init()
        self.assertTrue(self.bus.closed)

    def test_owned_bus_close_failure_can_be_retried(self):
        imu = self.imu(bus=None, sda_pin=21, scl_pin=22,
                       pin_factory=self.pin_factory, bus_factory=self.bus_factory)
        imu.init()
        with patch.object(self.bus, "deinit", side_effect=OSError("release")):
            with self.assertRaises(OSError):
                imu.deinit()
        self.assertFalse(imu.is_initialized)
        imu.deinit()
        self.assertTrue(self.bus.closed)

    def test_library_can_own_bus_or_borrow_it(self):
        driver = MPU6050(sda=21, scl=22, bus_factory=self.bus_factory,
                         pin_factory=self.pin_factory, sleep_ms=self.clock.sleep_ms)
        driver.deinit()
        self.assertTrue(self.bus.closed)

    def test_disabled_registers_nothing_and_app_runs(self):
        with patch.object(config, "IMU_ENABLED", False), \
                patch("hal.imu.IMUSensor") as factory:
            app = App(0)
            self.assertIsNone(register_imu(app))
            register_components(app)
            app.run(max_cycles=2)
            factory.assert_not_called()
        self.assertEqual(app.state, states.STOPPED)

    def test_enabled_registration_and_recoverable_read_error_with_app(self):
        imu = self.imu()
        with patch.object(config, "IMU_ENABLED", True), \
                patch("hal.imu.IMUSensor", return_value=imu) as factory:
            app = App(0)
            self.assertIs(register_imu(app, bus=self.bus), imu)
            self.assertIs(factory.call_args.kwargs["bus"], self.bus)
            app.setup()
            self.bus.fail_reads = 3
            app.step()
            self.assertEqual(app.state, states.READY)
            self.assertEqual(imu.last_status, imu.READ_ERROR)
            self.clock.now += 100
            app.step()
            self.assertEqual(imu.last_status, imu.OK)
            app.shutdown()
            self.assertFalse(self.bus.closed)

    def test_gpio_conflicts_rejected_in_composition(self):
        with patch.object(config, "IMU_SDA_PIN", config.SERVO_PIN):
            with self.assertRaises(ValueError):
                create_imu()
        with patch.object(config, "IMU_SDA_PIN", config.ULTRASONIC_FRONT_TRIGGER_PIN):
            with self.assertRaises(ValueError):
                create_imu()

    def test_manual_script_inert_and_disabled_test_refused(self):
        path = Path(__file__).parents[1] / "test_imu.py"
        with patch("core.components.create_imu") as factory:
            script = runpy.run_path(str(path), run_name="manual_imu")
            factory.assert_not_called()
            with patch.object(config, "IMU_TEST_ENABLED", False):
                with self.assertRaises(ValueError):
                    script["main"]()
            factory.assert_not_called()

    def test_manual_calibration_requires_confirmation_and_closes_on_interrupt(self):
        path = Path(__file__).parents[1] / "test_imu.py"
        imu = self.imu()
        with patch.object(config, "IMU_TEST_ENABLED", True), \
                patch.object(config, "IMU_ENABLED", False), patch("builtins.print"), \
                patch("core.components.create_imu", return_value=imu), \
                patch("builtins.input", side_effect=["D", "NO", KeyboardInterrupt]), \
                patch.object(imu, "calibrate_gyro") as calibrate:
            script = runpy.run_path(str(path), run_name="manual_imu")
            script["main"]()
            calibrate.assert_not_called()
        self.assertFalse(imu.is_initialized)
        self.assertFalse(self.bus.closed)


if __name__ == "__main__":
    unittest.main()
