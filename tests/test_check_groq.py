from __future__ import annotations

import json
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from scripts import check_groq


FAKE_GROQ_KEY = "gsk_" + ("x" * 52)


class CheckGroqTests(unittest.TestCase):
    def test_aponta_chave_vazia(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("GROQ_API_KEY=\n", encoding="utf-8")

            resultados = check_groq.executar_check_groq(root_dir=root)

        self.assertEqual(len(resultados), 1)
        self.assertEqual(resultados[0].status, "erro")
        self.assertIn("vazia", resultados[0].detalhe)

    def test_valida_modelo_disponivel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text(
                f"GROQ_API_KEY={FAKE_GROQ_KEY}\n"
                "GROQ_MODEL=llama-3.3-70b-versatile\n",
                encoding="utf-8",
            )
            resposta = _RespostaHttp(
                {
                    "data": [
                        {"id": "llama-3.3-70b-versatile"},
                        {"id": "outro-modelo"},
                    ]
                }
            )

            with patch("scripts.check_groq.urlopen", return_value=resposta):
                resultados = check_groq.executar_check_groq(root_dir=root)

        self.assertEqual([resultado.status for resultado in resultados], ["ok", "ok"])
        self.assertIn("disponivel", resultados[1].detalhe)

    def test_aponta_modelo_ausente(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text(
                f"GROQ_API_KEY={FAKE_GROQ_KEY}\n"
                "GROQ_MODEL=modelo-inexistente\n",
                encoding="utf-8",
            )
            resposta = _RespostaHttp({"data": [{"id": "llama-3.3-70b-versatile"}]})

            with patch("scripts.check_groq.urlopen", return_value=resposta):
                resultados = check_groq.executar_check_groq(root_dir=root)

        self.assertEqual([resultado.status for resultado in resultados], ["ok", "erro"])
        self.assertIn("modelo-inexistente", resultados[1].detalhe)

    def test_valida_chat_curto(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text(f"GROQ_API_KEY={FAKE_GROQ_KEY}\n", encoding="utf-8")
            respostas = [
                _RespostaHttp({"data": [{"id": check_groq.MODELO_PADRAO}]}),
                _RespostaHttp({"choices": [{"message": {"content": "OK"}}]}),
            ]

            with patch("scripts.check_groq.urlopen", side_effect=respostas):
                resultados = check_groq.executar_check_groq(
                    root_dir=root,
                    testar_chat=True,
                )

        self.assertEqual([resultado.status for resultado in resultados], ["ok", "ok", "ok"])

    def test_http_403_nao_expoe_chave(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text(f"GROQ_API_KEY={FAKE_GROQ_KEY}\n", encoding="utf-8")

            with patch("scripts.check_groq.urlopen", side_effect=_http_error(403)):
                resultados = check_groq.executar_check_groq(root_dir=root)

        self.assertEqual([resultado.status for resultado in resultados], ["ok", "erro"])
        self.assertIn("HTTP 403", resultados[1].detalhe)
        self.assertNotIn(FAKE_GROQ_KEY, resultados[1].detalhe)

    def test_http_403_inclui_detalhe_curto_da_api(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text(f"GROQ_API_KEY={FAKE_GROQ_KEY}\n", encoding="utf-8")
            erro = _http_error(403, {"error": {"message": "Forbidden"}})

            with patch("scripts.check_groq.urlopen", side_effect=erro):
                resultados = check_groq.executar_check_groq(root_dir=root)

        self.assertEqual([resultado.status for resultado in resultados], ["ok", "erro"])
        self.assertIn("Forbidden", resultados[1].detalhe)

    def test_http_403_cloudflare_1010_nao_trata_como_chave_invalida(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text(f"GROQ_API_KEY={FAKE_GROQ_KEY}\n", encoding="utf-8")
            erro = _http_error(403, "error code: 1010")

            with patch("scripts.check_groq.urlopen", side_effect=erro):
                resultados = check_groq.executar_check_groq(root_dir=root)

        self.assertEqual([resultado.status for resultado in resultados], ["ok", "erro"])
        self.assertIn("Cloudflare 1010", resultados[1].detalhe)
        self.assertNotIn("gere uma nova chave", resultados[1].detalhe)


class _RespostaHttp:
    def __init__(self, corpo: dict[str, object], status: int = 200) -> None:
        self.status = status
        self._corpo = json.dumps(corpo).encode("utf-8")

    def __enter__(self) -> "_RespostaHttp":
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> bool:
        return False

    def read(self) -> bytes:
        return self._corpo


def _http_error(code: int, corpo: dict[str, object] | str | None = None) -> HTTPError:
    if isinstance(corpo, str):
        fp = BytesIO(corpo.encode("utf-8"))
    else:
        fp = BytesIO(json.dumps(corpo).encode("utf-8")) if corpo is not None else None
    return HTTPError(
        url=check_groq.MODELS_URL,
        code=code,
        msg="erro",
        hdrs=None,
        fp=fp,
    )


if __name__ == "__main__":
    unittest.main()
