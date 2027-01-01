from __future__ import annotations

import copy
import json
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Tuple

from .extractor import _contains_answer, extract_candidates
from .grid_builder import build_grid
from .groq_client import chat_json, get_groq_model, is_groq_enabled
from .verifier import verify_puzzle

TOPICS = ("sports", "entertainment", "current_affairs")
PERSONA_TOPIC = {
    "sports_fan": "sports",
    "entertainment_fan": "entertainment",
    "current_affairs_fan": "current_affairs",
}
TARGET_MIN = 5
TARGET_MAX = 6


@dataclass
class CreatorPolicy:
    topic_quotas: Dict[str, int] = field(
        default_factory=lambda: {"sports": 1, "entertainment": 2, "current_affairs": 5}
    )
    clue_difficulty: Dict[str, float] = field(
        default_factory=lambda: {"sports": 0.72, "entertainment": 0.68, "current_affairs": 0.25}
    )
    max_article_only_words: int = 5
    target_intersections: int = 1
    min_len: int = 4
    max_len: int = 8

    def to_dict(self) -> dict:
        return copy.deepcopy(asdict(self))


def _pick_clue_tier(difficulty: float, in_headline: bool) -> Tuple[str, str]:
    """Map continuous difficulty [0, 1] to (tier_name, clue_key)."""
    if difficulty < 0.36:
        return "easy", "easy"
    if difficulty < 0.66:
        return "medium", "medium"
    return "hard", "hard"


def _clamp(v: float, lo: float = 0.05, hi: float = 0.95) -> float:
    return round(max(lo, min(hi, v)), 2)


class CreatorAgent:
    """Parameter-driven crossword creator that learns from persona play logs."""

    def __init__(self, policy: CreatorPolicy | None = None):
        self.policy = policy or CreatorPolicy()

    def create_puzzle(
        self,
        puzzle_id: str,
        news_date: str,
        articles: List[dict],
        seed: int = 42,
    ) -> Tuple[dict, Dict[str, str]]:
        """Build a valid 9x9, 8-word crossword using current learned policy.

        Returns (puzzle_dict_without_plays, article_texts_by_word_id).
        """
        candidates = extract_candidates(
            articles,
            min_len=self.policy.min_len,
            max_len=self.policy.max_len,
        )
        # Rank candidates slightly by policy preferences:
        # if difficulty is low, prefer headline-visible words; if high, allow body-only words.
        avg_diff = sum(self.policy.clue_difficulty.values()) / 3.0
        for c in candidates:
            if avg_diff < 0.45 and c["in_headline"]:
                c["score"] += 1.0
            elif avg_diff > 0.65 and not c["in_headline"]:
                c["score"] += 0.6

        grid, raw_words = build_grid(
            candidates=candidates,
            topic_quotas=self.policy.topic_quotas,
            target_intersections=self.policy.target_intersections,
            max_article_only=self.policy.max_article_only_words,
            seed=seed,
        )

        words_out: List[dict] = []
        article_texts: Dict[str, str] = {}
        for rw in raw_words:
            cand = rw["cand"]
            topic = rw["topic"]
            diff = self.policy.clue_difficulty.get(topic, 0.5)
            _, tier_key = _pick_clue_tier(diff, cand["in_headline"])
            clue = cand["clues"][tier_key]

            words_out.append(
                {
                    "id": rw["id"],
                    "direction": rw["direction"],
                    "row": rw["row"],
                    "col": rw["col"],
                    "answer": rw["answer"],
                    "clue": clue,
                    "topic": topic,
                    "source": rw["source"],
                }
            )
            article_texts[rw["id"]] = cand["article_text"]

        if is_groq_enabled():
            self._rewrite_clues_with_groq(words_out, article_texts)

        puzzle = {
            "puzzle_id": puzzle_id,
            "news_date": news_date,
            "grid": grid,
            "words": words_out,
            "plays": [],
        }
        return puzzle, article_texts

    def _rewrite_clues_with_groq(
        self,
        words_out: List[dict],
        article_texts: Dict[str, str],
    ) -> None:
        items = []
        for w in words_out:
            diff = self.policy.clue_difficulty.get(w["topic"], 0.5)
            tier, _ = _pick_clue_tier(diff, True)
            items.append(
                {
                    "id": w["id"],
                    "answer": w["answer"],
                    "length": len(w["answer"]),
                    "topic": w["topic"],
                    "difficulty": tier,
                    "article": article_texts.get(w["id"], w["source"]["title"])[:320],
                }
            )

        system_prompt = (
            "You are a senior newspaper crossword editor. Write crisp, fun, accurate "
            "clues (max 14 words each) for the given daily news words. "
            "STRICT RULES: "
            "1) Never include the answer word or its stem inside the clue. "
            "2) Match requested difficulty: "
            "'easy' = direct factual hint solvable from a headline; "
            "'medium' = clear news-context definition without giving it away; "
            "'hard' = clever, oblique angle using article detail. "
            "3) Return strict JSON: {\"clues\": {\"<id>\": \"<clue text>\"}}."
        )
        user_prompt = json.dumps({"words": items}, ensure_ascii=False)
        res = chat_json(system_prompt, user_prompt, temperature=0.45, max_tokens=700)
        if not res or not isinstance(res.get("clues"), dict):
            return

        clue_map = res["clues"]
        for w in words_out:
            new_clue = clue_map.get(w["id"])
            if not isinstance(new_clue, str):
                continue
            cleaned = new_clue.strip().strip('"')
            if len(cleaned) < 10 or len(cleaned) > 160:
                continue
            if _contains_answer(cleaned, w["answer"]):
                continue
            w["clue"] = cleaned

    def analyze_round(self, puzzle: dict, plays: List[dict]) -> dict:
        """Summarize how each persona performed on a puzzle (read-only analysis)."""
        word_map = {w["id"]: w for w in puzzle["words"]}
        topic_counts = {t: 0 for t in TOPICS}
        for w in puzzle["words"]:
            if w["topic"] in topic_counts:
                topic_counts[w["topic"]] += 1

        persona_stats: Dict[str, dict] = {}
        for play in plays:
            who = play["persona"]
            own_topic = PERSONA_TOPIC[who]
            on_total = on_solved = off_total = off_solved = 0
            blank_count = wrong_count = 0
            for att in play["attempts"]:
                w = word_map[att["word"]]
                correct = att["guess"] == w["answer"]
                if not att["guess"]:
                    blank_count += 1
                elif not correct:
                    wrong_count += 1
                if w["topic"] == own_topic:
                    on_total += 1
                    if correct:
                        on_solved += 1
                else:
                    off_total += 1
                    if correct:
                        off_solved += 1

            solved = play["words_solved"]
            if solved < TARGET_MIN:
                status = "too_hard"
            elif solved > TARGET_MAX:
                status = "too_easy"
            else:
                status = "on_target"

            persona_stats[who] = {
                "words_solved": solved,
                "gave_up": play["gave_up"],
                "status": status,
                "on_topic_solved": on_solved,
                "on_topic_attempted": on_total,
                "off_topic_solved": off_solved,
                "off_topic_attempted": off_total,
                "blank_attempts": blank_count,
                "wrong_attempts": wrong_count,
            }

        return {
            "topic_counts": topic_counts,
            "persona_stats": persona_stats,
        }

    def improve(self, puzzle: dict, plays: List[dict], round_num: int) -> dict:
        """Update creator policy automatically using only persona play feedback."""
        before = self.policy.to_dict()
        analysis = self.analyze_round(puzzle, plays)
        stats = analysis["persona_stats"]
        if is_groq_enabled():
            llm_result = self._improve_with_groq(before, analysis, round_num)
            if llm_result is not None:
                return llm_result

        changes: List[str] = []

        # Track who is below/above target
        undershot = [p for p, s in stats.items() if s["words_solved"] < TARGET_MIN]
        overshot = [p for p, s in stats.items() if s["words_solved"] > TARGET_MAX]
        gave_up_personas = [p for p, s in stats.items() if s["gave_up"]]

        # 1. Rebalance topic quotas toward undershooting personas (preserving sum = 8)
        if undershot:
            # Sort most underserved first
            undershot_sorted = sorted(undershot, key=lambda p: stats[p]["words_solved"])
            for p in undershot_sorted:
                need_t = PERSONA_TOPIC[p]
                if self.policy.topic_quotas[need_t] >= 3:
                    continue
                # Pick donor topic: prefer overshooting persona's topic, else largest quota >= 3
                donor_candidates = sorted(
                    [t for t in TOPICS if t != need_t and self.policy.topic_quotas[t] >= 3],
                    key=lambda t: (
                        self.policy.topic_quotas[t],
                        max(
                            stats[per]["words_solved"]
                            for per, top in PERSONA_TOPIC.items()
                            if top == t
                        ),
                    ),
                    reverse=True,
                )
                if donor_candidates:
                    donor = donor_candidates[0]
                    self.policy.topic_quotas[donor] -= 1
                    self.policy.topic_quotas[need_t] += 1
                    changes.append(
                        f"Shifted 1 slot from {donor} to {need_t} because {p} solved "
                        f"only {stats[p]['words_solved']}/8 (target 5–6)."
                    )

        # 2. Adjust clue difficulty per topic (damped proportional controller to avoid overshoot)
        for p, s in stats.items():
            own_t = PERSONA_TOPIC[p]
            solved = s["words_solved"]
            old_d = self.policy.clue_difficulty[own_t]
            if solved < TARGET_MIN:
                gap = TARGET_MIN - solved
                step = min(0.14, 0.04 * gap + 0.03)
                self.policy.clue_difficulty[own_t] = _clamp(old_d - step, lo=0.20, hi=0.90)
                if self.policy.clue_difficulty[own_t] != old_d:
                    changes.append(
                        f"Lowered {own_t} clue_difficulty {old_d:.2f} → "
                        f"{self.policy.clue_difficulty[own_t]:.2f} (help {p}: {solved}/8)."
                    )
                if s["off_topic_solved"] <= 2 and solved <= 3:
                    for ot in TOPICS:
                        if ot == own_t:
                            continue
                        prev_ot = self.policy.clue_difficulty[ot]
                        new_ot = _clamp(prev_ot - 0.05, lo=0.20, hi=0.90)
                        if new_ot < prev_ot:
                            self.policy.clue_difficulty[ot] = new_ot
                            changes.append(
                                f"Lowered {ot} clue_difficulty {prev_ot:.2f} → "
                                f"{new_ot:.2f} so headline-only readers like {p} solve more cross-topic clues."
                            )
            elif solved > TARGET_MAX:
                gap = solved - TARGET_MAX
                step = min(0.16, 0.06 * gap + 0.04)
                self.policy.clue_difficulty[own_t] = _clamp(old_d + step, lo=0.20, hi=0.90)
                if self.policy.clue_difficulty[own_t] != old_d:
                    changes.append(
                        f"Raised {own_t} clue_difficulty {old_d:.2f} → "
                        f"{self.policy.clue_difficulty[own_t]:.2f} ({p} solved {solved}/8, too easy)."
                    )

        # 3. Adjust article-only word cap (key lever for headline-only vs full-article balance)
        avg_solved = sum(s["words_solved"] for s in stats.values()) / max(1, len(stats))
        if (gave_up_personas or avg_solved < 4.5) and self.policy.max_article_only_words > 2:
            old_cap = self.policy.max_article_only_words
            new_cap = max(2, old_cap - 1)
            self.policy.max_article_only_words = new_cap
            changes.append(
                f"Reduced max_article_only_words {old_cap} → {new_cap} "
                f"(avg={avg_solved:.1f}/8, gave_up={gave_up_personas}) so more answers appear in headlines."
            )
        elif avg_solved > 6.2 and self.policy.max_article_only_words < 5:
            old_cap = self.policy.max_article_only_words
            new_cap = old_cap + 1
            self.policy.max_article_only_words = new_cap
            changes.append(
                f"Increased max_article_only_words {old_cap} → {new_cap} "
                f"(avg={avg_solved:.1f}/8, too easy) to add deeper article-only clues."
            )

        # 4. Adjust crossing density when a low-patience persona gives up
        if "sports_fan" in gave_up_personas or "entertainment_fan" in gave_up_personas:
            if self.policy.target_intersections < 2:
                self.policy.target_intersections = 2
                changes.append(
                    "Raised target_intersections 1 → 2 to give crossing-letter hints "
                    "before low-patience personas hit their miss limit."
                )

        if not changes:
            changes.append(
                "All personas landed in the 5–6/8 target band; kept current policy unchanged."
            )

        after = self.policy.to_dict()
        return {
            "round": round_num,
            "puzzle_id": puzzle["puzzle_id"],
            "news_date": puzzle["news_date"],
            "topic_counts": analysis["topic_counts"],
            "persona_results": stats,
            "in_target_count": sum(1 for s in stats.values() if s["status"] == "on_target"),
            "changes": changes,
            "policy_before": before,
            "policy_after": after,
            "updated_by": "heuristic_controller",
        }

    def _improve_with_groq(
        self,
        before: dict,
        analysis: dict,
        round_num: int,
    ) -> dict | None:
        system_prompt = (
            "You are a self-improving crossword creator agent. "
            "After each round, three fixed personas play your 8-word puzzle. "
            "Goal: every persona solves 5 or 6 out of 8 words. Fewer than 5 is too hard; "
            "more than 6 is too easy. "
            "Given ONLY the play stats and current policy, return an updated policy JSON:\n"
            "{\n"
            '  "topic_quotas": {"sports": int, "entertainment": int, "current_affairs": int},\n'
            '  "clue_difficulty": {"sports": float, "entertainment": float, "current_affairs": float},\n'
            '  "max_article_only_words": int,\n'
            '  "target_intersections": int,\n'
            '  "reasons": ["short clear bullet explaining each change"]\n'
            "}\n"
            "Constraints: topic_quotas must sum to 8 (each 1..5), clue_difficulty in [0.20, 0.90], "
            "max_article_only_words in [1, 5], target_intersections in [1, 2]."
        )
        user_prompt = json.dumps(
            {
                "round": round_num,
                "current_policy": before,
                "topic_counts": analysis["topic_counts"],
                "persona_results": analysis["persona_stats"],
            },
            ensure_ascii=False,
        )
        res = chat_json(system_prompt, user_prompt, temperature=0.25, max_tokens=500)
        if not res:
            return None

        quotas = res.get("topic_quotas")
        diffs = res.get("clue_difficulty")
        reasons = res.get("reasons")
        if not isinstance(quotas, dict) or not isinstance(diffs, dict):
            return None

        try:
            q_clean = {t: max(1, min(5, int(quotas[t]))) for t in TOPICS}
            # Ensure quotas sum strictly to 8
            while sum(q_clean.values()) > 8:
                biggest = max(TOPICS, key=lambda t: q_clean[t])
                q_clean[biggest] -= 1
            while sum(q_clean.values()) < 8:
                smallest = min(TOPICS, key=lambda t: q_clean[t])
                q_clean[smallest] += 1

            d_clean = {t: _clamp(float(diffs[t]), lo=0.20, hi=0.90) for t in TOPICS}
            art_cap = max(1, min(5, int(res.get("max_article_only_words", self.policy.max_article_only_words))))
            cross = max(1, min(2, int(res.get("target_intersections", self.policy.target_intersections))))
        except Exception:
            return None

        self.policy.topic_quotas = q_clean
        self.policy.clue_difficulty = d_clean
        self.policy.max_article_only_words = art_cap
        self.policy.target_intersections = cross

        changes = [str(r).strip() for r in reasons if str(r).strip()] if isinstance(reasons, list) else []
        if not changes:
            changes = [f"Groq ({get_groq_model()}) updated policy based on Round {round_num} results."]

        return {
            "round": round_num,
            "puzzle_id": f"round-{round_num}",
            "news_date": analysis.get("news_date", ""),
            "topic_counts": analysis["topic_counts"],
            "persona_results": analysis["persona_stats"],
            "in_target_count": sum(1 for s in analysis["persona_stats"].values() if s["status"] == "on_target"),
            "changes": changes,
            "policy_before": before,
            "policy_after": self.policy.to_dict(),
            "updated_by": f"groq:{get_groq_model()}",
        }
