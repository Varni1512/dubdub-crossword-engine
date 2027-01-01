import json
import os
import subprocess
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from engine.groq_client import get_groq_model, is_groq_enabled

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "output"

app = FastAPI(title="News Crossword Engine API")

allowed_origins = os.environ.get("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in allowed_origins if o.strip()],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "groq_enabled": is_groq_enabled(),
        "model": get_groq_model() if is_groq_enabled() else None,
    }


@app.get("/api/log")
def get_log():
    path = OUTPUT_DIR / "improvement_log.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="improvement_log.json not found. Run POST /api/run first.")
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/puzzles")
def list_puzzles():
    puzzles = {}
    for p in sorted(OUTPUT_DIR.glob("*.json")):
        if p.name == "improvement_log.json":
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        puzzles[data.get("puzzle_id", p.stem)] = data
    return puzzles


@app.get("/api/puzzles/{puzzle_id}")
def get_puzzle(puzzle_id: str):
    path = OUTPUT_DIR / f"{puzzle_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Puzzle {puzzle_id} not found.")
    return json.loads(path.read_text(encoding="utf-8"))


@app.post("/api/run")
def run_engine(refresh: bool = False):
    cmd = [sys.executable, str(ROOT / "run.py")]
    if refresh:
        cmd.append("--refresh")
    proc = subprocess.run(cmd, cwd=str(ROOT.parent), capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        raise HTTPException(
            status_code=500,
            detail={"message": "Engine run failed", "stdout": proc.stdout[-1500:], "stderr": proc.stderr[-1500:]},
        )
    return {
        "status": "ok",
        "groq_enabled": is_groq_enabled(),
        "model": get_groq_model() if is_groq_enabled() else None,
        "output": proc.stdout[-2000:],
    }
