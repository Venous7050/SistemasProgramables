# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Verificar history audit mediante pruebas automatizadas.
"""Pruebas sin Firebase, MQTT, Telegram ni hardware."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("history_audit", Path(__file__).resolve().parents[1] / "audit-history.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class HistoryAuditTests(unittest.TestCase):
    def test_old_emergency_and_manual_are_preserved_without_evidence(self):
        result = audit.classify({"old": {"timestamp": 1, "tipo": "EMERGENCIA_CONFIRMADA"}, "manual": {"tipo": "CAPTURA_MANUAL"}}, [])
        self.assertTrue(all(v["clasificacion"] == "SIN_CONFIRMAR_CONSERVAR" for v in result.values()))

    def test_explicit_drill_and_user_visible_set_have_distinct_evidence(self):
        result = audit.classify({"drill": {"tipo": "SIMULACRO"}, "visible": {"tipo": "EMERGENCIA_CONFIRMADA"}, "new": {"tipo": "EMERGENCIA_CONFIRMADA"}}, ["visible"])
        self.assertEqual(result["drill"]["clasificacion"], "PRUEBA_EXPLICITA")
        self.assertEqual(result["visible"]["clasificacion"], "LOTE_25_DECLARADO_POR_USUARIO")
        self.assertEqual(result["new"]["clasificacion"], "SIN_CONFIRMAR_CONSERVAR")

    def test_pagination_order_includes_key_tiebreaker(self):
        self.assertEqual(audit.newest_ids({"a": {"timestamp": 10}, "c": {"timestamp": 10}, "b": {"timestamp": 9}}, 2), ["c", "a"])

    def test_secret_values_and_token_urls_are_omitted(self):
        result, paths = audit.redact_secrets({"telegram": {"detalle": "api.telegram.org/bot123:abc/sendPhoto"}, "nested": ["secret-value"], "private_key": "pem", "foto_storage": {"ruta": "moto_sos/evidencias/id.jpg"}}, ["secret-value"])
        text = json.dumps(result)
        self.assertNotIn("123:abc", text)
        self.assertNotIn("secret-value", text)
        self.assertNotIn('"pem"', text)
        self.assertEqual(len(paths), 3)
        self.assertEqual(result["foto_storage"]["ruta"], "moto_sos/evidencias/id.jpg")

    def test_analysis_with_zero_objects_is_preserved_verbatim(self):
        value = {"analisis_ia": {"estado": "OK", "objetos": [], "vehiculos": {}, "placas_candidatas": []}}
        self.assertEqual(audit.redact_secrets(value, [])[0], value)

    def test_reader_rejects_unrelated_and_traversal_paths_before_network(self):
        reader = audit.ReadOnlyFirebase.__new__(audit.ReadOnlyFirebase)
        for path in ["usuarios", "comandos", "../usuarios", "historico_accidentes/id", ""]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                reader.get(path)

    def fixture(self, folder):
        history = {"a": {"tipo": "SIMULACRO"}, "b": {"tipo": "EMERGENCIA_CONFIRMADA"}}
        values = {
            "snapshot.json": {"paths": {"historico_accidentes": history}},
            "dry-run.json": {"proposed_ids": ["a"], "preserved_ids": ["b"]},
            "proposed-records.json": {"a": history["a"]},
        }
        entries = {}
        for name, value in values.items():
            data = audit.canonical(value)
            (folder / name).write_bytes(data)
            entries[name] = {"sha256": audit.digest(data), "bytes": len(data)}
        (folder / "manifest.json").write_text(json.dumps({"files": entries, "original_ids": ["a", "b"]}), encoding="utf-8")

    def test_offline_verification_checks_all_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            self.fixture(folder)
            self.assertEqual(audit.verify(folder)["records"], 2)

    def test_corruption_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            self.fixture(folder)
            (folder / "snapshot.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Integridad"):
                audit.verify(folder)

    def test_missing_original_ids_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            self.fixture(folder)
            manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
            manifest["original_ids"].append("missing")
            (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "IDs originales"):
                audit.verify(folder)


if __name__ == "__main__":
    unittest.main()
