"""
Interaction logging (part of the Output + Logging stage).

Appends one JSON object per request to logs/interactions.jsonl so every run is
auditable: what was asked, which songs were retrieved (and by which fallback
path), what was recommended, whether the explanation came from the LLM or the
offline fallback, any unknown genre/mood the user named, and latency.

JSON Lines (one JSON object per line) is used because it is append-only and
trivial to read back later for analysis.
"""

import json
import os
from datetime import datetime, timezone
from typing import Dict, List

# logs/ lives at the project root (one level up from src/).
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
LOG_PATH = os.path.join(LOG_DIR, "interactions.jsonl")


def log_interaction(
    query: str,
    retrieval_method: str,
    retrieved_ids: List[int],
    recommended_ids: List[int],
    explanation_source: str,
    profile_notes: Dict,
    latency_ms: float,
    log_path: str = LOG_PATH,
) -> None:
    """
    Append a single interaction record as one JSON line.

    Logging must never break the app, so any I/O error is swallowed.
    """
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "query": query,
        "retrieval_method": retrieval_method,       # tfidf | keyword | catalog
        "retrieved_ids": retrieved_ids,
        "recommended_ids": recommended_ids,
        "explanation_source": explanation_source,   # llm | fallback
        "unknown_genre": profile_notes.get("unknown_genre"),
        "unknown_mood": profile_notes.get("unknown_mood"),
        "genre_source": profile_notes.get("genre_source"),
        "mood_source": profile_notes.get("mood_source"),
        "latency_ms": round(latency_ms, 1),
    }
    try:
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
    except OSError:
        pass  # never let logging crash the pipeline
