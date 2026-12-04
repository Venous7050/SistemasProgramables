# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Verificar camera config mediante pruebas automatizadas.
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from servidor import configuracion


class TestCameraConfig(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.file = self.root / '.env'
        for setting in (patch.object(configuracion, 'REPO_ROOT', self.root),
                        patch.object(configuracion, '_CAMERA_EXTERNAL_ENV', {})):
            setting.start()
            self.addCleanup(setting.stop)

    def test_un_origen_genera_ambos_endpoints_y_se_relee(self):
        self.file.write_text('CAMERA_BASE_URL=http://camara-a.local:8080\n', encoding='utf8')
        self.assertEqual(configuracion.obtener_urls_camara(),
                         ('http://camara-a.local:8080/shot.jpg', 'http://camara-a.local:8080/video'))
        self.file.write_text('CAMERA_BASE_URL=http://camara-b.local:8080\n', encoding='utf8')
        self.assertEqual(configuracion.obtener_urls_camara()[1], 'http://camara-b.local:8080/video')

    def test_legacy_solo_sin_origen_y_configuracion_invalida(self):
        self.file.write_text('CAMERA_STREAM_URL=http://legacy.local/video\n', encoding='utf8')
        self.assertEqual(configuracion.obtener_urls_camara(), ('', 'http://legacy.local/video'))
        self.file.write_text('CAMERA_BASE_URL=http://camara.local/video\n', encoding='utf8')
        with self.assertRaises(ValueError):
            configuracion.obtener_urls_camara()
