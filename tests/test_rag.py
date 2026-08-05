"""
Tests for the RAG pipeline additions: validation, retriever (incl. fallbacks),
profile derivation, and partial-profile scoring.

The original tests/test_recommender.py targets the stubbed OOP Recommender
class; these cover the new functional RAG modules that main.py actually uses.
"""

import pytest

from src.pipeline import load_catalog, run
from src.profile import derive_profile
from src.recommender import score_song
from src.retriever import Retriever
from src.validation import ValidationError, validate_k, validate_query


@pytest.fixture(scope="module")
def catalog():
    return load_catalog()


@pytest.fixture(scope="module")
def retriever(catalog):
    return Retriever(catalog)


# --- validation ------------------------------------------------------------

def test_validate_query_trims_valid_input():
    assert validate_query("  lofi study  ") == "lofi study"


@pytest.mark.parametrize("bad", [None, "", "   ", "ab"])
def test_validate_query_rejects_bad_input(bad):
    with pytest.raises(ValidationError):
        validate_query(bad)


def test_validate_query_rejects_too_long():
    with pytest.raises(ValidationError):
        validate_query("x" * 301)


def test_validate_k_clamps_to_catalog_size(catalog):
    assert validate_k(1000, len(catalog)) == len(catalog)
    with pytest.raises(ValidationError):
        validate_k(0, len(catalog))


# --- retriever + fallbacks -------------------------------------------------

def test_tfidf_retrieval_finds_relevant_songs(retriever):
    results, method = retriever.retrieve("lofi beats for studying", n=5)
    assert method == "tfidf"
    assert results, "expected at least one hit"
    top_genres = {song["genre"] for song, _ in results[:3]}
    # Study/lofi-flavored genres should dominate the top hits.
    assert top_genres & {"lofi", "ambient", "classical", "jazz"}


def test_gibberish_falls_back_to_full_catalog(retriever, catalog):
    results, method = retriever.retrieve("zzzxqqq wwwvvv", n=5)
    assert method == "catalog"
    assert len(results) == len(catalog)  # nothing dropped -> engine still fed


# --- profile derivation ----------------------------------------------------

def test_profile_uses_genre_named_in_query(catalog):
    lofi = [s for s in catalog if s["genre"] == "lofi"][:2]
    profile, notes = derive_profile("i want some lofi", lofi, catalog)
    assert profile["favorite_genre"] == "lofi"
    assert notes["genre_source"] == "query"


def test_profile_flags_unknown_genre(catalog):
    some = catalog[:3]
    profile, notes = derive_profile("play me some kpop", some, catalog)
    assert profile["favorite_genre"] is None          # skipped, not guessed
    assert notes["unknown_genre"] == "kpop"           # recorded for logging
    assert notes["genre_source"] == "unknown"


def test_profile_falls_back_to_retrieved_mode(catalog):
    retrieved = [
        {"genre": "rock", "mood": "intense", "energy": 0.9, "valence": 0.4, "acousticness": 0.1},
        {"genre": "rock", "mood": "intense", "energy": 0.8, "valence": 0.5, "acousticness": 0.2},
        {"genre": "pop", "mood": "happy", "energy": 0.7, "valence": 0.8, "acousticness": 0.3},
    ]
    profile, notes = derive_profile("something good", retrieved, catalog)
    assert notes["genre_source"] == "retrieved"
    assert profile["favorite_genre"] == "rock"        # mode of retrieved set
    assert profile["target_energy"] == pytest.approx(0.8, abs=0.01)  # centroid


# --- partial-profile scoring -----------------------------------------------

def test_score_song_handles_none_categorical():
    song = {"genre": "lofi", "mood": "chill", "energy": 0.4, "valence": 0.6, "acousticness": 0.8}
    profile = {
        "favorite_genre": None,          # unknown -> skipped + renormalized
        "favorite_mood": "chill",
        "target_energy": 0.4,
        "target_valence": 0.6,
        "target_acousticness": 0.8,
    }
    score, reasons = score_song(profile, song)
    assert 0.0 <= score <= 1.0
    assert all("genre" not in r for r in reasons)     # genre was skipped


def test_empty_profile_scores_zero():
    song = {"genre": "lofi", "mood": "chill", "energy": 0.4, "valence": 0.6, "acousticness": 0.8}
    empty = {k: None for k in (
        "favorite_genre", "favorite_mood", "target_energy",
        "target_valence", "target_acousticness",
    )}
    score, _ = score_song(empty, song)
    assert score == 0.0


# --- end-to-end pipeline (offline; no API key needed) ----------------------

def test_pipeline_runs_end_to_end(catalog, retriever):
    result = run("chill lofi for studying", k=3, catalog=catalog, retriever=retriever)
    assert len(result.recommendations) == 3
    assert result.explanation                          # some text either way
    assert result.explanation_source in {"llm", "fallback"}
    assert result.retrieval_method in {"tfidf", "keyword", "catalog"}
