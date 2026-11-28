"""Eval metrics: exact match, normalized match, content preservation."""
import re
from collections import Counter

MARKER = re.compile(r"^\s*(?:>\s*)*(?:\d+[.)]|[-*+])\s+")
WORD = re.compile(r"[A-Za-z0-9]+")

def normalize(t):
    lines = [re.sub(r"[ \t]+", " ", l).strip() for l in t.replace("\r\n", "\n").split("\n")]
    out = "\n".join(lines)
    return re.sub(r"\n{2,}", "\n\n", out).strip()

def content_words(t):
    words = []
    for l in t.split("\n"):
        words += WORD.findall(MARKER.sub("", l))
    return words

def content_stats(pred, target):
    tw, pw = Counter(content_words(target)), Counter(content_words(pred))
    n = max(1, sum(tw.values()))
    dropped = sum((tw - pw).values())
    added = sum((pw - tw).values())
    return dropped / n, added / n, content_words(pred) == content_words(target)
