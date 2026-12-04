# Piezas impresas en 3D — MEOWGUARD

Archivos de diseño del chasis y soportes del carrito. Los `.stl` sirven para imprimir directamente; los `.3mf` son proyectos del laminador (ElegooSlicer / OrcaSlicer 2.4.2) y se abren con ese programa.

## Piezas

| Archivo | Formato | Medidas del modelo (mm, X × Y × Z) |
|---|---|---|
| `stl/Tapa_Cuna_Motor_Cinchos.stl` | STL | 88.5 × 92.0 × 13.7 |
| `stl/Tanque_M3.stl` | STL | 85.4 × 30.0 × 43.0 |
| `stl/T_TPU.stl` | STL | 33.2 × 45.6 × 25.5 |
| `stl/Tubo_Ventana_Izquierda_TPU.stl` | STL | 56.6 × 21.8 × 132.8 |
| `3mf/Cuerpo_Superior.3mf` | 3MF (proyecto con configuración de impresión) | — |
| `3mf/Base_Esp32.3mf` | 3MF | — |
| `3mf/Nivel.3mf` | 3MF | — |
| `3mf/Soporte.3mf` | 3MF | — |
| `3mf/Sostenedor_Tornillos.3mf` | 3MF | — |
| `3mf/separador_tornillo.3mf` | 3MF | — |

Las medidas de los STL se calcularon de la geometría del archivo.

## Parámetros de impresión

Tomados del proyecto `Cuerpo_Superior.3mf`, el único que conserva la configuración del laminador:

| Parámetro | Valor |
|---|---|
| Impresora | Elegoo Centauri 2, boquilla 0.4 mm |
| Material | PETG (Elegoo Rapid PETG) |
| Altura de capa | 0.20 mm |
| Perímetros (paredes) | 2 |
| Capas superiores / inferiores | 5 / 3 |
| Relleno | 15 %, rectilíneo |
| Temperatura de boquilla | 250 °C |
| Temperatura de cama | 70 °C (placa PEI texturizada) |
| Soportes | No |
| Borde de adherencia (brim) | Automático |

Las piezas con `TPU` en el nombre (`T_TPU`, `Tubo_Ventana_Izquierda_TPU`) están pensadas para material flexible. PENDIENTE: registrar aquí la temperatura, la velocidad y el relleno con los que se imprimieron realmente.

## Adaptador llanta–eje del motorreductor

PENDIENTE (lo pidió la maestra en la revisión): indicar cuál de estos archivos es el adaptador que acopla las llantas al eje de los motorreductores, y agregar:

- Material y parámetros con los que se imprimió el adaptador.
- Medidas del eje del motorreductor (diámetro, forma, por ejemplo con caras planas, y largo).
- Una foto del acople montado, en `media/` (por ejemplo `media/acople_llanta_eje.jpg`) y enlazada desde este archivo.
