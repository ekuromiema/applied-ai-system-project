import csv
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

@dataclass
class Song:
    """
    Represents a song and its attributes.
    Required by tests/test_recommender.py
    """
    id: int
    title: str
    artist: str
    genre: str
    mood: str
    energy: float
    tempo_bpm: float
    valence: float
    danceability: float
    acousticness: float

@dataclass
class UserProfile:
    """
    Represents a user's taste preferences.
    Required by tests/test_recommender.py
    """
    favorite_genre: str
    favorite_mood: str
    target_energy: float
    target_valence: float
    target_acousticness: float

class Recommender:
    """
    OOP implementation of the recommendation logic.
    Required by tests/test_recommender.py
    """
    def __init__(self, songs: List[Song]):
        self.songs = songs

    def recommend(self, user: UserProfile, k: int = 5) -> List[Song]:
        # TODO: Implement recommendation logic
        return self.songs[:k]

    def explain_recommendation(self, user: UserProfile, song: Song) -> str:
        # TODO: Implement explanation logic
        return "Explanation placeholder"

def load_songs(csv_path: str) -> List[Dict]:
    """
    Loads songs from a CSV file into a list of dictionaries.

    Numeric columns are converted to floats (and id to int) so the
    scoring functions can do math on them later. Text columns
    (title, artist, genre, mood) are left as strings.

    Required by src/main.py
    """
    numeric_fields = {
        "energy",
        "tempo_bpm",
        "valence",
        "danceability",
        "acousticness",
    }

    songs: List[Dict] = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            song: Dict = {}
            for key, value in row.items():
                if key == "id":
                    song[key] = int(value)
                elif key in numeric_fields:
                    song[key] = float(value)
                else:
                    song[key] = value
            songs.append(song)

    return songs

# Feature weights (must sum to 1.0 so the final score stays in [0, 1]).
WEIGHTS = {
    "genre": 0.30,
    "mood": 0.20,
    "energy": 0.20,
    "valence": 0.15,
    "acousticness": 0.15,
}


def score_song(user_prefs: Dict, song: Dict) -> Tuple[float, List[str]]:
    """
    Scores a single song against user preferences.

    Returns (score, reasons):
      - score:   weighted sum in [0, 1] of per-feature similarity
      - reasons: one human-readable line per feature showing how much
                 it contributed (similarity x weight), so the user can
                 see why the song scored the way it did.

    Categorical features (genre, mood) use exact match only for now:
    1.0 if identical, 0.0 otherwise.
    Numeric features (energy, valence, acousticness) use
    similarity = 1 - abs(target - song_value).

    The user_prefs dict keys mirror the UserProfile dataclass fields:
    favorite_genre, favorite_mood, target_energy, target_valence,
    target_acousticness.

    A categorical preference may be None when the user named a genre or mood
    that does not exist in the catalog (an "unknown" value). Such a feature is
    dropped from the score and the weights of the remaining features are
    renormalized, so the final score still lands in [0, 1] and stays
    comparable across songs. This also fixes the original all-or-nothing
    behavior where an unknown genre silently wasted 30% of every score.
    Note: profile derivation always supplies a genre and a mood -- None here
    only ever means "not in the catalog", never "the user skipped it", and the
    pipeline logs those unknown values separately.

    Required by recommend_songs() and src/main.py
    """
    categorical = [
        ("genre", "favorite_genre"),
        ("mood", "favorite_mood"),
    ]
    numeric = [
        ("energy", "target_energy"),
        ("valence", "target_valence"),
        ("acousticness", "target_acousticness"),
    ]

    # Only score features whose preference is known (unknown categoricals
    # arrive as None from profile derivation and are skipped here).
    active = [
        (feature, pref_key, kind)
        for kind, pairs in (("cat", categorical), ("num", numeric))
        for feature, pref_key in pairs
        if user_prefs.get(pref_key) is not None
    ]

    if not active:
        return 0.0, ["no usable preferences in profile"]

    # Renormalize weights over the active features so the score stays in [0, 1].
    total_weight = sum(WEIGHTS[feature] for feature, _, _ in active)

    reasons: List[str] = []
    score = 0.0
    for feature, pref_key, kind in active:
        weight = WEIGHTS[feature] / total_weight
        preferred = user_prefs[pref_key]
        song_value = song[feature]

        if kind == "cat":
            similarity = 1.0 if song_value == preferred else 0.0
            verdict = "match" if similarity == 1.0 else "no match"
            detail = f"'{song_value}' vs '{preferred}' ({verdict})"
        else:
            similarity = max(0.0, 1.0 - abs(preferred - song_value))
            detail = f"{song_value:.2f} vs target {preferred:.2f}"

        contribution = similarity * weight
        score += contribution
        reasons.append(
            f"{feature}: {detail} "
            f"-> {similarity:.2f} x {weight:.2f} = {contribution:.2f}"
        )

    return score, reasons

def recommend_songs(user_prefs: Dict, songs: List[Dict], k: int = 5) -> List[Tuple[Dict, float, str]]:
    """
    Scores every song against the user's preferences and returns the
    top k as (song, score, explanation) tuples, sorted from highest to
    lowest score.

    Ties are broken by song id so the output is deterministic.

    Required by src/main.py
    """
    # Score each song once. score_song returns (score, reasons).
    scored = [(song, *score_song(user_prefs, song)) for song in songs]

    # Highest score first; break ties by id for stable ordering.
    scored.sort(key=lambda item: (-item[1], item[0]["id"]))

    # Keep the top k and turn the reasons list into a readable string.
    return [
        (song, score, "\n  ".join(reasons))
        for song, score, reasons in scored[:k]
    ]
