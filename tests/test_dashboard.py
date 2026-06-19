from __future__ import annotations

import unittest
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT_DIR / "dashboard" / "index.html"


class DashboardTests(unittest.TestCase):
    def test_dashboard_tem_fallback_manual_para_json_local(self) -> None:
        html = DASHBOARD.read_text(encoding="utf-8")

        self.assertIn('id="json-enviados-file"', html)
        self.assertIn('id="json-reservas-file"', html)
        self.assertIn("importJsonFile", html)
        self.assertIn("STORAGE_ENVIADOS", html)
        self.assertIn("STORAGE_RESERVAS", html)
        self.assertIn("JSON local bloqueado", html)

    def test_dashboard_preserva_dados_quando_fetch_falha(self) -> None:
        html = DASHBOARD.read_text(encoding="utf-8")

        self.assertIn("if (enviados.ok)", html)
        self.assertIn("if (reservas.ok)", html)
        self.assertNotIn("state.enviados = Array.isArray(enviados) ? enviados : []", html)
        self.assertNotIn("state.reservas = Array.isArray(reservas) ? reservas : []", html)


if __name__ == "__main__":
    unittest.main()
