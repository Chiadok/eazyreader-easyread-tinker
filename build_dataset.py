"""Build the synthetic + permissively licensed Markdown cleanup dataset.

Clean targets: Prettier -> markdownlint --fix -> Prettier, kept only if lint-clean and stable.
Inputs: the clean target corrupted by corrupt.py. No user documents are used.
"""
import json, pathlib, random, re, hashlib
import mdtools, synth, corrupt
from metrics import content_words

ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT / "sources"
OUT = ROOT / "data"
PUBLIC = [  # (repo, license, globs)
    ("prettier/prettier", "MIT", ["prettier/docs/*.md"]),
    ("DavidAnson/markdownlint", "MIT", ["markdownlint/doc/*.md", "markdownlint/README.md"]),
    ("markdown-it/markdown-it", "MIT", ["markdown-it/docs/*.md", "markdown-it/README.md"]),
]
BAD = re.compile(r"(^import |^export |<[A-Za-z!/]|:::|markdownlint-|\{%|^\s*\|.*\|.*$\n^\s*\|?\s*[^-\s|])", re.M)

def public_chunks():
    chunks = []
    for repo, lic, globs in PUBLIC:
        for g in globs:
            for f in sorted(SRC.glob(g)):
                text = f.read_text(encoding="utf-8")
                text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
                parts = re.split(r"\n(?=## )", text)
                for i, p in enumerate(parts):
                    p = p.strip() + "\n"
                    if 250 <= len(p) <= 3000 and not re.search(r"(^import |^export |<[A-Za-z!/]|:::|markdownlint-|\{%)", p, re.M):
                        chunks.append({"group": f"{repo}:{f.relative_to(SRC)}", "source": repo, "license": lic,
                                       "file": str(f.relative_to(SRC)), "text": p})
    return chunks

def main(n_synth=1500, seed=7):
    r = random.Random(seed)
    raw = public_chunks()
    pub_count = len(raw)
    raw += [{"group": f"synthetic:{i}", "source": "synthetic (synth.py)", "license": "generated, no third-party text",
             "file": f"synth-{i}", "text": synth.make_doc(1000 + i)} for i in range(n_synth)]
    # canonicalize
    canon = mdtools.run([x["text"] for x in raw], ["prettier", "fix"])
    again = mdtools.run([c["text"] for c in canon], ["prettier", "lint"])
    kept = []
    for x, c, a in zip(raw, canon, again):
        if c["failed"] or a["failed"] or a["errors"] != 0 or a["text"] != c["text"]:
            continue
        x["clean"] = c["text"]
        kept.append(x)
    print(f"public chunks {pub_count}, total {len(raw)}, lint-clean+stable kept {len(kept)}")
    # dedupe
    seen, uniq = set(), []
    for x in kept:
        h = hashlib.sha1(x["clean"].encode()).hexdigest()
        if h not in seen: seen.add(h); uniq.append(x)
    # group split
    groups = sorted({x["group"] for x in uniq}); r.shuffle(groups)
    n = len(groups); test_g = set(groups[: n // 10]); val_g = set(groups[n // 10: n // 10 + n // 20])
    rows = {"train": [], "val": [], "test": []}
    for x in uniq:
        split = "test" if x["group"] in test_g else "val" if x["group"] in val_g else "train"
        variants = 2 if (split == "train" and not x["source"].startswith("synthetic")) else 1
        for v in range(variants):
            for _ in range(10):
                bad, applied = corrupt.corrupt(x["clean"], r)
                if bad != x["clean"] and content_words(bad) == content_words(x["clean"]):
                    break
            else:
                continue
            rows[split].append({"id": f"{x['file']}#{v}", "source": x["source"], "license": x["license"],
                                "group": x["group"], "corruptions": applied, "input": bad, "target": x["clean"]})
    OUT.mkdir(exist_ok=True)
    for k, v in rows.items():
        r.shuffle(v)
        with open(OUT / f"{k}.jsonl", "w") as f:
            for row in v: f.write(json.dumps(row) + "\n")
        by = {}
        for row in v: by[row["source"]] = by.get(row["source"], 0) + 1
        print(k, len(v), by)

if __name__ == "__main__":
    main()
