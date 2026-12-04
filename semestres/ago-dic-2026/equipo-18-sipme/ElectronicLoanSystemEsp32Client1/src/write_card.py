# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   write_card.py
# Objetivo:  Utilidad para grabar credenciales NDEF/MIFARE en tarjetas NFC.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

"""Utilidad manual para grabar credenciales en tarjetas MIFARE Classic o tags NTAG con el PN532.

Uso en REPL de MicroPython o con mpremote:
    from write_card import write_credentials
    write_credentials("21210001", "1234")
"""

import time
from i2c_manager import I2CManager
from pn532 import PN532_I2C, DEFAULT_KEYA, A


def _build_ndef_tlv(control_number: str, pin: str) -> bytes:
    text = f"{control_number.strip()}|{pin.strip()}".encode("utf-8")
    lang = b"es"
    payload = bytes([len(lang)]) + lang + text
    # NDEF Short Record, MB=1, ME=1, SR=1, TNF=0x01 (Well-Known), Type='T'
    ndef_record = bytes([0xD1, 0x01, len(payload), 0x54]) + payload
    if len(ndef_record) >= 0xFF:
        raise ValueError("Payload NDEF demasiado largo")
    return bytes([0x03, len(ndef_record)]) + ndef_record + b"\xFE"


def write_credentials(control_number: str, pin: str, timeout_s: int = 15):
    i2c = I2CManager(22, 21).get_i2c()
    nfc = PN532_I2C(i2c)
    nfc.set_mode()

    print("Acerca la tarjeta MIFARE Classic o tag NTAG al PN532...")
    deadline = time.time() + timeout_s
    target = []
    while time.time() < deadline:
        target = nfc.list_passive_target(timeout=200)
        if target:
            break
        time.sleep_ms(100)

    if not target:
        raise OSError("Tiempo agotado: no se detecto ninguna tarjeta o tag")

    tg = target[0]
    sel_res = target[2]
    uid = target[3]

    if sel_res & 0x20:
        raise OSError("El dispositivo detectado es ISO-DEP/HCE, no una tarjeta fisica escribible")

    if sel_res == 0x00:
        tlv = _build_ndef_tlv(control_number, pin)
        while len(tlv) % 4 != 0:
            tlv += b"\x00"
        page = 4
        for offset in range(0, len(tlv), 4):
            nfc.ntag_write_page(tg, page, tlv[offset:offset + 4])
            page += 1
        print(f"NTAG grabado con NDEF ({len(tlv)} bytes en paginas 4-{page - 1})")
    else:
        ctrl_bytes = control_number.strip().encode("utf-8")
        pin_bytes = pin.strip().encode("utf-8")
        if len(ctrl_bytes) > 16 or len(pin_bytes) > 16:
            raise ValueError("Numero de control o PIN excede 16 bytes")
        nfc.mifare_classic_auth(uid, tg, DEFAULT_KEYA, A, 4)
        nfc.mifare_classic_write(tg, 4, ctrl_bytes)
        nfc.mifare_classic_write(tg, 5, pin_bytes)
        print("MIFARE Classic grabada en bloques 4 y 5")
