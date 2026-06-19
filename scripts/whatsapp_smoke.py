from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services import whatsapp


Status = Literal["ok", "erro"]


@dataclass(frozen=True)
class ResultadoSmokeWhatsApp:
    etapa: str
    status: Status
    detalhe: str


def executar_smoke_whatsapp(
    telefone: str,
    enviar_mensagem: bool = False,
    mensagem: str | None = None,
) -> list[ResultadoSmokeWhatsApp]:
    telefone_limpo = telefone.strip()
    if not telefone_limpo:
        return [ResultadoSmokeWhatsApp("Telefone", "erro", "telefone vazio")]

    resultados: list[ResultadoSmokeWhatsApp] = []

    if not whatsapp.iniciar():
        return [ResultadoSmokeWhatsApp("WhatsApp", "erro", "falha ao iniciar Selenium/WhatsApp Web")]

    resultados.append(ResultadoSmokeWhatsApp("WhatsApp", "ok", "Selenium iniciado"))

    texto = _mensagem_padrao() if enviar_mensagem and not mensagem else (mensagem or "")
    if not whatsapp.enviar(telefone_limpo, texto):
        etapa = "Envio" if enviar_mensagem else "Conversa"
        detalhe = "falha ao enviar mensagem" if enviar_mensagem else "falha ao abrir conversa"
        resultados.append(ResultadoSmokeWhatsApp(etapa, "erro", detalhe))
        return resultados

    if enviar_mensagem:
        resultados.append(ResultadoSmokeWhatsApp("Envio", "ok", "mensagem de teste enviada"))
    else:
        resultados.append(ResultadoSmokeWhatsApp("Conversa", "ok", "conversa aberta sem envio"))

    ultima = whatsapp.ler_ultima_mensagem()
    detalhe_ultima = "nenhuma mensagem recebida encontrada"
    if ultima:
        detalhe_ultima = f"ultima mensagem recebida com {len(ultima)} caracteres"
    resultados.append(ResultadoSmokeWhatsApp("Leitura", "ok", detalhe_ultima))

    return resultados


def main() -> int:
    _configurar_logging()
    _carregar_dotenv()

    parser = argparse.ArgumentParser(description="Smoke test real do canal WhatsApp/Selenium")
    parser.add_argument("--telefone", required=True, help="telefone brasileiro do contato de teste")
    parser.add_argument(
        "--enviar",
        action="store_true",
        help="envia uma mensagem curta de teste; sem esta flag apenas abre a conversa",
    )
    parser.add_argument(
        "--mensagem",
        help="mensagem de teste; usada apenas com --enviar",
    )
    parser.add_argument("--json", action="store_true", help="emite o resultado em JSON")
    args = parser.parse_args()

    resultados = executar_smoke_whatsapp(
        telefone=args.telefone,
        enviar_mensagem=args.enviar,
        mensagem=args.mensagem,
    )

    if args.json:
        print(json.dumps([asdict(resultado) for resultado in resultados], ensure_ascii=False, indent=2))
    else:
        _imprimir(resultados)

    return 1 if any(resultado.status == "erro" for resultado in resultados) else 0


def _mensagem_padrao() -> str:
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    return f"Teste ReservaBot enviado em {agora}. Pode ignorar esta mensagem."


def _carregar_dotenv() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv(PROJECT_ROOT / ".env")
    except ModuleNotFoundError:
        return


def _configurar_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def _imprimir(resultados: list[ResultadoSmokeWhatsApp]) -> None:
    for resultado in resultados:
        prefixo = "OK" if resultado.status == "ok" else "ERRO"
        print(f"[{prefixo}] {resultado.etapa}: {resultado.detalhe}")


if __name__ == "__main__":
    raise SystemExit(main())
