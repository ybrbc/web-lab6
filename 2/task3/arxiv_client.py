import re
from urllib.parse import unquote, urlsplit

import requests

from task2.arxiv_service import ARXIV_API_URL, parse_arxiv_entries
from task2.model import ArxivPaper

_HEADERS = {"User-Agent": "Python-arXiv-Client/1.0"}
_TIMEOUT = 15.0
_ARXIV_ID_PATTERN = re.compile(
    r"(?:\d{4}\.\d{4,5}|[A-Za-z][A-Za-z0-9.-]*/\d{7})(?:v\d+)?"
)


def normalize_arxiv_id(value: str) -> str:
    """Accept an arXiv ID or an arxiv.org abstract/PDF URL."""
    value = value.strip()

    if value.startswith(("http://", "https://")):
        parsed = urlsplit(value)
        if parsed.hostname not in {"arxiv.org", "www.arxiv.org"}:
            raise ValueError("Ожидалась ссылка на arxiv.org")

        match = re.fullmatch(r"/(?:abs|pdf)/(.+)", unquote(parsed.path))
        if match is None:
            raise ValueError("Некорректная ссылка на статью arXiv")

        value = match.group(1)
        if value.endswith(".pdf"):
            value = value[:-4]

    if value.startswith("arXiv:"):
        value = value[6:]

    if _ARXIV_ID_PATTERN.fullmatch(value) is None:
        raise ValueError("Некорректный идентификатор статьи arXiv")

    return value


def fetch_arxiv_paper(article_id: str) -> ArxivPaper | None:
    """Fetch one article from arXiv using the API's id_list parameter."""
    normalized_id = normalize_arxiv_id(article_id)
    response = requests.get(
        ARXIV_API_URL,
        params={"id_list": normalized_id, "max_results": 1},
        headers=_HEADERS,
        timeout=_TIMEOUT,
    )
    response.raise_for_status()

    papers = parse_arxiv_entries(response.content)
    return papers[0] if papers else None
