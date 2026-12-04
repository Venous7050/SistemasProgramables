# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   qr_service.py
# Objetivo:  Envia capturas raw a la API para decodificar codigos QR de material.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

import json
import constants
from request_manager import Request


class QrService:
    """Gestiona la lectura de codigos QR enviando capturas al backend."""

    def read_qr_raw(self, raw_bytes: bytes, width: int = 320, height: int = 240):
        """Envia una imagen GRAYSCALE cruda al backend y devuelve (exito, texto_qr)."""
        url = f"{constants.api_base_uri}/esp/actions/qr/esp?width={width}&height={height}"
        response = None
        try:
            response = Request.post_raw(url, raw_bytes)
            status = getattr(response, "status_code", 0)
            print("QR HTTP status:", status)
            if status == 200:
                data = json.loads(response.content)
                if isinstance(data, dict) and data.get("result"):
                    return True, str(data["result"]).strip()
            else:
                print("QR HTTP body:", response.text)
            return False, None
        except Exception as e:
            print("QR request error:", e)
            return False, None
        finally:
            if response is not None and hasattr(response, "close"):
                try:
                    response.close()
                except Exception:
                    pass
