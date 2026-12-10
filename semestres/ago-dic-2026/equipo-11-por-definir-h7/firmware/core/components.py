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
# Archivo: firmware/core/components.py

"""Composición según configuración, separada del ciclo de vida genérico."""

import config


def register_components(application):
    """Devuelve runtime MQTT o bomba local; construir no activa salidas."""
    if config.MQTT_ENABLED:
        return register_remote_components(application)
    if config.PUMP_ENABLED and config.MOTORS_ENABLED:
        if config.PUMP_RELAY_PIN in (
                config.MOTOR_LEFT_FORWARD_PIN, config.MOTOR_LEFT_REVERSE_PIN,
                config.MOTOR_RIGHT_FORWARD_PIN, config.MOTOR_RIGHT_REVERSE_PIN):
            raise ValueError("La bomba y los motores no pueden compartir GPIO")
    pump = None
    if config.PUMP_ENABLED:
        from hal.pump_relay import PumpRelay
        pump = PumpRelay(
            pin=config.PUMP_RELAY_PIN,
            active_low=config.PUMP_RELAY_ACTIVE_LOW,
            max_on_ms=config.PUMP_MAX_ON_MS)
        application.register(pump)
    register_motors(application)
    register_servo(application)
    register_ultrasonics(application)
    register_imu(application)
    register_gps(application)
    register_optical_level(application)
    return pump  # Conservar la interfaz existente de la bomba.


def register_remote_components(application):
    """Composición remota; servo sólo con bypass manual explícito."""
    from core.mqtt.runtime import MQTTRuntime
    if config.PUMP_ENABLED and config.MOTORS_ENABLED and config.PUMP_RELAY_PIN in (
            config.MOTOR_LEFT_FORWARD_PIN, config.MOTOR_LEFT_REVERSE_PIN,
            config.MOTOR_RIGHT_FORWARD_PIN, config.MOTOR_RIGHT_REVERSE_PIN):
        raise ValueError("La bomba y los motores no pueden compartir GPIO")
    pump = None
    if config.PUMP_ENABLED:
        from hal.pump_relay import PumpRelay
        pump = PumpRelay(config.PUMP_RELAY_PIN, config.PUMP_RELAY_ACTIVE_LOW,
                         config.PUMP_MAX_ON_MS)
    servo = None
    if config.SERVO_ENABLED and config.SERVO_CALIBRATION_BYPASS:
        validate_servo_pins()
        servo = create_servo()
    runtime = MQTTRuntime(
        motors=create_motor_driver() if config.MOTORS_ENABLED else None,
        pump=pump, ultrasonics=create_ultrasonics(),
        imu=create_imu() if config.IMU_ENABLED else None, servo=servo,
        gps=create_gps() if config.GPS_ENABLED else None,
        optical_level=create_optical_level() if config.OPTICAL_LEVEL_ENABLED else None)
    application.register(runtime)
    return runtime


def create_motor_driver():
    """Construir sin tocar hardware; compartido con el diagnóstico manual."""
    from hal.motor_driver import MotorDriver
    return MotorDriver(
        left_forward_pin=config.MOTOR_LEFT_FORWARD_PIN,
        left_reverse_pin=config.MOTOR_LEFT_REVERSE_PIN,
        right_forward_pin=config.MOTOR_RIGHT_FORWARD_PIN,
        right_reverse_pin=config.MOTOR_RIGHT_REVERSE_PIN,
        frequency_hz=config.MOTOR_PWM_FREQUENCY_HZ,
        default_speed=config.MOTOR_DEFAULT_SPEED,
        max_speed=config.MOTOR_MAX_SPEED,
        left_inverted=config.MOTOR_LEFT_INVERTED,
        right_inverted=config.MOTOR_RIGHT_INVERTED,
        reverse_deadtime_ms=config.MOTOR_REVERSE_DEADTIME_MS,
        command_timeout_ms=config.MOTOR_COMMAND_TIMEOUT_MS)


def register_motors(application):
    """Devuelve el controlador para futuros consumidores de comandos."""
    if not config.MOTORS_ENABLED:
        return None
    motors = create_motor_driver()
    application.register(motors)
    return motors


def create_servo():
    """Construcción sin GPIO/PWM; configuración compartida con diagnóstico."""
    from hal.servo import Servo
    return Servo(
        pin=config.SERVO_PIN,
        frequency_hz=config.SERVO_PWM_FREQUENCY_HZ,
        min_pulse_us=config.SERVO_MIN_PULSE_US,
        max_pulse_us=config.SERVO_MAX_PULSE_US,
        min_angle=config.SERVO_MIN_ANGLE,
        max_angle=config.SERVO_MAX_ANGLE,
        center_angle=config.SERVO_CENTER_ANGLE,
        open_angle=config.SERVO_OPEN_ANGLE,
        closed_angle=config.SERVO_CLOSED_ANGLE,
        initial_angle=config.SERVO_INITIAL_ANGLE)


def register_servo(application):
    """Registrar al final; devuelve la instancia para futuros consumidores."""
    if not config.SERVO_ENABLED:
        return None
    validate_servo_pins()
    servo = create_servo()
    application.register(servo)
    return servo


def validate_servo_pins():
    """Validar colisiones tanto en composición local como en modo remoto."""
    if config.SERVO_PIN is not None:
        if config.PUMP_ENABLED and config.SERVO_PIN == config.PUMP_RELAY_PIN:
            raise ValueError("El servo y la bomba no pueden compartir GPIO")
        if config.MOTORS_ENABLED and config.SERVO_PIN in (
                config.MOTOR_LEFT_FORWARD_PIN, config.MOTOR_LEFT_REVERSE_PIN,
                config.MOTOR_RIGHT_FORWARD_PIN, config.MOTOR_RIGHT_REVERSE_PIN):
            raise ValueError("El servo y los motores no pueden compartir GPIO")


def create_ultrasonics(front_enabled=None, tank_enabled=None):
    """Construir el conjunto; selección explícita solo para diagnóstico manual."""
    if front_enabled is None:
        front_enabled = config.ULTRASONIC_FRONT_ENABLED
    if tank_enabled is None:
        tank_enabled = config.ULTRASONIC_TANK_ENABLED
    if not front_enabled and not tank_enabled:
        return None
    from hal.ultrasonic import UltrasonicSensor, UltrasonicCoordinator
    # Reservar los GPIO ya asignados, incluso con actuadores deshabilitados:
    # habilitarlos posteriormente no debe crear un conflicto oculto de cableado.
    reserved = (config.PUMP_RELAY_PIN, config.SERVO_PIN,
                config.MOTOR_LEFT_FORWARD_PIN, config.MOTOR_LEFT_REVERSE_PIN,
                config.MOTOR_RIGHT_FORWARD_PIN, config.MOTOR_RIGHT_REVERSE_PIN)
    selected = []
    for enabled, trigger, echo in (
            (front_enabled, config.ULTRASONIC_FRONT_TRIGGER_PIN,
             config.ULTRASONIC_FRONT_ECHO_PIN),
            (tank_enabled, config.ULTRASONIC_TANK_TRIGGER_PIN,
             config.ULTRASONIC_TANK_ECHO_PIN)):
        if not enabled:
            selected.append(None)
            continue
        for pin in (trigger, echo):
            if pin is not None and pin in reserved:
                raise ValueError("GPIO ultrasónico reservado por un actuador")
        selected.append(UltrasonicSensor(
            trigger, echo, echo_timeout_us=config.ULTRASONIC_ECHO_TIMEOUT_US,
            interval_ms=config.ULTRASONIC_INTERVAL_MS,
            min_distance_cm=config.ULTRASONIC_MIN_DISTANCE_CM,
            max_distance_cm=config.ULTRASONIC_MAX_DISTANCE_CM))
    return UltrasonicCoordinator(
        front_sensor=selected[0], tank_sensor=selected[1],
        min_trigger_interval_ms=config.ULTRASONIC_MIN_TRIGGER_INTERVAL_MS,
        empty_distance_cm=config.TANK_EMPTY_DISTANCE_CM if tank_enabled else None,
        full_distance_cm=config.TANK_FULL_DISTANCE_CM if tank_enabled else None)


def register_ultrasonics(application):
    """Devuelve el coordinador consultable; registrar una sola vez por App."""
    sensors = create_ultrasonics()
    if sensors is not None:
        application.register(sensors)
    return sensors


def create_imu(bus=None):
    """Construir sin activar I2C; bus externo permanece propiedad del llamador."""
    from hal.imu import IMUSensor
    reserved = (config.PUMP_RELAY_PIN, config.SERVO_PIN,
                config.MOTOR_LEFT_FORWARD_PIN, config.MOTOR_LEFT_REVERSE_PIN,
                config.MOTOR_RIGHT_FORWARD_PIN, config.MOTOR_RIGHT_REVERSE_PIN,
                config.ULTRASONIC_FRONT_TRIGGER_PIN, config.ULTRASONIC_FRONT_ECHO_PIN,
                config.ULTRASONIC_TANK_TRIGGER_PIN, config.ULTRASONIC_TANK_ECHO_PIN)
    for pin in (config.IMU_SDA_PIN, config.IMU_SCL_PIN):
        if pin is not None and pin in reserved:
            raise ValueError("GPIO I2C reservado por otro componente")
    return IMUSensor(
        sda_pin=config.IMU_SDA_PIN, scl_pin=config.IMU_SCL_PIN,
        frequency_hz=config.IMU_I2C_FREQUENCY_HZ, address=config.IMU_I2C_ADDRESS,
        expected_who_am_i=config.IMU_WHO_AM_I,
        i2c_timeout_us=config.IMU_I2C_TIMEOUT_US, i2c_attempts=config.IMU_I2C_ATTEMPTS,
        sample_interval_ms=config.IMU_SAMPLE_INTERVAL_MS,
        accel_range_g=config.IMU_ACCEL_RANGE_G, gyro_range_dps=config.IMU_GYRO_RANGE_DPS,
        axis_map=config.IMU_AXIS_MAP,
        calibration_samples=config.IMU_GYRO_CALIBRATION_SAMPLES,
        calibration_interval_ms=config.IMU_GYRO_CALIBRATION_INTERVAL_MS,
        calibration_min_valid_percent=config.IMU_GYRO_CALIBRATION_MIN_VALID_PERCENT,
        bus=bus)


def register_imu(application, bus=None):
    """Devuelve IMU consultable, o None si está deshabilitada."""
    if not config.IMU_ENABLED:
        return None
    imu = create_imu(bus=bus)
    application.register(imu)
    return imu


def create_gps(uart=None):
    """Construir sin activar UART; el puerto inyectado pertenece al llamador."""
    from hal.gps import GPSSensor
    reserved = (config.PUMP_RELAY_PIN, config.SERVO_PIN,
                config.MOTOR_LEFT_FORWARD_PIN, config.MOTOR_LEFT_REVERSE_PIN,
                config.MOTOR_RIGHT_FORWARD_PIN, config.MOTOR_RIGHT_REVERSE_PIN,
                config.ULTRASONIC_FRONT_TRIGGER_PIN, config.ULTRASONIC_FRONT_ECHO_PIN,
                config.ULTRASONIC_TANK_TRIGGER_PIN, config.ULTRASONIC_TANK_ECHO_PIN,
                config.IMU_SDA_PIN, config.IMU_SCL_PIN)
    for pin in (config.GPS_RX_PIN, config.GPS_TX_PIN):
        if pin is not None and pin in reserved:
            raise ValueError("GPIO GPS reservado por otro componente")
    return GPSSensor(rx_pin=config.GPS_RX_PIN, tx_pin=config.GPS_TX_PIN, uart_id=config.GPS_UART_ID,
                     baudrate=config.GPS_BAUDRATE,
                     max_bytes_per_update=config.GPS_MAX_BYTES_PER_UPDATE,
                     max_sentence_bytes=config.GPS_MAX_SENTENCE_BYTES, uart=uart)


def register_gps(application, uart=None):
    if not config.GPS_ENABLED:
        return None
    gps = create_gps(uart)
    application.register(gps)
    return gps


def create_optical_level(adc=None):
    """Sensor de tanque sin iniciar ADC; no compartir GPIO con otros módulos."""
    from hal.optical_level import OpticalLevelSensor
    if config.ULTRASONIC_TANK_ENABLED:
        raise ValueError("Seleccionar un solo sensor de nivel del tanque")
    reserved = (config.PUMP_RELAY_PIN, config.SERVO_PIN,
                config.MOTOR_LEFT_FORWARD_PIN, config.MOTOR_LEFT_REVERSE_PIN,
                config.MOTOR_RIGHT_FORWARD_PIN, config.MOTOR_RIGHT_REVERSE_PIN,
                config.ULTRASONIC_FRONT_TRIGGER_PIN, config.ULTRASONIC_FRONT_ECHO_PIN,
                config.ULTRASONIC_TANK_TRIGGER_PIN, config.ULTRASONIC_TANK_ECHO_PIN,
                config.IMU_SDA_PIN, config.IMU_SCL_PIN, config.GPS_RX_PIN, config.GPS_TX_PIN)
    if config.OPTICAL_LEVEL_ADC_PIN in reserved:
        raise ValueError("GPIO óptico reservado por otro componente")
    return OpticalLevelSensor(
        config.OPTICAL_LEVEL_ADC_PIN, interval_ms=config.OPTICAL_LEVEL_INTERVAL_MS,
        samples=config.OPTICAL_LEVEL_SAMPLES, sample_gap_ms=config.OPTICAL_LEVEL_SAMPLE_GAP_MS,
        warmup_ms=config.OPTICAL_LEVEL_WARMUP_MS,
        voltage_scale=config.OPTICAL_LEVEL_VOLTAGE_SCALE,
        empty_distance_cm=config.TANK_EMPTY_DISTANCE_CM,
        full_distance_cm=config.TANK_FULL_DISTANCE_CM, adc=adc)


def register_optical_level(application, adc=None):
    if not config.OPTICAL_LEVEL_ENABLED:
        return None
    sensor = create_optical_level(adc)
    application.register(sensor)
    return sensor
