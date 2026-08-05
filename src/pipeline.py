"""
Pipeline orchestration -- the RAG feature integrated into the main app logic.

Wires the stages together end to end:

    User query
        -> validation.validate_query        (Validation)
        -> Retriever.retrieve               (Retriever / RAG)
        -> profile.derive_profile           (grounds prefs in retrieved songs)
        -> recommender.score_song + blend   (Recommendation Engine)
        -> explainer.explain                (LLM Explanation, with fallback)
        -> logging_utils.log_interaction    (Output + Logging)

The final ranking blends *retrieval relevance* with the original *content
score*, so both "what the query is about" and "how well the numeric features
match" shape the result.
"""

import os
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from src.explainer import explain
from src.logging_utils import log_interaction
from src.profile import derive_profile
from src.recommender import load_songs, score_song
from src.retriever import Retriever
from src.validation import validate_k, validate_query

# How many songs the retriever surfaces as candidates before re-ranking.
RETRIEVE_N = 8
# Blend weight: final = ALPHA * retrieval_relevance + (1 - ALPHA) * content_score.
ALPHA = 0.5

DATA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "songs.csv"
)


@dataclass
class PipelineResult:
    query: str
    retrieval_method: str
    profile: Dict
    notes: Dict
    recommendations: List[Tuple[Dict, float, str]]  # (song, blended_score, reasons)
    explanation: str
    explanation_source: str
    latency_ms: float


def load_catalog(path: str = DATA_PATH) -> List[Dict]:
    """Load the song catalog (path resolved relative to this file)."""
    return load_songs(path)


def run(
    query: str,
    k: int = 5,
    catalog: Optional[List[Dict]] = None,
    retriever: Optional[Retriever] = None,
) -> PipelineResult:
    """
    Run the full pipeline for one query and return a PipelineResult.

    ``catalog`` and ``retriever`` can be injected (tests / reuse) to avoid
    reloading the CSV and refitting TF-IDF on every call.
    """
    start = time.perf_counter()

    # 1. Validation (raises ValidationError on bad input; caller handles it).
    query = validate_query(query)

    if catalog is None:
        catalog = load_catalog()
    if retriever is None:
        retriever = Retriever(catalog)
    k = validate_k(k, len(catalog))

    # 2. Retriever (RAG) -- with its own safe fallback chain inside.
    retrieved, method = retriever.retrieve(query, n=RETRIEVE_N)
    retrieved_songs = [song for song, _ in retrieved]

    # 3. Derive a profile grounded in the retrieved songs.
    profile, notes = derive_profile(query, retrieved_songs, catalog)

    # 4. Recommendation Engine: score each candidate and blend with relevance.
    max_sim = max((sim for _, sim in retrieved), default=0.0)
    ranked: List[Tuple[Dict, float, str]] = []
    for song, sim in retrieved:
        content_score, reasons = score_song(profile, song)
        norm_sim = (sim / max_sim) if max_sim > 0 else 0.0
        blended = ALPHA * norm_sim + (1 - ALPHA) * content_score
        ranked.append((song, blended, "\n  ".join(reasons)))

    # Highest blended score first; break ties by id for determinism.
    ranked.sort(key=lambda item: (-item[1], item[0]["id"]))
    recommendations = ranked[:k]

    # 5. LLM Explanation (never raises; downgrades to offline fallback).
    explanation, source = explain(query, recommendations)

    latency_ms = (time.perf_counter() - start) * 1000.0

    # 6. Output + Logging.
    log_interaction(
        query=query,
        retrieval_method=method,
        retrieved_ids=[s["id"] for s in retrieved_songs],
        recommended_ids=[s["id"] for s, _, _ in recommendations],
        explanation_source=source,
        profile_notes=notes,
        latency_ms=latency_ms,
    )

    return PipelineResult(
        query=query,
        retrieval_method=method,
        profile=profile,
        notes=notes,
        recommendations=recommendations,
        explanation=explanation,
        explanation_source=source,
        latency_ms=latency_ms,
    )
