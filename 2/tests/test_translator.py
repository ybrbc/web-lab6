import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import main
from translator import WordTooLongError, split_text, translate_abstract


class FakeTranslator:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def translate(self, text: str) -> str:
        self.calls.append(text)
        return f"[{text}]"


class SplitTextTests(unittest.TestCase):
    def test_chunks_do_not_exceed_500_characters_or_split_words(self) -> None:
        words = [f"word{i}" for i in range(160)]
        text = " ".join(words)

        chunks = split_text(text)

        self.assertTrue(all(len(chunk) <= 500 for chunk in chunks))
        self.assertEqual(" ".join(chunks), text)
        self.assertEqual(
            [word for chunk in chunks for word in chunk.split()],
            words,
        )

    def test_empty_text_returns_no_chunks(self) -> None:
        self.assertEqual(split_text("  \n\t "), [])

    def test_word_longer_than_limit_raises_error(self) -> None:
        with self.assertRaises(WordTooLongError):
            split_text("x" * 501)

    def test_exactly_500_characters_fit_in_one_chunk(self) -> None:
        text = "a" * 500
        chunks = split_text(text)
        self.assertEqual(chunks, [text])
        self.assertTrue(all(len(chunk) <= 500 for chunk in chunks))


class TranslateAbstractTests(unittest.TestCase):
    def test_translates_each_chunk_and_joins_results(self) -> None:
        text = " ".join(f"word{i}" for i in range(160))
        translator = FakeTranslator()

        result = translate_abstract(text, translator)

        self.assertGreater(len(translator.calls), 1)
        self.assertTrue(all(len(chunk) <= 500 for chunk in translator.calls))
        self.assertEqual(result, " ".join(f"[{chunk}]" for chunk in translator.calls))

    def test_empty_text_does_not_call_translator(self) -> None:
        translator = FakeTranslator()
        self.assertEqual(translate_abstract("   ", translator), "")
        self.assertEqual(translator.calls, [])


class TranslateEndpointTests(unittest.TestCase):
    def test_endpoint_returns_translated_text(self) -> None:
        client = TestClient(main.app)
        with patch("main.translate_abstract", return_value="Перевод"):
            response = client.post(
                "/api/arxiv/translate",
                json={"abstract": "Short science abstract."},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"translated_text": "Перевод"})

    def test_endpoint_rejects_empty_abstract(self) -> None:
        client = TestClient(main.app)
        response = client.post(
            "/api/arxiv/translate",
            json={"abstract": "   "},
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
