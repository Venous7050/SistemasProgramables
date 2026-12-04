# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   return_loan_state.py
# Objetivo:  Controla la seleccion, apertura de cajon y devolucion de prestamos.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

import asyncio
from loan_service import LoanService


class ReturnLoanState:
    PAGE_SIZE = 4
    TOPIC_BUCKETS = b"/buckets"

    def __init__(self, auth_service, display, keypad, mqtt=None):
        self._auth_service = auth_service
        self._loan_service = LoanService(auth_service)
        self._display = display
        self._keypad = keypad
        self._mqtt = mqtt
        self._step = 0
        self._loans = []
        self._selected_index = 0
        self._current_page = 1
        self._has_next = False
        self._has_previous = False
        self._loan_selected = None

    async def start(self):
        while True:
            if self._step == 0:
                await self._choice_loan_to_return()
            elif self._step == 1:
                await self._confirm_loan_to_return()
            else:
                return

    def _draw_base(self):
        user = self._auth_service.get_user()
        user_name = f"{user.get('name', '')} {user.get('lastName', '')}".strip() if isinstance(user, dict) else "Usuario"
        control_number = self._auth_service.get_control_number()
        self._display.draw_authenticated_base(user_name, control_number)

    def _load_loans_page(self, page: int):
        try:
            response = self._loan_service.get_all(page=page, size=self.PAGE_SIZE, active=True)
            status = getattr(response, "status_code", 200)
            data = response.json()
            if hasattr(response, "close"):
                response.close()
            print("Loans resp:", status, data)
            if 200 <= status < 300 and isinstance(data, dict):
                new_items = data.get("items", data.get("Items", []))
                if new_items or page == 1:
                    self._loans = new_items
                    self._current_page = data.get("currentPage", data.get("CurrentPage", page))
                    self._has_next = bool(data.get("hasNext", data.get("HasNext", False)))
                    self._has_previous = bool(data.get("hasPrevious", data.get("HasPrevious", page > 1)))
                    return True
        except Exception as e:
            print("Error loading loans:", e)
            if page == 1:
                self._loans = []
                self._current_page = 1
                self._has_next = False
                self._has_previous = False
        return False

    async def _choice_loan_to_return(self):
        self._draw_base()
        self._loans = []
        self._selected_index = 0
        self._current_page = 1
        self._has_next = False
        self._has_previous = False
        self._load_loans_page(1)
        self._display.draw_loans_screen(self._loans, self._selected_index)

        while True:
            key = self._keypad.get_key()
            if key is not None:
                if key == "A":
                    if self._selected_index < len(self._loans) - 1:
                        self._selected_index += 1
                        self._display.update_loans_list(self._loans, self._selected_index)
                    elif self._has_next:
                        if self._load_loans_page(self._current_page + 1):
                            self._selected_index = 0
                            self._display.update_loans_list(self._loans, self._selected_index)
                elif key == "B":
                    if self._selected_index > 0:
                        self._selected_index -= 1
                        self._display.update_loans_list(self._loans, self._selected_index)
                    elif self._has_previous and self._current_page > 1:
                        if self._load_loans_page(self._current_page - 1):
                            self._selected_index = max(0, len(self._loans) - 1)
                            self._display.update_loans_list(self._loans, self._selected_index)
                elif key == "C":
                    if self._loans and 0 <= self._selected_index < len(self._loans):
                        self._loan_selected = self._loans[self._selected_index]
                        self._step = 1
                        return
                elif key == "D":
                    self._step = 2
                    return
            await asyncio.sleep_ms(15)

    def _get_selected_loan_info(self):
        if isinstance(self._loan_selected, dict):
            loan_id = self._loan_selected.get("id", 0)
            mat = self._loan_selected.get("material")
            mat_name = mat.get("name", f"Prestamo #{loan_id}") if isinstance(mat, dict) else f"Prestamo #{loan_id}"
            return loan_id, mat_name
        return 0, str(self._loan_selected)

    @staticmethod
    def _extract_bucket_number(loan_obj):
        if not isinstance(loan_obj, dict):
            return None
        mat = loan_obj.get("material")
        if not isinstance(mat, dict):
            return None
        raw = mat.get("bucketNumber")
        if raw is None:
            raw = mat.get("bucketId")
        try:
            val = int(raw)
            return val if val > 0 else None
        except (TypeError, ValueError):
            return None

    def _publish_bucket_cmd(self, bucket_number: int, action: str):
        self._mqtt.publish(self.TOPIC_BUCKETS, f"/{bucket_number}/{action}".encode())

    async def _wait_for_ack(self, allowed_keys):
        while True:
            key = self._keypad.get_key()
            if key in allowed_keys:
                return key
            await asyncio.sleep_ms(50)

    async def _confirm_loan_to_return(self):
        loan_id, loan_label = self._get_selected_loan_info()
        self._display.draw_confirm_return_screen(loan_label, loan_id)

        while True:
            key = self._keypad.get_key()
            if key is not None:
                if key == "D":
                    self._step = 0
                    return
                elif key == "C":
                    self._display.show_loan_status("Devolviendo...")
                    success, result = self._execute_return(loan_id)
                    if success:
                        bucket_number = self._extract_bucket_number(self._loan_selected)
                        if bucket_number is None and isinstance(result, dict):
                            bucket_number = self._extract_bucket_number(result)

                        if bucket_number is not None and self._mqtt is not None:
                            bucket_opened = False
                            try:
                                self._publish_bucket_cmd(bucket_number, "open")
                                bucket_opened = True
                                self._display.show_return_bucket_open(loan_label, bucket_number)
                                await self._wait_for_ack(("C",))
                            finally:
                                if bucket_opened:
                                    try:
                                        self._publish_bucket_cmd(bucket_number, "close")
                                    except Exception:
                                        pass
                        else:
                            self._display.show_return_success(loan_label)
                            await self._wait_for_ack(("C",))

                        self._step = 2
                        return
                    else:
                        self._display.show_loan_error("! Error al devolver\n" + result)
                        await self._wait_for_ack(("C", "D"))
                        self._step = 0
                        return
            await asyncio.sleep_ms(15)

    def _execute_return(self, loan_id: int):
        try:
            resp = self._loan_service.return_loan(loan_id)
            if hasattr(resp, "status_code"):
                status = resp.status_code
                if 200 <= status < 300:
                    data = resp.json()
                    if hasattr(resp, "close"):
                        resp.close()
                    return True, data
                if hasattr(resp, "close"):
                    resp.close()
                return False, f"Error {status}"
            data = resp.json()
            if hasattr(resp, "close"):
                resp.close()
            return True, data
        except Exception as e:
            print("Error returning loan:", e)
            return False, "Fallo de conexion"
