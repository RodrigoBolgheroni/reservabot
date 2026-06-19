from __future__ import annotations

import os
import unittest
from datetime import date, timedelta

from services import agente


class AgenteTests(unittest.TestCase):
    def test_remove_flag_antes_de_enviar_ao_cliente(self) -> None:
        texto = "Reserva confirmada para 20/06 as 20h. RESERVA_CONFIRMADA"

        self.assertTrue(agente.contem_flag_reserva(texto))
        self.assertEqual(
            agente.remover_flag_reserva(texto),
            "Reserva confirmada para 20/06 as 20h.",
        )

    def test_extrai_dados_basicos_da_reserva(self) -> None:
        dados = agente.extrair_dados_reserva(
            "Quero uma mesa para 4 no dia 20/06 as 20h",
            "Reserva confirmada.",
        )

        self.assertEqual(dados["horario"], "20:00")
        self.assertEqual(dados["pessoas"], 4)
        self.assertTrue(dados["data_reserva"].endswith("-06-20"))

    def test_extrai_dados_em_linguagem_natural(self) -> None:
        dados = agente.extrair_dados_reserva(
            "Pode ser 20 de dezembro as 8 da noite para quatro pessoas",
            "Reserva confirmada.",
        )

        self.assertEqual(dados["horario"], "20:00")
        self.assertEqual(dados["pessoas"], 4)
        self.assertTrue(dados["data_reserva"].endswith("-12-20"))

    def test_extrai_data_relativa_amanha(self) -> None:
        dados = agente.extrair_dados_reserva(
            "Amanha as 19h para 2 pessoas",
            "Reserva confirmada.",
        )

        self.assertEqual(
            dados["data_reserva"],
            (date.today() + timedelta(days=1)).isoformat(),
        )

    def test_fallback_sem_chave_groq_nao_trava(self) -> None:
        antiga = os.environ.pop("GROQ_API_KEY", None)
        try:
            resposta = agente.processar_mensagem(
                "5511999999999",
                "Quero reservar dia 20/06 as 20h para 4 pessoas",
                "Ana",
            )
        finally:
            if antiga is not None:
                os.environ["GROQ_API_KEY"] = antiga

        self.assertTrue(resposta["texto"])
        self.assertFalse(resposta["reserva_confirmada"])
        self.assertEqual(resposta["dados_reserva"]["horario"], "20:00")


if __name__ == "__main__":
    unittest.main()
