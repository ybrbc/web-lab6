"""FastAPI backend for arXiv search and abstract translation."""

import xml.etree.ElementTree as ET
from typing import Annotated

import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from task2.arxiv_service import fetch_arxiv_feed, parse_arxiv_entries
from task2.model import ArxivPaper
from task3.arxiv_client import fetch_arxiv_paper
from translator import WordTooLongError, translate_abstract

app = FastAPI(title="Поиск и перевод аннотаций arXiv")

# Vue-приложение может быть запущено на другом локальном порту.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class TranslationRequest(BaseModel):
    abstract: str = Field(min_length=1, max_length=50_000)


class TranslationResponse(BaseModel):
    translated_text: str


@app.get("/api/arxiv/search", response_model=list[ArxivPaper], tags=["arXiv"])
def search_articles(
    query: Annotated[str, Query(min_length=1, max_length=200)],
) -> list[ArxivPaper]:
    normalized_query = query.strip()
    if not normalized_query:
        raise HTTPException(status_code=400, detail="Введите слова для поиска.")

    try:
        xml_bytes = fetch_arxiv_feed(
            normalized_query,
            field="ti",
            max_results=10,
        )
        return parse_arxiv_entries(xml_bytes)
    except requests.Timeout as exc:
        raise HTTPException(
            status_code=504,
            detail="Сервис arXiv не ответил вовремя. Попробуйте позже.",
        ) from exc
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=502,
            detail="Не удалось получить данные от arXiv. Попробуйте позже.",
        ) from exc
    except ET.ParseError as exc:
        raise HTTPException(
            status_code=502,
            detail="Сервис arXiv вернул некорректный ответ.",
        ) from exc


@app.get("/api/arxiv/article", response_model=ArxivPaper, tags=["arXiv"])
def get_article(
    article_id: Annotated[str, Query(alias="id", min_length=1, max_length=300)],
) -> ArxivPaper:
    try:
        paper = fetch_arxiv_paper(article_id)
        if paper is None:
            raise HTTPException(
                status_code=404,
                detail="Статья не найдена. Проверьте ссылку или идентификатор.",
            )
        return paper
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail="Некорректная ссылка или идентификатор статьи arXiv.",
        ) from exc
    except requests.Timeout as exc:
        raise HTTPException(
            status_code=504,
            detail="Сервис arXiv не ответил вовремя. Попробуйте позже.",
        ) from exc
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=502,
            detail="Не удалось получить данные от arXiv. Попробуйте позже.",
        ) from exc
    except ET.ParseError as exc:
        raise HTTPException(
            status_code=502,
            detail="Сервис arXiv вернул некорректный ответ.",
        ) from exc


@app.post(
    "/api/arxiv/translate",
    response_model=TranslationResponse,
    tags=["arXiv"],
)
def translate_article_abstract(body: TranslationRequest) -> TranslationResponse:
    """Translate the abstract supplied by the frontend."""
    if not body.abstract.strip():
        raise HTTPException(status_code=422, detail="Аннотация не должна быть пустой.")

    try:
        translated_text = translate_abstract(body.abstract)
        return TranslationResponse(translated_text=translated_text)
    except WordTooLongError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail="Библиотека translate не установлена.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Не удалось перевести аннотацию. Попробуйте позже.",
        ) from exc
