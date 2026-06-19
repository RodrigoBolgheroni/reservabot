from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

import pandas as pd

from services.planilha import normalizar_telefone, obter_aniversariantes_do_dia


class PlanilhaTests(unittest.TestCase):
    def test_normaliza_telefones_brasileiros_validos(self) -> None:
        self.assertEqual(normalizar_telefone("(11) 99999-9999"), "5511999999999")
        self.assertEqual(normalizar_telefone("11 3333-4444"), "551133334444")
        self.assertEqual(normalizar_telefone("55 21 98888-7777"), "5521988887777")

    def test_descarta_telefones_invalidos(self) -> None:
        self.assertIsNone(normalizar_telefone("11,99999-9999"))
        self.assertIsNone(normalizar_telefone("abc11999999999"))
        self.assertIsNone(normalizar_telefone("123"))

    def test_filtra_aniversariantes_do_dia_e_limpa_dados(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "aniversariantes.xlsx"
            dados = pd.DataFrame(
                {
                    "Nome": [" Ana   Maria ", "Al", "Bruno", "Carla"],
                    "Telefone": [
                        "(11) 99999-9999",
                        "11988887777",
                        "abc",
                        "21 98888-7777",
                    ],
                    "Aniversario": ["12/06", "12/06", "12/06", "13/06"],
                }
            )
            dados.to_excel(caminho, index=False)

            resultado = obter_aniversariantes_do_dia(caminho, date(2026, 6, 12))

        self.assertEqual(
            resultado,
            [
                {
                    "nome": "Ana Maria",
                    "telefone": "5511999999999",
                    "aniversario": "12/06",
                }
            ],
        )


if __name__ == "__main__":
    unittest.main()
