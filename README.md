# 🎵 TuneRECS — A RAG-Powered Music Recommender

## The Original Project (Modules 1–3)

This project extends **Music Recommender Simulation (TuneRECS)**, a content-based
recommender I built in Module 4 from CodePath AI110. 

The original goal was to represent songs and a user "taste profile" as data, then design a scoring rule that turned that data into a ranked list of recommendations. It could score any song against a hand-typed profile (a favorite genre, a favorite mood, and target energy/valence/acousticness values), combine those five per-feature similarities into one weighted score, and rank the catalog — showing an arithmetic breakdown of *why* each song scored the way it did. It had no natural-language understanding, no retrieval, no LLM, and no inputnmvalidation: the profile had to be typed as a Python dictionary, and bad input crashed the program.

---

## Summary

**TuneRECS** now takes a request in plain English, *"chill lofi beats for late-night studying"*, **retrieves** the songs in its catalog that are actually relevant to that request, uses those retrieved songs as **context** to build a taste profile and rank recommendations, and then has an **LLM generate a natural-language explanation grounded in the retrieved songs**. Every stage degrades safely: if retrieval finds nothing, or the LLM is unavailable, the system still returns useful recommendations instead of crashing.

**Why it matters:** the original version could only answer a question the user had already translated into numbers, which is not how anyone actually asks for music. The interesting problem in a real recommender is bridging *how people describe what they want* and *what the system can compute over*. Retrieval-Augmented Generation (RAG) is that bridge here: retrieval turns loose language into a concrete set of candidate songs, and those candidates ground both the math and the explanation — so the LLM describes real songs from the catalog rather than inventing plausible-sounding ones.

---

## Architecture Overview

```
   User Input  (natural-language query, e.g. "chill lofi for studying")
       │
       ▼
   Validation          src/validation.py
       │               reject empty / too-short / too-long input
       ▼
   Retriever (RAG)     src/retriever.py
       │               TF-IDF over each song's searchable text
       │               fallback chain: tfidf → keyword → full catalog
       ▼
   Profile Derivation  src/profile.py
       │               genre/mood from the query; numeric targets from
       │               the mean ("centroid") of the retrieved songs
       ▼
   Recommendation      src/recommender.py
   Engine              weighted per-feature score, blended 50/50 with
       │               retrieval relevance, then ranked → top-k
       ▼
   LLM Explanation     src/explainer.py
       │               Gemini, grounded ONLY in the retrieved songs
       │               fallback: deterministic score breakdown
       ▼
   Output + Logging    src/main.py + src/logging_utils.py
                       console output + one JSON line per request
```

`src/pipeline.py` is the orchestrator that runs these stages in order and returns a
single `PipelineResult`. This is what makes the RAG feature *part of the application logic*. There is no code path to a recommendation that skips retrieval.

### How each stage works

**Retriever (the RAG step).** Each song gets a `search_text` built from its title, artist, genre, mood, and a new hand-written `description` field (e.g. *"late-night study beats, rainy, mellow, headphones, focus, calm coding session"*). A TF-IDF vectorizer is fitted over those documents once; a query is vectorized the same way and scored by cosine similarity. The top 8 songs become the candidate pool. Because the `description` text names *situations* ("gym", "studying", "date night"), the retriever
matches how people actually phrase requests, not just genre labels.

**Profile derivation.** The retrieved songs are the grounding context. Genre and mood come from the query when it names one that exists in the catalog; otherwise they are inferred from the most common genre/mood among the retrieved songs. The three numeric targets are the *mean* of the retrieved songs' features. So the profile the scorer sees is derived from evidence, not guessed from nothing.

**Recommendation engine.** The original weighted scoring rule is unchanged:

```
score = 0.30·genre + 0.20·mood + 0.20·energy + 0.15·valence + 0.15·acousticness
```

Categorical features (genre, mood) score 1.0 on an exact match and 0.0 otherwise; numeric features score `1 - abs(target - song_value)`. The final ranking blends this content score with retrieval relevance:

```
final = 0.5 · retrieval_relevance + 0.5 · content_score
```

so both "is this what the user was asking about" and "do the numbers line up" matter. Ties break by song id, keeping output deterministic. 

**Fallbacks.** Retrieval falls back TF-IDF → keyword overlap → the entire catalog, so the engine is *always* handed candidates. The LLM stage falls back to the deterministic score breakdown if there's no API key, if the API errors, or if the response gets truncated. The system runs completely offline with no key set.

---

## Setup Instructions

**1. Create and activate a virtual environment** (recommended):

```bash
python -m venv .venv
source .venv/bin/activate      # Mac or Linux
.venv\Scripts\activate         # Windows
```

**2. Install dependencies:**

```bash
pip install -r requirements.txt
```

**3. Set your Gemini API key.** The LLM explanation uses Google's Gemini API.

```powershell
$env:GEMINI_API_KEY="your_key_here"     # Windows PowerShell (this session)
setx GEMINI_API_KEY "your_key_here"     # Windows (permanent; reopen terminal)
```
```bash
export GEMINI_API_KEY="your_key_here"   # Mac or Linux
```

> This step is **optional**. Without a key the program still runs end to end and
> prints the deterministic score-breakdown explanation instead — that is the LLM
> fallback path working as designed.

**4. Run the app** from the project root:

```bash
python -m src.main "chill lofi beats for late-night studying"
```

| Command | What it does |
|---|---|
| `python -m src.main "sad piano music"` | Recommend for a natural-language request |
| `python -m src.main` | Prompt interactively for a request |
| `python -m src.main "upbeat funk" --k 3` | Return 3 recommendations instead of 5 |
| `pytest` | Run the test suite (17 tests) |

Interaction logs are appended to `logs/interactions.jsonl`.

---

## Sample Interactions

### Example 1 - A clear request (TF-IDF retrieval, genre and mood taken from the query)

**Input:** `python -m src.main "chill lofi beats for late-night studying" --k 3`

```
Query: chill lofi beats for late-night studying
(retrieval: tfidf | explanation: llm | 7748 ms)

Derived taste profile:
  genre:        lofi (from your request)
  mood:         chill (from your request)
  energy:       0.50 (mean of retrieved songs)
  valence:      0.63 (mean of retrieved songs)
  acousticness: 0.58 (mean of retrieved songs)

Top recommendations:

Midnight Coding by LoRoom - Score: 0.98
  because: genre: 'lofi' vs 'lofi' (match) -> 1.00 x 0.30 = 0.30
  mood: 'chill' vs 'chill' (match) -> 1.00 x 0.20 = 0.20
  energy: 0.42 vs target 0.50 -> 0.92 x 0.20 = 0.18
  valence: 0.56 vs target 0.63 -> 0.93 x 0.15 = 0.14
  acousticness: 0.71 vs target 0.58 -> 0.87 x 0.15 = 0.13

Library Rain by Paper Lanterns - Score: 0.64
  because: genre: 'lofi' vs 'lofi' (match) -> 1.00 x 0.30 = 0.30
  mood: 'chill' vs 'chill' (match) -> 1.00 x 0.20 = 0.20
  energy: 0.35 vs target 0.50 -> 0.85 x 0.20 = 0.17
  valence: 0.60 vs target 0.63 -> 0.97 x 0.15 = 0.15
  acousticness: 0.86 vs target 0.58 -> 0.72 x 0.15 = 0.11

Focus Flow by LoRoom - Score: 0.59
  because: genre: 'lofi' vs 'lofi' (match) -> 1.00 x 0.30 = 0.30
  mood: 'focused' vs 'chill' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.40 vs target 0.50 -> 0.90 x 0.20 = 0.18
  valence: 0.59 vs target 0.63 -> 0.96 x 0.15 = 0.14
  acousticness: 0.78 vs target 0.58 -> 0.80 x 0.15 = 0.12


Why these fit your request:
"Midnight Coding" by LoRoom is ideal for late-night studying, featuring chill lofi beats, a rainy atmosphere, and mellow vibes tailored for a calm focus session. "Library Rain" by Paper Lanterns adds to the relaxing mood with a quiet study playlist feel, combining soft rain, gentle piano, and vinyl warmth. Additionally, "Focus Flow" by LoRoom delivers a steady mellow groove designed for concentration and deep focus during your work session. Together, these lofi tracks provide the perfect mellow backdrop to keep you relaxed and focused through the night.
```

Note the profile: the words *"lofi"* and *"chill"* were recognized from the query, while
the numeric targets were computed from the retrieved songs.

### Example 2 - A request with no genre words at all (profile inferred from retrieval)

**Input:** `python -m src.main "high energy music to get hyped at the gym" --k 3`

```
Query: high energy music to get hyped at the gym
(retrieval: tfidf | explanation: llm | 7435 ms)

Derived taste profile:
  genre:        pop (inferred from retrieved songs)
  mood:         intense (inferred from retrieved songs)
  energy:       0.88 (mean of retrieved songs)
  valence:      0.71 (mean of retrieved songs)
  acousticness: 0.16 (mean of retrieved songs)

Top recommendations:

Gym Hero by Max Pulse - Score: 0.98
  because: genre: 'pop' vs 'pop' (match) -> 1.00 x 0.30 = 0.30
  mood: 'intense' vs 'intense' (match) -> 1.00 x 0.20 = 0.20
  energy: 0.93 vs target 0.88 -> 0.95 x 0.20 = 0.19
  valence: 0.77 vs target 0.71 -> 0.94 x 0.15 = 0.14
  acousticness: 0.05 vs target 0.16 -> 0.89 x 0.15 = 0.13

Basement Tapes by Static Youth - Score: 0.31
  because: genre: 'punk' vs 'pop' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'rebellious' vs 'intense' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.94 vs target 0.88 -> 0.94 x 0.20 = 0.19
  valence: 0.55 vs target 0.71 -> 0.84 x 0.15 = 0.13
  acousticness: 0.08 vs target 0.16 -> 0.92 x 0.15 = 0.14

Rooftop Lights by Indigo Parade - Score: 0.30
  because: genre: 'indie pop' vs 'pop' (no match) -> 0.00 x 0.30 = 0.00
  mood: 'happy' vs 'intense' (no match) -> 0.00 x 0.20 = 0.00
  energy: 0.76 vs target 0.88 -> 0.88 x 0.20 = 0.18
  valence: 0.81 vs target 0.71 -> 0.90 x 0.15 = 0.13
  acousticness: 0.35 vs target 0.16 -> 0.81 x 0.15 = 0.12


Why these fit your request:
"Gym Hero" is an ideal workout track, serving as an intense, high-energy pop anthem packed with motivation, hype, and a pumping beat to push your limits. For a grittier burst of intensity, "Basement Tapes" delivers fast, raw punk energy that is loud and unpolished to drive a heavy session. Finally, "Rooftop Lights" provides a bright, danceable indie pop vibe with uplifting festival energy to keep your spirits high. Together, these tracks offer the dynamic, high-energy beats you need to get completely hyped for the gym.
```

This is the case the original system could not handle at all. The query names no genre
and no mood, only a *situation* ("gym") and an *intensity* ("high energy", "hyped").
Retrieval matched those words against the song descriptions, and the profile
(`pop` / `intense`, energy `0.88`) was derived entirely from what came back.

### Example 3 — An unsupported genre (graceful degradation)

**Input:** `python -m src.main "some fun kpop to dance to" --k 2`

```
Query: some fun kpop to dance to
(retrieval: tfidf | explanation: llm | 7058 ms)
note: 'kpop' isn't a genre in the catalog.

Derived taste profile:
  genre:        - (not in catalog, skipped)
  mood:         romantic (inferred from retrieved songs)
  energy:       0.64 (mean of retrieved songs)
  valence:      0.78 (mean of retrieved songs)
  acousticness: 0.30 (mean of retrieved songs)

Top recommendations:

Velvet Hours by Marla Quinn - Score: 0.96
  because: mood: 'romantic' vs 'romantic' (match) -> 1.00 x 0.29 = 0.29
  energy: 0.48 vs target 0.64 -> 0.84 x 0.29 = 0.24
  valence: 0.70 vs target 0.78 -> 0.92 x 0.21 = 0.20
  acousticness: 0.40 vs target 0.30 -> 0.90 x 0.21 = 0.19

Neon Carnival by Discotheque 84 - Score: 0.77
  because: mood: 'playful' vs 'romantic' (no match) -> 0.00 x 0.29 = 0.00
  energy: 0.80 vs target 0.64 -> 0.84 x 0.29 = 0.24
  valence: 0.85 vs target 0.78 -> 0.93 x 0.21 = 0.20
  acousticness: 0.20 vs target 0.30 -> 0.90 x 0.21 = 0.19


Why these fit your request:
If you want great tracks to dance to, *Neon Carnival* brings lively energy with its playful funk groove, retro disco style, and fun, infectious rhythm that is perfect for a party. For a different vibe, *Velvet Hours* offers smooth romantic R&B with sensual and soulful vocals that suit a date night slow dance. Together, these tracks give you options whether you want an upbeat party atmosphere or a slower dance rhythm.
```

The catalog has no k-pop, and the system says so instead of silently pretending
otherwise. The genre feature is dropped and the remaining four weights are
renormalized (note `0.29` and `0.21` instead of `0.30` and `0.15`), so the score stays
in [0, 1] and comparable. **This example also exposes a real flaw** — see
*Testing Summary* below.

---

## Design Decisions

**Profile replayed with natural-language input** RAG only makes sense if there's something unstructured to retrieve against, if the input is already `{"favorite_genre": "lofi", "target_energy": 0.35}`, there's nothing left for retrieval to do. The downside is I lose precision: someone who knows they want exactly `energy: 0.35` can't say that anymore. I dealt with this by printing the derived profile, so you can actually see what the system inferred instead of it happening invisibly. Adding CLI flags to override individual fields would fix this properly, so I put that in future work.

**TF-IDF instead of embeddings.** The catalog is only 25 songs. An embedding model would understand that "melancholy" and "sad" mean similar things, which TF-IDF can't do, but that means adding an API key, network calls, and cost just to search 25 rows. TF-IDF is self-contained, instant, and deterministic, which also makes it way easier to test. The real cost shows up in testing: it matches words, not meaning.

**Added a `description` column to the song data.** . This was probably the single biggest improvement in the whole project. With just `title, artist, genre, mood`, TF-IDF had almost nothing to match against, a query like "music for the gym" returned nothing useful. I wrote the descriptions around use cases ("studying", "workout", "date night", "rainy day") because that's closer to how people actually phrase requests. The downside is I wrote every description myself, so retrieval quality depends on my word choices, which is a bias that I flagged in the model card.

**The LLM explains but does not choose.** Ranking is still fully deterministic; the LLM just writes a sentence or two about a list that's already decided. That keeps results reproducible, keeps the score breakdown available as a backup, and means the LLM can't invent a song that isn't in the catalog. The downside is the LLM can't catch a bad ranking. So if the scorer picks the wrong songs, it'll just explain the wrong songs.

**Unknown vs. missing categorical values are handled differently.** A genre the catalog doesn't have (like "kpop") gets dropped and logged, and the remaining weights get renormalized. But genre/mood are never just left blank, if the query doesn't name either, they get inferred from whatever songs got retrieved. Renormalizing also fixed a bug from Module 3 where an unknown genre silently ate 30% of every song's score without saying so.

**Every stage fails soft.** . Retrieval always returns something; the LLM always returns text. I'd rather have a recommender that's always reasonable than one that's great most of the time and crashes the rest. The tradeoff is failures are quiet, which is why I log every fallback to `logs/interactions.jsonl`, otherwise a degraded run and a normal run look the same.

---

## Testing Summary

**Automated tests: 17 passing** (`pytest`). `tests/test_rag.py` covers validation, TF-IDF retrieval, the fallback chain, profile derivation, partial-profile scoring, and one end-to-end run of the pipeline. `tests/test_recommender.py`still has the original Module 1–3 tests.

### What worked

- **Retrieval on situational language.** "high energy music to get hyped at the gym" correctly pulls up *Gym Hero*, even though the query has no genre or mood word in it at all. This is exactly the thing the original system couldn't do.
- **The fallback chain.** Gibberish input (`"zzzxqqq wwwvvv"`) falls through TF-IDF and keyword matching down to the full catalog and still returns a ranked list. Removing the API key cleanly triggers the offline explanation instead. Nothing crashes either way.
- **Weight renormalization.** Dropping an unknown genre and renormalizing keeps scores between 0 and 1 and comparable, and fixes the wasted-weight bug from Module 3.
- **Validation.** Empty, whitespace-only, and too-short queries now give a readable error and exit code 1, instead of the `KeyError` the original program threw.

### What didn't work

- **Test caught a real bug in my matching logic.** My first version matched genres by substring, so the query "kpop" matched "pop" sitting inside it, meaning the system would've confidently recommended pop songs for a k-pop request. I fixed it with word-boundary regex matching, which still works fine for multi-word genres like "indie pop." I don't think I would've caught this just by eyeballing the output.
- **Lexical retrieval matches words, not meaning - and that can backfire on itself**In Example 3, "some kpop to dance to" retrieved exactly one song, Velvet Hours (romantic r&b), just because the word "dance" shows up in its description. The profile then got built from that one song, so of course it matched perfectly and scored 1.00 — a suspiciously confident number for a bad recommendation. A high score just means "consistent with what got retrieved," not "a good answer," and one weak match can end up deciding the whole result.
- **The first Gemini integration truncated its own output.** Explanations would stop mid-sentence. Turned out it wasn't the prompt or the model — it was the token budget being shared with thinking tokens.

### What I learned

Testing the RAG version was harder than testing the original scorer, and I think I understand why now: the scoring function had one right answer I could just assert against, but retrieval quality is a judgment call, not a fact. I couldn't write `assert retrieved == [...]`, so instead I asserted on properties, that a study query returns study-ish genres, that gibberish triggers the fallback, that scores stay in [0, 1]. Going from "assert the exact answer" to "assert the pattern" was the main testing lesson for me.

The other thing I learned is that the worst failures are the quiet ones. Both the "kpop" and "pop" bug and the self-fulfilling 1.00 score produced output that looked completely fine. Neither one threw an error. Logging every request, which retrieval path fired, and whether the explanation was real or a fallback, ended up mattering a lot more than I expected, because otherwise a broken run and a healthy run look identical.

---

## Limitations and Risks

1. **Retrieval only matches words, not meaning** "sad" won't match a song described as "melancholy" unless the exact words line up. Embeddings would fix this.
2. **A high score doesn't mean a good recommendation.** Since the profile comes from the retrieved songs, a bad retrieval can end up scoring itself near-perfectly (see Example 3). The scores are internally consistent, not objectively correct.s are internally consistent, not objectively correct.
3. **Genre and mood matching is still all-or-nothing.** "rock" vs "metal" or "lofi" vs "ambient" score as harshly as completely unrelated genres
4. **The catalog is 25 songs across 19 genres**, so most genres have just one or two songs, and anyone whose taste falls between genres isn't well served.
5. **Descriptions are hand-written**, so retrieval is shaped by my own vocabulary and associations. If I didn't think to include a word, it's basically unsearchable.
6. **The LLM could still misdescribe songs.** The prompt tells it to stick to the facts it's given, but that's an instruction, not an enforced rule, there's nothing automatically checking that the explanation is actually true.

---

## Future Work

- Swap TF-IDF for embeddings, or combine both, so meaning matters and not just wording.
- Add a minimum number of candidates so one weak lexical match can't dominate the whole result.
- Give partial credit for related genres/moods instead of scoring them as completely unrelated.
- Add CLI flags (`--genre`, `--energy`, etc.) so users can override the derived profile directly.
- Add some kind of artist-diversity rule — right now LoRoom takes - two of the top three spots in Example 1.
Add a check that makes sure the LLM's explanation only talks about songs that were actually retrieved.

---

## Reflection

👉 **[Model Card](model_card.md)**

<!-- TODO (personal): add your own brief reflection here on what this project taught
     you about AI and problem-solving. Keep the graded responsible-AI content in
     model_card.md — reflection placed only in this README does not earn those points. -->
