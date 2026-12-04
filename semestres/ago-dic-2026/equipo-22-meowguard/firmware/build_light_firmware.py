# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: build_light_firmware.py
# Objetivo: Generar la aplicación modular, cargador y ZIP con menor presión de memoria.

"""Build a RAM-friendlier multi-file firmware and ZIP for Thonny upload."""
import ast
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent
FIREBASE = ROOT.parent / 'firebase'
TARGET = ROOT / 'firmware_ligero'


def src(name):
    return (FIREBASE if name.startswith('firebase_') else ROOT) / name
MODULES = ('battery.py', 'navigation.py', 'control.py', 'mqtt_config.py',
           'mqtt_control.py', 'firebase_config.py', 'firebase_sync.py', 'firebase_ca.py', 'wifi_connection.py')


class StripDocstrings(ast.NodeTransformer):
    def strip(self, node):
        self.generic_visit(node)
        if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
            node.body.pop(0)
        return node
    visit_Module = strip
    visit_ClassDef = strip
    visit_FunctionDef = strip
    visit_AsyncFunctionDef = strip


def write_python(name, tree):
    code = ast.unparse(ast.fix_missing_locations(StripDocstrings().visit(tree))) + '\n'
    compile(code, name, 'exec')
    (TARGET / name).write_text(code, encoding='utf-8')


def build():
    TARGET.mkdir(exist_ok=True)
    tree = ast.parse((ROOT / 'main.py').read_text(encoding='utf-8'))
    html = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(item, ast.Name) and item.id == 'PAGE' for item in node.targets))
    page = TARGET / 'index.html'
    page.write_text(html, encoding='utf-8')
    rewritten = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(item, ast.Name) and item.id == 'PAGE' for item in node.targets):
            continue
        if isinstance(node, ast.If) and isinstance(node.test, ast.Compare) and isinstance(node.test.left, ast.Name) and node.test.left.id == '__name__':
            # The small loader calls run() after importing all modules from flash.
            run = ast.parse('def run():\n    pass').body[0]
            run.body = node.body
            rewritten.append(run)
            continue
        if isinstance(node, ast.AsyncFunctionDef) and node.name == 'handle':
            class StreamHTML(ast.NodeTransformer):
                def visit_Expr(self, expr):
                    if 'PAGE.encode()' in ast.unparse(expr):
                        return ast.parse('await stream_page(writer)').body[0]
                    return self.generic_visit(expr)
            node = StreamHTML().visit(node)
        rewritten.append(node)
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            rewritten.append(ast.parse('gc.collect()').body[0])
    helpers = ast.parse('''
import gc
import os

async def stream_page(writer):
    try:
        length = os.stat('index.html')[6]
        page = open('index.html', 'rb')
    except OSError:
        writer.write(response(b'Falta index.html: copiar todos los archivos del paquete.', status='500 Internal Server Error'))
        return
    try:
        header = ('HTTP/1.1 200 OK\\r\\nContent-Type: text/html; charset=utf-8\\r\\nCache-Control: no-store\\r\\nConnection: close\\r\\nContent-Length: ' + str(length) + '\\r\\n\\r\\n').encode()
        writer.write(header)
        await asyncio.wait_for(writer.drain(), 1)
        while True:
            block = page.read(512)
            if not block:
                break
            writer.write(block)
            await asyncio.wait_for(writer.drain(), 1)
    finally:
        page.close()
''').body
    tree.body = helpers + rewritten
    write_python('app.py', tree)
    for name in MODULES:
        write_python(name, ast.parse(src(name).read_text(encoding='utf-8')))
    cfg = ast.parse(src('firebase_config.py').read_text(encoding='utf-8'))
    options = [node for node in cfg.body if isinstance(node, ast.Assign) and any(
        isinstance(item, ast.Name) and item.id in ('WIFI_SSID', 'WIFI_PASSWORD', 'FIREBASE_URL', 'FIREBASE_AUTH_TOKEN') for item in node.targets)]
    loader = ast.parse('''
import gc
from machine import Pin
for number in (13, 33, 27, 32):
    Pin(number, Pin.OUT, value=0)
gc.collect()
try:
    import firebase_config as config
    config.WIFI_SSID = WIFI_SSID
    config.WIFI_PASSWORD = WIFI_PASSWORD
    config.FIREBASE_URL = FIREBASE_URL
    config.FIREBASE_AUTH_TOKEN = FIREBASE_AUTH_TOKEN
    gc.collect()
    from wifi_connection import prepare_network
    print('Preparando WiFi antes de cargar la aplicacion; RAM libre:', gc.mem_free())
    prepare_network(config)
    gc.collect()
    print('Cargando modulos; RAM libre:', gc.mem_free())
    import app
    gc.collect()
    print('Iniciando MEOWGUARD; RAM libre:', gc.mem_free())
    app.run()
except (MemoryError, OSError) as error:
    for number in (13, 33, 27, 32):
        Pin(number, Pin.OUT, value=0)
    gc.collect()
    print('Fallo de arranque:', error)
    print('Ejecutar diagnostico_memoria.py y compartir el resultado.')
    raise
''')
    loader.body = options + loader.body
    write_python('main.py', loader)
    diagnostic = '''import gc
import sys
import os
gc.collect()
print('MicroPython:', sys.version)
print('Placa:', os.uname())
print('RAM libre:', gc.mem_free())
print('RAM usada:', gc.mem_alloc())
print('Formato MPY:', getattr(sys.implementation, '_mpy', 'desconocido'))
try:
    import esp32
    print('Heap nativo WiFi:', esp32.idf_heap_info(esp32.HEAP_DATA))
except (ImportError, AttributeError):
    print('Heap nativo WiFi: no disponible en esta version')
print('Archivos:', os.listdir())
'''
    (TARGET / 'diagnostico_memoria.py').write_text(diagnostic, encoding='utf-8')
    guide = '''MEOWGUARD - PAQUETE MODULAR DE MENOR CONSUMO DE RAM

1. Editar WIFI_SSID y WIFI_PASSWORD al principio de main.py. Copiar los valores
   de tu version anterior si ya los habias configurado. No compartir claves.
2. Con Thonny, copiar TODOS los archivos .py e index.html de esta carpeta a la
   raiz del sistema de archivos del ESP32. Reemplazar el main.py anterior.
   No copiar solo main.py: este cargador necesita app.py y los demas modulos.
3. Reiniciar con Ctrl+D. No ejecutar el archivo unificado antiguo por F5.
   Despues de este cambio de version, apagar y encender completamente la placa
   para limpiar el estado previo del controlador WiFi.
4. Si falta memoria, detener el programa con Ctrl+C y ejecutar
   diagnostico_memoria.py; compartir su salida. No contiene contrasenas.

Se conserva: automatico a20cm, manual sin bloqueo, potencia, MQTT, bateria y
Firebase. La pagina index.html se sirve en bloques de512bytes desde flash.
WiFi se activa antes de importar la aplicacion. Los errores de conexion tienen
15s de espera entre reintentos; no se reinicia el punto de acceso para reparar STA.
Se reduce memoria temporal de compilacion; esto no garantiza memoria
suficiente para TLS en todas las variantes/versiones de ESP32.
'''
    (TARGET / 'LEEME.txt').write_text(guide, encoding='utf-8')
    archive = ROOT / 'MEOWGUARD_firmware_ligero.zip'
    files = ['main.py', 'app.py', 'index.html', 'diagnostico_memoria.py', 'LEEME.txt'] + list(MODULES)
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as package:
        for name in files:
            package.write(TARGET / name, arcname=name)
    print('Paquete ligero:', archive)
    print('main.py:', (TARGET / 'main.py').stat().st_size, 'bytes; app.py:', (TARGET / 'app.py').stat().st_size, 'bytes')


if __name__ == '__main__':
    build()
