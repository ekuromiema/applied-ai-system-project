# 🎵 Music Recommender Simulation

## Project Summary

In this project you will build and explain a small music recommender system.

Your goal is to:

- Represent songs and a user "taste profile" as data
- Design a scoring rule that turns that data into recommendations
- Evaluate what your system gets right and wrong
- Reflect on how this mirrors real world AI recommenders

Replace this paragraph with your own summary of what your version does.

---

## How The System Works

This system utilizes content-based filtering, matching song features to a user's taste profile, and separates the functions used to score a song from the function used to rank it against others.

The features used for scoring are a song's genre, mood, energy, valence, and acousticness. The user profile stores the user's preference for each of these features.

Scoring converts each feature into a 0-1 similarity value:

```
Categorical (genre, mood): 1.0 exact match, 0.0 unrelated
Numeric (energy, valence, acousticness): 1 - abs(target - song_value)
```

These similarity values are then combined into a weighted sum, where each weight is based on a feature's importance. The weights sum to 1, which keeps the final score's range [0,1] and allows it to be comparable across songs:

```
score = 0.30·genre_score + 0.20·mood_score + 0.20·energy_score + 0.15·valence_score
      + 0.15·acoustic_score
```

The resulting score for a song shows how closely it matches the user's profile.

Ranking is a separate step that takes the scores across the full list and determines what the user actually sees.



Sample User Profile
```
user_profile = {
    "favorite_genre": "lofi",
    "favorite_mood": "chill",
    "target_energy": 0.40,
    "target_valence": 0.60,
    "target_acousticness": 0.80
}
```

---

## Getting Started

### Setup

1. Create a virtual environment (optional but recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python -m src.main
```

### Running Tests

Run the starter tests with:

```bash
pytest
```

You can add more tests in `tests/test_recommender.py`.

---

## Sample Recommendation Output

Paste a sample of your recommender's output here as a text block so a reader can see what it produces:

```
"High-Energy Pop"
User profile: genre: "pop", mood: "happy", energy: 0.80, valence: 0.82, acousticness: 0.20

Top recommendations:

Sunrise City - Score: 0.97
Because: genre: 'pop' vs 'pop' (match) -> 1.00 x 0.30 = 0.30
  mood: 'happy' vs 'happy' (match) -> 1.00 x 0.20 = 0.20
  energy: 0.82 vs target 0.90 -> 0.92 x 0.20 = 0.18
  valence: 0.84 vs target 0.85 -> 0.99 x 0.15 = 0.15
  acousticness: 0.18 vs target 0.10 -> 0.92 x 0.15 = 0.14

Gym Hero - Score: 0.77
Because: genre: 'pop' vs 'pop' (match) -> 1.00 x 0.30 = 0.30
  mood: 'intense' vs 'happy' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.93 vs target 0.90 -> 0.97 x 0.20 = 0.19
  valence: 0.77 vs target 0.85 -> 0.92 x 0.15 = 0.14
  acousticness: 0.05 vs target 0.10 -> 0.95 x 0.15 = 0.14

Rooftop Lights - Score: 0.63
Because: genre: 'indie pop' vs 'pop' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'happy' vs 'happy' (match) -> 1.00 x 0.20 = 0.20
  energy: 0.76 vs target 0.90 -> 0.86 x 0.20 = 0.17
  valence: 0.81 vs target 0.85 -> 0.96 x 0.15 = 0.14
  acousticness: 0.35 vs target 0.10 -> 0.75 x 0.15 = 0.11

Pulse Factory - Score: 0.48
Because: genre: 'edm' vs 'pop' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'euphoric' vs 'happy' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.95 vs target 0.90 -> 0.95 x 0.20 = 0.19
  valence: 0.88 vs target 0.85 -> 0.97 x 0.15 = 0.15
  acousticness: 0.04 vs target 0.10 -> 0.94 x 0.15 = 0.14

Neon Carnival - Score: 0.47
Because: genre: 'funk' vs 'pop' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'playful' vs 'happy' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.80 vs target 0.90 -> 0.90 x 0.20 = 0.18
  valence: 0.85 vs target 0.85 -> 1.00 x 0.15 = 0.15
  acousticness: 0.20 vs target 0.10 -> 0.90 x 0.15 = 0.14
```

```
"Chill Lofi"
User profile: genre: "lofi", mood: "chill", energy: 0.35, valence: 0.60, acousticness: 0.85

Top recommendations:

Library Rain - Score: 1.00
Because: genre: 'lofi' vs 'lofi' (match) -> 1.00 x 0.30 = 0.30
  mood: 'chill' vs 'chill' (match) -> 1.00 x 0.20 = 0.20
  energy: 0.35 vs target 0.35 -> 1.00 x 0.20 = 0.20
  valence: 0.60 vs target 0.60 -> 1.00 x 0.15 = 0.15
  acousticness: 0.86 vs target 0.85 -> 0.99 x 0.15 = 0.15

Midnight Coding - Score: 0.96
Because: genre: 'lofi' vs 'lofi' (match) -> 1.00 x 0.30 = 0.30
  mood: 'chill' vs 'chill' (match) -> 1.00 x 0.20 = 0.20
  energy: 0.42 vs target 0.35 -> 0.93 x 0.20 = 0.19
  valence: 0.56 vs target 0.60 -> 0.96 x 0.15 = 0.14
  acousticness: 0.71 vs target 0.85 -> 0.86 x 0.15 = 0.13

Focus Flow - Score: 0.78
Because: genre: 'lofi' vs 'lofi' (match) -> 1.00 x 0.30 = 0.30
  mood: 'focused' vs 'chill' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.40 vs target 0.35 -> 0.95 x 0.20 = 0.19
  valence: 0.59 vs target 0.60 -> 0.99 x 0.15 = 0.15
  acousticness: 0.78 vs target 0.85 -> 0.93 x 0.15 = 0.14

Spacewalk Thoughts - Score: 0.67
Because: genre: 'ambient' vs 'lofi' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'chill' vs 'chill' (match) -> 1.00 x 0.20 = 0.20
  energy: 0.28 vs target 0.35 -> 0.93 x 0.20 = 0.19
  valence: 0.65 vs target 0.60 -> 0.95 x 0.15 = 0.14
  acousticness: 0.92 vs target 0.85 -> 0.93 x 0.15 = 0.14

Paper Boats - Score: 0.48
Because: genre: 'folk' vs 'lofi' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'wistful' vs 'chill' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.33 vs target 0.35 -> 0.98 x 0.20 = 0.20
  valence: 0.52 vs target 0.60 -> 0.92 x 0.15 = 0.14
  acousticness: 0.90 vs target 0.85 -> 0.95 x 0.15 = 0.14

```

```
"Deep Intense Rock"
User profile: genre: "rock", mood: "intense", energy: 0.90, valence: 0.40, acousticness: 0.10

Top recommendations:

Storm Runner - Score: 0.99
Because: genre: 'rock' vs 'rock' (match) -> 1.00 x 0.30 = 0.30
  mood: 'intense' vs 'intense' (match) -> 1.00 x 0.20 = 0.20
  energy: 0.91 vs target 0.90 -> 0.99 x 0.20 = 0.20
  valence: 0.48 vs target 0.40 -> 0.92 x 0.15 = 0.14
  acousticness: 0.10 vs target 0.10 -> 1.00 x 0.15 = 0.15

Gym Hero - Score: 0.63
Because: genre: 'pop' vs 'rock' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'intense' vs 'intense' (match) -> 1.00 x 0.20 = 0.20
  energy: 0.93 vs target 0.90 -> 0.97 x 0.20 = 0.19
  valence: 0.77 vs target 0.40 -> 0.63 x 0.15 = 0.09
  acousticness: 0.05 vs target 0.10 -> 0.95 x 0.15 = 0.14

Iron Verdict - Score: 0.47
Because: genre: 'metal' vs 'rock' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'aggressive' vs 'intense' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.98 vs target 0.90 -> 0.92 x 0.20 = 0.18
  valence: 0.35 vs target 0.40 -> 0.95 x 0.15 = 0.14
  acousticness: 0.03 vs target 0.10 -> 0.93 x 0.15 = 0.14

Night Drive Loop - Score: 0.44
Because: genre: 'synthwave' vs 'rock' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'moody' vs 'intense' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.75 vs target 0.90 -> 0.85 x 0.20 = 0.17
  valence: 0.49 vs target 0.40 -> 0.91 x 0.15 = 0.14
  acousticness: 0.22 vs target 0.10 -> 0.88 x 0.15 = 0.13

Concrete Rhythm - Score: 0.42
Because: genre: 'hip hop' vs 'rock' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'confident' vs 'intense' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.68 vs target 0.90 -> 0.78 x 0.20 = 0.16
  valence: 0.62 vs target 0.40 -> 0.78 x 0.15 = 0.12
  acousticness: 0.12 vs target 0.10 -> 0.98 x 0.15 = 0.15

```

---

## Experiments You Tried

I ran an experiement on how the system would respond to edge case profiles such as conflicting features, genre/mood that doesn't exist in the data set, and out of range/missing values.

A few takeaways from these experiements I found were 
1. Contradictions aren't detected. The way the score is calculated can't detect that `mood: chill` doesn't align with `energy: 0.95`. So a users preference gets overruled by heavier features.
2. Unknown categoical features means half the score is wasted and the user is never informed
3. No input validation on numeric ranges or required keys so the system crashes

---

## Limitations and Risks

1. Genre only looks for exact matches so similar genres (eg. pop and indie pop, lofi and ambient) would show up lower on the recommendation list even if other features are similar.
2. Calalog is small and limited in the diversity which prevents users with more specific profiles from recieving good recommendations
3. Tie breaking songs with same scores is based on the lower song id so the song that is earlier in the catalog will always win the tie. No variation.

---

## Reflection

[**Model Card**](model_card.md)

I got a deeper insight on how real life algorithms are used to create recommendations. Obviously they are a lot more complex than what I did today, but implementing my own mini recommender made me appreciate them more. Building the scoring function made me to think about taste as something that could actually be broken down into measurable features. 

The other thing that stood out was the difference between scoring and ranking. At first it seemed unnecessary, I thought I could just implement both in the same function, but once I thought about diversity and tie-breaking, I understood why a actual system couldn't just sort by just the score. A list of the five most "correct" matches isn't necessarily the best list to actually show someone. It also helped me understand why my simple content-based approach has real limitations compared to what Spotify does.



