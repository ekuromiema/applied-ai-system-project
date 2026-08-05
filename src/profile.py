"""
Profile derivation: turn a free-text query + the retrieved songs into the
structured ``user_prefs`` dict that the existing scorer understands.

This is the bridge between the new natural-language input and the original
content-based engine. It is deliberately deterministic (no LLM) so ranking
stays reproducible.

Policy for the two categorical features (genre, mood), per project decision:
  - A genre/mood is ALWAYS supplied -- the user is never allowed to simply
    skip it. If the query names a known one we use it; otherwise we fall back
    to the dominant (most common) genre/mood among the retrieved songs, which
    grounds the preference in the retrieval context.
  - The one exception is an "unknown" value: the query clearly names a genre
    or mood that does not exist in the catalog (e.g. "k-pop"). That value is
    dropped (set to None, so score_song renormalizes around it) AND recorded
    in the returned notes so the pipeline can log it.

Numeric targets (energy, valence, acousticness) are the centroid (mean) of the
retrieved songs' features -- again grounding the preference in what was
retrieved.
"""

import re
from collections import Counter
from typing import Dict, List, Optional, Tuple

# Common genres/moods that are NOT in our catalog. Used only to recognize that
# a user *named* a genre/mood we don't carry, so we can flag it as "unknown"
# rather than silently ignoring it. Catalog values are detected dynamically.
EXTRA_GENRE_WORDS = {
    "kpop", "k-pop", "blues", "techno", "disco", "soul", "gospel", "dubstep",
    "trap", "grunge", "emo", "opera", "bluegrass", "ska", "rap", "afrobeat",
}
EXTRA_MOOD_WORDS = {
    "sad", "angry", "energetic", "calm", "peaceful", "dark", "uplifting",
    "hype", "upbeat", "gloomy", "anxious", "hopeful",
}

NUMERIC_FEATURES = ("energy", "valence", "acousticness")


def _contains_word(text: str, term: str) -> bool:
    """
    True if ``term`` appears in ``text`` as a whole word/phrase.

    Uses word boundaries so "pop" does NOT match inside "kpop", while still
    matching multi-word genres like "indie pop" and punctuated ones like "r&b".
    """
    return re.search(r"\b" + re.escape(term) + r"\b", text) is not None


def _match_categorical(
    query_lower: str,
    catalog_values: List[str],
    extra_words: set,
) -> Tuple[Optional[str], str]:
    """
    Decide the value for one categorical feature from the query.

    Returns (value, source) where source is one of:
      - "query"    : a catalog value was named in the query -> use it
      - "unknown"  : a non-catalog genre/mood was named     -> value is None
      - "retrieved": the query named nothing                -> caller fills in
    Catalog values are matched longest-first so "indie pop" wins over "pop".
    """
    for value in sorted(catalog_values, key=len, reverse=True):
        if _contains_word(query_lower, value):
            return value, "query"

    for word in extra_words:
        if _contains_word(query_lower, word):
            return None, "unknown"

    return None, "retrieved"


def _mode(values: List[str]) -> Optional[str]:
    if not values:
        return None
    return Counter(values).most_common(1)[0][0]


def _centroid(songs: List[Dict], feature: str) -> Optional[float]:
    vals = [s[feature] for s in songs if isinstance(s.get(feature), (int, float))]
    if not vals:
        return None
    return round(sum(vals) / len(vals), 3)


def derive_profile(
    query: str,
    retrieved: List[Dict],
    catalog: List[Dict],
) -> Tuple[Dict, Dict]:
    """
    Build a ``user_prefs`` dict from the query and retrieved songs.

    ``retrieved`` are the song dicts the retriever returned (its grounding
    context); ``catalog`` is the full song list (used to learn which genres and
    moods actually exist).

    Returns (profile, notes). ``notes`` records how each categorical was
    resolved and any unknown values, for logging.
    """
    query_lower = query.lower()
    catalog_genres = sorted({s["genre"] for s in catalog})
    catalog_moods = sorted({s["mood"] for s in catalog})

    genre, genre_source = _match_categorical(
        query_lower, catalog_genres, EXTRA_GENRE_WORDS
    )
    mood, mood_source = _match_categorical(
        query_lower, catalog_moods, EXTRA_MOOD_WORDS
    )

    notes: Dict = {
        "genre_source": genre_source,
        "mood_source": mood_source,
        "unknown_genre": None,
        "unknown_mood": None,
    }

    # "retrieved" means the query named nothing usable -> ground in the
    # dominant value of the retrieved set so the feature is never skipped.
    if genre_source == "retrieved":
        genre = _mode([s["genre"] for s in retrieved])
    elif genre_source == "unknown":
        notes["unknown_genre"] = _first_extra(query_lower, EXTRA_GENRE_WORDS)

    if mood_source == "retrieved":
        mood = _mode([s["mood"] for s in retrieved])
    elif mood_source == "unknown":
        notes["unknown_mood"] = _first_extra(query_lower, EXTRA_MOOD_WORDS)

    profile = {
        "favorite_genre": genre,   # None only when the named value is unknown
        "favorite_mood": mood,     # to the catalog (logged in notes)
        "target_energy": _centroid(retrieved, "energy"),
        "target_valence": _centroid(retrieved, "valence"),
        "target_acousticness": _centroid(retrieved, "acousticness"),
    }
    return profile, notes


def _first_extra(query_lower: str, extra_words: set) -> Optional[str]:
    """Return the first non-catalog genre/mood word found in the query."""
    for word in extra_words:
        if _contains_word(query_lower, word):
            return word
    return None
