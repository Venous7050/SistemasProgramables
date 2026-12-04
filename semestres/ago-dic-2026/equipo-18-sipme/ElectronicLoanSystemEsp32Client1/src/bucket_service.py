# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   bucket_service.py
# Objetivo:  Consulta cajones y materiales disponibles desde la API REST.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

from request_manager import Request
import constants

class BucketService:
    def __init__(self, auth_service):
        self._auth_service = auth_service

    def get_count_bucekts(self):
        if self._auth_service.isAuth():
            return Request.get(f"{constants.api_base_uri}/bucket/count", headers={
                "Authorization": "Bearer " + self._auth_service.getToken()
                })
        raise Exception("No auth")

    def get_materials(self, bucket_id: int, page: int = 1, size: int = 4):
        if self._auth_service.isAuth():
            return Request.get(
                f"{constants.api_base_uri}/bucket/{bucket_id}/materials?page={page}&size={size}",
                headers={
                    "Authorization": "Bearer " + self._auth_service.getToken()
                }
            )
        raise Exception("No auth")
