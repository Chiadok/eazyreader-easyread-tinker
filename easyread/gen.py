"""Synthetic structured source docs (long paragraphs, lists) for easy-reading data. No third-party text."""
import random, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import synth

def sent(r, topic):
    s = synth.sentence(r, topic, inline=False)
    if r.random() < 0.12:
        words = s.split(" "); i = r.randrange(1, len(words) - 1) if len(words) > 3 else 0
        words[i] = f"`{words[i].strip('.,')}`" if r.random() < 0.5 else f"[{words[i].strip('.,')}](https://{r.choice(synth.DOMAINS)}/{words[i].strip('.,').lower()})"
        s = " ".join(words)
    return s

def make_source(seed):
    r = random.Random(seed); topic = r.choice(list(synth.TOPICS))
    blocks = [f"# {synth.heading_text(r, topic)}", " ".join(sent(r, topic) for _ in range(r.randint(2, 4)))]
    for _ in range(r.randint(2, 4)):
        blocks.append(f"{'#' * r.choice([2, 2, 3])} {synth.heading_text(r, topic)}")
        for _ in range(r.randint(1, 3)):
            if r.random() < 0.7: blocks.append(" ".join(sent(r, topic) for _ in range(r.randint(3, 8))))
            else: blocks.append("\n".join("- " + sent(r, topic) for _ in range(r.randint(3, 6))))
    out, last = [], 1
    for b in blocks:
        if b.startswith("#"):
            lvl = min(len(b) - len(b.lstrip("#")), last + 1); b = "#" * lvl + b.lstrip("#"); last = lvl
        out.append(b)
    return "\n\n".join(out) + "\n"


def make_source_v2(seed):
    """v2: more bullet lists, numbered lists, and prose paragraphs that use ';' between clauses (negatives for the list cue)."""
    r = random.Random(seed); topic = r.choice(list(synth.TOPICS))
    def para(n):
        ss = [sent(r, topic) for _ in range(n)]
        out = []
        for s in ss:
            if out and r.random() < 0.15 and out[-1].endswith("."):
                out[-1] = out[-1][:-1] + "; " + s[0].lower() + s[1:]
            else: out.append(s)
        return " ".join(out)
    blocks = [f"# {synth.heading_text(r, topic)}", para(r.randint(2, 4))]
    for _ in range(r.randint(2, 4)):
        blocks.append(f"{'#' * r.choice([2, 2, 3])} {synth.heading_text(r, topic)}")
        for _ in range(r.randint(1, 3)):
            k = r.random()
            if k < 0.5: blocks.append(para(r.randint(3, 8)))
            elif k < 0.78: blocks.append("\n".join("- " + sent(r, topic) for _ in range(r.randint(3, 6))))
            else: blocks.append("\n".join(f"{i}. " + sent(r, topic) for i in range(1, r.randint(3, 6) + 1)))
    out, last = [], 1
    for b in blocks:
        if b.startswith("#"):
            lvl = min(len(b) - len(b.lstrip("#")), last + 1); b = "#" * lvl + b.lstrip("#"); last = lvl
        out.append(b)
    return "\n\n".join(out) + "\n"
