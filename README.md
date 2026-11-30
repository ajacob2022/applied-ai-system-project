# 🎵 VibeFinder 2.0: A RAG Music Assistant

## Original Project

This project extends **VibeFinder 1.0 (Music Recommender Simulation)** from Modules 1-3. VibeFinder 1.0 was a content-based recommender that loaded an 18-song CSV catalog and scored every song against a hand-written user profile (favorite genre, mood, target energy, and acoustic preference). It printed the top 5 songs with reasons, but the user had to type an exact profile dictionary, so it could not understand a plain request like "something for the gym."

## Title and Summary

**VibeFinder 2.0** lets you describe what you want in plain English ("chill music for studying for my exam") and returns the top 5 songs, the reasons each one was picked, which knowledge documents were used, and a confidence score. It uses **Retrieval-Augmented Generation (RAG)**: before answering, it retrieves the most relevant "vibe" documents from a custom knowledge base, turns them into a listening profile, then retrieves and ranks songs from the catalog. The final answer is built only from what was retrieved, so it never recommends a song that isn't in the catalog.

It matters because real users describe moods and activities, not feature vectors. Retrieval is the bridge between how people talk and what the recommender understands.

## Architecture Overview

![Architecture](assets/architecture.png)

Source: [`diagrams/architecture.mmd`](diagrams/architecture.mmd)

1. **Input guardrail** (`validate_query`) rejects empty, number-only, or overly long requests.
2. **Retriever** (`retrieve`) compares the request to 15 vibe documents in `data/knowledge.json` using bag-of-words cosine similarity and keeps matches above 0.15.
3. **Profile builder** (`build_profile`) uses genre/mood words typed directly by the user first, then fills in genre, mood, energy (similarity-weighted average), and acoustic preference from the retrieved documents. If nothing is found, the request is refused instead of guessed.
4. **Recommender** (`score_song`, `recommend_songs` from VibeFinder 1.0) scores the catalog in `data/songs.csv` against the profile.
5. **Confidence scorer** averages retrieval strength and how close the top song is to a perfect match. Below 0.5 the answer includes a warning.
6. **Answer composer** writes the response using only the retrieved documents and songs.
7. **Logging** records every query, retrieval result, profile, rejection, and confidence to `logs/vibefinder.log`.
8. **Testing**: `pytest` unit tests check the retriever and guardrails, and `src/evaluate.py` runs a fixed set of inputs (baseline vs. RAG) whose table I review by hand.

## Setup Instructions

1. Clone the repo and enter it:

   ```bash
   git clone https://github.com/ajacob2022/applied-ai-system-project.git
   cd applied-ai-system-project
   ```

2. (Optional) Create a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows
   ```

3. Install dependencies (only `pytest`; the app uses the Python standard library and needs no API key):

   ```bash
   pip install -r requirements.txt
   ```

4. Run the assistant with a request, or with no arguments for interactive mode:

   ```bash
   python -m src.main "chill music for studying"
   python -m src.main
   ```

5. Run the tests and the evaluation harness:

   ```bash
   pytest
   python -m src.evaluate
   ```

## Sample Interactions

### 1. Activity request (RAG fills in mood and energy)

```
$ python -m src.main "I need something to lift weights to at the gym"
You asked for: "I need something to lift weights to at the gym"
Matched vibes: workout (0.25)
Built profile: likes_acoustic=False, mood=intense, energy=0.92
Top picks:
  1. Gym Hero by Max Pulse [pop/intense] score 2.46 - mood match (+1.0), energy similarity (+0.99), acoustic fit (+0.47)
  2. Storm Runner by Voltline [rock/intense] score 2.44 - mood match (+1.0), energy similarity (+0.99), acoustic fit (+0.45)
  3. Neon Overdrive by Pulse Arcade [edm/euphoric] score 1.45 - energy similarity (+0.96), acoustic fit (+0.48)
  4. Iron Verdict by Graveshift [metal/angry] score 1.42 - energy similarity (+0.94), acoustic fit (+0.48)
  5. Sunrise City by Neon Echo [pop/happy] score 1.31 - energy similarity (+0.90), acoustic fit (+0.41)
Confidence: 0.74
```

### 2. Mood + activity request (two documents retrieved)

```
$ python -m src.main "chill music for studying for my exam"
You asked for: "chill music for studying for my exam"
Matched vibes: study (0.32), coding (0.16)
Built profile: likes_acoustic=True, genre=lofi, mood=chill, energy=0.41
Top picks:
  1. Library Rain by Paper Lanterns [lofi/chill] score 4.37 - genre match (+2.0), mood match (+1.0), energy similarity (+0.94), acoustic fit (+0.43)
  2. Midnight Coding by LoRoom [lofi/chill] score 4.35 - genre match (+2.0), mood match (+1.0), energy similarity (+0.99), acoustic fit (+0.35)
  3. Focus Flow by LoRoom [lofi/focused] score 3.38 - genre match (+2.0), energy similarity (+0.99), acoustic fit (+0.39)
  4. Spacewalk Thoughts by Orbit Bloom [ambient/chill] score 2.33 - mood match (+1.0), energy similarity (+0.87), acoustic fit (+0.46)
  5. Coffee Shop Stories by Slow Stereo [jazz/relaxed] score 1.41 - energy similarity (+0.96), acoustic fit (+0.45)
Confidence: 0.99
```

### 3. Emotional request

```
$ python -m src.main "sad songs after a breakup"
You asked for: "sad songs after a breakup"
Matched vibes: heartbreak (0.33)
Built profile: likes_acoustic=True, genre=blues, mood=sad, energy=0.33
Top picks:
  1. Rainy Window Blues by Otis Gray [blues/sad] score 4.40 - genre match (+2.0), mood match (+1.0), energy similarity (+1.00), acoustic fit (+0.40)
  2. Library Rain by Paper Lanterns [lofi/chill] score 1.41 - energy similarity (+0.98), acoustic fit (+0.43)
  3. Spacewalk Thoughts by Orbit Bloom [ambient/chill] score 1.41 - energy similarity (+0.95), acoustic fit (+0.46)
  4. Coffee Shop Stories by Slow Stereo [jazz/relaxed] score 1.41 - energy similarity (+0.96), acoustic fit (+0.45)
  5. Moonlit Sonata Redux by Clara Vey [classical/peaceful] score 1.33 - energy similarity (+0.85), acoustic fit (+0.48)
Confidence: 0.99
```

### 4. Guardrails

```
$ python -m src.main ""
Error: Please describe what you want to listen to.

$ python -m src.main "asdfgh qwerty"
Error: I couldn't connect that request to any genre, mood, or activity. Try something like 'chill music for studying'.
```

### Log excerpt (`logs/vibefinder.log`)

```
INFO Query='I need something to lift weights to at the gym' retrieved=[('workout', 0.25)] profile={'likes_acoustic': False, 'mood': 'intense', 'energy': 0.92}
INFO Top pick=Gym Hero confidence=0.74
INFO Query='chill music for studying for my exam' retrieved=[('study', 0.32), ('coding', 0.16)] profile={'likes_acoustic': True, 'genre': 'lofi', 'mood': 'chill', 'energy': 0.41}
INFO Top pick=Library Rain confidence=0.99
WARNING Rejected input '': Please describe what you want to listen to.
```

## Design Decisions

- **Local retrieval instead of an LLM API.** A small cosine-similarity retriever over a hand-written knowledge base runs with no API key, no cost, and gives the same output every time, so anyone can reproduce the results above. The trade-off is that it only understands words that appear in the knowledge base.
- **Retrieval drives the profile, not just the printout.** The retrieved documents decide the genre, mood, energy, and acoustic preference used for scoring, so removing retrieval changes the recommendations (see the baseline comparison below).
- **Direct keywords win over retrieval.** If the user types a real genre or mood ("rock for the gym"), it overrides what the documents suggest, because the user's own words are the strongest signal.
- **Refuse rather than guess.** If nothing is retrieved and no genre or mood is mentioned, the system returns an error instead of a random list.
- **Reused the VibeFinder 1.0 scorer unchanged.** The original `score_song` and `recommend_songs` are the second retrieval step, which kept the change small and kept the original tests passing.

## Testing Summary

**Unit tests:** 13 out of 13 pass (`pytest`).

```
tests/test_assistant.py::test_retrieval_finds_workout_doc PASSED
tests/test_assistant.py::test_retrieved_docs_shape_profile PASSED
tests/test_assistant.py::test_direct_keyword_overrides_retrieval PASSED
tests/test_assistant.py::test_recommendations_only_come_from_catalog PASSED
tests/test_assistant.py::test_confidence_is_between_zero_and_one PASSED
tests/test_assistant.py::test_validate_rejects_bad_input[empty] PASSED
tests/test_assistant.py::test_validate_rejects_bad_input[spaces] PASSED
tests/test_assistant.py::test_validate_rejects_bad_input[digits] PASSED
tests/test_assistant.py::test_validate_rejects_bad_input[too_long] PASSED
tests/test_assistant.py::test_unknown_request_is_refused PASSED
tests/test_assistant.py::test_low_confidence_adds_warning PASSED
tests/test_recommender.py::test_recommend_returns_songs_sorted_by_score PASSED
tests/test_recommender.py::test_explain_recommendation_returns_non_empty_string PASSED
============================== 13 passed ==============================
```

**Evaluation harness (`python -m src.evaluate`):** runs 12 fixed inputs with retrieval turned off (baseline) and on (RAG).

```
=== Baseline (no retrieval) ===
Query                                            Top pick                Conf  Result
'I need something to lift weights to at the...'  (rejected)              0.00  FAIL
'chill music for studying for my exam'           Library Rain            1.00  PASS
'sad songs after a breakup'                      Rainy Window Blues      1.00  PASS
'romantic dinner date'                           Velvet Hours            1.00  PASS
'help me fall asleep'                            (rejected)              0.00  FAIL
'party with friends tonight'                     (rejected)              0.00  FAIL
'long night drive on the highway'                (rejected)              0.00  FAIL
'happy pop'                                      Sunrise City            1.00  PASS
''                                               (rejected)              0.00  PASS
'12345'                                          (rejected)              0.00  PASS
'asdfgh qwerty'                                  (rejected)              0.00  PASS
'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx...'  (rejected)              0.00  PASS
Summary: 8/12 passed, average confidence 1.00

=== VibeFinder 2.0 (RAG) ===
Query                                            Top pick                Conf  Result
'I need something to lift weights to at the...'  Gym Hero                0.74  PASS
'chill music for studying for my exam'           Library Rain            0.99  PASS
'sad songs after a breakup'                      Rainy Window Blues      0.99  PASS
'romantic dinner date'                           Velvet Hours            1.00  PASS
'help me fall asleep'                            (rejected)              0.00  FAIL
'party with friends tonight'                     Neon Overdrive          1.00  PASS
'long night drive on the highway'                Night Drive Loop        1.00  PASS
'happy pop'                                      Sunrise City            1.00  PASS
''                                               (rejected)              0.00  PASS
'12345'                                          (rejected)              0.00  PASS
'asdfgh qwerty'                                  (rejected)              0.00  PASS
'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx...'  (rejected)              0.00  PASS
Summary: 11/12 passed, average confidence 0.96
```

**Human evaluation of the RAG run:**

| Test Input | Evaluation Criteria | Result |
|---|---|---|
| "I need something to lift weights to at the gym" | Top pick is high-energy and intense | Pass (Gym Hero) |
| "chill music for studying for my exam" | Top 3 are calm lofi tracks | Pass |
| "sad songs after a breakup" | Top pick is sad and low energy | Pass (Rainy Window Blues) |
| "help me fall asleep" | Returns calm, quiet songs | Fail: "asleep" doesn't match "sleep", so it was refused |
| "sad metal" | Flags the contradiction | Fail: confidence stayed 0.77 even though no song is both sad and metal |
| Empty input | Handled gracefully | Pass |

**What worked:** retrieval raised the pass rate from 8/12 to 11/12 and every activity-based request that had a matching document got a sensible top pick. Guardrails caught every bad input. **What didn't:** exact word matching ("asleep" vs. "sleep") and confidence that is too high for contradictory requests. **What I learned:** the system is only as good as its knowledge base vocabulary, and a confidence score needs to measure disagreement, not just how strong each signal is on its own.

## RAG Enhancement: Before and After

The custom knowledge base (`data/knowledge.json`) is a second data source on top of the song catalog. Without it, VibeFinder can only react to literal genre or mood names. For example, "party with friends tonight" contains no genre or mood, so the baseline refuses it. With retrieval, the request matches the `party` document (edm, euphoric, energy 0.95) and the top pick becomes Neon Overdrive. Across the 12 evaluation cases, retrieval improved the pass rate from **8/12 to 11/12**.

## Reflection

This project showed me that "AI" can be a small, explainable pipeline: retrieve the right context, use it to make a decision, and check the result. Most of my time went into the edges, like what to do when nothing is retrieved, how to stop bad input, and how to tell the user when the system isn't sure. Running a baseline next to the RAG version made the value of retrieval measurable instead of just a feeling.

The responsible-AI reflection (limitations, misuse, testing surprises, and AI collaboration) is in [model_card.md](model_card.md).

## Portfolio

- **GitHub:** https://github.com/ajacob2022/applied-ai-system-project
- **What this project says about me as an AI engineer:** I build AI features that can be checked. I prefer a simple system I can test, log, and explain over a black box, and I measure whether a feature actually helps (8/12 → 11/12) instead of assuming it does. I also document where my system fails, because knowing the limits is part of shipping something trustworthy.
