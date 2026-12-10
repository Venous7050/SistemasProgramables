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
# Archivo: firmware/tests/test_imu.py

"""Prueba manual MPU6050 en Thonny: aplicación y actuadores detenidos.

Verificar alimentación del módulo y pull-ups I2C a 3.3 V. No provoca fallos
eléctricos ni desconecta sensores. Calibración solo con módulo inmóvil.
"""

import config
from core.clock import sleep_ms
from core.components import create_imu


def show(imu, sample):
    if sample is None:
        print("[IMU] Sin muestra válida:", imu.last_status, imu.last_error)
        return
    a, g = sample["accel"], sample["gyro"]
    print("[IMU] Accel: X={:.3f} Y={:.3f} Z={:.3f} g".format(a["x"], a["y"], a["z"]))
    print("[IMU] Gyro: X={:.3f} Y={:.3f} Z={:.3f} deg/s".format(g["x"], g["y"], g["z"]))
    print("[IMU] Roll: {:.2f} deg; Pitch: {:.2f} deg".format(sample["roll"], sample["pitch"]))
    if sample["temperature"] is not None:
        print("[IMU] Temperatura: {:.2f} C".format(sample["temperature"]))


def monitor(imu):
    print("[IMU] Lecturas/errores reales; Ctrl+C vuelve al menú")
    try:
        while True:
            before = imu.measurement_count
            sample = imu.update()
            if imu.measurement_count != before:
                show(imu, sample)
            sleep_ms(max(500, config.IMU_SAMPLE_INTERVAL_MS))
    except KeyboardInterrupt:
        print("[IMU] Fin del monitor")


def main():
    if config.IMU_TEST_ENABLED is not True:
        raise ValueError("Habilitar explícitamente IMU_TEST_ENABLED")
    if config.IMU_ENABLED:
        raise ValueError("Mantener IMU_ENABLED=False durante el diagnóstico independiente")
    print("[IMU] Aplicación detenida; verificar SDA/SCL, alimentación y pull-ups")
    print("[IMU] SDA=GPIO{} SCL=GPIO{} a {} Hz".format(
        config.IMU_SDA_PIN, config.IMU_SCL_PIN, config.IMU_I2C_FREQUENCY_HZ))
    imu = create_imu()
    try:
        print("[IMU] Escaneando I2C y verificando dispositivo...")
        imu.init()
        print("[IMU] Direcciones detectadas:", [hex(address) for address in imu.detected_addresses])
        print("[IMU] WHO_AM_I:", hex(imu.who_am_i))
        print("[IMU] Inicialización correcta. Rangos: +/-", config.IMU_ACCEL_RANGE_G,
              "g; +/-", config.IMU_GYRO_RANGE_DPS, "deg/s; ejes", config.IMU_AXIS_MAP)
        while True:
            choice = input("A conexión / B lecturas / C inclinación / D calibrar / E errores / Q salir: ").strip().upper()
            if choice == "Q":
                break
            if choice == "A":
                print("[IMU] Direcciones:", [hex(address) for address in imu.detected_addresses],
                      "WHO_AM_I:", hex(imu.who_am_i), "estado:", imu.last_status)
            elif choice in ("B", "E"):
                if choice == "E":
                    print("[IMU] Observar errores si ocurren; no se manipulan pines ni conexiones")
                monitor(imu)
            elif choice == "C":
                for pose in ("horizontal", "inclinación lateral izquierda",
                             "inclinación lateral derecha", "proa hacia abajo",
                             "proa hacia arriba"):
                    if input("Colocar en {} y escribir SI: ".format(pose)).strip() == "SI":
                        sleep_ms(300)
                        show(imu, imu.read())
            elif choice == "D":
                if input("Mantener INMÓVIL durante calibración. Escribir SI: ").strip() == "SI":
                    try:
                        offsets = imu.calibrate_gyro()
                        print("[IMU] Offsets RAM deg/s:", offsets,
                              "muestras válidas:", imu.calibration_valid_samples)
                        show(imu, imu.read())
                    except ValueError as error:
                        print("[IMU] Calibración rechazada:", error)
    except KeyboardInterrupt:
        print("[IMU] Prueba interrumpida")
    except (OSError, ValueError) as error:
        print("[IMU] Error:", error)
        raise
    finally:
        imu.deinit()


if __name__ == "__main__":
    main()
