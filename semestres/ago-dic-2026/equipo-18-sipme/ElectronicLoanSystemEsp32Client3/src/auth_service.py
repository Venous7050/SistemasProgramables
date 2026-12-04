# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   auth_service.py
# Objetivo:  Envia frames raw a la API para autenticacion facial FaceID.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

import json
import constants
from request_manager import Request


class AuthService:
    """Gestiona la autenticacion facial enviando capturas al backend."""

    def login_face_raw(self, raw_bytes: bytes, width: int = 320, height: int = 240):
        """Envia una imagen GRAYSCALE cruda al backend y devuelve (exito, payload_bytes)."""
        url = f"{constants.api_base_uri}/auth/login/face/esp?width={width}&height={height}"
        response = None
        try:
            response = Request.post_raw(url, raw_bytes)
            status = getattr(response, "status_code", 0)
            print("FaceID HTTP status:", status)
            if status == 200:
                raw_resp = response.content
                data = json.loads(raw_resp)
                if isinstance(data, dict) and "token" in data and "user" in data:
                    return True, raw_resp
            else:
                print("FaceID HTTP body:", response.text)
            return False, None
        except Exception as e:
            print("FaceID request error:", e)
            return False, None
        finally:
            if response is not None and hasattr(response, "close"):
                try:
                    response.close()
                except Exception:
                    pass
