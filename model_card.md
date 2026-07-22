# 🎧 Model Card: Music Recommender Simulation

## 1. Model Name  
**TuneRECS**  

---

## 2. Intended Use  

This recommender is designed to take a user's taste profile and rank a small catalog of songs based on how closely each one matches that profile. It's meant for classroom exploration, not real users. The goal was to understand the mechanics behind recommendation systems by building a simplified version myself, not to actually recommend music to people. It assumes the user already knows their preferences and can express them as specific values (a genre, a mood, and target energy/valence/acousticness numbers), rather than creating taste profile from listening history the way a real system would.


---

## 3. How the Model Works  

The model compares each song to the each of user's profile features, then combines those comparisons into a single score. For genre and mood, it checks if the song matches exactly and gives full credit if it does, and no credit if it doesn't. For energy, valence, and acousticness, it measures how close the song's value is to the user's target value, so a song doesn't need to be a perfect match to still score well. Each feature is given a different amount of importance (genre matters most, then mood and energy, then valence and acousticness), and all of those weighted pieces are added together to get one final score for the song. Songs are then sorted from highest to lowest score to build the recommendation list.

---

## 4. Data  

The catalog has 19 songs, covering genres like pop, lofi, rock, ambient, jazz, synthwave, indie pop, hip hop, classical, edm, country, reggae, metal, r&b, and folk and moods like happy, chill, intense, relaxed, focused, moody, confident, melancholy, euphoric, nostalgic, laidback, aggressive, romantic, wistful, and playful. I added 9 new songs to the original 10-song starter catalog to cover more genres and moods, since the smaller catalog was too limited. Even with the added variety, some parts of musical taste are still missing. There's no house, no world/international genres, and only one song per newly added genre, so the catalog still can't represent specfic subsets within a genre.


---

## 5. Strengths  

The system works best for user profiles whose genre and mood exist as an exact label in the catalog. In those cases, the top recommendation matches my intuition almost perfectly, and the score breakdown clearly explains why. It also handles distinguishing between songs that look similar on the surface well — for example, Storm Runner (rock, intense) and Iron Verdict (metal, aggressive) are both loud and high-energy.


---

## 6. Limitations and Bias 

The genre and mood matching is still all-or-nothing, so a song that's musically close but not an exact label match, like rock vs. metal, or lofi vs. ambient, gets scored just as harsh as a song that's completely unrelated. With more genres in the catalog, this actually shows up more often, since there are more "close but not exact" pairs (r&b vs. jazz, funk vs. pop, country vs. folk) than there were before. This means the system can unfairly favor users whose taste line up exactly with one of the 15 genres in the catalog, while disadvantaging anyone whose taste sits between two of them.


---

## 7. Evaluation  

I tested profiles that lined up well with the catalog (lofi/chill, pop/happy) and edge cases, like a house music profile, so that profile still has the "no exact genre match anywhere" case. What I looked for was whether the top-ranked songs matched my own intuition, and whether the score breakdown explained why. What surprised me this time was how much more the categorical exact-match penalty shows up with a bigger, more varied catalog — with only 10 songs, there just weren't that many genres close-but-not-equal to each other, but with 19 songs spanning 15 genres, a lot more songs end up one label away from a perfect match, which makes the all-or-nothing genre scoring feel like a bigger limitation than it did before.


---

## 8. Future Work  

Ideas for how you would improve the model next.  

Prompts:  

- Additional features or preferences  
- Better ways to explain recommendations  
- Improving diversity among the top results  
- Handling more complex user tastes  

I'd still want to add partial credit for related genres and moods instead of only rewarding exact matches and test the algorithm on a large catalog. I'd also want to add diversity rules to the ranking step, since two of the added songs (Night Drive Loop and Midnight Coding/Focus Flow) share an artist with existing songs, which is exactly the kind of case that would let me actually test artist-diversity limits I couldn't test before. Input validation is still a priority so the system fails clearly instead of crashing on bad or missing data.


---

## 9. Personal Reflection  

Expanding the catalog actually taught me more than building the original scoring function did, because it exposed how much the exact-match genre/mood logic depends on the catalog being small and simple. With only a handful of genres, exact matching mostly worked out fine by coincidence — there just weren't many close-but-different genres to expose the flaw. Once I added more variety, it became obvious that the scoring system needs partial credit to feel fair, not just as a nice-to-have. It changed how I think about recommendation systems in general.
