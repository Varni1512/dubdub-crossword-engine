"""Single-command runner for the Self-Improving News Crossword Engine.

Usage:
    python3 run.py            # uses cached news (fetches once if cache is empty)
    python3 run.py --refresh  # force re-fetch RSS feeds before running

What it does automatically (zero manual intervention between rounds):
1. Loads 8 distinct days of real news (5 training days + 3 unseen final days
   ending on the day before today, e.g. 2026-12-30).
2. Runs 5 self-improvement rounds:
     - Creator generates puzzle from that day's news using its current policy.
     - Stateless PlayerAgent plays the puzzle as all 3 personas independently.
     - Official check_puzzle.py validates the puzzle.
     - Creator reads the play logs, diagnoses errors, and updates its own policy.
3. Saves the learned policy and runs it untouched on 3 unseen days:
     output/final-1.json, output/final-2.json, output/final-3.json
4. Writes output/improvement_log.json with per-round solves, policy diffs,
   and final unseen evaluation results.
"""
from __future__ import annotations

import argparse
import json
import sys
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
OUTPUT_DIR = ROOT / "output"
POLICY_DIR = ROOT / "data" / "policy_history"
FRONTEND_PUBLIC_OUTPUT = REPO_ROOT / "frontend" / "public" / "output"

from engine.creator import CreatorAgent, CreatorPolicy
from engine.extractor import extract_candidates
from engine.news_fetcher import cache_feeds, load_news_for_date, summarize_cache
from engine.player import play_all_personas
from engine.verifier import verify_puzzle


def _select_dates(yesterday_str: str) -> Tuple[List[str], List[str]]:
    """Select 5 training dates + 3 unseen final dates (ending at yesterday_str)."""
    summary = summarize_cache()
    eligible = []
    for d, counts in sorted(summary.items()):
        if d > yesterday_str:
            continue
        total = sum(counts.values())
        if total >= 10:
            eligible.append(d)

    if len(eligible) < 8:
        raise RuntimeError(
            f"Need at least 8 days of cached news on/before {yesterday_str}; found {len(eligible)}: {eligible}"
        )

    # Last 3 eligible dates (including yesterday_str if present) are the unseen final run
    selected = eligible[-8:]
    train_dates = selected[:5]
    final_dates = selected[5:]
    return train_dates, final_dates


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _print_row(label: str, news_date: str, plays: List[dict], ok: bool) -> None:
    s = {p["persona"]: p for p in plays}
    parts = []
    for who, short in (
        ("sports_fan", "Sports"),
        ("entertainment_fan", "Ent"),
        ("current_affairs_fan", "CA"),
    ):
        g = " (GAVE UP)" if s[who]["gave_up"] else ""
        parts.append(f"{short}: {s[who]['words_solved']}/8{g}")
    status = "PASS" if ok else "FAIL"
    print(f"  [{status}] {label:8s} ({news_date}) | " + " | ".join(parts))


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the self-improving crossword engine.")
    parser.add_argument("--refresh", action="store_true", help="Re-fetch live RSS feeds first")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    POLICY_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Fetch/load real news cache
    print("== Step 1: Loading real news feeds ==")
    cache_feeds(force=args.refresh)
    yesterday_str = (datetime.now().date() - timedelta(days=1)).isoformat()
    train_dates, final_dates = _select_dates(yesterday_str)
    print(f"  Training rounds (5 days): {train_dates}")
    print(f"  Unseen final run (3 days): {final_dates}\n")

    # 2. Initialize Creator with deliberately imbalanced starting policy
    creator = CreatorAgent(CreatorPolicy())
    _write_json(POLICY_DIR / "policy_initial.json", creator.policy.to_dict())

    improvement_log = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "target_band": {"min": 5, "max": 6, "total_words": 8},
        "training_dates": train_dates,
        "final_dates": final_dates,
        "initial_policy": creator.policy.to_dict(),
        "rounds": [],
        "final_run": [],
    }

    # 3. Run 5 self-improvement rounds automatically
    print("== Step 2: Running 5 self-improvement rounds ==")
    all_ok = True
    for idx, news_date in enumerate(train_dates, start=1):
        articles = load_news_for_date(news_date)
        puzzle_id = f"round-{idx}"
        puzzle, article_texts = creator.create_puzzle(
            puzzle_id=puzzle_id,
            news_date=news_date,
            articles=articles,
            seed=100 + idx * 17,
        )
        plays = play_all_personas(puzzle, article_texts)
        puzzle["plays"] = plays

        errs = verify_puzzle(puzzle)
        ok = len(errs) == 0
        all_ok = all_ok and ok

        _write_json(OUTPUT_DIR / f"round-{idx}.json", puzzle)
        _print_row(puzzle_id, news_date, plays, ok)
        if errs:
            for e in errs:
                print(f"      ERR: {e}")

        # Creator reads play logs, diagnoses errors, and updates its own policy
        entry = creator.improve(puzzle, plays, round_num=idx)
        entry["verification_pass"] = ok
        improvement_log["rounds"].append(entry)
        _write_json(POLICY_DIR / f"policy_after_round_{idx}.json", creator.policy.to_dict())

        for ch in entry["changes"]:
            print(f"      -> {ch}")

    # 4. Run final learned creator (frozen policy) on 3 unseen days
    print("\n== Step 3: Running final learned creator on 3 unseen days ==")
    final_policy = creator.policy.to_dict()
    improvement_log["final_policy"] = final_policy
    _write_json(POLICY_DIR / "policy_final.json", final_policy)

    for idx, news_date in enumerate(final_dates, start=1):
        articles = load_news_for_date(news_date)
        puzzle_id = f"final-{idx}"
        puzzle, article_texts = creator.create_puzzle(
            puzzle_id=puzzle_id,
            news_date=news_date,
            articles=articles,
            seed=500 + idx * 31,
        )
        plays = play_all_personas(puzzle, article_texts)
        puzzle["plays"] = plays

        errs = verify_puzzle(puzzle)
        ok = len(errs) == 0
        all_ok = all_ok and ok

        _write_json(OUTPUT_DIR / f"final-{idx}.json", puzzle)
        _print_row(puzzle_id, news_date, plays, ok)
        if errs:
            for e in errs:
                print(f"      ERR: {e}")

        analysis = creator.analyze_round(puzzle, plays)
        improvement_log["final_run"].append(
            {
                "puzzle_id": puzzle_id,
                "news_date": news_date,
                "verification_pass": ok,
                "topic_counts": analysis["topic_counts"],
                "persona_results": analysis["persona_stats"],
                "in_target_count": sum(
                    1 for s in analysis["persona_stats"].values() if s["status"] == "on_target"
                ),
            }
        )

    _write_json(OUTPUT_DIR / "improvement_log.json", improvement_log)
    # Sync generated JSON files to frontend/public/output for the React app
    FRONTEND_PUBLIC_OUTPUT.mkdir(parents=True, exist_ok=True)
    for json_file in OUTPUT_DIR.glob("*.json"):
        shutil.copy2(json_file, FRONTEND_PUBLIC_OUTPUT / json_file.name)
    print(f"\nSaved outputs to {OUTPUT_DIR}/ (synced to frontend/public/output/)")
    print(f"Overall check_puzzle.py status: {'ALL PASS' if all_ok else 'SOME FAILED'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
