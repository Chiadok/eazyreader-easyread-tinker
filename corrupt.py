"""Deliberate, content-preserving Markdown corruptions. Each takes (text, rng) and returns new text."""
import re

FENCE = re.compile(r"^\s*(```|~~~)")
HEAD = re.compile(r"^(#{1,6}) (.*)$")
BULLET = re.compile(r"^(\s*)- (.*)$")
ORDERED = re.compile(r"^(\s*)(\d+)\. (.*)$")
TABLE = re.compile(r"^\|.*\|$")

def _lines(text):
    """Return lines and a mask of which lines are inside fenced code (incl. fence lines)."""
    lines = text.split("\n")
    mask, inside = [], False
    for ln in lines:
        if FENCE.match(ln):
            mask.append(True); inside = not inside
        else:
            mask.append(inside)
    return lines, mask

def _map(text, r, fn, p=0.7):
    lines, mask = _lines(text)
    out = []
    for ln, m in zip(lines, mask):
        out.append(ln if m or r.random() > p else fn(ln))
    return "\n".join(out)

def heading_no_space(t, r): return _map(t, r, lambda l: HEAD.sub(r"\1\2", l))
def heading_extra_space(t, r): return _map(t, r, lambda l: HEAD.sub(lambda m: m.group(1) + " " * r.randint(2, 4) + m.group(2), l))
def heading_indent(t, r): return _map(t, r, lambda l: " " * r.randint(1, 3) + l if HEAD.match(l) else l)
def heading_closed(t, r): return _map(t, r, lambda l: l + " " + "#" * r.randint(1, 4) if HEAD.match(l) else l)

def heading_setext(t, r):
    def f(l):
        m = HEAD.match(l)
        if m and len(m.group(1)) <= 2:
            return m.group(2) + "\n" + ("=" if len(m.group(1)) == 1 else "-") * r.randint(3, max(3, len(m.group(2))))
        return l
    return _map(t, r, f)

def drop_block_blanks(t, r):
    lines, mask = _lines(t)
    out = []
    for i, ln in enumerate(lines):
        if ln == "" and 0 < i < len(lines) - 1 and not mask[i]:
            prev, nxt = lines[i - 1], lines[i + 1]
            special = lambda s: bool(HEAD.match(s) or FENCE.match(s) or TABLE.match(s) or BULLET.match(s) or ORDERED.match(s))
            # never merge two plain paragraphs; never glue text after a list/table (would change structure)
            if (special(nxt) and not TABLE.match(nxt) or HEAD.match(prev)) and r.random() < 0.7 and not BULLET.match(prev) and not ORDERED.match(prev) and not TABLE.match(prev):
                continue
        out.append(ln)
    return "\n".join(out)

def bullet_mixed(t, r): return _map(t, r, lambda l: BULLET.sub(lambda m: m.group(1) + r.choice("*+-") + " " + m.group(2), l), 0.6)
def bullet_spacing(t, r): return _map(t, r, lambda l: BULLET.sub(lambda m: m.group(1) + "-" + " " * r.randint(2, 4) + m.group(2), l), 0.6)

def list_indent(t, r):
    def f(l):
        m = BULLET.match(l)
        if not m: return l
        ind = m.group(1)
        new = " " if ind == "" else ind + " " * r.choice([1, 2])
        return new + "- " + m.group(2)
    return _map(t, r, f, 0.5)

def ordered_renumber(t, r):
    def f(l):
        m = ORDERED.match(l)
        if not m or m.group(2) == "1": return l
        return f"{m.group(1)}{r.choice([1, int(m.group(2)) + r.randint(1, 5), r.randint(2, 30)])}. {m.group(3)}"
    return _map(t, r, f, 0.8)

def trailing_ws(t, r): return _map(t, r, lambda l: l + r.choice([" ", "   ", "\t", "  \t"]) if l.strip() and not l.endswith("|") else l, 0.35)
def extra_blanks(t, r): return _map(t, r, lambda l: l + "\n" * r.randint(1, 3) if l == "" else l, 0.4)
def final_newline(t, r): return t.rstrip("\n") if r.random() < 0.6 else t + "\n\n\n"

def _cells(l): return [c.strip() for c in l.strip().strip("|").split("|")]

def table_no_outer_pipes(t, r): return _map(t, r, lambda l: " | ".join(_cells(l)) if TABLE.match(l) else l, 1.0)
def table_squash(t, r): return _map(t, r, lambda l: "|" + "|".join(_cells(l)) + "|" if TABLE.match(l) else l, 1.0)
def table_jitter(t, r): return _map(t, r, lambda l: "|" + "|".join(" " * r.randint(0, 3) + c + " " * r.randint(0, 5) for c in _cells(l)) + ("|" if r.random() < 0.6 else "") if TABLE.match(l) else l, 1.0)

def table_sep(t, r):
    def f(l):
        if TABLE.match(l) and set(l) <= set("|:- "):
            cs = _cells(l)
            return "|" + "|".join((c[0] if c[0] == ":" else "") + "-" * r.randint(1, 6) + (c[-1] if c[-1] == ":" and len(c) > 1 else "") for c in cs) + "|"
        return l
    return _map(t, r, f, 1.0)

LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)")
def link_space(t, r): return _map(t, r, lambda l: LINK.sub(r"[\1] (\2)", l))
def link_reversed(t, r): return _map(t, r, lambda l: LINK.sub(r"(\1)[\2]", l))
def link_text_spaces(t, r): return _map(t, r, lambda l: LINK.sub(r"[ \1 ](\2)", l))
def autolink_bare(t, r): return _map(t, r, lambda l: re.sub(r"<(https?://[^>\s]+)>", r"\1", l))

def emphasis_spaces(t, r): return _map(t, r, lambda l: re.sub(r"\*\*([^*\s][^*]*?)\*\*", r"** \1 **", l))
def emphasis_style(t, r): return _map(t, r, lambda l: re.sub(r"(?<![\w_])_([^_\s][^_]*?)_(?![\w_])", r"*\1*", l))
def codespan_spaces(t, r): return _map(t, r, lambda l: re.sub(r"(?<!`)`([^`\s][^`]*?)`(?!`)", r"` \1 `", l))

def fence_tilde(t, r):
    return "\n".join(re.sub(r"^(\s*)```", r"\1~~~", l) for l in t.split("\n"))

def quote_spaces(t, r): return _map(t, r, lambda l: re.sub(r"^> ", lambda m: ">" + " " * r.randint(2, 4), l))
def hr_style(t, r): return _map(t, r, lambda l: r.choice(["***", "* * *", "___", "- - -"]) if l == "---" else l, 1.0)

ALL = [heading_no_space, heading_extra_space, heading_indent, heading_closed, heading_setext, drop_block_blanks,
       bullet_mixed, bullet_spacing, list_indent, ordered_renumber, trailing_ws, extra_blanks, final_newline,
       table_no_outer_pipes, table_squash, table_jitter, table_sep, link_space, link_reversed, link_text_spaces,
       autolink_bare, emphasis_spaces, emphasis_style, codespan_spaces, fence_tilde, quote_spaces, hr_style]
TABLE_EXCLUSIVE = {"table_no_outer_pipes", "table_squash", "table_jitter"}

def corrupt(text, r, k_min=3, k_max=7):
    """Apply k random corruptions; returns (corrupted, names_applied_that_changed_text)."""
    applied, used_table = [], False
    for fn in r.sample(ALL, len(ALL)):
        if len(applied) >= r.randint(k_min, k_max): break
        if fn.__name__ in TABLE_EXCLUSIVE:
            if used_table: continue
        new = fn(text, r)
        if new != text:
            if fn.__name__ in TABLE_EXCLUSIVE: used_table = True
            text = new; applied.append(fn.__name__)
    return text, applied
