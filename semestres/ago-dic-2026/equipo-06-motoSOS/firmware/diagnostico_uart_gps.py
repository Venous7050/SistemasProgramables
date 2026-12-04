# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Implementar diagnostico uart gps en HAL.
"""Ejecutar SOLO en Thonny/MicroPython, con Moto-SOS detenido.

Prueba independiente: no necesita config.py ni gps_motosos.py. No transmite
comandos al GPS. Los valores por defecto corresponden al montaje RX27/TX26
verificado el 2026-11-04; pueden indicarse otros pines al llamar comprobar().
"""
from machine import UART
import utime as time


def comprobar(segundos=30, rx=27, tx=26, baudios=9600):
    if not 1 <= segundos <= 120:
        raise ValueError('Usa entre 1 y 120 segundos')
    try:
        uart = UART(2, baudrate=baudios, bits=8, parity=None, stop=1,
                    rx=rx, tx=tx, timeout=0, rxbuf=1024)
    except TypeError:
        uart = UART(2, baudrate=baudios, bits=8, parity=None, stop=1,
                    rx=rx, tx=tx, timeout=0)
    total = errores = 0
    muestra = b''
    inicio = ultimo = time.ticks_ms()
    print('GPS UART2: RX', rx, 'TX', tx, 'baudios', baudios,
          '; prueba de', segundos, 'segundos')
    try:
        while time.ticks_diff(time.ticks_ms(), inicio) < segundos * 1000:
            try:
                for _ in range(8):
                    disponibles = uart.any()
                    if not disponibles:
                        break
                    datos = uart.read(min(disponibles, 256))
                    if datos:
                        total += len(datos)
                        if len(muestra) < 512:
                            muestra += datos[:512 - len(muestra)]
            except OSError as exc:
                errores += 1
                if errores <= 3:
                    print('ERROR UART:', repr(exc))
            ahora = time.ticks_ms()
            if time.ticks_diff(ahora, ultimo) >= 5000:
                print('Bytes recibidos:', total, '| Errores UART:', errores)
                ultimo = ahora
            time.sleep_ms(10)
    except KeyboardInterrupt:
        print('Prueba detenida')
    finally:
        uart.deinit()
    print('TOTAL BYTES:', total, '| ERRORES UART:', errores)
    for offset in range(0, len(muestra), 160):
        print('MUESTRA:', repr(muestra[offset:offset + 160]))
    if total == 0:
        print('SIN BYTES: revisar TX del GPS -> RX', rx, ', GND, alimentacion y configuracion.')
        print('Este resultado por si solo NO demuestra que el GPS este averiado.')
    else:
        print('Llegan bytes. Revisar MUESTRA: texto $GP/$GN sugiere NMEA;')
        print('los bytes por si solos no demuestran checksum ni posicion validos.')
    return {'bytes_recibidos': total, 'errores_uart': errores}


if __name__ == '__main__':
    comprobar()
