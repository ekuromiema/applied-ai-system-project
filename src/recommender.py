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

    Required by recommend_songs() and src/main.py
    """
    reasons: List[str] = []
    score = 0.0

    # Categorical features: exact match -> 1.0, otherwise 0.0.
    categorical = [
        ("genre", "favorite_genre"),
        ("mood", "favorite_mood"),
    ]
    for feature, pref_key in categorical:
        preferred = user_prefs[pref_key]
        song_value = song[feature]
        similarity = 1.0 if song_value == preferred else 0.0
        weight = WEIGHTS[feature]
        contribution = similarity * weight
        score += contribution
        verdict = "match" if similarity == 1.0 else "no match"
        reasons.append(
            f"{feature}: '{song_value}' vs '{preferred}' ({verdict}) "
            f"-> {similarity:.2f} x {weight:.2f} = {contribution:.2f}"
        )

    # Numeric features: similarity = 1 - |target - value|, floored at 0.
    numeric = [
        ("energy", "target_energy"),
        ("valence", "target_valence"),
        ("acousticness", "target_acousticness"),
    ]
    for feature, pref_key in numeric:
        target = user_prefs[pref_key]
        song_value = song[feature]
        similarity = max(0.0, 1.0 - abs(target - song_value))
        weight = WEIGHTS[feature]
        contribution = similarity * weight
        score += contribution
        reasons.append(
            f"{feature}: {song_value:.2f} vs target {target:.2f} "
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
