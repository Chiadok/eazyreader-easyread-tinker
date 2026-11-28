"""v2 dataset: list cue in the wall of text + more/numbered lists.
 data_v2/train: v1 train docs (re-flattened with cue) + 520 new v2 synthetic docs (bullets, numbered, ';' prose negatives)
 data_v2/val:   v1 val docs (re-flattened) + 20 new v2 docs
 data_v2/test_a: the SAME 55 v1 test docs (same targets), re-flattened with the list cue
 data_v2/test_b: 30 new v2 synthetic docs with numbered lists (not seen in training)"""
import json, pathlib, random, sys, hashlib
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import rules, gen, build
from metrics_er import words, tldr_split

def md_by_target():
    items = [(f"synthetic:{i}", gen.make_source(5000 + i)) for i in range(640)] + [(g, p) for g, _, _, p in build.public_sources()]
    out = {}
    for g, md in items:
        try: out[rules.restyle(md)] = md
        except Exception: pass
    return out

def row(group, source, lic, md, split):
    t, w = rules.restyle(md), rules.flatten(md, cue=True)
    assert words(tldr_split(t)[1]) == words(w)
    return dict(id=hashlib.sha1(t.encode()).hexdigest()[:10], group=group, source=source, license=lic, input=w, target=t, split=split)

def main():
    m = md_by_target(); od = HERE / "data_v2"; od.mkdir(exist_ok=True); r = random.Random(23)
    out = {"train": [], "val": [], "test_a": [], "test_b": []}
    for sp, key in (("train", "train"), ("val", "val"), ("test", "test_a")):
        for l in open(HERE / f"data/{sp}.jsonl"):
            x = json.loads(l); md = m[x["target"]]
            out[key].append(row(x["group"], x["source"], x["license"], md, key))
    syn = lambda s: ("synthetic:v2", "synthetic (easyread/gen.py v2)", "generated, no third-party text", gen.make_source_v2(s))
    for s in range(30000, 30520): out["train"].append(row(*(syn(s)), "train"))
    for s in range(31000, 31020): out["val"].append(row(*(syn(s)), "val"))
    for s in range(32000, 32030): out["test_b"].append(row(*(syn(s)), "test_b"))
    for k, v in out.items():
        r.shuffle(v); li = sum(x["target"].count("\n- ") + x["target"].count("\n1. ") for x in v)
        with open(od / f"{k}.jsonl", "w") as f:
            for x in v: f.write(json.dumps(x) + "\n")
        print(k, len(v), "list starts/docs", round(li / len(v), 2), "sources", {s: sum(1 for x in v if x["source"] == s) for s in {x["source"] for x in v}})

if __name__ == "__main__": main()
