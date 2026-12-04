# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   loan_service.py
# Objetivo:  Consume los endpoints de consulta, creacion y devolucion de prestamos.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

from request_manager import Request
import constants

class LoanService:
    def __init__(self, auth_service):
        self.auth_service = auth_service

    def create_student_loan(self, material_id: int):
        if self.auth_service.isAuth():
            data = {"materialId": material_id}
            return Request.post(
                f"{constants.api_base_uri}/loans/student",
                data,
                headers={"Authorization": "Bearer " + self.auth_service.getToken()}
            )
        raise Exception("No auth")

    def get_all(self, page: int = 1, size: int = 4, active: bool = False):
        if self.auth_service.isAuth():
            url = f"{constants.api_base_uri}/loans?page={page}&size={size}"
            if active:
                url += "&status=active"
            return Request.get(
                url,
                headers={"Authorization": "Bearer " + self.auth_service.getToken()}
            )
        raise Exception("No auth")

    def return_loan(self, loan_id: int):
        if self.auth_service.isAuth():
            return Request.post(
                f"{constants.api_base_uri}/loans/{loan_id}",
                {},
                headers={"Authorization": "Bearer " + self.auth_service.getToken()}
            )
