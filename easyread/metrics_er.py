"""Easy-reading metrics: content preservation, TL;DR reuse, structure, readability."""
import re, difflib, statistics
WORD = re.compile(r"[A-Za-z0-9]+")
TLDR_RE = re.compile(r"^>\s*\*{0,2}TL;DR:?\*{0,2}:?\s*(.*)$", re.I | re.M)

def words(t):
    t = re.sub(r"\[([^\]]*)\]\(([^)]*)\)", r"\1 \2", t)  # keep link text and urls as words
    return [w.lower() for w in WORD.findall(t)]

def tldr_split(md):
    """-> (tldr_text or '', markdown without the TL;DR line)"""
    m = TLDR_RE.search(md)
    if not m: return "", md
    return m.group(1), md[:m.start()] + md[m.end():]

def preservation(pred, wall):
    tl, body = tldr_split(pred)
    a, b = words(wall), words(body)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    dropped = changed = added = 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "delete": dropped += i2 - i1
        elif op == "insert": added += j2 - j1
        elif op == "replace": changed += max(i2 - i1, j2 - j1); dropped += 0
    n = max(1, len(a))
    return dict(dropped=dropped / n, changed=changed / n, added=added / n, exact_words=(a == b), n=len(a))

def tldr_check(pred, wall):
    """Share of TL;DR sentences that are verbatim (word-level) spans of the source. None if no TL;DR."""
    tl, _ = tldr_split(pred)
    if not tl.strip(): return None
    src = " ".join(words(wall)); sents = re.split(r"(?<=[.!?])\s+", tl.strip())
    ok = [(" ".join(words(s)) in src) for s in sents if words(s)]
    return sum(ok) / max(1, len(ok))

def _syll(w):
    w = w.lower(); n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and n > 1 and not w.endswith("le"): n -= 1
    return max(1, n)

def flesch(md):
    prose = re.sub(r"`[^`]*`|https?://\S+|<[^>]+>|\([^)]*\)\s*$", " ", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md))
    prose = "\n".join(l for l in prose.split("\n") if not l.startswith("#"))
    prose = TLDR_RE.sub("", prose)
    w = re.findall(r"[A-Za-z]+", prose)
    s = max(1, len(re.findall(r"[.!?](?:\s|$)", prose)))
    if not w: return None
    return 206.835 - 1.015 * len(w) / s - 84.6 * sum(_syll(x) for x in w) / len(w)

def structure(md):
    _, body = tldr_split(md)
    lines = body.split("\n")
    heads = [len(re.match(r"#+", l).group()) for l in lines if re.match(r"#{1,6}\s", l)]
    pars, cur = [], []
    for l in lines + [""]:
        if l.strip() and not re.match(r"(#{1,6}\s|-\s|\d+\.\s|>|---)", l.strip()): cur.append(l)
        else:
            if cur: pars.append(len(words(" ".join(cur)))); cur = []
    items = sum(1 for l in lines if re.match(r"\s*(-|\d+\.)\s", l))
    return dict(headings=len(heads), max_depth=max(heads, default=0), avg_par_words=statistics.mean(pars) if pars else 0,
                max_par_words=max(pars, default=0), list_items=items, bold=len(re.findall(r"\*\*[^*]+\*\*", body)),
                has_tldr=bool(TLDR_RE.search(md)))
