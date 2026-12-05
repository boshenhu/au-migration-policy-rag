from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

TOKEN_PATTERN = re.compile(r"[a-z0-9$]+")


def tokenize(value: str) -> list[str]:
    return TOKEN_PATTERN.findall(value.casefold())


@dataclass(frozen=True)
class SearchHit:
    rank: int
    score: float
    chunk_id: str
    text: str


class BM25Index:
    def __init__(self, chunks: list[dict[str, Any]], k1: float = 1.5, b: float = 0.75) -> None:
        self._chunks = chunks
        self._k1 = k1
        self._b = b
        self._tokens = [tokenize(chunk.get("text", "")) for chunk in chunks]
        self._term_counts = [Counter(tokens) for tokens in self._tokens]
        self._document_frequencies = Counter(term for term_counts in self._term_counts for term in set(term_counts))
        self._average_length = sum(len(tokens) for tokens in self._tokens) / len(self._tokens) if self._tokens else 0.0

    def search(self, query: str, top_k: int = 5) -> list[SearchHit]:
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        if not self._chunks:
            return []

        scores = [(self._score(query, document_index), document_index) for document_index in range(len(self._chunks))]
        ranked = sorted(scores, key=lambda item: (-item[0], item[1]))[:top_k]
        return [
            SearchHit(
                rank=rank,
                score=score,
                chunk_id=str(self._chunks[document_index].get("chunk_id", "")),
                text=str(self._chunks[document_index].get("text", "")),
            )
            for rank, (score, document_index) in enumerate(ranked, start=1)
        ]

    def _score(self, query: str, document_index: int) -> float:
        query_terms = tokenize(query)
        document_tokens = self._tokens[document_index]
        document_length = len(document_tokens)
        if not query_terms or not document_length or not self._average_length:
            return 0.0

        term_counts = self._term_counts[document_index]
        score = 0.0
        for term in query_terms:
            frequency = term_counts[term]
            if not frequency:
                continue
            document_frequency = self._document_frequencies[term]
            inverse_document_frequency = math.log(
                (len(self._chunks) - document_frequency + 0.5) / (document_frequency + 0.5) + 1.0
            )
            saturation = frequency * (self._k1 + 1.0)
            length_normalisation = self._k1 * (1.0 - self._b + self._b * document_length / self._average_length)
            score += inverse_document_frequency * saturation / (frequency + length_normalisation)
        return score
