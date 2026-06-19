from __future__ import annotations

import unittest
from unittest.mock import patch

from scripts.whatsapp_smoke import executar_smoke_whatsapp


class WhatsAppSmokeTests(unittest.TestCase):
    def test_abre_conversa_sem_enviar_por_padrao(self) -> None:
        with patch("scripts.whatsapp_smoke.whatsapp.iniciar", return_value=True) as iniciar:
            with patch("scripts.whatsapp_smoke.whatsapp.enviar", return_value=True) as enviar:
                with patch("scripts.whatsapp_smoke.whatsapp.ler_ultima_mensagem", return_value="Oi"):
                    resultados = executar_smoke_whatsapp("11999999999")

        iniciar.assert_called_once_with()
        enviar.assert_called_once_with("11999999999", "")
        self.assertEqual([resultado.status for resultado in resultados], ["ok", "ok", "ok"])
        self.assertIn("sem envio", resultados[1].detalhe)

    def test_envia_mensagem_quando_flag_ativa(self) -> None:
        with patch("scripts.whatsapp_smoke.whatsapp.iniciar", return_value=True):
            with patch("scripts.whatsapp_smoke.whatsapp.enviar", return_value=True) as enviar:
                with patch("scripts.whatsapp_smoke.whatsapp.ler_ultima_mensagem", return_value=None):
                    resultados = executar_smoke_whatsapp(
                        telefone="11999999999",
                        enviar_mensagem=True,
                        mensagem="Teste",
                    )

        enviar.assert_called_once_with("11999999999", "Teste")
        self.assertEqual([resultado.status for resultado in resultados], ["ok", "ok", "ok"])
        self.assertIn("enviada", resultados[1].detalhe)

    def test_falha_quando_selenium_nao_inicia(self) -> None:
        with patch("scripts.whatsapp_smoke.whatsapp.iniciar", return_value=False):
            resultados = executar_smoke_whatsapp("11999999999")

        self.assertEqual(len(resultados), 1)
        self.assertEqual(resultados[0].status, "erro")

    def test_falha_quando_conversa_nao_abre(self) -> None:
        with patch("scripts.whatsapp_smoke.whatsapp.iniciar", return_value=True):
            with patch("scripts.whatsapp_smoke.whatsapp.enviar", return_value=False):
                resultados = executar_smoke_whatsapp("11999999999")

        self.assertEqual([resultado.status for resultado in resultados], ["ok", "erro"])
        self.assertIn("abrir conversa", resultados[1].detalhe)


if __name__ == "__main__":
    unittest.main()
