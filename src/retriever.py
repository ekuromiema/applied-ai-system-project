"""
Retriever (the RAG stage).

Stage 2 of the pipeline (Validation -> *Retriever* -> Recommendation Engine).
Given a natural-language query, find the songs in the catalog whose text is
most relevant, so they can be used as grounding context for both ranking and
the LLM explanation.

Retrieval is TF-IDF over a per-song ``search_text`` (title + artist + genre +
mood + description). The catalog is tiny (25 songs) and Anthropic has no
embeddings endpoint, so a self-contained lexical retriever is the right tool:
it needs no extra API key and makes the "fall back safely if retrieval fails"
requirement trivial.

Fallback chain (each step only runs if the previous found nothing):
  1. TF-IDF cosine similarity  -> method "tfidf"
  2. keyword token overlap     -> method "keyword"
  3. the whole catalog         -> method "catalog"
So the downstream engine is *always* handed candidates, no matter how odd the
query is.
"""

import re
from typing import Dict, List, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# One retrieval result: (song, relevance_score in [0, 1]).
Result = Tuple[Dict, float]

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def build_search_text(song: Dict) -> str:
    """Concatenate the song's text fields into one searchable document."""
    parts = [
        str(song.get("title", "")),
        str(song.get("artist", "")),
        str(song.get("genre", "")),
        str(song.get("mood", "")),
        str(song.get("description", "")),
    ]
    return " ".join(p for p in parts if p)


def _tokens(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


class Retriever:
    """
    Fits a TF-IDF index over the catalog once, then answers queries.

    Build it a single time and reuse it across queries -- fitting the
    vectorizer is the expensive part.
    """

    def __init__(self, songs: List[Dict]):
        if not songs:
            raise ValueError("Cannot build a retriever over an empty catalog.")
        self.songs = songs
        self._search_texts = [build_search_text(s) for s in songs]
        self._vectorizer = TfidfVectorizer(stop_words="english")
        self._matrix = self._vectorizer.fit_transform(self._search_texts)

    def retrieve(self, query: str, n: int = 8) -> Tuple[List[Result], str]:
        """
        Return up to ``n`` relevant songs plus the retrieval method used.

        The method label ("tfidf" / "keyword" / "catalog") is returned so the
        pipeline can log which path answered -- useful for showing that the
        safe fallbacks actually fire.
        """
        tfidf_hits = self._tfidf(query, n)
        if tfidf_hits:
            return tfidf_hits, "tfidf"

        keyword_hits = self._keyword(query, n)
        if keyword_hits:
            return keyword_hits, "keyword"

        # Last resort: hand back the whole catalog with zero relevance so the
        # recommendation engine still has something to rank.
        return [(song, 0.0) for song in self.songs], "catalog"

    def _tfidf(self, query: str, n: int) -> List[Result]:
        query_vec = self._vectorizer.transform([query])
        sims = cosine_similarity(query_vec, self._matrix)[0]
        ranked = sorted(
            zip(self.songs, sims),
            key=lambda item: (-item[1], item[0]["id"]),
        )
        return [(song, float(sim)) for song, sim in ranked if sim > 0.0][:n]

    def _keyword(self, query: str, n: int) -> List[Result]:
        query_tokens = set(_tokens(query))
        if not query_tokens:
            return []

        scored: List[Result] = []
        for song, text in zip(self.songs, self._search_texts):
            song_tokens = set(_tokens(text))
            overlap = len(query_tokens & song_tokens)
            if overlap > 0:
                # Normalize by query size so the score is a rough [0, 1].
                scored.append((song, overlap / len(query_tokens)))

        scored.sort(key=lambda item: (-item[1], item[0]["id"]))
        return scored[:n]
