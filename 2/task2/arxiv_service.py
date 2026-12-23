import xml.etree.ElementTree as ET
from typing import Annotated, Literal

import requests
from fastapi import APIRouter, HTTPException, Query

from .model import ArxivPaper

arxiv_router = APIRouter(prefix="/arxiv", tags=["Arxiv"])
ARXIV_API_URL = "https://export.arxiv.org/api/query"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}
ArxivField = Literal["ti", "au", "abs", "all", "cat"]


def _normalize_whitespace(value: str | None) -> str:
    return " ".join(value.split()) if value else ""


def _find_text(parent: ET.Element, path: str) -> str:
    element = parent.find(path, ATOM_NS)
    return _normalize_whitespace(element.text if element is not None else None)


def fetch_arxiv_feed(
    query: str,
    *,
    field: ArxivField = "ti",
    max_results: int = 10,
    timeout: float = 15.0,
) -> bytes:
    params = {
        "search_query": f'{field}:"{query}"',
        "sortBy": "submittedDate",
        "sortOrder": "descending",
        "max_results": max_results,
    }
    headers = {"User-Agent": "Python-arXiv-Client/1.0"}
    response = requests.get(
        ARXIV_API_URL,
        params=params,
        headers=headers,
        timeout=timeout,
    )
    response.raise_for_status()
    return response.content


def parse_arxiv_entries(xml_bytes: bytes) -> list[ArxivPaper]:
    root = ET.fromstring(xml_bytes)
    papers: list[ArxivPaper] = []

    for entry in root.findall("atom:entry", ATOM_NS):
        authors = [
            name
            for author in entry.findall("atom:author", ATOM_NS)
            if (name := _find_text(author, "atom:name"))
        ]
        published = _find_text(entry, "atom:published")

        papers.append(
            ArxivPaper(
                title=_find_text(entry, "atom:title"),
                authors=authors,
                published=published[:10],
                link=_find_text(entry, "atom:id"),
                summary=_find_text(entry, "atom:summary"),
            )
        )

    return papers


@arxiv_router.get("/search")
def search_arxiv(
    query: Annotated[str, Query(min_length=1, max_length=200)],
    field: ArxivField = "ti",
    max_results: Annotated[int, Query(ge=1, le=10)] = 10,
) -> list[ArxivPaper]:
    try:
        xml_bytes = fetch_arxiv_feed(query, field=field, max_results=max_results)
        return parse_arxiv_entries(xml_bytes)
    except requests.Timeout as exc:
        raise HTTPException(status_code=504, detail="arXiv request timed out") from exc
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Failed to fetch data from arXiv") from exc
    except ET.ParseError as exc:
        raise HTTPException(status_code=502, detail="Invalid XML received from arXiv") from exc
