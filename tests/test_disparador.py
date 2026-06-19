from __future__ import annotations

import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from services import agente, dados, disparador


class DisparadorTests(unittest.TestCase):
    def test_fluxo_disparo_e_confirmacao_de_reserva(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            planilha = base / "aniversariantes.xlsx"
            enviados_json = base / "enviados.json"
            reservas_json = base / "reservas.json"
            hoje = date(2026, 6, 12)
            amanha = hoje + timedelta(days=1)

            pd.DataFrame(
                {
                    "Nome": ["Ana Maria", "Bo", "Carla"],
                    "Telefone": ["(11) 99999-9999", "11988887777", "21988887777"],
                    "Aniversario": [
                        hoje.strftime("%d/%m"),
                        hoje.strftime("%d/%m"),
                        amanha.strftime("%d/%m"),
                    ],
                }
            ).to_excel(planilha, index=False)

            mensagens_enviadas: list[tuple[str, str]] = []
            ultima_mensagem = {"texto": "mensagem antiga"}
            original_ja_enviado = dados.ja_enviado
            original_marcar_enviado = dados.marcar_enviado
            original_adicionar_reserva = dados.adicionar_reserva

            def fake_enviar(telefone: str, texto: str) -> bool:
                mensagens_enviadas.append((telefone, texto))
                return True

            def fake_ja_enviado(telefone: str, data_referencia: date | None = None) -> bool:
                return original_ja_enviado(telefone, data_referencia, enviados_json)

            def fake_marcar_enviado(
                telefone: str,
                nome: str = "",
                data_referencia: date | None = None,
            ) -> bool:
                return original_marcar_enviado(telefone, nome, data_referencia, enviados_json)

            def fake_add_reserva(reserva: dados.Reserva) -> bool:
                return original_adicionar_reserva(reserva, reservas_json)

            def fake_processar(
                telefone: str,
                mensagem_cliente: str,
                nome_cliente: str = "",
            ) -> agente.RespostaAgente:
                return {
                    "texto": "Reserva confirmada para 20/06 as 20h.",
                    "reserva_confirmada": True,
                    "dados_reserva": {
                        "data_reserva": "2026-06-20",
                        "horario": "20:00",
                        "pessoas": 4,
                    },
                }

            with (
                patch("services.disparador.whatsapp.enviar", side_effect=fake_enviar),
                patch("services.disparador.whatsapp.ler_ultima_mensagem", side_effect=lambda: ultima_mensagem["texto"]),
                patch("services.disparador.dados.ja_enviado", side_effect=fake_ja_enviado),
                patch("services.disparador.dados.marcar_enviado", side_effect=fake_marcar_enviado),
                patch("services.disparador.dados.adicionar_reserva", side_effect=fake_add_reserva),
                patch("services.disparador._aguardar_intervalo_envio", return_value=None),
            ):
                resultado = disparador.executar_disparo_diario(planilha, hoje)
                self.assertEqual(len(resultado), 1)
                self.assertEqual(resultado[0]["status"], "enviado")
                self.assertTrue(original_ja_enviado("5511999999999", hoje, enviados_json))

                ultima_mensagem["texto"] = "Quero reservar dia 20/06 as 20h para 4 pessoas"
                conversa = disparador.listar_conversas_ativas()["5511999999999"]

                with patch("services.disparador.agente.processar_mensagem", side_effect=fake_processar):
                    disparador._monitorar_conversa("5511999999999", conversa)

            reservas = dados.ler_reservas(reservas_json)
            self.assertEqual(len(reservas), 1)
            self.assertEqual(reservas[0]["telefone"], "5511999999999")
            self.assertNotIn("5511999999999", disparador.listar_conversas_ativas())
            self.assertTrue(any("Reserva confirmada" in texto for _, texto in mensagens_enviadas))

        disparador.remover_conversa_ativa("5511999999999")


if __name__ == "__main__":
    unittest.main()
