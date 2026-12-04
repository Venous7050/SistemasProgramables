# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   nfc_manager.py
# Objetivo:  Lee tarjetas MIFARE, tags NTAG y Android HCE mediante el lector PN532.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

from pn532 import PN532_I2C, DEFAULT_KEYA, A
from buzzer_manager import BuzzerManeger
import asyncio
import time


class NfcManager:
    SPE_SELECT_APDU = b"\x00\xA4\x04\x00\x08\xF0\x53\x50\x45\x4C\x4F\x41\x4E\x00"
    NDEF_KEYA = [0xD3, 0xF7, 0xD3, 0xF7, 0xD3, 0xF7]

    def __init__(self, i2c):
        self._nfc = PN532_I2C(i2c)
        self._nfc.set_mode()
        self._buzzer = BuzzerManeger(19)

    def _decode_utf8_clean(self, raw_bytes):
        filtered = bytes([b for b in raw_bytes if b not in (0x00, 0xFF)])
        if not filtered:
            return ""
        try:
            return filtered.decode("utf-8").strip()
        except Exception:
            return ""

    def _split_payload(self, payload):
        if not payload or "|" not in payload:
            return None
        control_number, pin = payload.split("|", 1)
        control_number = control_number.strip()
        pin = pin.strip()
        if control_number and pin:
            return control_number, pin
        return None

    def _extract_tlv_ndef(self, data):
        idx = 0
        n = len(data)
        while idx < n:
            tag = data[idx]
            if tag == 0x00:
                idx += 1
                continue
            if tag == 0xFE:
                break
            if idx + 1 >= n:
                return None
            length = data[idx + 1]
            val_start = idx + 2
            if length == 0xFF:
                if idx + 3 >= n:
                    return None
                length = (data[idx + 2] << 8) | data[idx + 3]
                val_start = idx + 4
            val_end = val_start + length
            if tag == 0x03:
                if val_end > n:
                    return None
                return data[val_start:val_end]
            idx = val_end
        return None

    def _decode_ndef_record(self, tnf, rec_type, payload):
        try:
            if tnf == 0x01 and rec_type == b"T":
                if len(payload) < 1:
                    return None
                status = payload[0]
                lang_len = status & 0x3F
                if 1 + lang_len > len(payload):
                    return None
                text_bytes = payload[1 + lang_len:]
                encoding = "utf-16" if (status & 0x80) else "utf-8"
                return text_bytes.decode(encoding).strip()
            if tnf == 0x01 and rec_type == b"U":
                if len(payload) < 2:
                    return None
                return payload[1:].decode("utf-8").strip()
            if tnf in (0x02, 0x04):
                return payload.decode("utf-8").strip()
        except Exception:
            return None
        return None

    def _parse_ndef_message(self, data):
        idx = 0
        n = len(data)
        while idx < n:
            if idx + 2 > n:
                break
            header = data[idx]
            sr = bool(header & 0x10)
            il = bool(header & 0x08)
            tnf = header & 0x07
            type_len = data[idx + 1]
            pos = idx + 2
            if sr:
                if pos >= n:
                    break
                payload_len = data[pos]
                pos += 1
            else:
                if pos + 4 > n:
                    break
                payload_len = int.from_bytes(data[pos:pos + 4], "big")
                pos += 4
            id_len = 0
            if il:
                if pos >= n:
                    break
                id_len = data[pos]
                pos += 1
            if pos + type_len + id_len + payload_len > n:
                break
            rec_type = data[pos:pos + type_len]
            pos += type_len + id_len
            payload = data[pos:pos + payload_len]
            pos += payload_len

            decoded = self._decode_ndef_record(tnf, rec_type, payload)
            creds = self._split_payload(decoded)
            if creds:
                return creds

            idx = pos
            if header & 0x40:
                break
        return None

    def _extract_credentials_from_bytes(self, raw_bytes):
        ndef = self._extract_tlv_ndef(raw_bytes)
        if ndef is not None:
            creds = self._parse_ndef_message(ndef)
            if creds:
                return creds

        text = self._decode_utf8_clean(raw_bytes)
        return self._split_payload(text)

    def _auth_mifare_sector1(self, tg, uid):
        try:
            self._nfc.mifare_classic_auth(uid, tg, DEFAULT_KEYA, A, 4)
            return tg
        except Exception:
            # Failed auth puts MIFARE Classic in HALT state; re-select before trying NDEF key.
            target = self._nfc.list_passive_target(timeout=100)
            if not target:
                raise OSError("Card lost during auth")
            tg = target[0]
            uid = target[3]
            self._nfc.mifare_classic_auth(uid, tg, self.NDEF_KEYA, A, 4)
            return tg

    def _read_mifare_classic_data(self, tg, uid):
        tg = self._auth_mifare_sector1(tg, uid)
        b4 = self._nfc.mifare_classic_read(tg, 4)
        b5 = self._nfc.mifare_classic_read(tg, 5)
        b6 = self._nfc.mifare_classic_read(tg, 6)

        creds = self._extract_credentials_from_bytes(bytes(b4) + bytes(b5) + bytes(b6))
        if creds:
            return creds

        control_number = self._decode_utf8_clean(b4)
        pin = self._decode_utf8_clean(b5)
        if not control_number or not pin:
            raise OSError("Empty or invalid MIFARE Classic card")
        return control_number, pin

    def _read_ntag_data(self, tg):
        buf = bytearray()
        for page in range(4, 40, 4):
            try:
                chunk = self._nfc.ntag_read(tg, page)
            except Exception as e:
                if page == 4:
                    raise e
                break
            buf.extend(chunk)
            if self._extract_tlv_ndef(bytes(buf)) is not None:
                break
            if 0xFE in chunk:
                break
            if 0x03 not in buf and (b"\x00\x00" in bytes(chunk) or page >= 12):
                break

        creds = self._extract_credentials_from_bytes(bytes(buf))
        if not creds:
            raise OSError("Empty or invalid NTAG")
        return creds

    def _read_hce_data(self, tg):
        resp = self._nfc.in_data_exchange(tg, self.SPE_SELECT_APDU)
        if len(resp) < 2 or resp[-2:] != b"\x90\x00":
            raise OSError("HCE card inactive or rejected")
        payload = resp[:-2].decode("utf-8").strip()
        creds = self._split_payload(payload)
        if not creds:
            raise OSError("Invalid HCE payload")
        return creds

    async def start(self, success, err):
        last_uid = ""
        last_time = 0

        while True:
            try:
                target = self._nfc.list_passive_target(timeout=100)
                if target:
                    current_time = time.time()
                    tg = target[0]
                    sel_res = target[2]
                    uid = target[3]
                    uid_hex = "".join([f"{b:02X}" for b in uid])

                    if last_uid != uid_hex or (current_time - last_time) > 2:
                        last_uid = uid_hex
                        last_time = current_time
                        self._buzzer.on()
                        try:
                            if sel_res & 0x20:
                                control_number, pin = self._read_hce_data(tg)
                            elif sel_res == 0x00:
                                control_number, pin = self._read_ntag_data(tg)
                            else:
                                control_number, pin = self._read_mifare_classic_data(tg, uid)

                            if not control_number or not pin:
                                raise OSError("Missing credentials on NFC target")

                            await asyncio.sleep(0.5)
                            self._buzzer.off()
                            success(control_number, pin)
                        except Exception as e:
                            await asyncio.sleep(0.5)
                            self._buzzer.off()
                            err(e)

                await asyncio.sleep_ms(15)

            except Exception as e:
                await asyncio.sleep(0.5)
                self._buzzer.off()
                err(e)
