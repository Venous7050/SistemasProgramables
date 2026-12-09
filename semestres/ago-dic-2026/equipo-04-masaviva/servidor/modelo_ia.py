# ==============================================================================
# Proyecto:    MasaViva - Incubadora inteligente de masa madre con IoT e IA
# Archivo:     Servidor/modelo_ia.py
# Objetivo:    Modelo de IA que predice a qué hora la masa madre va a duplicar
#              su volumen. Usa aprendizaje automático supervisado (regresión
#              lineal robusta de Huber, scikit-learn) entrenado en tiempo real
#              con las lecturas del sensor ultrasónico.
# Integrantes: Juan Pablo Mateo Vázquez Ortega       No. control: 23240446
#              Diego Alejandro Morales Vega          No. control: 22240344
#              Christopher Leonardo Troncoso Ponce   No. control: 23240378
# Materia:     Sistemas Programables - Instituto Tecnológico de León
# Grupo:       7D            Maestra: Tapia Ibarra Ma Verónica
# Fecha:       Diciembre 2026
# ==============================================================================
"""
¿Por qué regresión de Huber y no una regresión lineal normal?

El HC-SR04 a veces rebota en las paredes del frasco y da lecturas que brincan
(ej. 28 % y luego 50 % sin que la masa se mueva). Una regresión de mínimos
cuadrados normal se "jala" mucho hacia esos valores raros porque eleva el error
al cuadrado. La pérdida de Huber es cuadrática para errores chicos y lineal para
errores grandes, entonces los datos atípicos pesan mucho menos y la recta sigue
la tendencia real de la masa.

Flujo del modelo:
  1. Guardar puntos (tiempo, % de crecimiento, temperatura).
  2. Si el % baja de golpe más de 25 puntos -> la alimentaron, se reinicia.
  3. Tomar solo la ventana reciente (ej. últimas 2 h).
  4. Entrenar HuberRegressor: % = m * minutos + b
  5. m = velocidad de fermentación (% por minuto).
  6. Extrapolar cuándo % = 100  ->  hora estimada en que estará lista.
  7. Calcular R² para saber qué tan confiable es la predicción.
"""
import time
from datetime import datetime

import numpy as np
from sklearn.linear_model import HuberRegressor, LinearRegression
from sklearn.metrics import r2_score


class PredictorFermentacion:

    def __init__(self, ventana_min=120, lapso_min=10, min_puntos=5,
                 cada_seg=20, pronto_min=30, **_):
        self.ventana_min = ventana_min
        self.lapso_min = lapso_min
        self.min_puntos = min_puntos
        self.cada_seg = cada_seg
        self.pronto_min = pronto_min
        self.puntos = []          # lista de (timestamp_s, pct, temp)

    # ------------------------------------------------------------------
    def reiniciar(self):
        self.puntos = []

    def agregar(self, t, pct, temp=None, forzar=False):
        """Agrega una lectura. Regresa True si se guardó."""
        if self.puntos:
            t_ult = self.puntos[-1][0]
            # Comparamos contra la mediana de los últimos 5 puntos (no contra
            # el último, que puede ser una lectura rara del sensor)
            recientes = sorted(p[1] for p in self.puntos[-5:])
            referencia = recientes[len(recientes) // 2]
            if pct < referencia - 25:            # bajó de golpe: la alimentaron
                self.reiniciar()
            elif not forzar and (t - t_ult) < self.cada_seg:
                return False                     # muy pronto, no guardar
        self.puntos.append((t, float(pct), temp))
        return True

    # ------------------------------------------------------------------
    def _ventana(self, ahora):
        limite = ahora - self.ventana_min * 60
        return [p for p in self.puntos if p[0] >= limite]

    @staticmethod
    def _entrenar(x, y):
        """Entrena Huber; si no converge (pocos datos), usa lineal normal."""
        X = x.reshape(-1, 1)
        try:
            modelo = HuberRegressor(epsilon=1.35, max_iter=500).fit(X, y)
            nombre = "HuberRegressor"
        except Exception:
            modelo = LinearRegression().fit(X, y)
            nombre = "LinearRegression"
        m = float(modelo.coef_[0])
        b = float(modelo.intercept_)
        r2 = float(r2_score(y, modelo.predict(X))) if len(set(y)) > 1 else 0.0
        return m, b, max(0.0, r2), nombre

    # ------------------------------------------------------------------
    def predecir(self, ahora=None):
        """Regresa un diccionario con la predicción y el estado."""
        ahora = ahora or time.time()
        datos = self._ventana(ahora)
        base = {"n": len(datos), "modelo": "HuberRegressor", "ts": int(ahora * 1000)}

        if datos and datos[-1][1] >= 100:
            return {**base, "estado": "LISTA", "pct_actual": datos[-1][1],
                    "minutos_faltan": 0, "mensaje": "La masa ya dobló su tamaño"}

        lapso = (datos[-1][0] - datos[0][0]) / 60 if len(datos) > 1 else 0
        if len(datos) < self.min_puntos or lapso < self.lapso_min:
            return {**base, "estado": "SIN_DATOS",
                    "mensaje": "Juntando datos ({:.1f} de {} min)".format(lapso, self.lapso_min)}

        t0 = datos[0][0]
        x = np.array([(p[0] - t0) / 60 for p in datos])      # minutos
        y = np.array([p[1] for p in datos])                   # % crecimiento
        m, b, r2, nombre = self._entrenar(x, y)

        confianza = "Alta" if r2 >= 0.8 else "Media" if r2 >= 0.5 else "Baja"
        x_ult = (datos[-1][0] - t0) / 60
        pct_ahora = m * x_ult + b
        res = {**base, "modelo": nombre, "velocidad_pct_h": round(m * 60, 2),
               "r2": round(r2, 3), "confianza": confianza,
               "pct_actual": round(pct_ahora, 1),
               "desde_ts": int(datos[-1][0] * 1000)}

        if m <= 0.005:                                       # < 0.3 %/h
            return {**res, "estado": "NO_CRECE",
                    "mensaje": "La masa no está subiendo"}

        faltan = max(0.0, (100 - pct_ahora) / m)
        if faltan > 48 * 60:
            return {**res, "estado": "NO_CRECE", "minutos_faltan": round(faltan),
                    "mensaje": "Va muy lento (más de 48 h)"}

        t_lista = datos[-1][0] + faltan * 60
        estado = "LISTA" if faltan <= 0 else "PRONTO" if faltan <= self.pronto_min else "FERMENTANDO"
        temps = [p[2] for p in datos if p[2] is not None]
        temp_prom = round(sum(temps) / len(temps), 1) if temps else None

        return {**res, "estado": estado,
                "minutos_faltan": round(faltan, 1),
                "hora_lista": datetime.fromtimestamp(t_lista).strftime("%Y-%m-%d %H:%M"),
                "hora_lista_ts": int(t_lista * 1000),
                "temp_promedio": temp_prom,
                "mensaje": "Estará lista en aprox. {} h {} min".format(int(faltan // 60), int(faltan % 60))}
