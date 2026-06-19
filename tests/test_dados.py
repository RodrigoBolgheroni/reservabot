from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from services import dados


class DadosTests(unittest.TestCase):
    def test_marca_e_verifica_enviado_por_dia(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "enviados.json"

            self.assertFalse(dados.ja_enviado("5511999999999", date(2026, 6, 12), caminho))
            self.assertTrue(
                dados.marcar_enviado(
                    "5511999999999",
                    "Ana Maria",
                    date(2026, 6, 12),
                    caminho,
                )
            )
            self.assertTrue(dados.ja_enviado("5511999999999", date(2026, 6, 12), caminho))
            self.assertFalse(dados.ja_enviado("5511999999999", date(2026, 6, 13), caminho))

    def test_adiciona_reserva_com_timestamp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "reservas.json"

            self.assertTrue(
                dados.adicionar_reserva(
                    {
                        "telefone": "5511999999999",
                        "nome": "Ana Maria",
                        "horario": "20:00",
                        "pessoas": 4,
                    },
                    caminho,
                )
            )
            reservas = dados.ler_reservas(caminho)

        self.assertEqual(len(reservas), 1)
        self.assertEqual(reservas[0]["telefone"], "5511999999999")
        self.assertEqual(reservas[0]["nome"], "Ana Maria")
        self.assertIn("confirmado_em", reservas[0])

    def test_json_invalido_retorna_lista_vazia(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "quebrado.json"
            caminho.write_text("{", encoding="utf-8")
            self.assertEqual(dados.ler_enviados(caminho), [])


if __name__ == "__main__":
    unittest.main()
