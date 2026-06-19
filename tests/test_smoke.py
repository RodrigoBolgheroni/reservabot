from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path


class SmokeScriptTests(unittest.TestCase):
    def test_smoke_offline_script(self) -> None:
        root = Path(__file__).resolve().parents[1]
        resultado = subprocess.run(
            [sys.executable, "scripts/smoke_offline.py"],
            cwd=root,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("Smoke offline OK", resultado.stdout)


if __name__ == "__main__":
    unittest.main()
