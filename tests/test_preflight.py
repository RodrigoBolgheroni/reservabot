from __future__ import annotations

import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from openpyxl import Workbook

from preflight import _check_groq_api, _imprimir_json, _ler_env, executar_checks
from urllib.error import HTTPError
from io import BytesIO


class PreflightTests(unittest.TestCase):
    def test_preflight_reconhece_estrutura_minima_valida(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _criar_estrutura_minima(root)

            resultados = executar_checks(
                root_dir=root,
                min_python=(3, 9),
                verificar_dependencias=False,
            )

        erros = [resultado for resultado in resultados if resultado.status == "erro"]
        self.assertEqual(erros, [])
        self.assertIn("Sistema", {resultado.nome for resultado in resultados})
        self.assertIn("Chrome", {resultado.nome for resultado in resultados})

    def test_preflight_aponta_json_invalido(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _criar_estrutura_minima(root)
            (root / "data" / "reservas.json").write_text("{", encoding="utf-8")

            resultados = executar_checks(
                root_dir=root,
                min_python=(3, 9),
                verificar_dependencias=False,
            )

        erros = {resultado.nome: resultado for resultado in resultados if resultado.status == "erro"}
        self.assertIn("reservas.json", erros)

    def test_saida_json_do_preflight(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _criar_estrutura_minima(root)
            resultados = executar_checks(
                root_dir=root,
                min_python=(3, 9),
                verificar_dependencias=False,
            )

        with patch("sys.stdout", new_callable=StringIO) as stdout:
            _imprimir_json(resultados)

        conteudo = stdout.getvalue()
        self.assertIn('"nome": "Python"', conteudo)
        self.assertIn('"status": "ok"', conteudo)

    def test_check_groq_api_com_chave_configurada(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("GROQ_API_KEY=teste\n", encoding="utf-8")

            with patch("preflight.urlopen", return_value=_RespostaHttp(200)):
                resultado = _check_groq_api(root)

        self.assertEqual(resultado.status, "ok")

    def test_check_groq_api_sem_chave(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("GROQ_API_KEY=\n", encoding="utf-8")

            resultado = _check_groq_api(root)

        self.assertEqual(resultado.status, "erro")
        self.assertIn("vazia", resultado.detalhe)

    def test_ler_env_remove_aspas_do_valor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = root / ".env"
            env.write_text('GROQ_API_KEY="teste"\n', encoding="utf-8")

            valores = _ler_env(env)

        self.assertEqual(valores["GROQ_API_KEY"], "teste")

    def test_check_groq_api_cloudflare_1010_nao_trata_como_chave_invalida(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("GROQ_API_KEY=gsk_teste\n", encoding="utf-8")
            erro = HTTPError(
                url="https://api.groq.com/openai/v1/models",
                code=403,
                msg="erro",
                hdrs=None,
                fp=BytesIO(b"error code: 1010"),
            )

            with patch("preflight.urlopen", side_effect=erro):
                resultado = _check_groq_api(root)

        self.assertEqual(resultado.status, "erro")
        self.assertIn("Cloudflare 1010", resultado.detalhe)


def _criar_estrutura_minima(root: Path) -> None:
    for diretorio in ("services", "scheduler", "data", "dashboard"):
        (root / diretorio).mkdir(parents=True, exist_ok=True)

    for arquivo in (
        "run.py",
        "requirements.txt",
        ".env.example",
        "services/agente.py",
        "services/whatsapp.py",
        "services/disparador.py",
        "services/planilha.py",
        "services/dados.py",
        "scheduler/__init__.py",
        "dashboard/index.html",
    ):
        (root / arquivo).write_text("", encoding="utf-8")

    (root / ".env").write_text("GROQ_API_KEY=teste\n", encoding="utf-8")
    (root / "data" / "enviados.json").write_text("[]\n", encoding="utf-8")
    (root / "data" / "reservas.json").write_text("[]\n", encoding="utf-8")

    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Nome", "Telefone", "Aniversário"])
    workbook.save(root / "data" / "aniversariantes.xlsx")


class _RespostaHttp:
    def __init__(self, status: int) -> None:
        self.status = status

    def __enter__(self) -> "_RespostaHttp":
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> bool:
        return False


if __name__ == "__main__":
    unittest.main()
