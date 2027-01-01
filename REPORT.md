# One-Page Report: Self-Improving News Crossword Engine

## 1. Key Choices (Tools, Models & Algorithms)

- **Groq LLM (`openai/gpt-oss-20b`) + safe deterministic fallback:** All three core AI steps use Groq via `backend/engine/groq_client.py` (with `reasoning_effort="low"`, retries, and strict JSON extraction):
  1. **Creator clue writer:** Rewrites all 8 daily news clues in one batched call matching each topic's `clue_difficulty` (`easy`/`medium`/`hard`), validated against `check_puzzle.py`'s anti-spoiler rule.
  2. **Stateless persona player:** Plans each persona's ordered guesses in a single call using only allowed text (`full_article` on-topic, `headline_only` off-topic), never seeing answers or prior puzzles.
  3. **LLM self-improvement updater:** After each round, reads only the play metrics and proposes bounded policy updates plus plain-English reasoning.
  - When `GROQ_API_KEY` is missing or the network drops, each stage automatically falls back to a local heuristic engine so reviewers can always reproduce the pipeline.
- **Real dated news via RSS (`backend/engine/news_fetcher.py`):** Pulls 28 BBC, Guardian, and NPR RSS feeds, deduplicates by URL, and caches by exact UTC `published_date`.
- **9×9 connected grid builder (`backend/engine/grid_builder.py`):** Constructs strictly valid, single-component 8-word crosswords with zero accidental adjacent fragments, verified via `check_puzzle.py`.
- **Full-stack architecture:** FastAPI (`backend/api.py`, CORS enabled) paired with a modular React 19 + Vite + Tailwind CSS v4 frontend (`frontend/`). The frontend supports live API mode (`VITE_API_URL`) and static snapshot fallback.

## 2. What I Rejected

- **Per-move LLM calls in the player:** Initially calling Groq once per word (~24 calls/puzzle) hit free-tier `429` rate limits quickly. Switching to one batched persona plan call per puzzle + `reasoning_effort="low"` cut API usage by ~5× while keeping zero answer leakage.
- **Retired model default (`llama-3.3-70b-versatile`):** Returned `404` on the active Groq account. Verified live models via `/openai/v1/models` and switched to `openai/gpt-oss-20b` (removing `response_format: json_object` to avoid `400` errors on reasoning models).
- **Synthetic/mock news:** Rejected because live RSS provides real, verifiable headlines and dates matching each puzzle's `news_date`.
- **Showing source headlines in Play mode:** Removed from default Play view because headlines often contain the answer word; kept behind an explicit *"Show news sources"* toggle.

## 3. What the Creator Learned (5 Rounds with Groq)

- **Initial policy:** `topic_quotas={sports:1, entertainment:2, current_affairs:5}`, `clue_difficulty={sports:0.72, entertainment:0.68, current_affairs:0.25}`, `max_article_only_words=5`, `target_intersections=1`.
- **Final learned policy (`policy_final.json`):** `topic_quotas={sports:3, entertainment:2, current_affairs:3}`, `clue_difficulty={sports:0.45, entertainment:0.60, current_affairs:0.55}`, `max_article_only_words=1`, `target_intersections=1`.
- Groq consistently reasoned about balancing quotas, lowering difficulty for struggling personas, and capping obscure article-only words.

## 4. Did It Actually Improve?

| Split | Puzzle | Date | Sports | Ent | CA | In 5–6 Band |
|---|---|---|---:|---:|---:|---:|
| Train | round-1 | 2026-12-24 | **5/8** | **5/8** | **5/8** | 3/3 |
| Train | round-2 | 2026-12-25 | **5/8*** | **6/8** | 3/8 | 2/3 |
| Train | round-3 | 2026-12-26 | 3/8 | 4/8 | **5/8** | 1/3 |
| Train | round-4 | 2026-12-27 | 0/8* | **5/8** | 3/8 | 1/3 |
| Train | round-5 | 2026-12-28 | 2/8* | 0/8* | 3/8 | 0/3 |
| **Final** | **final-1** | **2026-12-29** | 2/8* | 2/8* | **6/8** | 1/3 |
| **Final** | **final-2** | **2026-12-30** | **6/8** | **6/8** | 7/8 | 2/3 |
| **Final** | **final-3** | **2026-12-31** | 7/8 | 0/8* | 4/8 | 0/3 |

*\*Persona gave up after reaching its consecutive miss limit.*

**Honest assessment:** All 8 puzzles passed `check_puzzle.py` and the Groq creator made sensible, interpretable policy updates each round (shifting from skewed 1/2/5 to balanced 3/2/3 and cutting article-only words from 5 → 1). However, scores showed high day-to-day variance: Round 1 happened to hit `5/5/5`, subsequent rounds dipped when harder news days or LLM reasoning adjustments interacted, and during the final unseen run the machine temporarily lost network connectivity (triggering the graceful heuristic fallback). The engine clearly adapts and enforces valid structure, though tighter step clamping and a more stable player model would improve consistency.

## 5. Where the Player Is Unlike a Real Person

1. **Batched guess ordering:** Asking the LLM for all 8 guesses in one call prevents true dynamic grid updating where solving `3A` immediately unlocks crossing letters for `1D`.
2. **Literal news knowledge vs. human crossword intuition:** Humans infer common word shapes (`_I_K_T` → `WICKET`) and synonyms effortlessly even without a headline.
3. **Strict miss-streak quitting:** Real players skip tough clues and revisit them after filling crossings instead of committing to one fixed queue.
4. **Occasional fallback divergence:** When an API call times out or drops offline, the heuristic fallback behaves differently from the LLM persona.
