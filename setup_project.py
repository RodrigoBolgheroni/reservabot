from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent

DIRECTORIES = (
    "services",
    "scheduler",
    "data",
    "dashboard",
)

EMPTY_FILES = (
    "run.py",
    "services/__init__.py",
    "services/agente.py",
    "services/whatsapp.py",
    "services/disparador.py",
    "services/planilha.py",
    "services/dados.py",
    "scheduler/__init__.py",
    "scripts/__init__.py",
    "dashboard/index.html",
)

JSON_FILES = {
    "data/enviados.json": "[]\n",
    "data/reservas.json": "[]\n",
}

EXCEL_FILE = "data/aniversariantes.xlsx"

ENV_TEMPLATE = """GROQ_API_KEY=
GROQ_MODEL=llama-3.3-70b-versatile

NOME_RESTAURANTE=ReservaBot
AGENTE_PERSONALIDADE=educado, objetivo e acolhedor
MENSAGEM_ANIVERSARIO=Ola, {nome}! Feliz aniversario! Temos uma condicao especial para voce comemorar aqui no restaurante. Quer reservar uma mesa?

HORARIO_DISPARO=09:00
TIMEZONE=America/Sao_Paulo
EXECUTAR_DISPARO_AO_INICIAR=false

INTERVALO_ENVIO_MIN_SEGUNDOS=3
INTERVALO_ENVIO_MAX_SEGUNDOS=5
INTERVALO_MONITORAMENTO_SEGUNDOS=10

WHATSAPP_PROFILE_DIR=data/chrome_profile
WHATSAPP_WAIT_TIMEOUT_SEGUNDOS=60
"""


def criar_estrutura() -> None:
    for directory in DIRECTORIES:
        path = PROJECT_ROOT / directory
        path.mkdir(parents=True, exist_ok=True)
        print(f"[dir]  {path.relative_to(PROJECT_ROOT)}")

    for relative_path in EMPTY_FILES:
        path = PROJECT_ROOT / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.touch()
            print(f"[new]  {relative_path}")
        else:
            print(f"[skip] {relative_path}")

    for relative_path, content in JSON_FILES.items():
        path = PROJECT_ROOT / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.stat().st_size == 0:
            path.write_text(content, encoding="utf-8")
            print(f"[json] {relative_path}")
        else:
            print(f"[skip] {relative_path}")

    _criar_env()
    _criar_planilha_modelo(PROJECT_ROOT / EXCEL_FILE)


def _criar_env() -> None:
    exemplo = PROJECT_ROOT / ".env.example"
    if not exemplo.exists() or exemplo.stat().st_size == 0:
        exemplo.write_text(ENV_TEMPLATE, encoding="utf-8")
        print("[env]  .env.example")
    else:
        print("[skip] .env.example")

    env = PROJECT_ROOT / ".env"
    if not env.exists() or env.stat().st_size == 0:
        env.write_text(exemplo.read_text(encoding="utf-8"), encoding="utf-8")
        print("[env]  .env")
    else:
        print("[skip] .env")


def _criar_planilha_modelo(path: Path) -> None:
    if path.exists() and path.stat().st_size > 0:
        print(f"[skip] {EXCEL_FILE}")
        return

    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        from openpyxl import Workbook
    except ModuleNotFoundError:
        path.touch(exist_ok=True)
        print(f"[new]  {EXCEL_FILE}")
        return

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Aniversariantes"
    sheet.append(["Nome", "Telefone", "Aniversário"])
    workbook.save(path)
    print(f"[xlsx] {EXCEL_FILE}")


if __name__ == "__main__":
    criar_estrutura()
