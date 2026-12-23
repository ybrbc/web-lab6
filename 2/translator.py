"""Translation of arXiv abstracts in chunks accepted by translate."""

from typing import Protocol

MAX_CHUNK_LENGTH = 500


class TextTranslator(Protocol):
    """Minimal interface required from a translation provider."""

    def translate(self, text: str) -> str:
        ...


class WordTooLongError(ValueError):
    """Raised when one word cannot fit into the provider's character limit."""


def split_text(text: str, max_length: int = MAX_CHUNK_LENGTH) -> list[str]:
    """Split text into chunks no longer than max_length, without splitting words."""
    if max_length < 1:
        raise ValueError("max_length должен быть положительным числом")

    chunks: list[str] = []
    current_words: list[str] = []
    current_length = 0

    for word in text.split():
        if len(word) > max_length:
            raise WordTooLongError(
                f"Одно слово содержит {len(word)} символов; лимит — {max_length}."
            )

        added_length = len(word) + (1 if current_words else 0)
        if current_words and current_length + added_length > max_length:
            chunks.append(" ".join(current_words))
            current_words = [word]
            current_length = len(word)
        else:
            current_words.append(word)
            current_length += added_length

    if current_words:
        chunks.append(" ".join(current_words))

    return chunks


def translate_abstract(
    abstract: str,
    translator: TextTranslator | None = None,
) -> str:
    """Translate an abstract into Russian, sending at most 500 characters per call.

    The translator argument is mainly useful for tests. In normal use the
    translate package is initialized with Russian as the target language.
    """
    chunks = split_text(abstract)
    if not chunks:
        return ""

    if translator is None:
        from translate import Translator

        translator = Translator(to_lang="ru")

    translated_chunks = [translator.translate(chunk) for chunk in chunks]
    return " ".join(part.strip() for part in translated_chunks if part.strip())
