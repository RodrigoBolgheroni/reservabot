from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services import dados


def limpar_estado(
    enviados_path: Path = dados.ENVIADOS_PATH,
    reservas_path: Path = dados.RESERVAS_PATH,
    limpar_reservas: bool = False,
) -> bool:
    ok_enviados = dados.salvar_enviados([], enviados_path)
    ok_reservas = True
    if limpar_reservas:
        ok_reservas = dados.salvar_reservas([], reservas_path)
    return ok_enviados and ok_reservas


def main() -> int:
    parser = argparse.ArgumentParser(description="Limpa estado local de teste do ReservaBot")
    parser.add_argument(
        "--reservas",
        action="store_true",
        help="tambem limpa data/reservas.json; por padrao apenas enviados.json e resetado",
    )
    args = parser.parse_args()

    if not limpar_estado(limpar_reservas=args.reservas):
        print("Falha ao limpar estado local.")
        return 1

    alvo = "enviados.json e reservas.json" if args.reservas else "enviados.json"
    print(f"Estado limpo: {alvo}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
