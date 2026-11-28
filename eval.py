"""Evaluate systems on the held-out test split.

Systems: identity, prettier, markdownlint_fix, prettier+markdownlint_fix (linter baselines, local, $0),
base (free-tier Inkling 2 Mini), finetune (sampler path from train.py). Model systems need TINKER_API_KEY.
Usage: python eval.py [--systems a,b,...] [--sampler tinker://...] [--limit N]
"""
import argparse, asyncio, json, os, pathlib, statistics
import mdtools
from metrics import normalize, content_stats
from common import FREE_MODEL, EFFORT, assert_free, messages, renderer

ROOT = pathlib.Path(__file__).resolve().parent
RES = ROOT / "results"
LINTERS = {"identity": [], "prettier": ["prettier"], "markdownlint_fix": ["fix"], "prettier+markdownlint_fix": ["prettier", "fix"],
           "prettier+markdownlint_fix+prettier": ["prettier", "fix", "prettier"]}

async def model_preds(rows, sampler_path=None, concurrency=8):
    import tinker
    assert_free(FREE_MODEL)
    sc = tinker.ServiceClient()
    client = await (sc.create_sampling_client(model_path=sampler_path) if sampler_path
                    else sc.create_sampling_client(base_model=FREE_MODEL))
    rend = renderer(); sem = asyncio.Semaphore(concurrency)
    tok = rend.tokenizer if hasattr(rend, "tokenizer") else None
    async def one(row):
        async with sem:
            prompt = rend.build_generation_prompt(messages(row["input"]), effort=EFFORT)
            res = await client.sample(prompt=prompt, num_samples=1, sampling_params=tinker.SamplingParams(
                max_tokens=4096, temperature=0.0, stop=rend.get_stop_sequences()))
            msg, term = rend.parse_response(res.sequences[0].tokens)
            from tinker_cookbook.renderers import get_text_content
            return get_text_content(msg), len(res.sequences[0].tokens), str(term)
    out = await asyncio.gather(*(one(r) for r in rows))
    return out

def score(name, rows, preds):
    in_lint = mdtools.run([r["input"] for r in rows], ["lint"])
    out_lint = mdtools.run(preds, ["lint"])
    per = []
    for r, p, li, lo in zip(rows, preds, in_lint, out_lint):
        d, a, ce = content_stats(p, r["target"])
        per.append(dict(exact=p == r["target"], norm=normalize(p) == normalize(r["target"]), lint_in=li["errors"],
                        lint_out=lo["errors"], dropped=d, added=a, content_exact=ce))
    li, lo = sum(x["lint_in"] for x in per), sum(x["lint_out"] for x in per)
    n = len(per)
    return dict(system=name, n=n, lint_errors_in=li, lint_errors_out=lo,
                lint_reduction_pct=round(100 * (li - lo) / max(1, li), 1),
                lint_clean_pct=round(100 * sum(x["lint_out"] == 0 for x in per) / n, 1),
                exact_match_pct=round(100 * sum(x["exact"] for x in per) / n, 1),
                normalized_match_pct=round(100 * sum(x["norm"] for x in per) / n, 1),
                content_exact_pct=round(100 * sum(x["content_exact"] for x in per) / n, 1),
                words_dropped_pct=round(100 * statistics.mean(x["dropped"] for x in per), 2),
                words_added_pct=round(100 * statistics.mean(x["added"] for x in per), 2))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", default="identity,prettier,markdownlint_fix,prettier+markdownlint_fix,prettier+markdownlint_fix+prettier")
    ap.add_argument("--sampler", default=None, help="tinker:// sampler weights path for the fine-tune")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--split", default="test")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(ROOT / f"data/{a.split}.jsonl")][: a.limit]
    RES.mkdir(exist_ok=True)
    table = []
    for s in a.systems.split(","):
        if s in LINTERS:
            preds = [x["text"] for x in mdtools.run([r["input"] for r in rows], LINTERS[s])] if LINTERS[s] else [r["input"] for r in rows]
        elif s in ("base", "finetune"):
            if not os.environ.get("TINKER_API_KEY"):
                print(f"skip {s}: TINKER_API_KEY not set"); continue
            if s == "finetune" and not a.sampler:
                raise SystemExit("--sampler required for finetune")
            got = asyncio.run(model_preds(rows, a.sampler if s == "finetune" else None))
            preds = [g[0] for g in got]
        else:
            raise SystemExit(f"unknown system {s}")
        with open(RES / f"preds_{s}.jsonl", "w") as f:
            for r, p in zip(rows, preds): f.write(json.dumps({"id": r["id"], "pred": p}) + "\n")
        table.append(score(s, rows, preds)); print(json.dumps(table[-1]))
    prev = json.loads((RES / "summary.json").read_text()) if (RES / "summary.json").exists() else {}
    prev.update({t["system"]: t for t in table})
    (RES / "summary.json").write_text(json.dumps(prev, indent=2))

if __name__ == "__main__":
    main()
