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
# e.g.:
# User profile: genre: "pop", mood: "happy", energy: 0.80, valence: 0.82, acousticness: 0.20

Top recommendations:

Sunrise City - Score: 0.99
Because: genre: 'pop' vs 'pop' (match) -> 1.00 x 0.30 = 0.30
  mood: 'happy' vs 'happy' (match) -> 1.00 x 0.20 = 0.20
  energy: 0.82 vs target 0.80 -> 0.98 x 0.20 = 0.20
  valence: 0.84 vs target 0.82 -> 0.98 x 0.15 = 0.15
  acousticness: 0.18 vs target 0.20 -> 0.98 x 0.15 = 0.15

Gym Hero - Score: 0.74
Because: genre: 'pop' vs 'pop' (match) -> 1.00 x 0.30 = 0.30
  mood: 'intense' vs 'happy' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.93 vs target 0.80 -> 0.87 x 0.20 = 0.17
  valence: 0.77 vs target 0.82 -> 0.95 x 0.15 = 0.14
  acousticness: 0.05 vs target 0.20 -> 0.85 x 0.15 = 0.13

Rooftop Lights - Score: 0.67
Because: genre: 'indie pop' vs 'pop' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'happy' vs 'happy' (match) -> 1.00 x 0.20 = 0.20
  energy: 0.76 vs target 0.80 -> 0.96 x 0.20 = 0.19
  valence: 0.81 vs target 0.82 -> 0.99 x 0.15 = 0.15
  acousticness: 0.35 vs target 0.20 -> 0.85 x 0.15 = 0.13

Neon Carnival - Score: 0.50
Because: genre: 'funk' vs 'pop' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'playful' vs 'happy' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.80 vs target 0.80 -> 1.00 x 0.20 = 0.20
  valence: 0.85 vs target 0.82 -> 0.97 x 0.15 = 0.15
  acousticness: 0.20 vs target 0.20 -> 1.00 x 0.15 = 0.15

Night Drive Loop - Score: 0.44
Because: genre: 'synthwave' vs 'pop' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'moody' vs 'happy' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.75 vs target 0.80 -> 0.95 x 0.20 = 0.19
  valence: 0.49 vs target 0.82 -> 0.67 x 0.15 = 0.10
  acousticness: 0.22 vs target 0.20 -> 0.98 x 0.15 = 0.15
```

**Screenshot or video** *(optional)*: <!-- Insert a screenshot or demo video link here -->

---

## Experiments You Tried

Use this section to document the experiments you ran. For example:

- What happened when you changed the weight on genre from 2.0 to 0.5
- What happened when you added tempo or valence to the score
- How did your system behave for different types of users

---

## Limitations and Risks

Summarize some limitations of your recommender.

Examples:

- It only works on a tiny catalog
- It does not understand lyrics or language
- It might over favor one genre or mood

You will go deeper on this in your model card.

---

## Reflection

Read and complete `model_card.md`:

[**Model Card**](model_card.md)

Write 1 to 2 paragraphs here about what you learned:

- about how recommenders turn data into predictions
- about where bias or unfairness could show up in systems like this



