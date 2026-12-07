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
# Archivo: firmware/config.py

"""Única fuente de valores de configuración de NAUTILUS."""

LOOP_INTERVAL_MS = 50
DIAGNOSTIC_INTERVAL_MS = 1000  # Reservado; no activa diagnósticos.

PUMP_ENABLED = True
PUMP_RELAY_PIN = 27  # ESP32 DevKitC V4: IO27, entrada IN del módulo de relé.
PUMP_RELAY_ACTIVE_LOW = True  # Provisional: verificar el módulo.
PUMP_MAX_ON_MS = 5000

# Permiso independiente de PUMP_ENABLED, solo para tests/test_pump.py.
PUMP_TEST_ENABLED = True
PUMP_TEST_ON_MS = 1000

# Puente H provisional: cuatro entradas PWM activas en HIGH; ambas LOW = paro.
# Confirmar la tabla eléctrica del módulo antes de conectar/habilitar.
MOTORS_ENABLED = True
# ESP32 DevKitC V4: salidas PWM; GPIO27 reservado para la bomba.
MOTOR_LEFT_FORWARD_PIN = 26
MOTOR_LEFT_REVERSE_PIN = 25
MOTOR_RIGHT_FORWARD_PIN = 32
MOTOR_RIGHT_REVERSE_PIN = 33
MOTOR_PWM_FREQUENCY_HZ = 1000
MOTOR_DEFAULT_SPEED = 30
MOTOR_MAX_SPEED = 100
MOTOR_LEFT_INVERTED = False
MOTOR_RIGHT_INVERTED = False
MOTOR_REVERSE_DEADTIME_MS = 100
MOTOR_COMMAND_TIMEOUT_MS = 2000

# Diagnóstico manual independiente; cada caso pide además confirmación.
MOTORS_TEST_ENABLED = False

# SG90: calibrar sin asumir que los extremos sean mecánicamente seguros.
SERVO_ENABLED = True
# Bypass manual solicitado: permite ángulos nominales sin posiciones calibradas.
SERVO_CALIBRATION_BYPASS = True
SERVO_REMOTE_AUTHORIZED = True
SERVO_PIN = 18  # ESP32 DevKitC V4: IO18, señal PWM del SG90.
SERVO_PWM_FREQUENCY_HZ = 50
SERVO_MIN_PULSE_US = 1000
SERVO_MAX_PULSE_US = 2000
SERVO_MIN_ANGLE = 0
SERVO_MAX_ANGLE = 180
SERVO_CENTER_ANGLE = 90
SERVO_OPEN_ANGLE = None
SERVO_CLOSED_ANGLE = None
SERVO_INITIAL_ANGLE = None  # Sin pulsos de posición hasta una orden explícita.
SERVO_TEST_ENABLED = True

# Ultrasónicos DevKitC V4: Trigger 17/23, Echo 16/35 (GPIO35 solo entrada).
# Validar protocolo y adaptar Echo si el módulo entrega 5 V.
ULTRASONIC_FRONT_ENABLED = False
ULTRASONIC_TANK_ENABLED = False
ULTRASONIC_FRONT_TRIGGER_PIN = 17
ULTRASONIC_FRONT_ECHO_PIN = 16
ULTRASONIC_TANK_TRIGGER_PIN = 23
ULTRASONIC_TANK_ECHO_PIN = 35
ULTRASONIC_ECHO_TIMEOUT_US = 30000  # Inicial; ajustar al alcance real.
ULTRASONIC_INTERVAL_MS = 100  # Intervalo mínimo por sensor.
# Desde fin de una lectura a la siguiente.
ULTRASONIC_MIN_TRIGGER_INTERVAL_MS = 60
ULTRASONIC_MIN_DISTANCE_CM = None
ULTRASONIC_MAX_DISTANCE_CM = None
TANK_EMPTY_DISTANCE_CM = None
TANK_FULL_DISTANCE_CM = None
ULTRASONIC_TEST_ENABLED = True

# MPU6050 DevKitC V4: SDA=GPIO21, SCL=GPIO22; verificar montaje y orientación.
IMU_ENABLED = False
IMU_SDA_PIN = 22
IMU_SCL_PIN = 21
IMU_I2C_FREQUENCY_HZ = 100000
IMU_I2C_ADDRESS = 0x68
# Identificador observado en el módulo probado por el usuario.
IMU_WHO_AM_I = 0x72
# Espera de clock stretching, no plazo total de muestra.
IMU_I2C_TIMEOUT_US = 10000
IMU_I2C_ATTEMPTS = 3
IMU_SAMPLE_INTERVAL_MS = 100
IMU_ACCEL_RANGE_G = 2
IMU_GYRO_RANGE_DPS = 250
# Ejes casco XYZ desde ejes sensor; signo permite invertir.
IMU_AXIS_MAP = (1, 2, 3)
IMU_GYRO_CALIBRATION_SAMPLES = 100
IMU_GYRO_CALIBRATION_INTERVAL_MS = 10
IMU_GYRO_CALIBRATION_MIN_VALID_PERCENT = 90
IMU_TEST_ENABLED = True

# MQTT v1. Activar sólo después de configurar secrets.py y validar el montaje.
MQTT_ENABLED = True
MQTT_DEVICE_ID = "nautilus-01"
MQTT_CLIENT_ID = "nautilus-fw-01"
MQTT_KEEPALIVE_S = 30
MQTT_MAX_JSON_BYTES = 1024
MQTT_RECONNECT_MS = 2000
WIFI_CONNECT_TIMEOUT_MS = 15000
WIFI_RECONNECT_MS = 2000
MQTT_IO_TIMEOUT_MS = 2000
MQTT_MAX_PENDING = 24
MOTOR_REMOTE_AUTHORIZED = True
MOTOR_INDEPENDENT_PWM_VERIFIED = False
# Permiso manual de prueba; no certifica interbloqueos ni validación eléctrica.
PUMP_REMOTE_AUTHORIZED = True
MQTT_FRONT_PUBLISH_MS = 200
MQTT_TANK_PUBLISH_MS = 1000
MQTT_IMU_PUBLISH_MS = 200

# GPS NMEA GGA por UART: GPIO4 RX y GPIO19 TX.
GPS_ENABLED = False
GPS_TEST_ENABLED = True
GPS_RX_PIN = 4
GPS_TX_PIN = 19
GPS_UART_ID = 2
GPS_BAUDRATE = 115200
GPS_MAX_BYTES_PER_UPDATE = 256
GPS_MAX_SENTENCE_BYTES = 120
GPS_MQTT_PUBLISH_MS = 1000

# Sensor óptico de nivel Sharp GP2Y0A41SK0F, salida analógica a ADC1.
OPTICAL_LEVEL_ENABLED = False
OPTICAL_LEVEL_TEST_ENABLED = False
OPTICAL_LEVEL_ADC_PIN = 34
# V_sensor = V_ADC * factor; 2.0 para divisor 1:1, si se instala.
OPTICAL_LEVEL_VOLTAGE_SCALE = 1.0
OPTICAL_LEVEL_INTERVAL_MS = 500
OPTICAL_LEVEL_SAMPLES = 10
OPTICAL_LEVEL_SAMPLE_GAP_MS = 5
OPTICAL_LEVEL_WARMUP_MS = 100
OPTICAL_LEVEL_MQTT_PUBLISH_MS = 1000
