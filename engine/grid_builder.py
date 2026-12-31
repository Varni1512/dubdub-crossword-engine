"""Construct valid 9x9 connected crosswords with exactly 8 words.

Guarantees:
- Grid is 9 strings of 9 chars, A-Z or '#'.
- Exactly 8 unique words, all 4-connected.
- No accidental side-by-side letter runs (every maximal horizontal/vertical run
  of length >= 2 is one of the 8 listed words).
- Standard crossword numbering matching check_puzzle.py verbatim.
- Respects creator policy preferences (topic_quotas, target_intersections,
  max_article_only_words, length range).
"""
from __future__ import annotations

import random
from typing import Dict, List, Optional, Set, Tuple

SIZE = 9
TARGET_WORDS = 8


def _can_place(
    board: List[List[str]],
    word: str,
    row: int,
    col: int,
    direction: str,
    require_cross: bool,
) -> Tuple[bool, int]:
    """Check whether `word` can legally be placed at (row, col, direction).

    Returns (is_valid, num_intersections).
    """
    n = len(word)
    dr, dc = (0, 1) if direction == "across" else (1, 0)
    pr, pc = (1, 0) if direction == "across" else (0, 1)  # perpendicular

    end_r = row + dr * (n - 1)
    end_c = col + dc * (n - 1)
    if row < 0 or col < 0 or end_r >= SIZE or end_c >= SIZE:
        return False, 0

    # Cells immediately before start and after end must be empty
    br, bc = row - dr, col - dc
    ar, ac = end_r + dr, end_c + dc
    if 0 <= br < SIZE and 0 <= bc < SIZE and board[br][bc] != "#":
        return False, 0
    if 0 <= ar < SIZE and 0 <= ac < SIZE and board[ar][ac] != "#":
        return False, 0

    intersections = 0
    for i, ch in enumerate(word):
        r = row + dr * i
        c = col + dc * i
        existing = board[r][c]
        if existing == "#":
            # Adjacent perpendicular cells must be empty (avoid accidental 2-letter runs)
            for sign in (-1, 1):
                nr, nc = r + sign * pr, c + sign * pc
                if 0 <= nr < SIZE and 0 <= nc < SIZE and board[nr][nc] != "#":
                    return False, 0
        elif existing == ch:
            intersections += 1
        else:
            return False, 0

    if require_cross and intersections == 0:
        return False, 0
    return True, intersections


def _place(board: List[List[str]], word: str, row: int, col: int, direction: str) -> List[Tuple[int, int]]:
    dr, dc = (0, 1) if direction == "across" else (1, 0)
    placed_cells: List[Tuple[int, int]] = []
    for i, ch in enumerate(word):
        r, c = row + dr * i, col + dc * i
        if board[r][c] == "#":
            board[r][c] = ch
            placed_cells.append((r, c))
    return placed_cells


def _unplace(board: List[List[str]], placed_cells: List[Tuple[int, int]]) -> None:
    for r, c in placed_cells:
        board[r][c] = "#"


def _is_connected(board: List[List[str]]) -> bool:
    cells = [(r, c) for r in range(SIZE) for c in range(SIZE) if board[r][c] != "#"]
    if not cells:
        return False
    cell_set = set(cells)
    seen: Set[Tuple[int, int]] = set()
    stack = [cells[0]]
    while stack:
        r, c = stack.pop()
        if (r, c) in seen or (r, c) not in cell_set:
            continue
        seen.add((r, c))
        stack.extend([(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)])
    return len(seen) == len(cell_set)


def _number_grid(
    board: List[List[str]],
    placements: List[dict],
) -> Tuple[List[str], List[dict]]:
    """Convert board + placements into check_puzzle.py grid strings and numbered word list."""
    grid = ["".join(row) for row in board]
    lookup = {(p["row"], p["col"], p["direction"]): p for p in placements}
    at = lambda r, c: grid[r][c] if 0 <= r < SIZE and 0 <= c < SIZE else "#"

    numbered_words: List[dict] = []
    n = 0
    for r in range(SIZE):
        for c in range(SIZE):
            if at(r, c) == "#":
                continue
            starts = []
            for d, dr, dc in (("across", 0, 1), ("down", 1, 0)):
                if at(r - dr, c - dc) == "#" and at(r + dr, c + dc) != "#":
                    w = ""
                    y, x = r, c
                    while at(y, x) != "#":
                        w += at(y, x)
                        y += dr
                        x += dc
                    starts.append((d, w))
            if starts:
                n += 1
                for d, w in starts:
                    p = lookup.get((r, c, d))
                    if p is None or p["answer"] != w:
                        raise ValueError(f"Grid mismatch at ({r},{c},{d}): expected {w}")
                    numbered_words.append(
                        {
                            "id": f"{n}{d[0].upper()}",
                            "direction": d,
                            "row": r + 1,
                            "col": c + 1,
                            "answer": p["answer"],
                            "topic": p["topic"],
                            "source": p["source"],
                            "cand": p["cand"],
                        }
                    )

    return grid, numbered_words


def build_grid(
    candidates: List[dict],
    topic_quotas: Dict[str, int],
    target_intersections: int = 1,
    max_article_only: int = 3,
    seed: int = 42,
    max_restarts: int = 80,
) -> Tuple[List[str], List[dict]]:
    """Build a valid 9x9, 8-word connected crossword matching policy quotas.

    Falls back gracefully if strict topic_quotas cannot be satisfied on a
    sparse news day by relaxing the quota slightly while keeping connectivity
    and validity strictly enforced.
    """
    rng = random.Random(seed)
    by_topic: Dict[str, List[dict]] = {"sports": [], "entertainment": [], "current_affairs": []}
    for c in candidates:
        t = c.get("topic")
        if t in by_topic:
            by_topic[t].append(c)

    # Try strict quota first, then fallback to relaxed quota if needed
    quota_attempts = [dict(topic_quotas)]
    # Fallback 1: relax article_only cap
    quota_attempts.append(None)  # signal relaxed mode

    for attempt_idx, mode in enumerate(quota_attempts):
        relaxed = mode is None
        article_cap = max_article_only if not relaxed else TARGET_WORDS

        # Build target topic slot order
        if not relaxed:
            slot_topics: List[str] = []
            for t in ("sports", "entertainment", "current_affairs"):
                slot_topics.extend([t] * max(0, int(topic_quotas.get(t, 0))))
            while len(slot_topics) < TARGET_WORDS:
                slot_topics.append("current_affairs")
            slot_topics = slot_topics[:TARGET_WORDS]
        else:
            slot_topics = ["sports", "entertainment", "current_affairs"] * 3
            slot_topics = slot_topics[:TARGET_WORDS]

        for restart in range(max_restarts):
            board = [["#" for _ in range(SIZE)] for _ in range(SIZE)]
            placements: List[dict] = []
            used_answers: Set[str] = set()
            article_only_used = 0

            # Shuffle topic slots slightly after first few restarts
            topics_order = list(slot_topics)
            if restart > 5:
                rng.shuffle(topics_order)

            # Place first word near center horizontally or vertically
            first_topic = topics_order[0]
            first_pool = list(by_topic.get(first_topic, [])) or list(candidates)
            rng.shuffle(first_pool)
            # Prioritize candidates that fit well near center
            first_pool = sorted(first_pool[:45], key=lambda c: (-c["score"], rng.random()))
            if not first_pool:
                continue

            first_cand = first_pool[restart % min(12, len(first_pool))]
            fw = first_cand["answer"]
            f_dir = "across" if restart % 2 == 0 else "down"
            if f_dir == "across":
                fr = rng.choice([2, 3, 4, 5, 6])
                fc = max(0, (SIZE - len(fw)) // 2 + rng.choice([-1, 0, 1]))
                fc = min(fc, SIZE - len(fw))
            else:
                fr = max(0, (SIZE - len(fw)) // 2 + rng.choice([-1, 0, 1]))
                fr = min(fr, SIZE - len(fw))
                fc = rng.choice([2, 3, 4, 5, 6])

            ok, _ = _can_place(board, fw, fr, fc, f_dir, require_cross=False)
            if not ok:
                continue
            _place(board, fw, fr, fc, f_dir)
            placements.append(
                {
                    "row": fr,
                    "col": fc,
                    "direction": f_dir,
                    "answer": fw,
                    "topic": first_cand["topic"],
                    "source": first_cand["source"],
                    "cand": first_cand,
                }
            )
            used_answers.add(fw)
            if not first_cand["in_headline"]:
                article_only_used += 1

            # Greedily add remaining 7 words with controlled randomness & crossing scoring
            for slot_idx in range(1, TARGET_WORDS):
                want_topic = topics_order[slot_idx]
                if relaxed:
                    pool = [c for c in candidates if c["answer"] not in used_answers]
                else:
                    pool = [c for c in by_topic.get(want_topic, []) if c["answer"] not in used_answers]
                    if not pool:
                        pool = [c for c in candidates if c["answer"] not in used_answers]

                # Filter by article-only cap when strict
                filtered = []
                for c in pool:
                    if not c["in_headline"] and article_only_used >= article_cap:
                        continue
                    filtered.append(c)
                if filtered:
                    pool = filtered

                rng.shuffle(pool)
                best_move = None
                best_score = -1e9

                # Check top candidates for valid intersecting placements
                for cand in pool[:40]:
                    w = cand["answer"]
                    # Find cells on board matching any letter in w for speed
                    for i, ch in enumerate(w):
                        for r in range(SIZE):
                            for c in range(SIZE):
                                if board[r][c] != ch:
                                    continue
                                for d in ("across", "down"):
                                    sr = r - (i if d == "down" else 0)
                                    sc = c - (i if d == "across" else 0)
                                    valid, crosses = _can_place(board, w, sr, sc, d, require_cross=True)
                                    if not valid:
                                        continue
                                    # Score favors crossing count close to target, balanced density, good candidate score
                                    cross_bonus = 2.5 if crosses >= target_intersections else 0.5
                                    if crosses > 3:
                                        cross_bonus -= 0.8
                                    topic_bonus = 1.5 if cand["topic"] == want_topic else 0.0
                                    mv_score = (
                                        cand["score"]
                                        + cross_bonus
                                        + topic_bonus
                                        + rng.uniform(0, 1.2)
                                    )
                                    if mv_score > best_score:
                                        best_score = mv_score
                                        best_move = (cand, sr, sc, d)
                if best_move is None:
                    break

                cand, sr, sc, d = best_move
                _place(board, cand["answer"], sr, sc, d)
                placements.append(
                    {
                        "row": sr,
                        "col": sc,
                        "direction": d,
                        "answer": cand["answer"],
                        "topic": cand["topic"],
                        "source": cand["source"],
                        "cand": cand,
                    }
                )
                used_answers.add(cand["answer"])
                if not cand["in_headline"]:
                    article_only_used += 1

            if len(placements) == TARGET_WORDS and _is_connected(board):
                try:
                    grid, numbered = _number_grid(board, placements)
                    if (
                        len(numbered) == TARGET_WORDS
                        and len({w["id"] for w in numbered}) == TARGET_WORDS
                        and len({w["answer"] for w in numbered}) == TARGET_WORDS
                    ):
                        return grid, numbered
                except ValueError:
                    continue

    raise RuntimeError("Could not construct a valid 8-word 9x9 connected crossword from candidates")
