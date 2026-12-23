import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import main
from task2.model import ArxivPaper


class SearchEndpointTests(unittest.TestCase):
    def test_search_returns_articles_without_translating_them(self) -> None:
        paper = ArxivPaper(
            title="A study of neural networks",
            authors=["A. Author"],
            published="2026-01-15",
            link="https://arxiv.org/abs/2601.01234",
            summary="Original abstract text.",
        )

        with (
            patch("main.fetch_arxiv_feed", return_value=b"<feed />"),
            patch("main.parse_arxiv_entries", return_value=[paper]),
            patch("main.translate_abstract") as translate,
        ):
            response = TestClient(main.app).get(
                "/api/arxiv/search",
                params={"query": "neural networks"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]["summary"], "Original abstract text.")
        translate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
