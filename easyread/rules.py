"""Easy-reading restyle rules (deterministic) used to build targets, plus the rule-based baseline."""
import re
from collections import Counter

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z`\[(\"'])")
PLAIN_SPLIT = re.compile(r"(`[^`]*`|\[[^\]]*\]\([^)]*\)|<[^>]+>|https?://\S+)")
HEAD = re.compile(r"^(#{1,6})\s+(.*)$")
BULLET = re.compile(r"^-\s+(.*)$")
ORDERED = re.compile(r"^\d+\.\s+(.*)$")
WORD5 = re.compile(r"[A-Za-z]{5,}")
STOP = set("""about above after again against almost along already also although always another around because before being below
between both could does doing during either every first following further having however include includes instead later least
might never often other others otherwise rarely should since sometimes still such than their theirs there these they those
though through under until usually using very where whether which while with within without would your yours will quickly
slowly gently simply default optional later final""".split())
TLDR = "> **TL;DR:** "

def sentences(par): return SENT_SPLIT.split(par.strip())

def parse(md):
    """Parse the restricted source format into blocks: ('h', level, text) ('p', text) ('ul', [items])."""
    blocks, lines, i = [], md.strip().split("\n"), 0
    cur_par, cur_ul, cur_ol = [], [], []
    def flush():
        nonlocal cur_par, cur_ul, cur_ol
        if cur_par: blocks.append(("p", " ".join(cur_par))); cur_par = []
        if cur_ul: blocks.append(("ul", cur_ul)); cur_ul = []
        if cur_ol: blocks.append(("ol", cur_ol)); cur_ol = []
    for ln in lines:
        if not ln.strip(): flush(); continue
        h, b, o = HEAD.match(ln), BULLET.match(ln), ORDERED.match(ln)
        if h: flush(); blocks.append(("h", len(h.group(1)), h.group(2)))
        elif b:
            if cur_par or cur_ol: flush()
            cur_ul.append(b.group(1))
        elif o:
            if cur_par or cur_ul: flush()
            cur_ol.append(o.group(1))
        else:
            if cur_ul or cur_ol: flush()
            cur_par.append(ln.strip())
    flush()
    return blocks

def render(blocks):
    out = []
    for b in blocks:
        if b[0] == "h": out.append("#" * b[1] + " " + b[2])
        elif b[0] == "p": out.append(b[1])
        elif b[0] == "ul": out.append("\n".join("- " + x for x in b[1]))
        elif b[0] == "ol": out.append("\n".join(f"{i}. {x}" for i, x in enumerate(b[1], 1)))
        elif b[0] == "q": out.append(b[1])
    return "\n\n".join(out) + "\n"

def strip_bold(t): return re.sub(r"\*\*([^*]+)\*\*|__([^_]+)__", lambda m: m.group(1) or m.group(2), t)

def split_par(par, max_s=3):
    s = sentences(par)
    if len(s) <= max_s: return [" ".join(s)]
    groups = -(-len(s) // max_s); size = -(-len(s) // groups)
    return [" ".join(s[i:i + size]) for i in range(0, len(s), size)]

def _plain_parts(text): return PLAIN_SPLIT.split(text)

def key_term(texts):
    c, first = Counter(), {}
    for t in texts:
        for j, seg in enumerate(_plain_parts(t)):
            if j % 2: continue
            for w in WORD5.findall(seg):
                lw = w.lower()
                if lw in STOP: continue
                c[lw] += 1; first.setdefault(lw, len(first))
    cand = [(n, -first[w], w) for w, n in c.items() if n >= 2]
    return max(cand)[2] if cand else None

def bold_first(text, term):
    parts = _plain_parts(text)
    for j in range(0, len(parts), 2):
        m = re.search(r"(?<![A-Za-z])(" + re.escape(term) + r")(?![A-Za-z])", parts[j], re.I)
        if m:
            parts[j] = parts[j][:m.start()] + "**" + m.group(1) + "**" + parts[j][m.end():]
            return "".join(parts), True
    return text, False

def restyle(md):
    """Source (flat structure, long paragraphs) -> easy-reading Markdown with all original words kept."""
    blocks = [(b[0], b[1], strip_bold(b[2])) if b[0] == "h" else
              (b[0], strip_bold(b[1])) if b[0] == "p" else (b[0], [strip_bold(x) for x in b[1]]) for b in parse(md)]
    # sections: split at headings
    sec_idx = [i for i, b in enumerate(blocks) if b[0] == "h"]
    bounds = list(zip(sec_idx, sec_idx[1:] + [len(blocks)]))
    out = list(blocks)
    for s, e in bounds:
        texts = [t for b in blocks[s + 1:e] for t in ([b[1]] if b[0] == "p" else b[1] if b[0] in ("ul", "ol") else [])]
        term = key_term(texts)
        if not term: continue
        done = False
        for i in range(s + 1, e):
            if done: break
            b = blocks[i]
            if b[0] == "p":
                t, done = bold_first(b[1], term); out[i] = ("p", t)
            elif b[0] in ("ul", "ol"):
                items = list(b[1])
                for k, it in enumerate(items):
                    t, done = bold_first(it, term)
                    if done: items[k] = t; break
                out[i] = (b[0], items)
    # split long paragraphs (after bolding, sentences still intact)
    final = []
    for b in out:
        if b[0] == "p": final += [("p", x) for x in split_par(b[1])]
        else: final.append(b)
    # TL;DR: first sentence of the first paragraph under each of the first 3 headings
    tl = []
    for s, e in bounds[:3]:
        for b in final_section(final, blocks, s, e):
            if b[0] == "p": tl.append(strip_bold(sentences(b[1])[0])); break
    heads = [i for i, b in enumerate(final) if b[0] == "h"]
    if tl and heads:
        final.insert(heads[0] + 1, ("q", TLDR + " ".join(tl)))
    return render(final)

def final_section(final, blocks, s, e):
    """Blocks of `final` that belong to the s-th..e-th source section (matched by heading order)."""
    hs = [i for i, b in enumerate(final) if b[0] == "h"]
    k = [i for i, b in enumerate(blocks) if b[0] == "h"].index(s)
    start = hs[k]; end = hs[k + 1] if k + 1 < len(hs) else len(final)
    return final[start + 1:end]

def _enum(items, numbered):
    """Cue for list items in running text: items separated by '; ' (bullets) or '(1) ... (2) ...' (numbered)."""
    items = [x.rstrip() for x in items]
    items = [x[:-1] if x.endswith(".") else x for x in items]
    if numbered: return "; ".join(f"({i}) {x}" for i, x in enumerate(items, 1)) + "."
    return "; ".join(items) + "."

def flatten(md, cue=False):
    """Wall of text: drop all structure, keep every word in order. cue=True keeps a light punctuation cue for lists."""
    parts = []
    for b in parse(strip_bold(md)):
        if b[0] == "h": parts.append(b[2])
        elif b[0] == "p": parts.append(b[1])
        elif b[0] in ("ul", "ol"): parts += ([_enum(b[1], b[0] == "ol")] if cue else b[1])
    return " ".join(parts) + "\n"

def rule_baseline(wall):
    """Rule-based restyler: no headings/lists (can't know them); 3-sentence paragraphs, bold the most repeated
    word once, TL;DR = first two sentences."""
    text = wall.strip(); s = sentences(text)
    term = key_term([text]); body = text
    if term: body, _ = bold_first(body, term)
    pars = split_par(body, 3)
    out = []
    if len(s) >= 3: out.append(TLDR + " ".join(strip_bold(x) for x in s[:2]))
    out += pars
    return "\n\n".join(out) + "\n"
