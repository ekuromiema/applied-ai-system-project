"""
Input validation for the RAG recommender pipeline.

Stage 1 of the pipeline (User Input -> *Validation* -> Retriever -> ...).
The original app did no validation at all and would crash on bad input
(README "Experiments": "No input validation ... so the system crashes").
This module turns bad input into a clear, catchable error instead.
"""

from typing import Optional


class ValidationError(ValueError):
    """Raised when a user query or parameter fails validation."""


# A free-text request has to be long enough to retrieve on but not so long
# that it is almost certainly junk / a pasted document.
MIN_QUERY_LEN = 3
MAX_QUERY_LEN = 300


def validate_query(text: Optional[str]) -> str:
    """
    Validate and normalize a natural-language query.

    Returns the trimmed query on success. Raises ValidationError with a
    human-readable message on failure so main.py can print it cleanly
    instead of surfacing a traceback.
    """
    if text is None:
        raise ValidationError("No query provided. Describe what you want to hear.")

    if not isinstance(text, str):
        raise ValidationError("Query must be text.")

    cleaned = text.strip()

    if not cleaned:
        raise ValidationError("Query is empty. Describe what you want to hear.")

    if len(cleaned) < MIN_QUERY_LEN:
        raise ValidationError(
            f"Query is too short (min {MIN_QUERY_LEN} characters). "
            "Try something like 'chill lofi for studying'."
        )

    if len(cleaned) > MAX_QUERY_LEN:
        raise ValidationError(
            f"Query is too long (max {MAX_QUERY_LEN} characters)."
        )

    return cleaned


def validate_k(k: int, catalog_size: int) -> int:
    """
    Validate the number of recommendations requested.

    Clamps to [1, catalog_size] rather than erroring, since an out-of-range
    k is a reasonable thing to gently correct.
    """
    if not isinstance(k, int):
        raise ValidationError("k must be an integer.")
    if k < 1:
        raise ValidationError("k must be at least 1.")
    return min(k, catalog_size)
