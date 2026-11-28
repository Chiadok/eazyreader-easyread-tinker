"""Compare wall / rules / base / v1 / v2 / gold on a v2 test file. Model systems sample only from the free tier.
Judge = base model (model-judged, randomized order).  usage: python eval_v2.py --test test_a --v1 tinker://... --v2 tinker://..."""
import argparse, asyncio, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import rules, eval_er as E
from common_er import messages
RES = HERE / "results" / "v2"; RES.mkdir(parents=True, exist_ok=True)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--test", default="test_a"); ap.add_argument("--v1"); ap.add_argument("--v2")
    ap.add_argument("--judge", action="store_true"); a = ap.parse_args()
    rows = [json.loads(l) for l in open(HERE / f"data_v2/{a.test}.jsonl")]; walls = [r["input"] for r in rows]
    preds = {"wall": walls, "rules": [rules.rule_baseline(w) for w in walls], "gold": [r["target"] for r in rows]}
    for name, path, ver in (("base", None, "v2"), ("v1", a.v1, "v1"), ("v2", a.v2, "v2")):
        f = RES / f"preds_{a.test}_{name}.json"
        if f.exists(): preds[name] = json.loads(f.read_text()); continue
        if name != "base" and not path: continue
        preds[name] = asyncio.run(E.sample_all([messages(w, ver=ver) for w in walls], path)); f.write_text(json.dumps(preds[name]))
    order = [s for s in ("wall", "rules", "base", "v1", "v2", "gold") if s in preds]
    table = [E.score(s, rows, preds[s]) for s in order]
    (RES / f"summary_{a.test}.json").write_text(json.dumps(table, indent=2))
    for t in table: print(json.dumps(t))
    if a.judge and "v2" in preds:
        js = {}
        for name, l, r in (("v2_vs_v1", "v2", "v1"), ("v2_vs_base", "v2", "base"), ("v2_vs_rules", "v2", "rules"), ("v2_vs_wall", "v2", "wall"), ("v1_vs_base", "v1", "base")):
            js[name] = asyncio.run(E.judge(rows, preds[l], preds[r])); print(name, js[name])
        (RES / f"judge_{a.test}.json").write_text(json.dumps(js, indent=2))

if __name__ == "__main__": main()
