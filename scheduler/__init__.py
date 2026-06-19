from __future__ import annotations

import logging
import os
from collections.abc import Callable
from typing import Any

from services import disparador


logger = logging.getLogger(__name__)


def iniciar_scheduler(
    tarefa_disparo: Callable[[], Any] = disparador.executar_disparo_diario,
    horario: str | None = None,
) -> Any:
    from apscheduler.schedulers.background import BackgroundScheduler

    hora, minuto = _parse_horario(horario or os.getenv("HORARIO_DISPARO", "09:00"))
    timezone = os.getenv("TIMEZONE", "America/Sao_Paulo")

    scheduler = BackgroundScheduler(timezone=timezone)
    scheduler.add_job(
        tarefa_disparo,
        trigger="cron",
        hour=hora,
        minute=minuto,
        id="disparo_diario",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.add_job(
        disparador.resetar_enviados_do_dia,
        trigger="cron",
        hour=0,
        minute=0,
        id="reset_enviados",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.start()

    logger.info("Scheduler iniciado. Disparo diario: %02d:%02d.", hora, minuto)
    return scheduler


def parar_scheduler(scheduler: Any) -> None:
    if scheduler and getattr(scheduler, "running", False):
        scheduler.shutdown(wait=False)
        logger.info("Scheduler encerrado.")


def _parse_horario(valor: str) -> tuple[int, int]:
    partes = valor.strip().split(":")
    if len(partes) != 2:
        logger.warning("HORARIO_DISPARO invalido (%s). Usando 09:00.", valor)
        return 9, 0

    try:
        hora = int(partes[0])
        minuto = int(partes[1])
    except ValueError:
        logger.warning("HORARIO_DISPARO invalido (%s). Usando 09:00.", valor)
        return 9, 0

    if not (0 <= hora <= 23 and 0 <= minuto <= 59):
        logger.warning("HORARIO_DISPARO fora do intervalo (%s). Usando 09:00.", valor)
        return 9, 0

    return hora, minuto
