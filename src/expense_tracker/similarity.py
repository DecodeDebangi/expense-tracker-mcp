"""Spots names that mean the same thing, so Claude can't quietly split totals across duplicates."""

import re
from difflib import SequenceMatcher

IGNORED_WORDS = {"and", "the", "of", "for"}
TYPO_RATIO = 0.85


def _words(name: str) -> frozenset[str]:
    words = re.findall(r"[a-z0-9]+", name.lower().replace("&", " and "))
    # Plurals are trimmed the same way on both sides, so "loans" and "loan" meet.
    return frozenset(
        word[:-1] if len(word) > 3 and word.endswith("s") else word
        for word in words
        if word not in IGNORED_WORDS
    )


def is_similar(name: str, existing: str) -> bool:
    """Same words in any order, one name's words inside the other's, or a likely typo."""
    new_words, old_words = _words(name), _words(existing)
    if not new_words or not old_words:
        return False
    if new_words <= old_words or old_words <= new_words:
        return True
    joined_new, joined_old = " ".join(sorted(new_words)), " ".join(sorted(old_words))
    return SequenceMatcher(None, joined_new, joined_old).ratio() >= TYPO_RATIO
