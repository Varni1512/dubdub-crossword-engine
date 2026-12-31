# Self-Improving News Crossword Engine

A two-agent news crossword engine built for the **dubdub AI Engineer (Intern - Content Engine)** assignment.

- **Creator agent (`engine/creator.py`)** turns one day's real news into a valid **9×9, 8-word connected crossword** using a learnable policy (`topic_quotas`, `clue_difficulty`, `max_article_only_words`, `target_intersections`).
- **Player agent (`engine/player.py`)** plays every puzzle independently as three fixed, stateless personas (`sports_fan`, `entertainment_fan`, `current_affairs_fan`). It has zero memory between puzzles, never updates, and never sees the answers.
- **Self-improvement loop (`run.py`)** runs **5 training rounds** on 5 distinct days of news (`2026-12-23` to `2026-12-27`), automatically updating the creator's policy after each round using only the play logs, then evaluates the frozen learned policy on **3 unseen days** (`2026-12-28`, `2026-12-29`, `2026-12-30`).

---

## Project Structure

```
.
├── run.py                    # Single command: 5 rounds + 3 unseen final puzzles
├── server.py                 # Local web server for the interactive UI
├── check_puzzle.py           # Official validator provided with the assignment
├── sample_puzzle.json        # Official sample format
├── engine/
│   ├── news_fetcher.py       # Fetches & caches real dated RSS news (BBC, Guardian, NPR)
│   ├── extractor.py          # Extracts answers + easy/medium/hard clues per article
│   ├── grid_builder.py       # 9×9 connected 8-word crossword generator
│   ├── player.py             # Stateless 3-persona player (no answer leakage)
│   ├── creator.py            # Policy-driven creator & automatic updater
│   └── verifier.py           # Wrapper around check_puzzle.check()
├── data/
│   ├── news_cache/           # Cached daily news JSON (YYYY-MM-DD.json)
│   └── policy_history/       # Policy snapshots before/after each round
├── output/
│   ├── round-1.json ... round-5.json
│   ├── final-1.json ... final-3.json   # Submission puzzle files (all PASS)
│   └── improvement_log.json            # Per-round scores & policy diffs
├── web/
│   └── index.html            # Clean light-theme UI to explore/play puzzles
├── REPORT.md                 # One-page summary & reflection
└── README.md
```

---

## How to Run

No third-party dependencies or API keys are required — **Python 3.10+ standard library only**.

### 1. Run the full 5-round loop + 3 unseen final puzzles

```bash
python3 run.py
```

*(By default this uses the cached real news in `data/news_cache/` so results are fast and reproducible. Pass `--refresh` to pull fresh live RSS feeds.)*

### 2. Verify every generated puzzle file

```bash
python3 check_puzzle.py output/final-1.json output/final-2.json output/final-3.json
```

All 8 generated puzzles (`round-1` through `round-5`, `final-1` through `final-3`) pass `check_puzzle.py` with zero errors.

### 3. Open the interactive web UI

```bash
python3 server.py
```

Then visit `http://127.0.0.1:8080/web/` in your browser to:
- Browse all 5 training rounds and 3 final puzzles
- Play the crossword yourself or view the solution
- Replay each persona's exact attempts (correct / wrong / blank / gave up)
- Inspect the live news source article behind every clue
- View the self-improvement trajectory chart and policy change log

---

## What to Attach in Submission

- **Code**: Link to this repository
- **3 puzzle files**: `output/final-1.json`, `output/final-2.json`, `output/final-3.json`
- **Improvement log**: `output/improvement_log.json`
- **One-page report**: `REPORT.md`
