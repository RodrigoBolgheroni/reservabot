from __future__ import annotations

import argparse
import ast
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Literal


Status = Literal["ok", "erro"]

ROOT_DIR = Path(__file__).resolve().parents[1]

ARQUIVOS_OBRIGATORIOS = (
    "run.py",
    ".env.example",
    ".python-version",
    "pyproject.toml",
    "requirements.txt",
    "setup_project.py",
    "preflight.py",
    "services/agente.py",
    "services/whatsapp.py",
    "services/disparador.py",
    "services/planilha.py",
    "services/dados.py",
    "scheduler/__init__.py",
    "data/aniversariantes.xlsx",
    "data/enviados.json",
    "data/reservas.json",
    "dashboard/index.html",
    "scripts/setup_windows.ps1",
    "scripts/run_bot.ps1",
    "scripts/smoke_offline.py",
    "scripts/check_groq.py",
    "scripts/reset_state.py",
    "scripts/seed_test_contact.py",
    "scripts/whatsapp_smoke.py",
)

DEPENDENCIAS_OBRIGATORIAS = (
    "selenium",
    "webdriver-manager",
    "pyperclip",
    "groq",
    "APScheduler",
    "pandas",
    "openpyxl",
    "python-dotenv",
    "certifi",
    "truststore",
)

WHATSAPP_PUBLICAS = ["iniciar", "enviar", "ler_ultima_mensagem"]

TERMOS_PROIBIDOS_FASE_1 = (
    "flask",
    "fastapi",
    "sqlalchemy",
    "sqlite3",
    "psycopg",
    "mysql",
)


@dataclass(frozen=True)
class ResultadoAuditoria:
    nome: str
    status: Status
    detalhe: str


def auditar(root_dir: Path = ROOT_DIR) -> list[ResultadoAuditoria]:
    return [
        _check_arquivos(root_dir),
        _check_requirements(root_dir),
        _check_pyproject(root_dir),
        _check_whatsapp_publico(root_dir),
        _check_persistencia_json(root_dir),
        _check_dashboard_puro(root_dir),
        _check_sem_backend_ou_banco(root_dir),
        _check_run_orquestracao(root_dir),
        _check_testes(root_dir),
        _check_scripts_operacionais(root_dir),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Auditoria da especificacao ReservaBot Fase 1")
    parser.add_argument("--json", action="store_true", help="emite a auditoria em JSON")
    args = parser.parse_args()

    resultados = auditar()
    if args.json:
        print(json.dumps([asdict(resultado) for resultado in resultados], ensure_ascii=False, indent=2))
    else:
        _imprimir(resultados)

    return 1 if any(resultado.status == "erro" for resultado in resultados) else 0


def _check_arquivos(root_dir: Path) -> ResultadoAuditoria:
    faltando = [path for path in ARQUIVOS_OBRIGATORIOS if not (root_dir / path).exists()]
    vazios = [
        path
        for path in ARQUIVOS_OBRIGATORIOS
        if (root_dir / path).exists() and (root_dir / path).stat().st_size == 0
    ]

    problemas = []
    if faltando:
        problemas.append(f"faltando: {', '.join(faltando)}")
    if vazios:
        problemas.append(f"vazios: {', '.join(vazios)}")

    if problemas:
        return ResultadoAuditoria("Arquivos", "erro", "; ".join(problemas))

    return ResultadoAuditoria("Arquivos", "ok", "estrutura Fase 1 presente")


def _check_requirements(root_dir: Path) -> ResultadoAuditoria:
    texto = _read(root_dir / "requirements.txt")
    faltando = [
        dependencia
        for dependencia in DEPENDENCIAS_OBRIGATORIAS
        if dependencia.lower() not in texto.lower()
    ]

    if faltando:
        return ResultadoAuditoria("Dependencias", "erro", f"faltando: {', '.join(faltando)}")

    return ResultadoAuditoria("Dependencias", "ok", "requirements cobre tecnologias da Fase 1")


def _check_pyproject(root_dir: Path) -> ResultadoAuditoria:
    texto = _read(root_dir / "pyproject.toml")
    esperados = (
        'requires-python = ">=3.13"',
        'reservabot = "run:main"',
        'reservabot-preflight = "preflight:main"',
        'reservabot-audit = "scripts.audit_spec:main"',
        'reservabot-smoke = "scripts.smoke_offline:main"',
        'reservabot-check-groq = "scripts.check_groq:main"',
        'reservabot-reset-state = "scripts.reset_state:main"',
        'reservabot-seed-test-contact = "scripts.seed_test_contact:main"',
        'reservabot-whatsapp-smoke = "scripts.whatsapp_smoke:main"',
    )
    faltando = [termo for termo in esperados if termo not in texto]

    if faltando:
        return ResultadoAuditoria("PyProject", "erro", f"faltando: {', '.join(faltando)}")

    return ResultadoAuditoria("PyProject", "ok", "Python 3.13+ e entry points declarados")


def _check_whatsapp_publico(root_dir: Path) -> ResultadoAuditoria:
    caminho = root_dir / "services" / "whatsapp.py"
    try:
        tree = ast.parse(caminho.read_text(encoding="utf-8"))
    except SyntaxError as erro:
        return ResultadoAuditoria("WhatsApp", "erro", f"syntax error: {erro}")

    funcoes = {
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_")
    }
    all_publicas = _extrair_all(tree)

    if sorted(all_publicas) != sorted(WHATSAPP_PUBLICAS):
        return ResultadoAuditoria("WhatsApp", "erro", f"__all__ invalido: {all_publicas}")

    extras = sorted(funcoes - set(WHATSAPP_PUBLICAS))
    if extras:
        return ResultadoAuditoria("WhatsApp", "erro", f"funcoes publicas extras: {extras}")

    return ResultadoAuditoria("WhatsApp", "ok", "abstracao publica preservada")


def _check_persistencia_json(root_dir: Path) -> ResultadoAuditoria:
    for arquivo in ("data/enviados.json", "data/reservas.json"):
        path = root_dir / arquivo
        try:
            conteudo = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as erro:
            return ResultadoAuditoria("Persistencia", "erro", f"{arquivo}: {erro}")
        if not isinstance(conteudo, list):
            return ResultadoAuditoria("Persistencia", "erro", f"{arquivo} precisa ser lista")

    return ResultadoAuditoria("Persistencia", "ok", "JSONs locais validos")


def _check_dashboard_puro(root_dir: Path) -> ResultadoAuditoria:
    texto = _read(root_dir / "dashboard" / "index.html").lower()
    esperados = (
        "localstorage",
        "fetch(",
        "xlsx",
        "panel-inicio",
        "panel-reservas",
        "json-enviados-file",
        "json-reservas-file",
    )
    faltando = [termo for termo in esperados if termo not in texto]
    frameworks = [termo for termo in ("react", "vue", "angular") if termo in texto]

    if faltando:
        return ResultadoAuditoria("Dashboard", "erro", f"faltando: {', '.join(faltando)}")
    if frameworks:
        return ResultadoAuditoria("Dashboard", "erro", f"frameworks nao permitidos: {', '.join(frameworks)}")

    return ResultadoAuditoria("Dashboard", "ok", "HTML/CSS/JS puro com dados locais")


def _check_sem_backend_ou_banco(root_dir: Path) -> ResultadoAuditoria:
    arquivos_codigo = list((root_dir / "services").glob("*.py")) + [
        root_dir / "run.py",
        root_dir / "scheduler" / "__init__.py",
    ]
    texto = "\n".join(_read(path).lower() for path in arquivos_codigo)
    encontrados = [termo for termo in TERMOS_PROIBIDOS_FASE_1 if termo in texto]

    if encontrados:
        return ResultadoAuditoria("Restricoes", "erro", f"termos proibidos: {', '.join(encontrados)}")

    return ResultadoAuditoria("Restricoes", "ok", "sem backend web ou banco na Fase 1")


def _check_run_orquestracao(root_dir: Path) -> ResultadoAuditoria:
    texto = _read(root_dir / "run.py")
    esperados = ("threading.Thread", "iniciar_scheduler", "monitorar_respostas", "whatsapp.iniciar")
    faltando = [termo for termo in esperados if termo not in texto]

    if faltando:
        return ResultadoAuditoria("Run", "erro", f"faltando: {', '.join(faltando)}")

    return ResultadoAuditoria("Run", "ok", "entrypoint orquestra scheduler, WhatsApp e monitor")


def _check_testes(root_dir: Path) -> ResultadoAuditoria:
    testes = list((root_dir / "tests").glob("test_*.py"))
    if len(testes) < 6:
        return ResultadoAuditoria("Testes", "erro", f"poucos arquivos de teste: {len(testes)}")

    return ResultadoAuditoria("Testes", "ok", f"{len(testes)} arquivos de teste encontrados")


def _check_scripts_operacionais(root_dir: Path) -> ResultadoAuditoria:
    scripts = (
        "scripts/setup_windows.ps1",
        "scripts/run_bot.ps1",
        "scripts/smoke_offline.py",
        "scripts/check_groq.py",
        "scripts/reset_state.py",
        "scripts/seed_test_contact.py",
        "scripts/whatsapp_smoke.py",
    )
    faltando = [path for path in scripts if not (root_dir / path).exists()]
    if faltando:
        return ResultadoAuditoria("Scripts", "erro", f"faltando: {', '.join(faltando)}")

    return ResultadoAuditoria(
        "Scripts",
        "ok",
        "setup, run, smoke, Groq doctor, preparo e WhatsApp smoke disponiveis",
    )


def _extrair_all(tree: ast.Module) -> list[str]:
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(target, ast.Name) and target.id == "__all__" for target in node.targets):
            continue
        if isinstance(node.value, (ast.List, ast.Tuple)):
            return [
                item.value
                for item in node.value.elts
                if isinstance(item, ast.Constant) and isinstance(item.value, str)
            ]
    return []


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _imprimir(resultados: Iterable[ResultadoAuditoria]) -> None:
    for resultado in resultados:
        prefixo = "OK" if resultado.status == "ok" else "ERRO"
        print(f"[{prefixo}] {resultado.nome}: {resultado.detalhe}")


if __name__ == "__main__":
    raise SystemExit(main())
