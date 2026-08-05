"""
LLM explanation (the generation stage).

Stage 4 of the pipeline (Recommendation Engine -> *LLM Explanation* -> Output).
Given the user's query and the top-k recommended songs, ask Gemini to write a
short, friendly explanation of why these fit the request -- grounded strictly
in the song facts we pass in (RAG: generate using the retrieved information).

Safety net: if there is no API key, or the API call fails for any reason, we
fall back to a deterministic explanation built from the scorer's own
per-feature ``reasons``. The app therefore runs fully offline and never
crashes because of the LLM.

A recommendation is the (song, score, reasons_text) tuple produced by
recommender.recommend_songs().
"""

import os
from typing import Dict, List, Tuple

# Uses Google's Gemini API via the `google-genai` SDK. `gemini-flash-latest` is
# a fast, low-cost alias that always resolves to a current Flash model --
# change this one constant to use a different/newer Gemini model.
DEFAULT_MODEL = "gemini-flash-latest"
MAX_TOKENS = 2048

Recommendation = Tuple[Dict, float, str]

SYSTEM_PROMPT = (
    "You are a music recommendation assistant. You are given a user's request "
    "and a short list of candidate songs, each with its genre, mood, and a "
    "description. Write a warm, concise explanation (3-5 sentences) of why "
    "these songs suit the request. Ground every claim ONLY in the song facts "
    "provided -- never invent songs, artists, or attributes that are not "
    "listed. Refer to songs by title. Do not use markdown headers."
)


def _api_key() -> str:
    """The Gemini key, from either standard env var (empty string if unset)."""
    return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""


def _format_context(recommendations: List[Recommendation]) -> str:
    """Render the retrieved/recommended songs as plain-text context."""
    lines = []
    for song, score, _reasons in recommendations:
        lines.append(
            f"- {song['title']} by {song['artist']} "
            f"(genre: {song['genre']}, mood: {song['mood']}, "
            f"match score: {score:.2f}) -- {song.get('description', '')}"
        )
    return "\n".join(lines)


def _fallback_text(query: str, recommendations: List[Recommendation]) -> str:
    """Deterministic explanation from the scorer's own reasons (no LLM)."""
    lines = [f"Recommendations for: \"{query}\" (offline explanation)\n"]
    for song, score, reasons in recommendations:
        lines.append(f"{song['title']} - score {score:.2f}")
        lines.append(f"  because: {reasons}")
    return "\n".join(lines)


def _hit_token_limit(response) -> bool:
    """
    True if the model stopped because it ran out of output tokens.

    A MAX_TOKENS finish means the text ends mid-sentence. Written defensively:
    the shape of `candidates` varies, and a missing field must never crash the
    explanation step.
    """
    try:
        for candidate in response.candidates or []:
            reason = getattr(candidate, "finish_reason", None)
            if reason is not None and "MAX_TOKENS" in str(reason):
                return True
    except (AttributeError, TypeError):
        pass
    return False


def explain(
    query: str,
    recommendations: List[Recommendation],
    model: str = DEFAULT_MODEL,
) -> Tuple[str, str]:
    """
    Return (explanation_text, source) where source is "llm" or "fallback".

    Never raises: any failure downgrades to the deterministic fallback.
    """
    if not recommendations:
        return "No songs matched your request.", "fallback"

    # No key -> straight to fallback, no network attempt.
    if not _api_key():
        return _fallback_text(query, recommendations), "fallback"

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=_api_key())
        user_message = (
            f"User request: {query}\n\n"
            f"Candidate songs:\n{_format_context(recommendations)}\n\n"
            "Explain why these fit the request."
        )
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            max_output_tokens=MAX_TOKENS,
        )
        response = client.models.generate_content(
            model=model,
            contents=user_message,
            config=config,
        )
        text = (response.text or "").strip()

        if not text:
            return _fallback_text(query, recommendations), "fallback"

        # If the model ran out of budget the text ends mid-sentence, which looks
        # broken. Prefer the complete offline explanation over a truncated one.
        if _hit_token_limit(response):
            print(
                "Gemini warning: response hit the token limit and was truncated; "
                "using the offline explanation instead."
            )
            return _fallback_text(query, recommendations), "fallback"

        return text, "llm"

    except Exception as e:
        # Missing SDK, auth error, rate limit, network failure -- all downgrade
        # to the offline explanation rather than crashing the app.
        print("Gemini error:", e)
        return _fallback_text(query, recommendations), "fallback"
