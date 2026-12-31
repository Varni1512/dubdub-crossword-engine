"""Wrapper around the official check_puzzle.py validator."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import check_puzzle  # noqa: E402


def verify_puzzle(puzzle: dict) -> List[str]:
    """Return list of validation errors (empty list means PASS)."""
    return check_puzzle.check(puzzle)
