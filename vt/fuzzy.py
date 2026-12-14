"""Fuzzy near-match search used by the generator AND by pool_check.py (one definition, so the
threshold stated in the README is the one both use).

THRESHOLD = 0.80 on difflib.SequenceMatcher.ratio() (2*matches / total characters, 1.0 = identical),
compared case-insensitively. A target is a "near-match" of a piece of drive text if any run of the
same number of words (1 to 4 words) in some drive line scores >= THRESHOLD, or if any single drive
word scores >= THRESHOLD against the target's distinctive word (surname / first word of a company).
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

THRESHOLD = 0.80
_STRIP = ".,;:()\"'[]{}!?"


def words(line: str) -> list[str]:
    return [w.strip(_STRIP) for w in line.split() if w.strip(_STRIP)]


def ratio(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


class NGramIndex:
    """All 1..4-word runs of every drive line, by number of words, de-duplicated."""

    def __init__(self, lines: list[str], max_n: int = 4):
        self.by_n: dict[int, set[str]] = {n: set() for n in range(1, max_n + 1)}
        for ln in lines:
            ws = words(ln)
            for n in range(1, max_n + 1):
                for i in range(len(ws) - n + 1):
                    self.by_n[n].add(" ".join(ws[i:i + n]).lower())

    def best(self, target: str) -> tuple[float, str]:
        """Highest ratio between `target` and any same-word-count run in the drive."""
        t = target.lower()
        n = min(max(len(t.split()), 1), 4)
        best, which = 0.0, ""
        lt = len(t)
        for cand in self.by_n[n]:
            lc = len(cand)
            # ratio can never exceed 2*min/(lt+lc): skip candidates whose length alone rules out THRESHOLD
            if 2 * min(lt, lc) / (lt + lc) < THRESHOLD:
                continue
            sm = SequenceMatcher(None, t, cand)
            if sm.real_quick_ratio() < THRESHOLD or sm.quick_ratio() < THRESHOLD:
                continue
            r = sm.ratio()
            if r > best:
                best, which = r, cand
        return best, which

    def near(self, target: str) -> tuple[bool, float, str]:
        r, w = self.best(target)
        return r >= THRESHOLD, r, w
