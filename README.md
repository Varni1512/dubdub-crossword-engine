# Self-Improving News Crossword Engine

A two-agent news crossword engine built for the **dubdub AI Engineer (Intern - Content Engine)** assignment, organized cleanly into `backend/` (Python engine) and `frontend/` (React `.jsx` + Tailwind CSS).

---

## Project Structure

```
.
├── backend/
│   ├── run.py                  # Single command: 5 rounds + 3 unseen final puzzles
│   ├── server.py               # Optional static server for production build
│   ├── engine/
│   │   ├── news_fetcher.py     # Fetches & caches real dated RSS news (BBC, Guardian, NPR)
│   │   ├── extractor.py        # Extracts answers + easy/medium/hard clues per article
│   │   ├── grid_builder.py     # 9×9 connected 8-word crossword generator
│   │   ├── player.py           # Stateless 3-persona player (no answer leakage)
│   │   ├── creator.py          # Policy-driven creator & automatic updater
│   │   └── verifier.py         # Wrapper around root check_puzzle.py
│   ├── data/
│   │   ├── news_cache/         # Cached daily news JSON (YYYY-MM-DD.json)
│   │   └── policy_history/     # Policy snapshots before/after each round
│   └── output/
│       ├── round-1.json ... round-5.json
│       ├── final-1.json ... final-3.json   # Submission puzzle files (all PASS)
│       └── improvement_log.json            # Per-round scores & policy diffs
├── frontend/
│   ├── package.json            # React 19 + Vite + Tailwind CSS
│   ├── vite.config.js
│   ├── index.html
│   ├── public/output/          # Synced automatically by backend/run.py
│   └── src/
│       ├── App.jsx
│       ├── index.css
│       ├── main.jsx
│       ├── utils/crossword.js
│       └── components/
│           ├── CrosswordGrid.jsx
│           ├── ClueList.jsx
│           ├── ImprovementChart.jsx
│           └── PolicyLog.jsx
├── check_puzzle.py             # Official validator provided by dubdub
├── sample_puzzle.json          # Official sample format provided by dubdub
├── REPORT.md                   # One-page summary & reflection
└── README.md
```

---

## How to Run

### 1. Backend — run the 5-round loop + 3 unseen final puzzles
No third-party Python packages or API keys required (**Python 3.10+ stdlib only**).

```bash
python3 backend/run.py
```

This generates `backend/output/*.json`, validates every puzzle with `check_puzzle.py`, and automatically syncs the JSON files to `frontend/public/output/`.

Pass `--refresh` to re-fetch live RSS feeds first.

### 2. Verify submission puzzle files

```bash
python3 check_puzzle.py backend/output/final-1.json backend/output/final-2.json backend/output/final-3.json
```

### 3. Frontend — React + Tailwind CSS UI

```bash
cd frontend
npm install
npm run dev
```

Open the URL printed by Vite (usually `http://localhost:5173`).

For production build:
```bash
cd frontend
npm run build
```

---

## Deploy Frontend (Vercel / Netlify)

1. Push the repo to GitHub.
2. Import the repo into **Vercel** or **Netlify**.
3. Set **Root Directory** to `frontend`.
4. Build Command: `npm run build` · Output Directory: `dist`.
5. Click **Deploy**!
