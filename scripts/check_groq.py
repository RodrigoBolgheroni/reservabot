from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from preflight import ROOT_DIR, ResultadoCheck, _ler_env


MODELO_PADRAO = "llama-3.3-70b-versatile"
MODELS_URL = "https://api.groq.com/openai/v1/models"
CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
HTTP_HEADERS_BASE = {
    "Accept": "application/json",
    "User-Agent": "ReservaBot/0.1 Python",
}


def executar_check_groq(
    root_dir: Path = ROOT_DIR,
    testar_chat: bool = False,
    modelo: str | None = None,
    timeout: int = 20,
) -> list[ResultadoCheck]:
    env = _ler_env(root_dir / ".env")
    api_key = env.get("GROQ_API_KEY", "").strip()
    modelo_final = (modelo or env.get("GROQ_MODEL") or MODELO_PADRAO).strip()
    resultado_env = _validar_formato_chave(api_key)

    if resultado_env.status == "erro":
        return [resultado_env]

    resultados = [resultado_env, _consultar_modelos(api_key, modelo_final, timeout)]
    if testar_chat and resultados[0].status != "erro":
        if resultados[-1].status != "erro":
            resultados.append(_testar_chat(api_key, modelo_final, timeout))

    return resultados


def main() -> int:
    parser = argparse.ArgumentParser(description="Diagnostico dedicado da Groq para o ReservaBot")
    parser.add_argument(
        "--chat",
        action="store_true",
        help="faz uma chamada curta de chat ao modelo configurado",
    )
    parser.add_argument(
        "--modelo",
        help=f"modelo a validar; padrao: GROQ_MODEL ou {MODELO_PADRAO}",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=20,
        help="timeout da chamada HTTP em segundos",
    )
    parser.add_argument("--json", action="store_true", help="emite o diagnostico em JSON")
    args = parser.parse_args()

    resultados = executar_check_groq(
        testar_chat=args.chat,
        modelo=args.modelo,
        timeout=args.timeout,
    )

    if args.json:
        _imprimir_json(resultados)
    else:
        _imprimir_resultados(resultados)

    return 1 if any(resultado.status == "erro" for resultado in resultados) else 0


def _consultar_modelos(api_key: str, modelo: str, timeout: int) -> ResultadoCheck:
    request = Request(
        MODELS_URL,
        headers={**HTTP_HEADERS_BASE, "Authorization": f"Bearer {api_key}"},
        method="GET",
    )

    try:
        with _abrir_url(request, timeout=timeout) as resposta:
            status = getattr(resposta, "status", 200)
            if not 200 <= status < 300:
                return ResultadoCheck("Groq Modelos", "erro", f"HTTP {status}")

            ids_modelos = _extrair_ids_modelos(_ler_json_resposta(resposta))
            if not ids_modelos:
                return ResultadoCheck(
                    "Groq Modelos",
                    "aviso",
                    "chave aceita; lista de modelos nao veio no formato esperado",
                )

            if modelo in ids_modelos:
                return ResultadoCheck(
                    "Groq Modelos",
                    "ok",
                    f"chave aceita; modelo {modelo} disponivel",
                )

            return ResultadoCheck(
                "Groq Modelos",
                "erro",
                f"modelo {modelo} nao apareceu em /models",
            )
    except HTTPError as erro:
        return _resultado_http_error("Groq Modelos", erro)
    except URLError as erro:
        return ResultadoCheck("Groq Modelos", "erro", f"falha de rede: {erro.reason}")
    except TimeoutError:
        return ResultadoCheck("Groq Modelos", "erro", "timeout ao chamar API")


def _validar_formato_chave(api_key: str) -> ResultadoCheck:
    if not api_key:
        return ResultadoCheck("Groq Env", "erro", "GROQ_API_KEY vazia")

    if not api_key.startswith("gsk_"):
        return ResultadoCheck(
            "Groq Env",
            "aviso",
            "GROQ_API_KEY presente, mas o prefixo nao parece gsk_",
        )

    if len(api_key) < 40:
        return ResultadoCheck(
            "Groq Env",
            "aviso",
            "GROQ_API_KEY presente, mas curta para o formato usual da Groq",
        )

    return ResultadoCheck("Groq Env", "ok", "GROQ_API_KEY presente com formato esperado")


def _testar_chat(api_key: str, modelo: str, timeout: int) -> ResultadoCheck:
    payload = {
        "model": modelo,
        "messages": [
            {
                "role": "user",
                "content": "Responda apenas OK para validar a conexao.",
            }
        ],
        "temperature": 0,
        "max_tokens": 8,
    }
    request = Request(
        CHAT_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            **HTTP_HEADERS_BASE,
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with _abrir_url(request, timeout=timeout) as resposta:
            status = getattr(resposta, "status", 200)
            if not 200 <= status < 300:
                return ResultadoCheck("Groq Chat", "erro", f"HTTP {status}")

            conteudo = _extrair_texto_chat(_ler_json_resposta(resposta))
            if conteudo:
                return ResultadoCheck("Groq Chat", "ok", f"chat respondeu usando {modelo}")

            return ResultadoCheck("Groq Chat", "erro", "chat retornou resposta vazia")
    except HTTPError as erro:
        return _resultado_http_error("Groq Chat", erro)
    except URLError as erro:
        return ResultadoCheck("Groq Chat", "erro", f"falha de rede: {erro.reason}")
    except TimeoutError:
        return ResultadoCheck("Groq Chat", "erro", "timeout ao chamar API")


def _ler_json_resposta(resposta: Any) -> dict[str, Any]:
    corpo = resposta.read()
    if not corpo:
        return {}
    dados = json.loads(corpo.decode("utf-8"))
    return dados if isinstance(dados, dict) else {}


def _extrair_ids_modelos(dados: dict[str, Any]) -> set[str]:
    itens = dados.get("data", [])
    if not isinstance(itens, list):
        return set()

    ids: set[str] = set()
    for item in itens:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            ids.add(item["id"])
    return ids


def _extrair_texto_chat(dados: dict[str, Any]) -> str:
    choices = dados.get("choices", [])
    if not isinstance(choices, list) or not choices:
        return ""

    primeira = choices[0]
    if not isinstance(primeira, dict):
        return ""

    mensagem = primeira.get("message")
    if not isinstance(mensagem, dict):
        return ""

    conteudo = mensagem.get("content")
    return conteudo.strip() if isinstance(conteudo, str) else ""


def _resultado_http_error(nome: str, erro: HTTPError) -> ResultadoCheck:
    detalhe_api = _ler_detalhe_http_error(erro)
    if "error code: 1010" in detalhe_api.lower():
        return ResultadoCheck(
            nome,
            "erro",
            "HTTP 403 Cloudflare 1010; a borda da Groq bloqueou este cliente/rede antes do teste da chave",
        )

    if erro.code in {401, 403}:
        detalhe = f"chave recusada: HTTP {erro.code}; gere uma nova chave no console da Groq"
        if detalhe_api:
            detalhe = f"{detalhe}; resposta: {detalhe_api}"
        return ResultadoCheck(
            nome,
            "erro",
            detalhe,
        )

    if erro.code == 404:
        return ResultadoCheck(nome, "erro", "HTTP 404; modelo ou endpoint nao encontrado")

    detalhe = f"HTTP {erro.code}"
    if detalhe_api:
        detalhe = f"{detalhe}; {detalhe_api}"

    return ResultadoCheck(nome, "erro", detalhe)


def _ler_detalhe_http_error(erro: HTTPError) -> str:
    try:
        corpo = erro.read().decode("utf-8", errors="replace")
    except Exception:
        return ""

    corpo = " ".join(corpo.split())
    if len(corpo) > 180:
        return f"{corpo[:177]}..."
    return corpo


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
