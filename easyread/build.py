"""Build the easy-reading dataset: input = wall of text, target = restyled readable Markdown, all words kept."""
import json, pathlib, random, re, sys, hashlib
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE))
import rules, gen
from metrics_er import words, tldr_split

SRC = ROOT / "sources"
PUBLIC = [("prettier/prettier", "MIT", "prettier/docs/*.md"), ("DavidAnson/markdownlint", "MIT", "markdownlint/doc/*.md"),
          ("DavidAnson/markdownlint", "MIT", "markdownlint/README.md"), ("markdown-it/markdown-it", "MIT", "markdown-it/docs/*.md")]
BAD = re.compile(r"(^\s*\||<[A-Za-z!/]|^\s*>|^\s*\d+[.)] |^\s{2,}[-*+] |^\s*[*+] |^={3,}|^-{3,}\s*$|^\[[^\]]+\]:|!\[|:::|\{%|^import |^export |markdownlint-)", re.M)

def public_sources():
    out = []
    for repo, lic, g in PUBLIC:
        for f in sorted(SRC.glob(g)):
            text = re.sub(r"\A---\n.*?\n---\n", "", f.read_text(encoding="utf-8"), flags=re.S)
            text = re.sub(r"^(```|~~~).*?^\1[^\n]*\n", "", text, flags=re.S | re.M)   # drop fenced code blocks
            text = re.sub(r"\n{3,}", "\n\n", text)
            for p in re.split(r"\n(?=##+ )", text):
                p = p.strip() + "\n"
                if BAD.search(p): continue
                if not (600 <= len(p) <= 3500): continue
                if len(re.findall(r"\n\n[^#\-\n][^\n]{150,}", p)) < 1: continue  # needs at least one long paragraph
                out.append((f"{repo}:{f.relative_to(SRC)}", repo, lic, p))
    return out

def main(n_synth=640, seed=11):
    r = random.Random(seed)
    items = [(f"synthetic:{i}", "synthetic (easyread/gen.py)", "generated, no third-party text", gen.make_source(5000 + i)) for i in range(n_synth)]
    pub = public_sources(); items += pub
    rows = []
    for group, source, lic, md in items:
        src_blocks = rules.parse(md)
        if sum(1 for b in src_blocks if b[0] == "h") < (2 if group.startswith('synthetic') else 1): continue
        try:
            target = rules.restyle(md); wall = rules.flatten(md)
        except Exception: continue
        tl, body = tldr_split(target)
        if words(body) != words(wall): continue          # all words kept, in order
        if not (350 <= len(wall) <= 4200): continue
        rows.append(dict(group=group, source=source, license=lic, input=wall, target=target))
    seen, uniq = set(), []
    for x in rows:
        h = hashlib.sha1(x["target"].encode()).hexdigest()
        if h not in seen: seen.add(h); uniq.append(x)
    groups = sorted({x["group"] for x in uniq}); r.shuffle(groups)
    pubg = [g for g in groups if not g.startswith("synthetic")]; syng = [g for g in groups if g.startswith("synthetic")]
    test_g = set(pubg[: max(2, len(pubg) // 5)] + syng[:50]); val_g = set(pubg[len(pubg) // 5: len(pubg) // 5 + 2] + syng[50:90])
    split = {"train": [], "val": [], "test": []}
    for x in uniq:
        x["split"] = "test" if x["group"] in test_g else "val" if x["group"] in val_g else "train"
        x["id"] = hashlib.sha1(x["target"].encode()).hexdigest()[:10]
        split[x["split"]].append(x)
    od = HERE / "data"; od.mkdir(exist_ok=True)
    for k, v in split.items():
        r.shuffle(v)
        with open(od / f"{k}.jsonl", "w") as f:
            for x in v: f.write(json.dumps(x) + "\n")
        by = {}
        for x in v: by[x["source"]] = by.get(x["source"], 0) + 1
        print(k, len(v), by)
    print("public candidates", len(pub))

if __name__ == "__main__": main()
