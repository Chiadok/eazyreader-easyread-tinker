"""Fully synthetic clean Markdown documents (no external text)."""
import random

TOPICS = {
    "reading": (["reader", "chapter", "margin", "bookmark", "highlight", "page", "library", "summary", "footnote", "outline"],
                ["opens", "saves", "marks", "lists", "groups", "sorts", "shows", "keeps", "links", "hides"]),
    "garden": (["seedling", "trellis", "compost", "bed", "watering can", "tomato", "basil", "mulch", "shovel", "greenhouse"],
               ["needs", "holds", "covers", "feeds", "shades", "supports", "drains", "warms", "protects", "grows"]),
    "kitchen": (["skillet", "recipe", "oven", "batter", "spice rack", "cutting board", "stock pot", "timer", "sauce", "dough"],
                ["heats", "rests", "mixes", "seasons", "cools", "rises", "simmers", "browns", "chills", "thickens"]),
    "travel": (["itinerary", "station", "ferry", "suitcase", "map", "ticket", "hostel", "trail", "border", "museum"],
               ["connects", "departs", "includes", "costs", "fits", "closes", "starts", "crosses", "covers", "requires"]),
    "software": (["config file", "build step", "cache", "release", "test suite", "plugin", "parser", "queue", "endpoint", "log file"],
                 ["loads", "runs", "skips", "retries", "writes", "parses", "returns", "checks", "stores", "rotates"]),
    "astronomy": (["telescope", "eyepiece", "nebula", "star chart", "orbit", "eclipse", "moon", "filter", "tripod", "comet"],
                  ["tracks", "reveals", "dims", "crosses", "rises", "aligns", "magnifies", "points", "reflects", "fades"]),
}
ADJ = ["quiet", "bright", "small", "careful", "early", "simple", "heavy", "spare", "fresh", "narrow", "steady", "rough",
       "clear", "older", "local", "weekly", "shared", "default", "optional", "final"]
ADV = ["usually", "often", "rarely", "quickly", "slowly", "always", "sometimes", "gently", "first", "later"]
CONNECT = ["After that,", "In most cases,", "If needed,", "Before you start,", "As a rule,", "On weekends,", "By default,",
           "For example,", "Over time,", "Once ready,"]
LANGS = ["python", "js", "bash", "json", "", "yaml", "go"]
DOMAINS = ["example.com", "example.org", "example.net", "docs.example.com", "notes.example.org"]

def _np(r, nouns):
    n = r.choice(nouns)
    return f"the {r.choice(ADJ)} {n}" if r.random() < 0.5 else f"the {n}"

def sentence(r, topic, inline=True):
    nouns, verbs = TOPICS[topic]
    s = f"{_np(r, nouns).capitalize()} {r.choice(ADV)} {r.choice(verbs)} {_np(r, nouns)}"
    if r.random() < 0.35:
        s = f"{r.choice(CONNECT)} {s[0].lower()}{s[1:]}"
    if r.random() < 0.3:
        s += f" and {r.choice(verbs)} {_np(r, nouns)}"
    words = s.split(" ")
    if inline and r.random() < 0.45 and len(words) > 4:
        i = r.randrange(1, len(words) - 1)
        kind = r.random()
        w = words[i]
        if kind < 0.25: words[i] = f"**{w}**"
        elif kind < 0.45: words[i] = f"_{w}_"
        elif kind < 0.65: words[i] = f"`{w}`"
        elif kind < 0.9: words[i] = f"[{w}](https://{r.choice(DOMAINS)}/{w.lower()})"
        else: words[i] = f"{w} (see <https://{r.choice(DOMAINS)}/{r.choice(nouns).replace(' ', '-')}>)"
    return " ".join(words) + "."

def paragraph(r, topic):
    return " ".join(sentence(r, topic) for _ in range(r.randint(1, 4)))

def heading_text(r, topic):
    nouns, verbs = TOPICS[topic]
    forms = [lambda: f"{r.choice(ADJ).capitalize()} {r.choice(nouns)}",
             lambda: f"How the {r.choice(nouns)} {r.choice(verbs)}",
             lambda: f"{r.choice(nouns).capitalize()} notes",
             lambda: f"Working with the {r.choice(nouns)}"]
    return r.choice(forms)()

def item_text(r, topic):
    nouns, verbs = TOPICS[topic]
    if r.random() < 0.5:
        return sentence(r, topic)
    return f"{r.choice(ADJ).capitalize()} {r.choice(nouns)}"

def bullet_list(r, topic, ordered=False):
    lines = []
    n = r.randint(2, 6)
    for i in range(n):
        m = f"{i + 1}." if ordered else "-"
        lines.append(f"{m} {item_text(r, topic)}")
        if r.random() < 0.2:
            ind = " " * (len(m) + 1)
            for _ in range(r.randint(1, 3)):
                lines.append(f"{ind}- {item_text(r, topic)}")
    return "\n".join(lines)

def table(r, topic):
    nouns, verbs = TOPICS[topic]
    cols = r.randint(2, 4)
    header = r.sample(["Name", "Status", "Count", "Notes", "Owner", "Size", "Type", "When"], cols)
    rows = []
    for _ in range(r.randint(2, 5)):
        row = []
        for c in header:
            if c in ("Count", "Size"): row.append(str(r.randint(1, 999)))
            elif c == "Status": row.append(r.choice(["ready", "pending", "done", "blocked"]))
            elif c == "When": row.append(r.choice(["Monday", "daily", "June", "later", "2024"]))
            else: row.append(f"{r.choice(ADJ)} {r.choice(nouns)}")
        rows.append(row)
    align = [r.choice(["---", "---", ":--", "--:", ":-:"]) for _ in header]
    out = ["| " + " | ".join(header) + " |", "| " + " | ".join(align) + " |"]
    out += ["| " + " | ".join(rw) + " |" for rw in rows]
    return "\n".join(out)

def code_block(r, topic):
    lang = r.choice(LANGS)
    nouns, verbs = TOPICS[topic]
    n = r.choice(nouns).replace(" ", "_")
    body = r.choice([
        f"{n} = load(\"{n}.txt\")\nprint({n}.count())",
        f"const {n} = await fetch(\"/api/{n}\");\nconsole.log({n}.status);",
        f"mkdir -p {n}\ncp *.md {n}/",
        f'{{\n  "{n}": {r.randint(1, 50)},\n  "enabled": true\n}}',
        f"{n}:\n  size: {r.randint(1, 9)}\n  mode: {r.choice(ADJ)}",
    ])
    return f"```{lang}\n{body}\n```"

def quote(r, topic):
    return "\n".join("> " + sentence(r, topic) for _ in range(r.randint(1, 2)))

def make_doc(seed):
    r = random.Random(seed)
    topic = r.choice(list(TOPICS))
    blocks = [f"# {heading_text(r, topic)}", paragraph(r, topic)]
    for _ in range(r.randint(2, 5)):
        blocks.append(f"{'#' * r.choice([2, 2, 3])} {heading_text(r, topic)}")
        for _ in range(r.randint(1, 3)):
            k = r.random()
            if k < 0.35: blocks.append(paragraph(r, topic))
            elif k < 0.55: blocks.append(bullet_list(r, topic))
            elif k < 0.67: blocks.append(bullet_list(r, topic, ordered=True))
            elif k < 0.8: blocks.append(table(r, topic))
            elif k < 0.9: blocks.append(code_block(r, topic))
            elif k < 0.96: blocks.append(quote(r, topic))
            else: blocks.append("---")
    # fix heading level jumps (### directly under #)
    out, last = [], 1
    for b in blocks:
        if b.startswith("#"):
            lvl = len(b) - len(b.lstrip("#"))
            lvl = min(lvl, last + 1)
            b = "#" * lvl + b.lstrip("#")
            last = lvl
        out.append(b)
    return "\n\n".join(out) + "\n"
