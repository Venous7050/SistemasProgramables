# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: prueba_rc522/prueba_rc522.py
# Objetivo: Consultar dos lectores RFID por SPI; no forma parte de la navegación principal.

from machine import Pin, SPI
from time import sleep_ms

from mfrc522 import MFRC522


def leer_uid(lector):
    lector.antenna_on()
    try:
        sleep_ms(12)
        estado, _ = lector.request(lector.REQIDL)
        if estado == lector.OK:
            estado, uid = lector.SelectTagSN()
            if estado == lector.OK:
                return " ".join("%02X" % byte for byte in uid)
    finally:
        lector.antenna_on(False)
    return None


def main():
    selectores = (Pin(21, Pin.OUT, value=1), Pin(22, Pin.OUT, value=1))
    resets = (Pin(27, Pin.OUT, value=0), Pin(33, Pin.OUT, value=0))
    spi = SPI(2, baudrate=1_000_000, polarity=0, phase=0,
              sck=Pin(18), mosi=Pin(23), miso=Pin(19))

    sleep_ms(5)
    for reset in resets:
        reset.value(1)
    sleep_ms(50)

    lectores = []
    for numero, selector in enumerate(selectores, 1):
        lector = MFRC522(spi, selector)
        lector.antenna_on(False)
        version = lector._rreg(0x37)
        print("Lector %d | Version: 0x%02X" % (numero, version))
        if version in (0x00, 0xFF):
            print("Lector %d | Revisa 3V3, GND y el cableado SPI." % numero)
        else:
            lectores.append((numero, lector))

    if not lectores:
        return

    print("Acerca una tarjeta a cada lector por turnos. Ctrl+C para salir.")
    while True:
        for numero, lector in lectores:
            uid = leer_uid(lector)
            if uid is not None:
                print("Lector %d | UID: %s" % (numero, uid))
                sleep_ms(300)
        sleep_ms(10)


if __name__ == "__main__":
    main()
