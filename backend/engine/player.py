from __future__ import annotations

import json
import math
import re
from typing import Dict, List, Set, Tuple

from .groq_client import chat_json, is_groq_enabled

WORD_RE = re.compile(r"\b[A-Za-z]+\b")
TOKEN_RE = re.compile(r"[a-z]+")

PERSONA_CONFIG: Dict[str, Dict] = {
    "sports_fan": {
        "topic": "sports",
        "miss_limit": 3,
        "confidence_threshold": 0.42,
        "article_boost": 0.22,
        "headline_only_penalty": 0.16,
    },
    "entertainment_fan": {
        "topic": "entertainment",
        "miss_limit": 4,
        "confidence_threshold": 0.40,
        "article_boost": 0.20,
        "headline_only_penalty": 0.14,
    },
    "current_affairs_fan": {
        "topic": "current_affairs",
        "miss_limit": 6,
        "confidence_threshold": 0.38,
        "article_boost": 0.18,
        "headline_only_penalty": 0.12,
    },
}

STOP_TOKENS: Set[str] = {
    "the", "and", "for", "with", "from", "that", "this", "have", "will", "into",
    "over", "after", "about", "what", "when", "where", "which", "while", "more",
    "most", "some", "such", "than", "then", "them", "they", "their", "there",
    "were", "been", "being", "also", "just", "like", "very", "your", "ours",
    "are", "was", "not", "but", "can", "all", "its", "has", "had", "out", "new",
    "one", "two", "now", "say", "says", "who", "how", "why", "off", "yet",
}


def _tokens(text: str) -> Set[str]:
    return {t for t in TOKEN_RE.findall(text.lower()) if len(t) >= 3 and t not in STOP_TOKENS}


def _word_cells(word_view: dict) -> List[Tuple[int, int]]:
    r0 = word_view["row"] - 1
    c0 = word_view["col"] - 1
    dr, dc = (0, 1) if word_view["direction"] == "across" else (1, 0)
    return [(r0 + dr * i, c0 + dc * i) for i in range(word_view["length"])]


def _matches_pattern(candidate: str, pattern: List[str]) -> bool:
    if len(candidate) != len(pattern):
        return False
    for ch, p in zip(candidate, pattern):
        if p != "_" and p != ch:
            return False
    return True


def _context_overlap(clue: str, evidence_text: str, word: str) -> float:
    """Measure how strongly the clue's non-blank tokens match evidence around `word`."""
    clue_toks = _tokens(clue.replace("_____", " "))
    if not clue_toks:
        return 0.0

    # Local window around occurrences of `word` in evidence
    hits = []
    for m in re.finditer(rf"\b{re.escape(word)}(?:s|es|ed|ing|'s)?\b", evidence_text, re.I):
        lo = max(0, m.start() - 100)
        hi = min(len(evidence_text), m.end() + 100)
        hits.append(evidence_text[lo:hi])

    if not hits:
        return 0.0

    best = 0.0
    for window in hits:
        win_toks = _tokens(window) - {word.lower()}
        if not win_toks:
            continue
        inter = len(clue_toks & win_toks)
        recall = inter / len(clue_toks)
        best = max(best, recall)
    return best


def _clue_specificity(clue: str) -> float:
    """Estimate clue clarity purely from the clue string (no hidden labels).

    Short, heavily truncated clues ('...' or very few content words) are harder
    to disambiguate than full sentence clues.
    """
    toks = _tokens(clue.replace("_____", " "))
    has_ellipsis = "..." in clue
    has_blank = "_____" in clue
    base = min(1.0, len(toks) / 7.5)
    if has_ellipsis:
        base *= 0.72
    if not has_blank:
        base *= 0.65
    return base


def _score_word_attempt(
    word_view: dict,
    known_board: Dict[Tuple[int, int], str],
    persona_cfg: dict,
) -> Tuple[str, float]:
    """Return (best_guess_or_empty, confidence) without ever seeing the answer."""
    on_topic = word_view["topic"] == persona_cfg["topic"]
    headline = word_view["headline"]
    # Strictly enforce persona reading rule:
    # on-topic reads full article text; off-topic reads headline ONLY.
    evidence = word_view["article_text"] if on_topic else headline
    clue = word_view["clue"]
    length = word_view["length"]
    cells = _word_cells(word_view)
    pattern = [known_board.get(cell, "_") for cell in cells]
    known_crossings = sum(1 for p in pattern if p != "_")

    # Extract all candidate words matching exact length & crossing pattern
    raw_candidates = WORD_RE.findall(evidence)
    seen: Set[str] = set()
    candidates: List[str] = []
    for rc in raw_candidates:
        up = rc.upper()
        if len(up) != length or up in seen:
            continue
        if up.lower() in STOP_TOKENS:
            continue
        seen.add(up)
        if _matches_pattern(up, pattern):
            candidates.append(up)

    clue_spec = _clue_specificity(clue)

    if not candidates:
        # Candidate not present in headline (common for off-topic body-only words!)
        # Player cannot solve it from headline alone unless many crossing letters exist.
        return "", 0.05 + 0.05 * known_crossings

    scored: List[Tuple[float, str]] = []
    clue_toks = _tokens(clue.replace("_____", " "))
    for cand in candidates:
        # Skip words that literally appear inside the clue text (crossword rule!)
        if cand.lower() in clue_toks:
            continue
        overlap = _context_overlap(clue, evidence, cand)
        # Disambiguation bonus when fewer candidates match pattern & length
        ambiguity_penalty = 0.08 * math.log2(max(1, len(candidates)))
        crossing_bonus = min(0.32, 0.14 * known_crossings)
        domain_adj = persona_cfg["article_boost"] if on_topic else -persona_cfg["headline_only_penalty"]

        conf = (
            0.34 * overlap
            + 0.24 * clue_spec
            + crossing_bonus
            + domain_adj
            - ambiguity_penalty
        )
        # Clamp to [0, 0.99]
        conf = max(0.0, min(0.99, conf))
        scored.append((conf, cand))

    if not scored:
        return "", 0.08

    scored.sort(key=lambda x: x[0], reverse=True)
    best_conf, best_guess = scored[0]

    # Small gap penalty if runner-up is almost tied
    if len(scored) >= 2:
        gap = best_conf - scored[1][0]
        if gap < 0.05:
            best_conf -= 0.07

    return best_guess, max(0.0, min(0.99, best_conf))


def _llm_plan_puzzle(
    persona: str,
    cfg: dict,
    sanitized_words: List[dict],
) -> List[Tuple[str, str]] | None:
    options = []
    for w in sanitized_words:
        on_topic = w["topic"] == cfg["topic"]
        evidence = w["article_text"][:320] if on_topic else w["headline"]
        options.append(
            {
                "id": w["id"],
                "topic": w["topic"],
                "length": w["length"],
                "clue": w["clue"],
                "reading_mode": "full_article" if on_topic else "headline_only",
                "news_text": evidence,
            }
        )

    persona_desc = {
        "sports_fan": "an avid sports fan (reads full sports articles, only headlines for everything else)",
        "entertainment_fan": "a film/music/celebrity fan (reads full entertainment articles, only headlines for everything else)",
        "current_affairs_fan": "a politics/business/tech reader (reads full current affairs articles, only headlines for everything else)",
    }[persona]

    system_prompt = (
        f"You are playing an 8-word news crossword as {persona_desc}. "
        "Order ALL 8 words from most confident to least confident and give your best guess "
        "for each word using ONLY the provided clue, length, and news_text. "
        "Important: if a word is headline_only and you genuinely cannot determine the exact word, "
        "leave guess as empty string \"\". "
        "Each non-empty guess MUST be uppercase A-Z matching the exact length. "
        "Return strict JSON: {\"attempts\": [{\"word\": \"<id>\", \"guess\": \"<WORD_OR_EMPTY>\"}]}"
    )
    user_prompt = json.dumps({"words": options}, ensure_ascii=False)
    res = chat_json(system_prompt, user_prompt, temperature=0.2, max_tokens=700)
    if not res or not isinstance(res.get("attempts"), list):
        return None

    valid_ids = {w["id"]: w for w in sanitized_words}
    seen: Set[str] = set()
    plan: List[Tuple[str, str]] = []
    for item in res["attempts"]:
        if not isinstance(item, dict):
            continue
        wid = str(item.get("word", "")).strip()
        if wid not in valid_ids or wid in seen:
            continue
        seen.add(wid)
        guess = re.sub(r"[^A-Z]", "", str(item.get("guess", "")).upper())
        if guess and len(guess) != valid_ids[wid]["length"]:
            guess = ""
        plan.append((wid, guess))

    return plan if len(plan) >= 4 else None


def play_puzzle_as_persona(
    persona: str,
    sanitized_words: List[dict],
    answer_oracle_fn,
) -> dict:
    cfg = PERSONA_CONFIG[persona]
    miss_limit = cfg["miss_limit"]
    threshold = cfg["confidence_threshold"]
    use_llm = is_groq_enabled()

    if use_llm:
        plan = _llm_plan_puzzle(persona, cfg, sanitized_words)
        if plan is not None:
            planned_ids = {wid for wid, _ in plan}
            for w in sanitized_words:
                if w["id"] not in planned_ids:
                    plan.append((w["id"], ""))

            attempts: List[dict] = []
            streak = 0
            solved_count = 0
            for wid, guess in plan:
                if streak >= miss_limit:
                    break
                is_correct = answer_oracle_fn(wid, guess)
                attempts.append({"word": wid, "guess": guess})
                if is_correct:
                    streak = 0
                    solved_count += 1
                else:
                    streak += 1

            return {
                "persona": persona,
                "attempts": attempts,
                "gave_up": streak >= miss_limit,
                "words_solved": solved_count,
            }

    remaining = list(sanitized_words)
    known_board: Dict[Tuple[int, int], str] = {}
    attempts = []
    streak = 0
    solved_count = 0

    while remaining and streak < miss_limit:
        options = []
        for w in remaining:
            guess, conf = _score_word_attempt(w, known_board, cfg)
            on_topic_pref = 0.04 if w["topic"] == cfg["topic"] else 0.0
            options.append((conf + on_topic_pref, conf, guess, w))

        options.sort(key=lambda x: (x[0], x[1]), reverse=True)
        _, best_conf, best_guess, chosen = options[0]

        submitted = best_guess if (best_guess and best_conf >= threshold) else ""
        if submitted and best_conf < threshold - 0.08:
            submitted = ""

        remaining.remove(chosen)
        is_correct = answer_oracle_fn(chosen["id"], submitted)
        attempts.append({"word": chosen["id"], "guess": submitted})

        if is_correct:
            streak = 0
            solved_count += 1
            for cell, ch in zip(_word_cells(chosen), submitted):
                known_board[cell] = ch
        else:
            streak += 1

    return {
        "persona": persona,
        "attempts": attempts,
        "gave_up": streak >= miss_limit,
        "words_solved": solved_count,
    }


def play_all_personas(puzzle: dict, article_texts_by_word_id: Dict[str, str]) -> List[dict]:
    """Run all three stateless personas independently against the same puzzle."""
    answers = {w["id"]: w["answer"] for w in puzzle["words"]}
    sanitized_words = [
        {
            "id": w["id"],
            "direction": w["direction"],
            "row": w["row"],
            "col": w["col"],
            "length": len(w["answer"]),
            "clue": w["clue"],
            "topic": w["topic"],
            "headline": w["source"]["title"],
            "article_text": article_texts_by_word_id.get(w["id"], w["source"]["title"]),
        }
        for w in puzzle["words"]
    ]

    def oracle(word_id: str, guess: str) -> bool:
        return bool(guess) and guess == answers[word_id]

    return [
        play_puzzle_as_persona(p, sanitized_words, oracle)
        for p in ("sports_fan", "entertainment_fan", "current_affairs_fan")
    ]
