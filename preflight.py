from __future__ import annotations

import argparse
import importlib.util
import json
import platform
import shutil
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Literal
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


Status = Literal["ok", "aviso", "erro"]

ROOT_DIR = Path(__file__).resolve().parent
MIN_PYTHON = (3, 13)

DEPENDENCIAS = {
    "selenium": "selenium",
    "webdriver-manager": "webdriver_manager",
    "pyperclip": "pyperclip",
    "groq": "groq",
    "APScheduler": "apscheduler",
    "pandas": "pandas",
    "openpyxl": "openpyxl",
    "python-dotenv": "dotenv",
    "certifi": "certifi",
    "truststore": "truststore",
}

HTTP_HEADERS_BASE = {
    "Accept": "application/json",
    "User-Agent": "ReservaBot/0.1 Python",
}


@dataclass(frozen=True)
class ResultadoCheck:
    nome: str
    status: Status
    detalhe: str


def executar_checks(
    root_dir: Path = ROOT_DIR,
    min_python: tuple[int, int] = MIN_PYTHON,
    verificar_dependencias: bool = True,
    testar_groq: bool = False,
) -> list[ResultadoCheck]:
    checks = [
        _check_python(min_python),
        _check_sistema_operacional(),
        _check_chrome(),
        _check_arquivos(root_dir),
        _check_env(root_dir),
        _check_json(root_dir / "data" / "enviados.json"),
        _check_json(root_dir / "data" / "reservas.json"),
        _check_planilha(root_dir / "data" / "aniversariantes.xlsx"),
    ]

    if verificar_dependencias:
        checks.extend(_check_dependencias())

    if testar_groq:
        checks.append(_check_groq_api(root_dir))

    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description="Preflight do ReservaBot Fase 1")
    parser.add_argument(
        "--sem-dependencias",
        action="store_true",
        help="nao verifica imports de pacotes externos",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emite o diagnostico em JSON",
    )
    parser.add_argument(
        "--testar-groq",
        action="store_true",
        help="valida a GROQ_API_KEY chamando a API de modelos da Groq",
    )
    args = parser.parse_args()

    resultados = executar_checks(
        verificar_dependencias=not args.sem_dependencias,
        testar_groq=args.testar_groq,
    )
    if args.json:
        _imprimir_json(resultados)
    else:
        _imprimir_resultados(resultados)
    return 1 if any(resultado.status == "erro" for resultado in resultados) else 0


def _check_python(min_python: tuple[int, int]) -> ResultadoCheck:
    atual = sys.version_info[:2]
    esperado = ".".join(str(parte) for parte in min_python)
    encontrado = ".".join(str(parte) for parte in atual)

    if atual >= min_python:
        return ResultadoCheck("Python", "ok", f"versao {encontrado}")

    return ResultadoCheck(
        "Python",
        "erro",
        f"versao {encontrado}; instale/ative Python {esperado}+",
    )


def _check_sistema_operacional() -> ResultadoCheck:
    sistema = platform.system()
    if sistema == "Windows":
        return ResultadoCheck("Sistema", "ok", "Windows detectado")

    return ResultadoCheck(
        "Sistema",
        "aviso",
        f"{sistema or 'desconhecido'} detectado; Fase 1 foi especificada para Windows",
    )


def _check_chrome() -> ResultadoCheck:
    candidatos = (
        "chrome",
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "msedge",
        "C:/Program Files/Google/Chrome/Application/chrome.exe",
        "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    )

    for candidato in candidatos:
        path = Path(candidato)
        if path.exists():
            return ResultadoCheck("Chrome", "ok", str(path))

        resolvido = shutil.which(candidato)
        if resolvido:
            return ResultadoCheck("Chrome", "ok", resolvido)

    return ResultadoCheck(
        "Chrome",
        "aviso",
        "Chrome/Chromium nao encontrado no PATH; Selenium pode falhar ao iniciar",
    )


def _check_arquivos(root_dir: Path) -> ResultadoCheck:
    obrigatorios = (
        "run.py",
        "requirements.txt",
        ".env",
        ".env.example",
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
    )
    faltando = [path for path in obrigatorios if not (root_dir / path).exists()]

    if not faltando:
        return ResultadoCheck("Arquivos", "ok", "estrutura obrigatoria encontrada")

    return ResultadoCheck("Arquivos", "erro", f"faltando: {', '.join(faltando)}")


def _check_env(root_dir: Path) -> ResultadoCheck:
    valores = _ler_env(root_dir / ".env")
    chave = valores.get("GROQ_API_KEY", "").strip()

    if chave:
        return ResultadoCheck("Ambiente", "ok", "GROQ_API_KEY configurada")

    return ResultadoCheck(
        "Ambiente",
        "aviso",
        "GROQ_API_KEY vazia; agente usara resposta de contingencia",
    )


def _check_json(path: Path) -> ResultadoCheck:
    try:
        conteudo = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return ResultadoCheck(path.name, "erro", "arquivo nao encontrado")
    except json.JSONDecodeError as erro:
        return ResultadoCheck(path.name, "erro", f"JSON invalido: {erro}")
    except OSError as erro:
        return ResultadoCheck(path.name, "erro", f"falha de leitura: {erro}")

    if isinstance(conteudo, list):
        return ResultadoCheck(path.name, "ok", f"{len(conteudo)} registros")

    return ResultadoCheck(path.name, "erro", "conteudo precisa ser uma lista")


def _check_planilha(path: Path) -> ResultadoCheck:
    if not path.exists():
        return ResultadoCheck("Planilha", "erro", "data/aniversariantes.xlsx ausente")

    if path.stat().st_size == 0:
        return ResultadoCheck("Planilha", "erro", "arquivo XLSX vazio")

    if importlib.util.find_spec("openpyxl") is None:
        return ResultadoCheck(
            "Planilha",
            "aviso",
            "openpyxl ausente; nao foi possivel validar cabecalho",
        )

    try:
        from openpyxl import load_workbook

        workbook = load_workbook(path, read_only=True)
        sheet = workbook.active
        headers = [sheet.cell(row=1, column=indice).value for indice in range(1, 4)]
    except Exception as erro:
        return ResultadoCheck("Planilha", "erro", f"falha ao abrir XLSX: {erro}")

    esperado = ["Nome", "Telefone", "Aniversário"]
    if headers == esperado:
        return ResultadoCheck("Planilha", "ok", "cabecalho Nome/Telefone/Aniversario")

    return ResultadoCheck(
        "Planilha",
        "aviso",
        f"cabecalho atual {headers}; esperado {esperado}",
    )


def _check_dependencias() -> Iterable[ResultadoCheck]:
    for nome, modulo in DEPENDENCIAS.items():
        if importlib.util.find_spec(modulo) is None:
            yield ResultadoCheck(nome, "erro", "pacote ausente")
        else:
            yield ResultadoCheck(nome, "ok", "import disponivel")


def _check_groq_api(root_dir: Path) -> ResultadoCheck:
    api_key = _ler_env(root_dir / ".env").get("GROQ_API_KEY", "").strip()
    if not api_key:
        return ResultadoCheck("Groq API", "erro", "GROQ_API_KEY vazia")

    request = Request(
        "https://api.groq.com/openai/v1/models",
        headers={**HTTP_HEADERS_BASE, "Authorization": f"Bearer {api_key}"},
        method="GET",
    )

    try:
        with _abrir_url(request, timeout=15) as resposta:
            status = getattr(resposta, "status", 200)
            if 200 <= status < 300:
                return ResultadoCheck("Groq API", "ok", "chave aceita pela API")
            return ResultadoCheck("Groq API", "erro", f"HTTP {status}")
    except HTTPError as erro:
        detalhe = _ler_detalhe_http_error(erro)
        if "error code: 1010" in detalhe.lower():
            return ResultadoCheck(
                "Groq API",
                "erro",
                "HTTP 403 Cloudflare 1010; a borda da Groq bloqueou este cliente/rede antes do teste da chave",
            )
        if erro.code in {401, 403}:
            return ResultadoCheck(
                "Groq API",
                "erro",
                f"chave recusada: HTTP {erro.code}; gere uma nova chave no console da Groq",
            )
        return ResultadoCheck("Groq API", "erro", f"HTTP {erro.code}")
    except URLError as erro:
        return ResultadoCheck("Groq API", "erro", f"falha de rede: {erro.reason}")
    except TimeoutError:
        return ResultadoCheck("Groq API", "erro", "timeout ao chamar API")


def _ler_env(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}

    valores: dict[str, str] = {}
    for linha in path.read_text(encoding="utf-8").splitlines():
        texto = linha.strip()
        if not texto or texto.startswith("#") or "=" not in texto:
            continue
        chave, valor = texto.split("=", 1)
        valores[chave.strip()] = _limpar_valor_env(valor)
    return valores


def _limpar_valor_env(valor: str) -> str:
    texto = valor.strip()
    if len(texto) >= 2 and texto[0] == texto[-1] and texto[0] in {"'", '"'}:
        return texto[1:-1].strip()
    return texto


def _ler_detalhe_http_error(erro: HTTPError) -> str:
    try:
        corpo = erro.read().decode("utf-8", errors="replace")
    except Exception:
        return ""
    return " ".join(corpo.split())


def _abrir_url(request: Request, timeout: int) -> object:
    contexto_ssl = _contexto_ssl_confiavel()
    if contexto_ssl is None:
        return urlopen(request, timeout=timeout)
    return urlopen(request, timeout=timeout, context=contexto_ssl)


def _contexto_ssl_confiavel() -> object | None:
    contexto_truststore = _contexto_ssl_truststore()
    if contexto_truststore is not None:
        return contexto_truststore

    return _contexto_ssl_certifi()


def _contexto_ssl_truststore() -> object | None:
    try:
        import ssl

        import truststore

        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except Exception:
        return None


def _contexto_ssl_certifi() -> object | None:
    try:
        import ssl

        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return None


def _imprimir_resultados(resultados: Iterable[ResultadoCheck]) -> None:
    simbolos = {"ok": "OK", "aviso": "AVISO", "erro": "ERRO"}
    for resultado in resultados:
        print(f"[{simbolos[resultado.status]}] {resultado.nome}: {resultado.detalhe}")


def _imprimir_json(resultados: Iterable[ResultadoCheck]) -> None:
    print(json.dumps([asdict(resultado) for resultado in resultados], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    raise SystemExit(main())
