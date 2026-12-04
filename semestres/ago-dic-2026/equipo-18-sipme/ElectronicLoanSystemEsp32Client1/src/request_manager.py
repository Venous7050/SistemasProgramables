# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   request_manager.py
# Objetivo:  Envia peticiones HTTP REST con soporte Bearer JWT desde MicroPython.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

import requests
import json

class Request:
    json_headers = {
        "Content-Type": "application/json"
    }
    
    @staticmethod
    def post(url: str = "", data: dict = {}, headers: dict = {}):
        data_to_json = Request._stringify(data)
        h = {"Content-Type": "application/json"}
        if headers:
            h.update(headers)
        return requests.post(url, data=data_to_json, headers=h)

    @staticmethod
    def get(url: str = "", headers: dict = {}):
        h = {"Content-Type": "application/json"}
        if headers:
            h.update(headers)
        return requests.get(url, headers=h)

    @staticmethod
    def patch(url: str = "", headers: dict = {}):
        h = {"Content-Type": "application/json"}
        if headers:
            h.update(headers)
        if hasattr(requests, "patch"):
            return requests.patch(url, data="", headers=h)
        return requests.request("PATCH", url, data="", headers=h)

    @staticmethod
    def _stringify(data):
        return json.dumps(data)
