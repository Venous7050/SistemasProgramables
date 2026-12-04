# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   display_manager.py
# Objetivo:  Renderiza las pantallas e interfaz de usuario en el display TFT ST7735.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

from ST7735 import TFT
from sysfont import sysfont

class DisplayManager:
    COLOR_BLUE = TFT.BLUE
    COLOR_WHITE = TFT.WHITE

    def __init__(self, spi, dc: int, reset: int, cs: int) -> None:
        self._display = TFT(spi, dc, reset, cs)

    def init_display(self, rotation: int = 0):
        self._display.initr()
        self._display.rotation(rotation)

    def text(self, cords: tuple[int, int], text: str, color = TFT.BLUE, size: int = 2, bg_color = None):
        self._display.text(cords, text, color, sysfont, size, False, bg_color) 

    def clean(self, color = TFT.WHITE):
        self._display.fill(color)

    def fill_rect(self, cords: tuple[int, int], size: tuple[int, int], color = TFT.BLUE):
        self._display.fillrect(cords, size, color)

    def draw_rect(self, cords: tuple[int, int], size: tuple[int, int], color = TFT.BLUE):
        self._display.rect(cords, size, color)

    def hline(self, cords: tuple[int, int], length: int, color = TFT.BLUE):
        self._display.hline(cords, length, color)

    def draw_login_screen(self, title: str, label: str, value: str = "", is_pin: bool = False):
        self.clean(TFT.WHITE)
        self._display.fillrect((0, 0), (160, 22), TFT.BLUE)
        self._display.text((8, 7), title[:24], TFT.WHITE, sysfont, 1, False, TFT.BLUE)

        self._display.text((10, 28), label[:15], TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.text((104, 28), "A:FaceID", TFT.BLUE, sysfont, 1, False, TFT.WHITE)

        self._display.rect((10, 40), (140, 24), TFT.BLUE)
        self.update_login_input(value, is_pin)

        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((6, 114), "C:Sig  D:Atras  *:Bor", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def update_login_input(self, value: str, is_pin: bool = False):
        self._display.fillrect((11, 41), (138, 22), TFT.WHITE)
        display_val = ("*" * len(value)) if is_pin else value
        if display_val:
            self._display.text((16, 44), display_val[:11], TFT.BLUE, sysfont, 2, False, TFT.WHITE)

    def show_login_error(self, message: str):
        self._display.fillrect((10, 68), (140, 36), TFT.BLUE)
        lines = message.split("\n") if "\n" in message else [message]
        y_pos = 72 if len(lines) > 1 else 80
        for line in lines[:3]:
            self._display.text((14, y_pos), line[:22], TFT.WHITE, sysfont, 1, False, TFT.BLUE)
            y_pos += 11

    def clear_login_error(self):
        self._display.fillrect((10, 68), (140, 36), TFT.WHITE)

    def show_login_status(self, message: str):
        self._display.fillrect((10, 68), (140, 36), TFT.WHITE)
        self._display.text((14, 80), message[:22], TFT.BLUE, sysfont, 1, False, TFT.WHITE)

    def draw_user_header(self, name: str, control_number: str):
        self._display.fillrect((0, 0), (160, 28), TFT.BLUE)
        display_name = f"Usr: {name}" if name else "Usuario"
        display_ctrl = f"No: {control_number}" if control_number else "No: --"
        self._display.text((4, 4), display_name[:25], TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.text((4, 16), display_ctrl[:25], TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.hline((0, 28), 160, TFT.WHITE)

    def draw_authenticated_base(self, name: str, control_number: str):
        self.clean(TFT.WHITE)
        self.draw_user_header(name, control_number)

    def draw_bucket_screen(self, max_buckets: int, selected_bucket: int = 0):
        self._display.text((10, 36), f"Almacen (1-{max_buckets}):", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.rect((10, 52), (140, 26), TFT.BLUE)
        self.update_bucket_selected(selected_bucket)
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((6, 114), "C:Confirmar  *:Bor", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def update_bucket_selected(self, selected_bucket: int):
        self._display.fillrect((12, 54), (136, 22), TFT.WHITE)
        val = str(selected_bucket) if selected_bucket > 0 else "-"
        self._display.text((16, 56), val, TFT.BLUE, sysfont, 2, False, TFT.WHITE)

    def draw_materials_screen(self, bucket_id: int, items: list, selected_index: int = 0):
        self._display.fillrect((0, 29), (160, 79), TFT.WHITE)
        self._display.text((6, 31), f"Almacen {bucket_id} - Materiales:", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self.update_materials_list(items, selected_index)
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((4, 114), "A:Abj B:Arr C:Ok D:Atr", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def update_materials_list(self, items: list, selected_index: int = 0):
        self._display.fillrect((0, 42), (160, 64), TFT.WHITE)
        if not items:
            self._display.text((10, 66), "Sin materiales", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
            return

        y_pos = 43
        for idx, item in enumerate(items[:4]):
            name = item.get("name", "Material") if isinstance(item, dict) else str(item)
            if idx == selected_index:
                self._display.fillrect((4, y_pos - 1), (152, 13), TFT.BLUE)
                self._display.text((8, y_pos + 1), f"> {name[:21]}", TFT.WHITE, sysfont, 1, False, TFT.BLUE)
            else:
                self._display.fillrect((4, y_pos - 1), (152, 13), TFT.WHITE)
                self._display.text((8, y_pos + 1), f"  {name[:21]}", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
            y_pos += 15

    def draw_confirm_loan_screen(self, material_name: str, material_id: int):
        self._display.fillrect((0, 29), (160, 79), TFT.WHITE)
        self._display.text((6, 31), "Confirmar prestamo:", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.rect((8, 44), (144, 40), TFT.BLUE)
        self._display.fillrect((9, 45), (142, 38), TFT.WHITE)
        self._display.text((12, 49), "Material:", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.text((12, 60), material_name[:20], TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.text((12, 71), f"ID: {material_id}", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((6, 114), "C:Aceptar  D:Cancelar", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def show_loan_status(self, message: str):
        self._display.fillrect((8, 88), (144, 18), TFT.WHITE)
        self._display.text((12, 92), message[:22], TFT.BLUE, sysfont, 1, False, TFT.WHITE)

    def show_loan_error(self, message: str):
        self._display.fillrect((8, 44), (144, 58), TFT.BLUE)
        lines = message.split("\n") if "\n" in message else [message]
        y_pos = 50
        for line in lines[:4]:
            self._display.text((12, y_pos), line[:22], TFT.WHITE, sysfont, 1, False, TFT.BLUE)
            y_pos += 12
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((6, 114), "D:Volver  C:Volver", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def show_loan_success(self, material_name: str):
        self._display.fillrect((8, 44), (144, 58), TFT.BLUE)
        self._display.text((12, 50), "Prestamo exitoso!", TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.text((12, 64), material_name[:20], TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.text((12, 78), "Registrado con exito", TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((6, 114), "C:Finalizar", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def draw_scan_qr_screen(self, bucket_id: int, material_name: str, status_msg: str = "Muestra QR a camara"):
        self._display.fillrect((0, 29), (160, 79), TFT.WHITE)
        self._display.text((6, 32), f"Almacen {bucket_id} abierto", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.text((6, 44), material_name[:22], TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.rect((8, 57), (144, 42), TFT.BLUE)
        self._display.fillrect((9, 58), (142, 40), TFT.WHITE)
        self._display.text((12, 62), "Escanea el QR:", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self.update_scan_qr_status(status_msg)
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((6, 114), "D:Cancelar  #:Salir", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def update_scan_qr_status(self, status_msg: str):
        self._display.fillrect((10, 74), (140, 22), TFT.WHITE)
        self._display.text((12, 78), status_msg[:22], TFT.BLUE, sysfont, 1, False, TFT.WHITE)

    def draw_activity_menu(self, options: list, selected_index: int = 0):
        self._display.fillrect((0, 29), (160, 79), TFT.WHITE)
        self._display.text((6, 33), "Elige una actividad:", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self.update_activity_menu(options, selected_index)
        self._display.text((8, 95), "#: Cerrar sesion", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((4, 114), "A:Abj B:Arr C:Ok #:Salir", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def update_activity_menu(self, options: list, selected_index: int = 0):
        self._display.fillrect((0, 46), (160, 46), TFT.WHITE)
        y_pos = 50
        for idx, label in enumerate(options[:2]):
            if idx == selected_index:
                self._display.fillrect((8, y_pos - 2), (144, 18), TFT.BLUE)
                self._display.text((12, y_pos + 3), f"> {label[:19]}", TFT.WHITE, sysfont, 1, False, TFT.BLUE)
            else:
                self._display.fillrect((8, y_pos - 2), (144, 18), TFT.WHITE)
                self._display.rect((8, y_pos - 2), (144, 18), TFT.BLUE)
                self._display.text((12, y_pos + 3), f"  {label[:19]}", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
            y_pos += 24

    def draw_reading_card_screen(self):
        self.clean(TFT.WHITE)
        self._display.fillrect((0, 0), (160, 22), TFT.BLUE)
        self._display.text((8, 7), "Inicio de sesion NFC", TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.rect((10, 42), (140, 44), TFT.BLUE)
        self._display.text((35, 54), "Leyendo tarjeta", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.text((53, 68), "Espere...", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)

    def draw_invalid_card_screen(self):
        self.clean(TFT.RED)
        self._display.text((32, 60), "Tarjeta invalida", TFT.WHITE, sysfont, 1, False, TFT.RED)

    def draw_faceid_screen(self):
        self.clean(TFT.WHITE)
        self._display.fillrect((0, 0), (160, 22), TFT.BLUE)
        self._display.text((8, 7), "LOGIN - FACE ID", TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.rect((10, 38), (140, 52), TFT.BLUE)
        self._display.text((26, 48), "Mira a la camara", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.text((22, 64), "Validando rostro...", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((8, 114), "D:Login teclado", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def show_faceid_success(self, user_name: str = ""):
        self._display.fillrect((10, 38), (140, 52), TFT.BLUE)
        self._display.text((24, 48), "FaceID exitoso!", TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        if user_name:
            self._display.text((16, 66), user_name[:20], TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def _extract_loan_label(self, loan) -> str:
        if isinstance(loan, dict):
            mat = loan.get("material")
            if isinstance(mat, dict) and mat.get("name"):
                return str(mat.get("name"))
            return str(loan.get("materialName") or loan.get("name") or f"Prestamo #{loan.get('id', '')}")
        return str(loan)

    def draw_loans_screen(self, loans: list, selected_index: int = 0):
        self._display.fillrect((0, 29), (160, 79), TFT.WHITE)
        self._display.text((6, 31), "Prestamos activos:", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self.update_loans_list(loans, selected_index)
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((4, 114), "A:Abj B:Arr C:Ok D:Atr", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def update_loans_list(self, loans: list, selected_index: int = 0):
        self._display.fillrect((0, 42), (160, 64), TFT.WHITE)
        if not loans:
            self._display.text((10, 66), "Sin prestamos", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
            return

        y_pos = 43
        for idx, loan in enumerate(loans[:4]):
            label = self._extract_loan_label(loan)
            if idx == selected_index:
                self._display.fillrect((4, y_pos - 1), (152, 13), TFT.BLUE)
                self._display.text((8, y_pos + 1), f"> {label[:21]}", TFT.WHITE, sysfont, 1, False, TFT.BLUE)
            else:
                self._display.fillrect((4, y_pos - 1), (152, 13), TFT.WHITE)
                self._display.text((8, y_pos + 1), f"  {label[:21]}", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
            y_pos += 15

    def draw_confirm_return_screen(self, loan_label: str, loan_id: int):
        self._display.fillrect((0, 29), (160, 79), TFT.WHITE)
        self._display.text((6, 31), "Confirmar devolucion:", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.rect((8, 44), (144, 40), TFT.BLUE)
        self._display.fillrect((9, 45), (142, 38), TFT.WHITE)
        self._display.text((12, 49), "Prestamo:", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.text((12, 60), loan_label[:20], TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.text((12, 71), f"ID: {loan_id}", TFT.BLUE, sysfont, 1, False, TFT.WHITE)
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((6, 114), "C:Aceptar  D:Cancelar", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def show_return_success(self, loan_label: str):
        self._display.fillrect((8, 44), (144, 58), TFT.BLUE)
        self._display.text((12, 50), "Devolucion exitosa!", TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.text((12, 64), loan_label[:20], TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.text((12, 78), "Registrado con exito", TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((6, 114), "C:Finalizar", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def show_return_bucket_open(self, loan_label: str, bucket_number: int):
        self._display.fillrect((8, 44), (144, 58), TFT.BLUE)
        self._display.text((12, 50), f"Almacen {bucket_number} abierto!", TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.text((12, 64), loan_label[:20], TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.text((12, 78), "Guarda el material", TFT.WHITE, sysfont, 1, False, TFT.BLUE)
        self._display.fillrect((0, 108), (160, 20), TFT.BLUE)
        self._display.text((6, 114), "C:Cerrar y salir", TFT.WHITE, sysfont, 1, False, TFT.BLUE)

    def test(self, user):
        self._display.fill(TFT.WHITE)          
        self._display.text((10, 50), user["name"], TFT.BLUE, sysfont, 2, False, TFT.WHITE) 
        self._display.text((10, 70), user["lastName"], TFT.BLUE, sysfont, 2, False, TFT.WHITE)
