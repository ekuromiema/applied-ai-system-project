"""
Command-line runner for the RAG music recommender.

Usage (from the project root):

    python -m src.main "chill lofi beats for late-night studying"
    python -m src.main "chill lofi beats for late-night studying" --k 3

If no query is given on the command line, you'll be prompted for one.

Pipeline: User Input -> Validation -> Retriever (RAG) -> Recommendation Engine
-> LLM Explanation -> Output + Logging. See src/pipeline.py for the wiring.
"""

import argparse
import sys

from src.pipeline import PipelineResult, run
from src.validation import ValidationError


def _describe_source(source: str) -> str:
    """Plain-English label for where a categorical preference came from."""
    return {
        "query": "from your request",
        "retrieved": "inferred from retrieved songs",
        "unknown": "not in catalog, skipped",
    }.get(source, source)


def _print_profile(result: PipelineResult) -> None:
    """
    Show the taste profile the system derived from the query.

    The profile is no longer typed in by hand -- it is inferred from the request
    (genre/mood) and from the retrieved songs (numeric targets). Printing it
    makes the scoring below transparent instead of appearing out of nowhere.
    """
    profile, notes = result.profile, result.notes

    genre = profile.get("favorite_genre") or "-"
    mood = profile.get("favorite_mood") or "-"

    print("\nDerived taste profile:")
    print(f"  genre:        {genre} ({_describe_source(notes.get('genre_source'))})")
    print(f"  mood:         {mood} ({_describe_source(notes.get('mood_source'))})")

    for label, key in (
        ("energy", "target_energy"),
        ("valence", "target_valence"),
        ("acousticness", "target_acousticness"),
    ):
        value = profile.get(key)
        shown = f"{value:.2f}" if isinstance(value, (int, float)) else "-"
        print(f"  {label + ':':<13} {shown} (mean of retrieved songs)")


def _print_result(result: PipelineResult) -> None:
    print(f"\nQuery: {result.query}")
    print(
        f"(retrieval: {result.retrieval_method} | "
        f"explanation: {result.explanation_source} | "
        f"{result.latency_ms:.0f} ms)"
    )
    if result.notes.get("unknown_genre"):
        print(f"note: '{result.notes['unknown_genre']}' isn't a genre in the catalog.")
    if result.notes.get("unknown_mood"):
        print(f"note: '{result.notes['unknown_mood']}' isn't a mood in the catalog.")

    _print_profile(result)

    print("\nTop recommendations:\n")
    for song, score, reasons in result.recommendations:
        print(f"{song['title']} by {song['artist']} - Score: {score:.2f}")
        print(f"  because: {reasons}")
        print()

    print("\nWhy these fit your request:")
    print(result.explanation)
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="RAG music recommender")
    parser.add_argument("query", nargs="*", help="natural-language request")
    parser.add_argument("--k", type=int, default=5, help="number of songs (default 5)")
    args = parser.parse_args()

    query = " ".join(args.query).strip()
    if not query:
        query = input("What do you want to hear? ").strip()

    try:
        result = run(query, k=args.k)
    except ValidationError as exc:
        print(f"Invalid request: {exc}")
        sys.exit(1)

    _print_result(result)


if __name__ == "__main__":
    main()
