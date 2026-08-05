# 🎧 Model Card: TuneRECS — RAG-Powered Music Recommender

## 1. Model Name

**TuneRECS** (v2 - RAG)

Originally built a content-based scorer over a hand-typed taste profile; extended in the final project into a retrieval-augmented system that accepts natural language, retrieves relevant songs as grounding context, and generates explanations with an LLM.

---

## 2. Intended Use

TuneRECS takes a request written in English (*"chill lofi beats for late-night studying"*), retrieves the songs from a small catalog that are most relevant to that request, ranks them against a taste profile derived from those retrieved songs, and explains the results in natural language.

It is built for **classroom exploration, not real users**. The goal is to understand the mechanics of retrieval-augmented recommendation by building a simplified version. Two assumptions matter: the catalog is tiny (25 songs), and a "good" recommendation is judged against my own intuition rather than real user feedback, so nothing here is validated against actual listening behavior.

Compared with v1, the system no longer assumes the user can express their taste as numbers. It infers the profile from what the user wrote and from what retrieval returned. It still does **not** learn from listening history the way a real recommender
would.

---

## 3. How the Model Works

The system is a five-stage pipeline (see the README architecture diagram); the RAG feature is integrated into the main application logic, so there is no path to a recommendation that skips retrieval.

1. **Validation** - rejects empty, whitespace-only, too-short, or over-long queries with a readable message instead of a crash.
2. **Retrieval (RAG)** - each song has a `search_text` (title, artist, genre, mood, and a hand-written natural-language `description`). A TF-IDF vectorizer is fitted over those documents; the query is vectorized the same way and scored by cosine similarity. The top 8 songs become the candidate pool. If TF-IDF finds nothing, the system falls back to keyword overlap, then to the entire catalog.
3. **Profile derivation** — the retrieved songs are the grounding context. Genre and mood come from the query when it names one the catalog carries; otherwise they are inferred from the most common genre/mood among the retrieved songs. Energy, valence, and acousticness targets are the *mean* of the retrieved songs' values.
4. **Scoring and ranking** — the original weighted rule is unchanged: genre 0.30, mood 0.20, energy 0.20, valence 0.15, acousticness 0.15. Categorical features score 1.0 on exact match and 0.0 otherwise; numeric features score `1 - abs(target - value)`. The final rank blends this content score 50/50 with retrieval relevance, breaking ties by song id for determinism. If a genre or mood is unknown to the catalog, that feature is dropped and the remaining weights are **renormalized**, so the score stays in [0, 1] and comparable across songs.
5. **LLM explanation** — the top-k songs and the original query are passed to Google's Gemini API, which writes a short explanation. The prompt instructs the model to ground every claim only in the supplied song facts and never to invent songs or attributes. **The LLM explains but does not choose**: ranking is fully deterministic, which keeps results reproducible and prevents the model from recommending anything outside the catalog.

Every stage degrades safely. If there is no API key, if the API errors, or if the response is truncated, the system substitutes the deterministic arithmetic score breakdown. Each request is logged as one JSON line to `logs/interactions.jsonl`, recording which retrieval path answered, whether the explanation was real or a
fallback, any unknown genre/mood, and latency.

---

## 4. Data

The catalog has **25 songs spanning 19 genres and 17 moods** — grown from the 10-song starter catalog (Module 1), to 19 songs (Module 3), to 25 for this project. Genres: ambient, classical, country, edm, folk, funk, hip hop, house, indie pop, jazz, latin, lofi, metal, pop, punk, r&b, reggae, rock, synthwave.

The significant data change for this project was adding a **`description` column** — a short natural-language blurb per song naming its vibe, instrumentation, and typical listening situation (e.g. *"late-night study beats, rainy, mellow, headphones, focus, calm coding session"*). This was necessary because retrieval needs text to match against, and `title, artist, genre, mood` gave TF-IDF almost nothing to work with: a query like "music for the gym" retrieved nothing useful before the descriptions existed. The descriptions deliberately name *use cases* because that's the vocabulary people actually use when asking for music.

**Data limitations.** With 25 songs across 19 genres, most genres have only one or two representatives, so the catalog cannot represent variation *within* a genre. All descriptions were hand-written by me, which makes retrieval quality a direct function of my vocabulary — a word I didn't think to include is effectively unsearchable. The catalog is also entirely fictional, so there is no real-world artist or listener data.

---

## 5. Strengths

The system's clearest strength is handling requests that name **no genre and no mood at all**. "high energy music to get hyped at the gym" correctly surfaces *Gym Hero*, deriving a `pop` / `intense` / energy-`0.88` profile purely from what retrieval returned. The original version could not process this request in any form.

It is also **transparent**. The output shows the derived profile with the provenance of each field (from your request / inferred from retrieved songs / not in catalog), plus the per-feature arithmetic for every recommendation. A user can see exactly why a song appeared and where the inferred preferences came from.

Finally, it is **robust**. Gibberish input, an unknown genre, a missing API key, and an API failure all produce useful output rather than a crash, and every degraded path is recorded in the logs. 

---

## 6. Limitations and Bias

**Retrieval is lexical, not semantic.** TF-IDF matches words, not meaning: a request for "sad" music won't match a song described as "melancholy". This systematically favors users who happen to phrase requests using my vocabulary, and disadvantages equivalent requests worded differently. 

**A high score does not mean a good recommendation.** This is the most important limitation, and it emerged from the RAG design itself. Because the profile is derived from the retrieved songs, a weak retrieval can produce a *self-fulfilling* score. For "some kpop to dance to", retrieval returned exactly one song — *Velvet Hours*, a romantic r&b track — solely because the word "dance" appears in its description. The profile was then derived from that single song, so it matched itself perfectly and scored **1.00**. The number means "internally consistent with what was retrieved", not "objectively correct", and a confident-looking score can hide a poor answer.

**Exact-match categorical scoring persists from v1.** "rock" vs "metal", or "lofi" vs "ambient", are penalized as harshly as completely unrelated pairs. With 19 genres there are now *more* close-but-not-equal pairs (r&b vs jazz, funk vs pop, country vs folk, house vs edm), so this bias shows up more often than it did with 10 songs. Users whose taste sits precisely on one of the 19 labels are favored over users whose taste sits between two.

**Description-authoring bias.** Because I wrote every description, my associations are baked into retrieval. If I described one song as good for "studying" and not another equally suitable one, the catalog is quietly biased toward my framing.

**Grounding is instructed, not enforced.** The prompt tells the LLM to use only the supplied facts, but nothing automatically verifies that its explanation makes only true claims. A subtly wrong statement would pass unnoticed.

**No personalization or memory.** Each request is independent; the system never learns.

---

## 7. Evaluation

Evaluation combined **17 automated tests** with manual inspection of the three sample interactions in the README.

The automated tests cover input validation, TF-IDF retrieval returning topically appropriate genres, the full fallback chain, profile derivation (all three provenance cases), partial-profile scoring with renormalization, and one end-to-end pipeline run.

Testing the RAG stage required a different approach than testing the original scorer. The scoring function had exactly one correct answer I could assert on. Retrieval quality is a judgment call, so instead of asserting an exact result set I asserted on **properties**: that a study-themed query returns study-ish genres, that gibberish triggers the documented `catalog` fallback, that scores stay within [0, 1], and that an
unknown genre is dropped rather than guessed.

**The most valuable result was a test catching a bug I would have missed.** My first matching implementation used substring comparison, so the query "kpop" matched the catalog genre "pop" nested inside it — the system would have confidently recommended pop for a k-pop request. Word-boundary regex matching fixed it while still supporting multi-word genres like "indie pop". Manual inspection would very likely have missed this, because the output looked entirely reasonable.

What surprised me most was that the **worst failures were silent**. The substring bug and the self-fulfilling 1.00 score both produced plausible output and raised no errors. That's what motivated logging every request with its retrieval path and explanation source: in the console, a degraded run and a healthy run look identical.

---

## 8. Future Work

- **Semantic retrieval.** Replace or hybridize TF-IDF with vector embeddings so   "sad" can match "melancholy". This addresses the single biggest limitation. - **A minimum-candidate floor**, so one weak lexical hit can't produce a   self-fulfilling near-perfect score.
- **Partial credit for related genres and moods** instead of all-or-nothing matching - carried over from the Module 3 future-work list and still the right fix.
- **Optional profile overrides** (`--genre`, `--energy`, …) so users who *do* know their exact preferences regain the precision v1 offered.
- **Artist-diversity rules** in ranking: *LoRoom* currently holds two of the top three slots for the lofi query, which is exactly the case I couldn't test with a smaller catalog.
- **Automated grounding checks** verifying that LLM explanations only reference retrieved songs and only make claims supported by the data.
- **A larger, non-fictional catalog**, so genre coverage isn't one-song-deep.

---

## 9. Responsible AI Reflection

### How I collaborated with AI on this project

I had already decicded the direction I wanted to go with for this project, natural-language input instead of a typed profile and LLM for explanation only and never for ranking, and I asked it to help me implement. For each piece, I'd describe what I wanted and have it draft the code, then I'd read through it line by line before accepting anything. When it suggested something outside of what I'd asked for, I made it explain the reasoning first — if the justification didn't hold up, I said so and adjusted.

### One helpful AI suggestion

Renormalizing the feature weights when a genre or mood is unknown was the one suggestion that actually fixed something I hadn't noticed was broken. In the earlier version, an unknown genre just zeroed out 30% of the score, a song could lose a third of its potential score and there was no way to know from the output. Renormalizing spreads that weight across the remaining features instead of just discarding it.

### One flawed AI suggestion

The first version of genre matching used substring matching, and it took a test to
catch why that was wrong. The query "kpop" would match against the catalog genre "pop"
because "pop" literally appears inside "kpop" as a string. That means the system
would've confidently recommended pop songs for someone asking about k-pop, and nothing
about the output would've looked wrong

## 10. Personal Reflection

Working through this project taught me more about the mechanics of RAG. Building a taste-profile scorer already had me think about how to weight and combine different features into one score, but adding retrieval on top of that had me thinking about how you test something that doesn't have one correct answer. I couldn't just assert on an exact result the way I could with the scoring function, so I had to learn to think in terms of properties and invariants instead.
