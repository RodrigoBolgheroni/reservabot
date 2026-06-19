from __future__ import annotations

import tempfile
import sys
from datetime import date
from pathlib import Path
from unittest.mock import patch

from openpyxl import Workbook

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from services import agente, dados, disparador


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        planilha = base / "aniversariantes.xlsx"
        enviados_json = base / "enviados.json"
        reservas_json = base / "reservas.json"

        _criar_planilha_teste(planilha)

        mensagens_enviadas: list[tuple[str, str]] = []
        ultima_mensagem = {"texto": "mensagem anterior"}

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

        def fake_adicionar_reserva(reserva: dados.Reserva) -> bool:
            return original_adicionar_reserva(reserva, reservas_json)

        def fake_processar(
            telefone: str,
            mensagem_cliente: str,
            nome_cliente: str = "",
        ) -> agente.RespostaAgente:
            return {
                "texto": "Reserva confirmada para amanha as 20h.",
                "reserva_confirmada": True,
                "dados_reserva": agente.extrair_dados_reserva(
                    mensagem_cliente,
                    "Reserva confirmada para amanha as 20h.",
                ),
            }

        with (
            patch("services.disparador.whatsapp.enviar", side_effect=fake_enviar),
            patch(
                "services.disparador.whatsapp.ler_ultima_mensagem",
                side_effect=lambda: ultima_mensagem["texto"],
            ),
            patch("services.disparador.dados.ja_enviado", side_effect=fake_ja_enviado),
            patch("services.disparador.dados.marcar_enviado", side_effect=fake_marcar_enviado),
            patch("services.disparador.dados.adicionar_reserva", side_effect=fake_adicionar_reserva),
            patch("services.disparador.agente.processar_mensagem", side_effect=fake_processar),
            patch("services.disparador._aguardar_intervalo_envio", return_value=None),
        ):
            resultado = disparador.executar_disparo_diario(planilha, date.today())
            _exigir(resultado and resultado[0]["status"] == "enviado", "disparo nao enviado")

            telefone = resultado[0]["telefone"]
            ultima_mensagem["texto"] = "Quero reservar amanha as 20h para 4 pessoas"
            conversa = disparador.listar_conversas_ativas()[telefone]
            disparador._monitorar_conversa(telefone, conversa)

        reservas = original_adicionar_reserva.__globals__["ler_reservas"](reservas_json)
        _exigir(len(reservas) == 1, "reserva nao foi registrada")
        _exigir(not disparador.listar_conversas_ativas(), "conversa ativa nao foi encerrada")
        _exigir(any(texto for _, texto in mensagens_enviadas), "nenhuma mensagem simulada")

    print("Smoke offline OK: planilha, disparo, conversa, agente e reserva simulados.")
    return 0


def _criar_planilha_teste(path: Path) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Nome", "Telefone", "Aniversário"])
    sheet.append(["Cliente Teste", "11999999999", date.today().strftime("%d/%m")])
    workbook.save(path)


def _exigir(condicao: bool, mensagem: str) -> None:
    if not condicao:
        raise RuntimeError(mensagem)


if __name__ == "__main__":
    raise SystemExit(main())
