# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Verificar archive history mediante pruebas automatizadas.
import importlib.util
from pathlib import Path
import unittest
spec = importlib.util.spec_from_file_location('archive_history', Path(__file__).resolve().parents[1] / 'archive-history.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ArchiveTests(unittest.TestCase):
    def plan(self):
        return module.plan_for({'paths': {'historico_accidentes': {
            'visible': {'timestamp': 3, 'tipo': 'EMERGENCIA_CONFIRMADA'},
            'manual': {'timestamp': 2, 'tipo': 'CAPTURA_MANUAL'},
            'drill': {'timestamp': 1, 'tipo': 'SIMULACRO'},
        }, 'vistas/emergencias': {'visible': {'timestamp': 3}}}}, 'fixed')

    def test_preserva_fuentes_y_clasificacion_sin_inferir_pruebas_por_fecha(self):
        plan = self.plan()
        self.assertEqual(plan['records']['manual']['clasificacion'], 'HISTORICO_SIN_CLASIFICAR')
        self.assertEqual(plan['records']['drill']['tipo_original'], 'SIMULACRO')
        original = {'otra_configuracion': True, 'archivados': {'other': {'estado': 'ARCHIVADO'}}}
        changed = module.transition(original, plan)
        self.assertEqual(original, {'otra_configuracion': True, 'archivados': {'other': {'estado': 'ARCHIVADO'}}})
        self.assertEqual(changed['archivados']['other'], original['archivados']['other'])
        self.assertNotIn('future', changed['archivados'])

    def test_restaura_solo_su_lote_y_conserva_trazabilidad_inicio_y_otros(self):
        plan = self.plan()
        archived = module.transition({'inicio_real': 123}, plan)
        restored = module.transition(archived, plan, restore=True)
        self.assertEqual(restored['inicio_real'], 123)
        self.assertEqual(restored['archivados']['drill']['estado'], 'RESTAURADO')
        self.assertEqual(restored['lotes']['fixed']['ids'], archived['lotes']['fixed']['ids'])
        archived['archivados']['drill']['lote'] = 'another'
        with self.assertRaises(ValueError):
            module.transition(archived, plan, restore=True)

    def test_aborta_si_un_original_cambia_o_esta_procesandose(self):
        with self.assertRaises(ValueError):
            module.check_sources({}, self.plan())
        with self.assertRaises(ValueError):
            module.plan_for({'paths': {'historico_accidentes': {'busy': {'estado': 'PROCESANDO'}}, 'vistas/emergencias': {}}}, 'busy')

    def test_no_sobrescribe_otros_lotes_y_es_idempotente(self):
        plan = self.plan()
        archived = module.transition(None, plan)
        self.assertEqual(module.transition(archived, plan), archived)
        with self.assertRaises(ValueError):
            module.transition({'archivados': {'drill': {'lote': 'other'}}}, plan)


if __name__ == '__main__':
    unittest.main()
