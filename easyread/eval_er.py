"""Eval on the held-out easy-reading test set. Systems: wall (input), rules (baseline), base, finetune, gold.
Model systems need TINKER_API_KEY and sample only from the free-tier model. Judge = base model (MODEL-JUDGED)."""
import argparse, asyncio, json, os, pathlib, random, re, statistics, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import rules, metrics_er as M
from common_er import FREE_MODEL, EFFORT, assert_free, messages, renderer
RES = HERE / "results"; RES.mkdir(exist_ok=True)

async def sample_all(prompts, sampler_path=None, concurrency=8, max_tokens=3500):
    import tinker
    from tinker_cookbook.renderers import get_text_content
    assert_free(FREE_MODEL)
    sc = tinker.ServiceClient()
    client = await (sc.create_sampling_client_async(model_path=sampler_path) if sampler_path else sc.create_sampling_client_async(base_model=FREE_MODEL))
    rend = renderer(); sem = asyncio.Semaphore(concurrency)
    async def one(msgs):
        async with sem:
            res = await client.sample_async(prompt=rend.build_generation_prompt(msgs, effort=EFFORT), num_samples=1,
                    sampling_params=tinker.SamplingParams(max_tokens=max_tokens, temperature=0.0, stop=rend.get_stop_sequences()))
            return get_text_content(rend.parse_response(res.sequences[0].tokens)[0])
    return await asyncio.gather(*(one(m) for m in prompts))

def score(name, rows, preds):
    pres = [M.preservation(p, r["input"]) for p, r in zip(preds, rows)]
    tl = [M.tldr_check(p, r["input"]) for p, r in zip(preds, rows)]; tl_v = [x for x in tl if x is not None]
    st = [M.structure(p) for p in preds]; fl = [x for x in (M.flesch(p) for p in preds) if x is not None]
    mean = lambda xs: round(statistics.mean(xs), 2) if xs else None
    return dict(system=name, n=len(rows),
        words_dropped_pct=mean([100 * x["dropped"] for x in pres]), words_changed_pct=mean([100 * x["changed"] for x in pres]),
        words_added_pct=mean([100 * x["added"] for x in pres]), docs_all_words_kept_pct=mean([100 * x["exact_words"] for x in pres]),
        tldr_present_pct=mean([100 * s["has_tldr"] for s in st]), tldr_verbatim_pct=mean([100 * x for x in tl_v]),
        headings=mean([s["headings"] for s in st]), max_heading_depth=mean([s["max_depth"] for s in st]),
        avg_par_words=mean([s["avg_par_words"] for s in st]), max_par_words=mean([s["max_par_words"] for s in st]),
        list_items=mean([s["list_items"] for s in st]), bold_terms=mean([s["bold"] for s in st]), flesch=mean(fl))

JUDGE = ("Two versions of the same document are shown. They contain the same words. Which one is easier to read and scan "
         "for a busy reader? Answer with exactly one letter: A or B.\n\n=== Version A ===\n{a}\n\n=== Version B ===\n{b}\n\nAnswer:")

async def judge(rows, left, right, seed=0):
    from tinker_cookbook.renderers import Message
    rng = random.Random(seed); flips = [rng.random() < 0.5 for _ in rows]
    prompts = [[Message(role="user", content=JUDGE.format(a=(r if f else l), b=(l if f else r)))] for l, r, f in zip(left, right, flips)]
    outs = await sample_all(prompts, concurrency=8, max_tokens=1500)
    wins = ties = 0; n = 0
    for o, f in zip(outs, flips):
        ms = re.findall(r"(?:ANSWER[:\s*]*|VERSION\s+|\*\*|^|\s)([AB])\b", o.split("<|content_text|>")[-1].upper()); m = ms[-1] if ms else None
        if not m: ties += 1; continue
        pick_left = (m == "B") if f else (m == "A"); wins += pick_left; n += 1
    return dict(left_win_pct=round(100 * wins / max(1, n), 1), n_valid=n, unparsed=ties)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--sampler"); ap.add_argument("--limit", type=int); ap.add_argument("--stage", default="all")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(HERE / "data/test.jsonl")][: a.limit]
    walls = [r["input"] for r in rows]
    preds = {"wall": walls, "rules": [rules.rule_baseline(w) for w in walls], "gold": [r["target"] for r in rows]}
    for s in ("base", "finetune"):
        f = RES / f"preds_{s}.json"
        if f.exists() and not a.stage == "regen": preds[s] = json.loads(f.read_text()); continue
        if s == "finetune" and not a.sampler: continue
        if s == "base" and a.stage == "finetune": continue
        preds[s] = asyncio.run(sample_all([messages(w) for w in walls], a.sampler if s == "finetune" else None))
        f.write_text(json.dumps(preds[s]))
    table = [score(s, rows, preds[s]) for s in ("wall", "rules", "base", "finetune", "gold") if s in preds]
    (RES / "summary.json").write_text(json.dumps(table, indent=2))
    for t in table: print(json.dumps(t))
    if "finetune" in preds and "base" in preds:
        js = {}
        for name, l, r in (("finetune_vs_base", "finetune", "base"), ("finetune_vs_rules", "finetune", "rules"),
                           ("finetune_vs_wall", "finetune", "wall"), ("rules_vs_wall", "rules", "wall"), ("gold_vs_wall", "gold", "wall")):
            js[name] = asyncio.run(judge(rows, preds[l], preds[r])); print(name, js[name])
        (RES / "judge.json").write_text(json.dumps(js, indent=2))

if __name__ == "__main__": main()
