from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

from scripts.reset_state import limpar_estado
from scripts.seed_test_contact import inserir_contato_teste


class OperationalScriptsTests(unittest.TestCase):
    def test_reset_state_limpa_enviados_sem_apagar_reservas_por_padrao(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            enviados = root / "enviados.json"
            reservas = root / "reservas.json"
            enviados.write_text('[{"telefone": "5511999999999", "data_envio": "2026-06-12", "enviado_em": "x"}]')
            reservas.write_text('[{"telefone": "5511999999999", "nome": "Ana", "confirmado_em": "x"}]')

            ok = limpar_estado(enviados_path=enviados, reservas_path=reservas)

            self.assertTrue(ok)
            self.assertEqual(json.loads(enviados.read_text(encoding="utf-8")), [])
            self.assertEqual(len(json.loads(reservas.read_text(encoding="utf-8"))), 1)

    def test_reset_state_limpa_reservas_com_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            enviados = root / "enviados.json"
            reservas = root / "reservas.json"
            enviados.write_text("[]")
            reservas.write_text('[{"telefone": "5511999999999", "nome": "Ana", "confirmado_em": "x"}]')

            ok = limpar_estado(
                enviados_path=enviados,
                reservas_path=reservas,
                limpar_reservas=True,
            )

            self.assertTrue(ok)
            self.assertEqual(json.loads(reservas.read_text(encoding="utf-8")), [])

    def test_seed_test_contact_insere_e_atualiza_por_telefone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "aniversariantes.xlsx"

            primeira = inserir_contato_teste(
                nome="Cliente Teste",
                telefone="11 99999-9999",
                aniversario="12/06",
                caminho_planilha=caminho,
            )
            segunda = inserir_contato_teste(
                nome="Cliente Atualizado",
                telefone="5511999999999",
                aniversario="13/06",
                caminho_planilha=caminho,
            )

            workbook = load_workbook(caminho)
            sheet = workbook.active

        self.assertIn("inserido", primeira)
        self.assertIn("atualizado", segunda)
        self.assertEqual(sheet.max_row, 2)
        self.assertEqual(sheet.cell(row=2, column=1).value, "Cliente Atualizado")
        self.assertEqual(sheet.cell(row=2, column=2).value, "5511999999999")
        self.assertEqual(sheet.cell(row=2, column=3).value, "13/06")

    def test_seed_test_contact_recusa_telefone_invalido(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "aniversariantes.xlsx"

            with self.assertRaises(ValueError):
                inserir_contato_teste(
                    nome="Cliente Teste",
                    telefone="123",
                    caminho_planilha=caminho,
                )


if __name__ == "__main__":
    unittest.main()
