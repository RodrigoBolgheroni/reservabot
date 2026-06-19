from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

from scripts.audit_spec import auditar


class AuditSpecTests(unittest.TestCase):
    def test_auditoria_do_projeto_atual_passa(self) -> None:
        root = Path(__file__).resolve().parents[1]
        resultados = auditar(root)

        erros = [resultado for resultado in resultados if resultado.status == "erro"]
        self.assertEqual(erros, [])

    def test_auditoria_detecta_whatsapp_publico_extra(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _criar_projeto_minimo(root)
            whatsapp = root / "services" / "whatsapp.py"
            whatsapp.write_text(
                "\n".join(
                    [
                        "__all__ = ['iniciar', 'enviar', 'ler_ultima_mensagem']",
                        "def iniciar(): return True",
                        "def enviar(telefone, texto): return True",
                        "def ler_ultima_mensagem(): return None",
                        "def detalhe_selenium(): return None",
                    ]
                ),
                encoding="utf-8",
            )

            resultados = auditar(root)

        erros = {resultado.nome: resultado for resultado in resultados if resultado.status == "erro"}
        self.assertIn("WhatsApp", erros)


def _criar_projeto_minimo(root: Path) -> None:
    for diretorio in ("services", "scheduler", "data", "dashboard", "scripts", "tests"):
        (root / diretorio).mkdir(parents=True, exist_ok=True)

    arquivos = {
        "run.py": "import threading\nfrom scheduler import iniciar_scheduler\nfrom services import whatsapp, disparador\nthreading.Thread(target=disparador.monitorar_respostas)\nwhatsapp.iniciar()\n",
        ".env.example": "GROQ_API_KEY=\n",
        ".python-version": "3.13\n",
        "pyproject.toml": "\n".join(
            [
                '[project]',
                'requires-python = ">=3.13"',
                '[project.scripts]',
                'reservabot = "run:main"',
                'reservabot-preflight = "preflight:main"',
                'reservabot-audit = "scripts.audit_spec:main"',
                'reservabot-smoke = "scripts.smoke_offline:main"',
            ]
        ),
        "requirements.txt": "\n".join(
            [
                "selenium",
                "webdriver-manager",
                "pyperclip",
                "groq",
                "APScheduler",
                "pandas",
                "openpyxl",
                "python-dotenv",
            ]
        ),
        "setup_project.py": "print('setup')\n",
        "preflight.py": "print('preflight')\n",
        "services/agente.py": "FLAG_RESERVA_CONFIRMADA = 'RESERVA_CONFIRMADA'\n",
        "services/__init__.py": "",
        "services/whatsapp.py": "__all__ = ['iniciar', 'enviar', 'ler_ultima_mensagem']\ndef iniciar(): return True\ndef enviar(telefone, texto): return True\ndef ler_ultima_mensagem(): return None\n",
        "services/disparador.py": "def monitorar_respostas(): pass\n",
        "services/planilha.py": "import pandas\n",
        "services/dados.py": "import json\n",
        "scheduler/__init__.py": "from apscheduler.schedulers.background import BackgroundScheduler\n",
        "dashboard/index.html": "<script>localStorage; fetch('x'); XLSX; </script><div id='panel-inicio'></div><div id='panel-reservas'></div>",
        "scripts/setup_windows.ps1": "Write-Host setup\n",
        "scripts/__init__.py": "",
        "scripts/run_bot.ps1": "Write-Host run\n",
        "scripts/smoke_offline.py": "print('smoke')\n",
        "tests/test_a.py": "def test_a(): pass\n",
        "tests/test_b.py": "def test_b(): pass\n",
        "tests/test_c.py": "def test_c(): pass\n",
        "tests/test_d.py": "def test_d(): pass\n",
        "tests/test_e.py": "def test_e(): pass\n",
        "tests/test_f.py": "def test_f(): pass\n",
    }

    for relative, content in arquivos.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    (root / "data" / "enviados.json").write_text("[]\n", encoding="utf-8")
    (root / "data" / "reservas.json").write_text("[]\n", encoding="utf-8")

    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Nome", "Telefone", "Aniversário"])
    workbook.save(root / "data" / "aniversariantes.xlsx")


if __name__ == "__main__":
    unittest.main()
