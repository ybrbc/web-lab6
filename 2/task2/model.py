# Article: id, title, authors, published, link, summary
from pydantic.dataclasses import dataclass


@dataclass(frozen=True)
class ArxivPaper:
    title: str
    authors: list[str]
    published: str
    link: str
    summary: str

