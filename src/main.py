"""
Command line runner for the Music Recommender Simulation.

This file helps you quickly run and test your recommender.

You will implement the functions in recommender.py:
- load_songs
- score_song
- recommend_songs
"""

from recommender import load_songs, recommend_songs


def main() -> None:
    songs = load_songs("data/songs.csv") 

    # Starter example profile (keys match the UserProfile dataclass fields)
    user_prefs = {
        "favorite_genre": "lofi", "favorite_mood": "chill",
        "target_energy": 0.35, "target_valence": 0.60, "target_acousticness": 0.85,
    }

# NORMAL = {
#     "High-Energy Pop": {
        
#     },
#     "Chill Lofi": {
#         "favorite_genre": "lofi", "favorite_mood": "chill",
#         "target_energy": 0.35, "target_valence": 0.60, "target_acousticness": 0.85,
#     },
#     "Deep Intense Rock": {
#         "favorite_genre": "rock", "favorite_mood": "intense",
#         "target_energy": 0.90, "target_valence": 0.40, "target_acousticness": 0.10,
#     },
# }

    recommendations = recommend_songs(user_prefs, songs, k=5)

    print("\nTop recommendations:\n")
    for rec in recommendations:
        # You decide the structure of each returned item.
        # A common pattern is: (song, score, explanation)
        song, score, explanation = rec
        print(f"{song['title']} - Score: {score:.2f}")
        print(f"Because: {explanation}")
        print()


if __name__ == "__main__":
    main()
