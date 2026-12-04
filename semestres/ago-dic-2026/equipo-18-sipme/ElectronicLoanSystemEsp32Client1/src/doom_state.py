# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   doom_state.py
# Objetivo:  Implementa el modo oculto DOOM raycaster 3D y audio PWM en la terminal.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

import asyncio
import math
import time
from machine import Pin, PWM
from ST7735 import TFT
from sysfont import sysfont


def _rgb565_bytes(r: int, g: int, b: int) -> tuple[int, int]:
    """Convierte RGB (0-255) a tupla (hi, lo) en formato RGB565."""
    c = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    return (c >> 8) & 0xFF, c & 0xFF


class DoomState:
    """Minijuego DOOM (raycaster 3D) encapsulado con su propio renderizado TFT."""

    SCREEN_W = 160
    SCREEN_H = 128
    VIEW_H = 96
    HUD_Y = 96
    HUD_H = 32
    COL_W = 8
    NUM_RAYS = SCREEN_W // COL_W
    HALF_VIEW = VIEW_H // 2
    FOV = 1.0472

    E1M1_RIFF = (
        (165, 85), (165, 85), (330, 120),
        (165, 85), (165, 85), (294, 120),
        (165, 85), (165, 85), (262, 120),
        (165, 85), (165, 85), (233, 120),
        (165, 85), (165, 85), (247, 100), (262, 120),
        (165, 85), (165, 85), (330, 120),
        (165, 85), (165, 85), (294, 120),
        (165, 85), (165, 85), (262, 120),
        (165, 85), (165, 85), (233, 240),
    )

    WORLD_MAP = (
        (1, 1, 1, 1, 1, 1, 1, 1, 1, 1),
        (1, 0, 0, 0, 2, 0, 0, 0, 4, 1),
        (1, 0, 1, 0, 2, 0, 3, 0, 0, 1),
        (1, 0, 1, 0, 0, 0, 3, 3, 0, 1),
        (1, 0, 0, 0, 0, 0, 0, 0, 0, 1),
        (1, 2, 2, 0, 1, 1, 0, 2, 0, 1),
        (1, 0, 0, 0, 1, 0, 0, 2, 0, 1),
        (1, 0, 3, 0, 0, 0, 0, 0, 0, 1),
        (1, 0, 3, 0, 0, 0, 2, 0, 0, 1),
        (1, 1, 1, 1, 1, 1, 1, 1, 1, 1),
    )

    WALL_COLORS = {
        1: (185, 45, 35),
        2: (130, 135, 145),
        3: (45, 95, 185),
        4: (210, 170, 30),
    }

    def __init__(self, keypad, display, buzzer_pin: int = 19):
        self._keypad = keypad
        self._display = display
        self._tft = display._display
        self._buzzer_pin = buzzer_pin
        self._pwm = None
        self._row_bytes = self.COL_W * 2
        self._col_buf = bytearray(self.COL_W * self.VIEW_H * 2)
        self._z_buffer = [100.0] * self.NUM_RAYS
        self._ceil_color = _rgb565_bytes(30, 24, 38)
        self._floor_color = _rgb565_bytes(55, 50, 45)
        self._dmg_ceil_color = _rgb565_bytes(110, 15, 15)
        self._angle_offsets = [
            (col - self.NUM_RAYS * 0.5) * (self.FOV / self.NUM_RAYS)
            for col in range(self.NUM_RAYS)
        ]
        self._cos_offsets = [math.cos(a) for a in self._angle_offsets]
        self._last_hud = None
        self._reset_game()

    def _reset_game(self):
        self._px = 1.5
        self._py = 1.5
        self._pa = 0.0
        self._hp = 100
        self._ammo = 24
        self._kills = 0
        self._fire_timer = 0
        self._damage_flash = 0
        self._status = "PLAYING"
        self._enemies = [
            {"x": 4.5, "y": 4.5, "hp": 2, "alive": True, "cd": 0},
            {"x": 7.5, "y": 2.5, "hp": 2, "alive": True, "cd": 0},
            {"x": 6.5, "y": 7.5, "hp": 3, "alive": True, "cd": 0},
            {"x": 2.5, "y": 6.5, "hp": 2, "alive": True, "cd": 0},
        ]
        self._total_enemies = len(self._enemies)

    async def _music_loop(self):
        try:
            self._pwm = PWM(Pin(self._buzzer_pin), freq=165, duty=0)
            while True:
                for freq, dur in self.E1M1_RIFF:
                    if self._status == "PLAYING":
                        self._pwm.freq(freq)
                        self._pwm.duty(256)
                        await asyncio.sleep_ms(dur)
                        self._pwm.duty(0)
                        await asyncio.sleep_ms(22)
                    else:
                        self._pwm.duty(0)
                        await asyncio.sleep_ms(120)
        except asyncio.CancelledError:
            pass
        finally:
            self._stop_buzzer()

    def _stop_buzzer(self):
        if self._pwm is not None:
            try:
                self._pwm.duty(0)
                self._pwm.deinit()
            except Exception:
                pass
            self._pwm = None
        try:
            Pin(self._buzzer_pin, Pin.OUT).value(0)
        except Exception:
            pass

    async def start(self):
        self._keypad.set_deadbounce(35)
        music_task = asyncio.create_task(self._music_loop())
        try:
            self._draw_splash()
            await asyncio.sleep_ms(1100)
            self._draw_hud_base()

            while True:
                key = self._keypad.get_key()
                if key == "D":
                    return

                if self._status == "PLAYING":
                    if key is not None:
                        self._handle_input(key)
                    self._update_enemies()
                    self._render_3d()
                    self._draw_weapon()
                    self._update_hud()
                else:
                    if key in ("C", "5", "A"):
                        self._reset_game()
                        self._draw_hud_base()

                await asyncio.sleep_ms(1)
        finally:
            music_task.cancel()
            self._stop_buzzer()
            self._keypad.set_deadbounce(400)

    def _is_wall(self, x: float, y: float) -> int:
        mx = int(x)
        my = int(y)
        if my < 0 or my >= len(self.WORLD_MAP) or mx < 0 or mx >= len(self.WORLD_MAP[0]):
            return 1
        return self.WORLD_MAP[my][mx]

    def _try_move(self, dx: float, dy: float):
        margin = 0.22
        nx = self._px + dx
        ny = self._py + dy
        if self._is_wall(nx + (margin if dx > 0 else -margin), self._py) == 0:
            self._px = nx
        if self._is_wall(self._px, ny + (margin if dy > 0 else -margin)) == 0:
            self._py = ny

    def _handle_input(self, key: str):
        move_step = 0.24
        rot_step = 0.20
        cos_a = math.cos(self._pa)
        sin_a = math.sin(self._pa)

        if key == "2":
            self._try_move(cos_a * move_step, sin_a * move_step)
        elif key == "8":
            self._try_move(-cos_a * move_step, -sin_a * move_step)
        elif key == "4":
            self._pa -= rot_step
        elif key == "6":
            self._pa += rot_step
        elif key == "1":
            self._try_move(sin_a * move_step, -cos_a * move_step)
        elif key == "3":
            self._try_move(-sin_a * move_step, cos_a * move_step)
        elif key in ("5", "A", "C"):
            self._shoot()

    def _shoot(self):
        if self._ammo <= 0 or self._fire_timer > 0:
            return
        self._ammo -= 1
        self._fire_timer = 3

        best_idx = -1
        best_dist = 999.0
        for idx, e in enumerate(self._enemies):
            if not e["alive"]:
                continue
            dx = e["x"] - self._px
            dy = e["y"] - self._py
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > 8.0:
                continue
            angle = math.atan2(dy, dx) - self._pa
            while angle > math.pi:
                angle -= 2 * math.pi
            while angle < -math.pi:
                angle += 2 * math.pi
            hit_tolerance = 0.22 / max(dist, 0.5)
            if abs(angle) <= max(hit_tolerance, 0.14):
                ray_dist = self._cast_single_ray(self._pa + angle)
                if dist < ray_dist and dist < best_dist:
                    best_dist = dist
                    best_idx = idx

        if best_idx >= 0:
            enemy = self._enemies[best_idx]
            enemy["hp"] -= 1
            if enemy["hp"] <= 0:
                enemy["alive"] = False
                self._kills += 1
                if self._kills >= self._total_enemies:
                    self._status = "VICTORY"
                    self._draw_end_screen("VICTORY!", TFT.GREEN, "Todos eliminados")

    def _update_enemies(self):
        if self._fire_timer > 0:
            self._fire_timer -= 1
        if self._damage_flash > 0:
            self._damage_flash -= 1

        for e in self._enemies:
            if not e["alive"]:
                continue
            dx = self._px - e["x"]
            dy = self._py - e["y"]
            dist = math.sqrt(dx * dx + dy * dy)

            if 0.65 < dist < 5.5:
                step = 0.045
                nx = e["x"] + (dx / dist) * step
                ny = e["y"] + (dy / dist) * step
                if self._is_wall(nx, e["y"]) == 0:
                    e["x"] = nx
                if self._is_wall(e["x"], ny) == 0:
                    e["y"] = ny

            if e["cd"] > 0:
                e["cd"] -= 1
            elif dist <= 0.85:
                self._hp = max(0, self._hp - 12)
                self._damage_flash = 2
                e["cd"] = 12
                if self._hp <= 0:
                    self._status = "GAMEOVER"
                    self._draw_end_screen("GAME OVER", TFT.RED, "Has muerto")
                    return

    def _cast_single_ray(self, ray_angle: float) -> float:
        ray_dx = math.cos(ray_angle)
        ray_dy = math.sin(ray_angle)
        map_x = int(self._px)
        map_y = int(self._py)

        delta_x = abs(1.0 / ray_dx) if abs(ray_dx) > 1e-6 else 1e6
        delta_y = abs(1.0 / ray_dy) if abs(ray_dy) > 1e-6 else 1e6

        if ray_dx < 0:
            step_x = -1
            side_x = (self._px - map_x) * delta_x
        else:
            step_x = 1
            side_x = (map_x + 1.0 - self._px) * delta_x

        if ray_dy < 0:
            step_y = -1
            side_y = (self._py - map_y) * delta_y
        else:
            step_y = 1
            side_y = (map_y + 1.0 - self._py) * delta_y

        for _ in range(20):
            if side_x < side_y:
                side_x += delta_x
                map_x += step_x
                side = 0
            else:
                side_y += delta_y
                map_y += step_y
                side = 1
            if self._is_wall(map_x, map_y) > 0:
                if side == 0:
                    return max(0.1, side_x - delta_x)
                return max(0.1, side_y - delta_y)
        return 10.0

    def _render_3d(self):
        if self._status != "PLAYING":
            return

        ceil_hi, ceil_lo = self._dmg_ceil_color if self._damage_flash > 0 else self._ceil_color
        floor_hi, floor_lo = self._floor_color

        buf = self._col_buf
        col_w = self.COL_W
        row_bytes = self._row_bytes
        view_h = self.VIEW_H
        half_view = self.HALF_VIEW
        px = self._px
        py = self._py
        pa = self._pa
        world_map = self.WORLD_MAP
        map_h = len(world_map)
        map_w = len(world_map[0])

        ceil_row = bytes((ceil_hi, ceil_lo)) * col_w
        floor_row = bytes((floor_hi, floor_lo)) * col_w

        for col in range(self.NUM_RAYS):
            ray_angle = pa + self._angle_offsets[col]
            ray_dx = math.cos(ray_angle)
            ray_dy = math.sin(ray_angle)

            map_x = int(px)
            map_y = int(py)
            delta_x = abs(1.0 / ray_dx) if abs(ray_dx) > 1e-6 else 1e6
            delta_y = abs(1.0 / ray_dy) if abs(ray_dy) > 1e-6 else 1e6

            if ray_dx < 0:
                step_x = -1
                side_x = (px - map_x) * delta_x
            else:
                step_x = 1
                side_x = (map_x + 1.0 - px) * delta_x

            if ray_dy < 0:
                step_y = -1
                side_y = (py - map_y) * delta_y
            else:
                step_y = 1
                side_y = (map_y + 1.0 - py) * delta_y

            wall_type = 1
            side = 0
            for _ in range(20):
                if side_x < side_y:
                    side_x += delta_x
                    map_x += step_x
                    side = 0
                else:
                    side_y += delta_y
                    map_y += step_y
                    side = 1
                if map_y < 0 or map_y >= map_h or map_x < 0 or map_x >= map_w:
                    wall_type = 1
                    break
                wt = world_map[map_y][map_x]
                if wt > 0:
                    wall_type = wt
                    break

            raw_dist = (side_x - delta_x) if side == 0 else (side_y - delta_y)
            perp_dist = max(0.15, raw_dist * self._cos_offsets[col])
            self._z_buffer[col] = perp_dist

            line_h = int(view_h / perp_dist)
            draw_start = max(0, half_view - (line_h >> 1))
            draw_end = min(view_h - 1, half_view + (line_h >> 1))

            base_r, base_g, base_b = self.WALL_COLORS.get(wall_type, (180, 50, 50))
            shade = max(0.25, min(1.0, 1.35 / (1.0 + perp_dist * 0.35)))
            if side == 1:
                shade *= 0.72
            w_hi, w_lo = _rgb565_bytes(int(base_r * shade), int(base_g * shade), int(base_b * shade))

            wall_h = draw_end - draw_start + 1
            floor_h = view_h - 1 - draw_end
            if draw_start > 0:
                end_ceil = draw_start * row_bytes
                buf[0:end_ceil] = ceil_row * draw_start
            else:
                end_ceil = 0

            end_wall = end_ceil + wall_h * row_bytes
            buf[end_ceil:end_wall] = bytes((w_hi, w_lo)) * (col_w * wall_h)

            if floor_h > 0:
                buf[end_wall:view_h * row_bytes] = floor_row * floor_h

            x0 = col * col_w
            self._tft.image(x0, 0, x0 + col_w - 1, view_h - 1, buf)

        self._render_enemies()

    def _render_enemies(self):
        visible = []
        for e in self._enemies:
            if not e["alive"]:
                continue
            dx = e["x"] - self._px
            dy = e["y"] - self._py
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < 0.35 or dist > 8.5:
                continue
            angle = math.atan2(dy, dx) - self._pa
            while angle > math.pi:
                angle -= 2 * math.pi
            while angle < -math.pi:
                angle += 2 * math.pi
            if abs(angle) < self.FOV * 0.65:
                visible.append((dist, angle, e))

        visible.sort(key=lambda item: item[0], reverse=True)
        imp_body = TFT.color(200, 70, 30)
        imp_head = TFT.color(230, 110, 50)
        imp_eye = TFT.YELLOW

        for dist, angle, _ in visible:
            screen_x = int((0.5 + angle / self.FOV) * self.SCREEN_W)
            col_idx = screen_x // self.COL_W
            if col_idx < 0 or col_idx >= self.NUM_RAYS:
                continue
            if dist >= self._z_buffer[col_idx]:
                continue

            spr_h = min(self.VIEW_H - 8, int(self.VIEW_H / dist * 0.72))
            spr_w = max(8, int(spr_h * 0.65))
            x0 = max(0, screen_x - (spr_w >> 1))
            y0 = max(2, self.HALF_VIEW - (spr_h >> 1) + int(spr_h * 0.12))
            if y0 + spr_h > self.VIEW_H:
                spr_h = self.VIEW_H - y0
            if spr_w <= 2 or spr_h <= 4:
                continue

            # Cuerpo y cabeza del demonio
            head_h = max(3, spr_h // 3)
            self._tft.fillrect((x0, y0 + head_h), (spr_w, spr_h - head_h), imp_body)
            self._tft.fillrect((x0 + 1, y0), (max(2, spr_w - 2), head_h), imp_head)
            if spr_w >= 10:
                eye_y = y0 + max(1, head_h // 3)
                self._tft.fillrect((x0 + 2, eye_y), (2, 2), imp_eye)
                self._tft.fillrect((x0 + spr_w - 4, eye_y), (2, 2), imp_eye)

    def _draw_weapon(self):
        if self._status != "PLAYING":
            return
        recoil = 6 if self._fire_timer > 0 else 0
        gx = 68
        gy = self.VIEW_H - 22 + recoil
        if self._fire_timer >= 2:
            self._tft.fillcircle((80, gy - 4), 7, TFT.YELLOW)
            self._tft.fillcircle((80, gy - 4), 4, TFT.RED)
        self._tft.fillrect((gx + 6, gy), (12, 16 - recoil), TFT.GRAY)
        self._tft.fillrect((gx + 2, gy + 10), (20, 12 - recoil), TFT.color(90, 55, 25))
        # Mira central
        self._tft.hline((77, self.HALF_VIEW), 7, TFT.GREEN)
        self._tft.vline((80, self.HALF_VIEW - 3), 7, TFT.GREEN)

    def _draw_splash(self):
        self._tft.fill(TFT.BLACK)
        self._tft.fillrect((0, 0), (160, 22), TFT.MAROON)
        self._tft.text((34, 4), "DOOM", TFT.YELLOW, sysfont, 2, False, TFT.MAROON)
        self._tft.text((18, 34), "2/8:Mov  4/6:Girar", TFT.WHITE, sysfont, 1, False, TFT.BLACK)
        self._tft.text((18, 48), "1/3:Strafe", TFT.WHITE, sysfont, 1, False, TFT.BLACK)
        self._tft.text((18, 62), "5/A/C:Disparar", TFT.YELLOW, sysfont, 1, False, TFT.BLACK)
        self._tft.text((18, 76), "D:Salir al Login", TFT.CYAN, sysfont, 1, False, TFT.BLACK)
        self._tft.text((28, 102), "Cargando...", TFT.GRAY, sysfont, 1, False, TFT.BLACK)

    def _draw_hud_base(self):
        self._last_hud = None
        self._tft.fillrect((0, self.HUD_Y), (self.SCREEN_W, self.HUD_H), TFT.color(40, 40, 48))
        self._tft.hline((0, self.HUD_Y), self.SCREEN_W, TFT.GRAY)
        self._tft.text((4, self.HUD_Y + 20), "5:Fire  D:Salir", TFT.GRAY, sysfont, 1, False, TFT.color(40, 40, 48))
        self._update_hud()

    def _update_hud(self):
        hud_state = (self._hp, self._ammo, self._kills)
        if hud_state == self._last_hud:
            return
        self._last_hud = hud_state
        bg = TFT.color(40, 40, 48)
        hp_col = TFT.GREEN if self._hp > 40 else TFT.RED
        self._tft.fillrect((4, self.HUD_Y + 4), (152, 12), bg)
        self._tft.text((4, self.HUD_Y + 5), f"HP:{self._hp}", hp_col, sysfont, 1, False, bg)
        self._tft.text((58, self.HUD_Y + 5), f"AM:{self._ammo}", TFT.YELLOW, sysfont, 1, False, bg)
        self._tft.text((106, self.HUD_Y + 5), f"K:{self._kills}/{self._total_enemies}", TFT.CYAN, sysfont, 1, False, bg)

    def _draw_end_screen(self, title: str, color: int, subtitle: str):
        self._tft.fillrect((14, 18), (132, 66), TFT.BLACK)
        self._tft.rect((14, 18), (132, 66), color)
        self._tft.text((28, 26), title, color, sysfont, 2, False, TFT.BLACK)
        self._tft.text((24, 50), subtitle[:20], TFT.WHITE, sysfont, 1, False, TFT.BLACK)
        self._tft.text((22, 66), "C:Reintentar D:Salir", TFT.YELLOW, sysfont, 1, False, TFT.BLACK)
