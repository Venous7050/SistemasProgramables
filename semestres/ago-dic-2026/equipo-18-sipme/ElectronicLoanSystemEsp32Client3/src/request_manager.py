# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   request_manager.py
# Objetivo:  Realiza peticiones HTTP binarias y JSON desde el ESP32 Cliente 3.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

import requests


class Request:
    """Realiza peticiones HTTP desde el ESP32."""

    @staticmethod
    def post_raw(url: str, raw_bytes: bytes, content_type: str = "application/octet-stream", timeout: int = 5):
        """Envia bytes crudos mediante POST HTTP."""
        try:
            return requests.post(
                url,
                data=raw_bytes,
                headers={"Content-Type": content_type},
                timeout=timeout,
            )
        except TypeError:
            return requests.post(
                url,
                data=raw_bytes,
                headers={"Content-Type": content_type},
            )
