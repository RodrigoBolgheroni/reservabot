from __future__ import annotations

import unittest
from unittest.mock import patch

from services import whatsapp


class WhatsAppTests(unittest.TestCase):
    def test_normaliza_telefone_brasileiro(self) -> None:
        self.assertEqual(whatsapp._normalizar_telefone("(11) 99999-9999"), "5511999999999")
        self.assertEqual(whatsapp._normalizar_telefone("55 21 98888-7777"), "5521988887777")

    def test_recusa_telefone_invalido(self) -> None:
        self.assertEqual(whatsapp._normalizar_telefone("123"), "")
        self.assertEqual(whatsapp._normalizar_telefone("442079460123"), "")

    def test_tecla_colar_usa_command_no_macos(self) -> None:
        keys = _Keys()
        with patch("services.whatsapp.platform.system", return_value="Darwin"):
            self.assertEqual(whatsapp._tecla_colar(keys), "COMMAND")

    def test_tecla_colar_usa_control_fora_do_macos(self) -> None:
        keys = _Keys()
        with patch("services.whatsapp.platform.system", return_value="Windows"):
            self.assertEqual(whatsapp._tecla_colar(keys), "CONTROL")


class _Keys:
    COMMAND = "COMMAND"
    CONTROL = "CONTROL"


if __name__ == "__main__":
    unittest.main()
