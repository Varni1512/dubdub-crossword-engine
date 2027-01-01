# Self-Improving News Crossword Engine

A two-agent AI news crossword engine built for the **dubdub AI Engineer (Intern - Content Engine)** assignment. Powered by **Groq LLM (`openai/gpt-oss-20b`)** with automatic local heuristic fallback when no API key is present or offline.

Organized cleanly into:
- **`backend/`** — Python engine + FastAPI server + real RSS news fetcher + Groq LLM integration
- **`frontend/`** — React 19 + Vite + Tailwind CSS v4 interactive crossword UI

---

## Project Structure

```
.
├── backend/
│   ├── api.py                  # FastAPI server (CORS enabled, connects to frontend)
│   ├── run.py                  # Single command: 5 rounds + 3 unseen final puzzles
│   ├── server.py               # Optional static server for production build
│   ├── requirements.txt        # fastapi, uvicorn
│   ├── .env.example            # Copy to .env and add GROQ_API_KEY
│   ├── engine/
│   │   ├── groq_client.py      # Groq chat-completions client (retries + JSON parsing)
│   │   ├── news_fetcher.py     # Fetches & caches real dated RSS news (BBC, Guardian, NPR)
│   │   ├── extractor.py        # Extracts answers + tiered clues + spoiler checks
│   │   ├── grid_builder.py     # 9×9 connected 8-word crossword generator
│   │   ├── player.py           # Stateless 3-persona player (Groq LLM + fallback)
│   │   ├── creator.py          # Policy-driven creator & LLM self-improvement updater
│   │   └── verifier.py         # Wrapper around root check_puzzle.py
│   ├── data/
│   │   ├── news_cache/         # Cached daily news JSON (YYYY-MM-DD.json)
│   │   └── policy_history/     # Policy snapshots before/after each round
│   └── output/
│       ├── round-1.json ... round-5.json
│       ├── final-1.json ... final-3.json   # Submission puzzle files (all PASS)
│       └── improvement_log.json            # Per-round scores, reasons & policy diffs
├── frontend/
│   ├── package.json            # React 19 + Vite + Tailwind CSS v4
│   ├── vite.config.js
│   ├── index.html
│   ├── .env.example            # Copy to .env and set VITE_API_URL
│   ├── public/output/          # Synced automatically by backend/run.py
│   └── src/
│       ├── App.jsx             # Clean orchestrator
│       ├── hooks/
│       │   └── useCrosswordData.js   # Live API (VITE_API_URL) with static fallback
│       ├── utils/crossword.js
│       └── components/
│           ├── Header.jsx
│           ├── PuzzleBoardPanel.jsx
│           ├── CrosswordGrid.jsx
│           ├── PersonaPanel.jsx
│           ├── ClueList.jsx
│           ├── ImprovementChart.jsx
│           └── PolicyLog.jsx
├── check_puzzle.py             # Official validator provided by dubdub
├── sample_puzzle.json          # Official sample format provided by dubdub
├── REPORT.md                   # One-page summary & reflection
└── README.md
```

---

## How to Run Locally

### 1. Configure Groq API key (optional — falls back cleanly if unset)

```bash
cp backend/.env.example backend/.env
# Add your GROQ_API_KEY in backend/.env
```

*(Never commit `backend/.env` — it is already in `.gitignore`.)*

### 2. Run the 5-round self-improvement loop + 3 unseen final puzzles

```bash
python3 backend/run.py
```

Generates all puzzles in `backend/output/`, validates each with `check_puzzle.py`, and automatically syncs JSON files to `frontend/public/output/`. Pass `--refresh` to fetch fresh live RSS feeds first.

### 3. Verify submission puzzle files

```bash
python3 check_puzzle.py backend/output/final-1.json backend/output/final-2.json backend/output/final-3.json
```

### 4. Run Backend API + React Frontend (2 terminals)

```bash
# Terminal 1 — FastAPI backend
cd backend
pip install -r requirements.txt
uvicorn api:app --reload --port 8000

# Terminal 2 — React + Tailwind frontend
cp frontend/.env.example frontend/.env
cd frontend
npm install
npm run dev
```

Frontend connects automatically to `VITE_API_URL` (e.g. `http://localhost:8000`). If the backend is not running or `VITE_API_URL` is unset, it falls back seamlessly to the static snapshot in `frontend/public/output/`.

---

## API Endpoints (`backend/api.py`)

- `GET /api/health` — server status, whether Groq LLM is enabled, and active model
- `GET /api/log` — returns `improvement_log.json`
- `GET /api/puzzles` — returns all generated puzzles keyed by `puzzle_id`
- `GET /api/puzzles/{puzzle_id}` — returns one puzzle
- `POST /api/run?refresh=false` — runs `backend/run.py` and regenerates outputs

---

## Deploy (Render + Vercel)

1. **Backend on Render:** Root Directory = `backend`, Build Command = `pip install -r requirements.txt`, Start Command = `uvicorn api:app --host 0.0.0.0 --port $PORT`, Env Vars = `GROQ_API_KEY`, `GROQ_MODEL=openai/gpt-oss-20b`, `CORS_ORIGINS=*`.
2. **Frontend on Vercel:** Root Directory = `frontend`, Build Command = `npm run build`, Output Directory = `dist`, Env Var = `VITE_API_URL=<your Render URL>`.
