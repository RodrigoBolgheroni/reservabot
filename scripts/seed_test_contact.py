from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.planilha import PLANILHA_PADRAO, normalizar_telefone


HEADERS = ("Nome", "Telefone", "Aniversário")


def inserir_contato_teste(
    nome: str,
    telefone: str,
    aniversario: str | None = None,
    caminho_planilha: Path = PLANILHA_PADRAO,
) -> str:
    telefone_normalizado = normalizar_telefone(telefone)
    if not telefone_normalizado:
        raise ValueError("telefone invalido para contato de teste")

    aniversario_final = aniversario or _aniversario_hoje()
    if not _aniversario_valido(aniversario_final):
        raise ValueError("aniversario precisa estar no formato DD/MM")

    nome_limpo = " ".join(nome.split())
    if len([char for char in nome_limpo if char.isalpha()]) < 3:
        raise ValueError("nome precisa ter ao menos 3 letras")

    caminho_planilha.parent.mkdir(parents=True, exist_ok=True)

    from openpyxl import Workbook, load_workbook

    if caminho_planilha.exists() and caminho_planilha.stat().st_size > 0:
        workbook = load_workbook(caminho_planilha)
        sheet = workbook.active
    else:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Aniversariantes"

    _garantir_cabecalho(sheet)
    row = _encontrar_linha_por_telefone(sheet, telefone_normalizado)
    atualizando = row is not None
    if row is None:
        row = sheet.max_row + 1

    sheet.cell(row=row, column=1, value=nome_limpo)
    sheet.cell(row=row, column=2, value=telefone_normalizado)
    sheet.cell(row=row, column=3, value=aniversario_final)
    workbook.save(caminho_planilha)

    acao = "atualizado" if atualizando else "inserido"
    return f"Contato de teste {acao}: {nome_limpo} / {telefone_normalizado} / {aniversario_final}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Insere ou atualiza contato de teste na planilha")
    parser.add_argument("--nome", default="Cliente Teste", help="nome do contato")
    parser.add_argument("--telefone", required=True, help="telefone brasileiro do contato")
    parser.add_argument(
        "--aniversario",
        help="aniversario no formato DD/MM; padrao: data de hoje",
    )
    args = parser.parse_args()

    try:
        print(
            inserir_contato_teste(
                nome=args.nome,
                telefone=args.telefone,
                aniversario=args.aniversario,
            )
        )
    except Exception as erro:
        print(f"Falha ao preparar contato de teste: {erro}")
        return 1

    return 0


def _garantir_cabecalho(sheet: object) -> None:
    atuais = [sheet.cell(row=1, column=indice).value for indice in range(1, 4)]
    if atuais == list(HEADERS):
        return

    for indice, header in enumerate(HEADERS, start=1):
        sheet.cell(row=1, column=indice, value=header)


def _encontrar_linha_por_telefone(sheet: object, telefone: str) -> int | None:
    for row in range(2, sheet.max_row + 1):
        atual = normalizar_telefone(sheet.cell(row=row, column=2).value)
        if atual == telefone:
            return row
    return None


def _aniversario_hoje() -> str:
    hoje = date.today()
    return f"{hoje.day:02d}/{hoje.month:02d}"


def _aniversario_valido(valor: str) -> bool:
    partes = valor.split("/")
    if len(partes) != 2 or not all(parte.isdigit() for parte in partes):
        return False

    dia, mes = (int(parte) for parte in partes)
    try:
        date(2000, mes, dia)
    except ValueError:
        return False
    return True


if __name__ == "__main__":
    raise SystemExit(main())
