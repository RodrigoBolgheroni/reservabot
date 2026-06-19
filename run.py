from __future__ import annotations

import argparse
import logging
import os
import threading
import time
from typing import Any

from scheduler import iniciar_scheduler, parar_scheduler
from services import disparador, whatsapp


logger = logging.getLogger(__name__)


def main() -> None:
    _carregar_env()
    _configurar_logs()

    args = _parse_args()
    parar_evento = threading.Event()
    scheduler: Any | None = None

    logger.info("ReservaBot iniciando.")

    if not args.sem_whatsapp:
        whatsapp_pronto = whatsapp.iniciar()
        if not whatsapp_pronto:
            logger.warning("WhatsApp Web nao iniciou. O scheduler tentara novamente nos disparos.")

    monitor = threading.Thread(
        target=disparador.monitorar_respostas,
        args=(parar_evento,),
        name="monitor-respostas",
        daemon=True,
    )
    monitor.start()

    if not args.sem_scheduler:
        scheduler = iniciar_scheduler()

    if args.disparar_agora or _bool_env("EXECUTAR_DISPARO_AO_INICIAR", False):
        thread_disparo = threading.Thread(
            target=disparador.executar_disparo_diario,
            name="disparo-manual",
            daemon=True,
        )
        thread_disparo.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Encerrando ReservaBot.")
    finally:
        parar_evento.set()
        parar_scheduler(scheduler)
        monitor.join(timeout=5)


def _carregar_env() -> None:
    try:
        from dotenv import load_dotenv
    except ModuleNotFoundError:
        return

    load_dotenv()


def _configurar_logs() -> None:
    nivel = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, nivel, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ReservaBot Fase 1")
    parser.add_argument(
        "--disparar-agora",
        action="store_true",
        help="executa o disparo de aniversariantes imediatamente",
    )
    parser.add_argument(
        "--sem-scheduler",
        action="store_true",
        help="inicia sem agendamento diario",
    )
    parser.add_argument(
        "--sem-whatsapp",
        action="store_true",
        help="nao abre o WhatsApp Web na inicializacao",
    )
    return parser.parse_args()


def _bool_env(nome: str, padrao: bool) -> bool:
    valor = os.getenv(nome)
    if valor is None:
        return padrao

    return valor.strip().lower() in {"1", "true", "sim", "yes", "on"}


if __name__ == "__main__":
    main()
