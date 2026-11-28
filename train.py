"""LoRA SFT on the free-tier Inkling 2 Mini. $0 cap: refuses any other model id.
Usage: python train.py [--smoke] [--epochs 2] [--batch 16] [--lr 3e-4] [--rank 32]"""
import argparse, asyncio, json, math, os, pathlib, random, sys, time
from common import FREE_MODEL, EFFORT, assert_free, messages, renderer

ROOT = pathlib.Path(__file__).resolve().parent

def to_datum(rend, row):
    from tinker_cookbook.supervised.common import datum_from_model_input_weights
    mi, w = rend.build_supervised_example(messages(row["input"], row["target"]), effort=EFFORT)
    return datum_from_model_input_weights(mi, w)

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true", help="2 steps, tiny batch, to verify the pipeline")
    ap.add_argument("--epochs", type=int, default=2); ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--rank", type=int, default=32)
    ap.add_argument("--model", default=FREE_MODEL); ap.add_argument("--ttl_days", type=int, default=30)
    a = ap.parse_args()
    assert_free(a.model)
    if not os.environ.get("TINKER_API_KEY"): sys.exit("BLOCKED: TINKER_API_KEY not set")
    import tinker
    from tinker import types
    rend = renderer()
    train = [json.loads(l) for l in open(ROOT / "data/train.jsonl")]
    val = [json.loads(l) for l in open(ROOT / "data/val.jsonl")][:32]
    if a.smoke: train, val, a.epochs, a.batch = train[:4], val[:2], 1, 2
    sc = tinker.ServiceClient()
    tc = await sc.create_lora_training_client_async(base_model=a.model, rank=a.rank, seed=0,
                                                    user_metadata={"project": "eazyreader-md-cleanup"})
    vdata = [to_datum(rend, r) for r in val]
    steps_per_epoch = math.ceil(len(train) / a.batch); total = steps_per_epoch * a.epochs
    log = open(ROOT / "results/train_log.jsonl", "a"); step = 0; t0 = time.time()
    rng = random.Random(0)
    for ep in range(a.epochs):
        order = train[:]; rng.shuffle(order)
        for i in range(0, len(order), a.batch):
            batch = [to_datum(rend, r) for r in order[i:i + a.batch]]
            lr = a.lr * (1 - step / total)
            fb = await tc.forward_backward_async(batch, "cross_entropy")
            op = await tc.optim_step_async(types.AdamParams(learning_rate=lr))
            fbr = await fb; await op
            ntok = sum(sum(d.loss_fn_inputs["weights"].data) for d in batch)
            rec = {"step": step, "epoch": ep, "lr": lr, "train_loss_per_tok": fbr.metrics["loss:sum"] / max(1, ntok)}
            if step % 25 == 0 or step == total - 1:
                vr = await (await tc.forward_async(vdata, "cross_entropy"))
                vt = sum(sum(d.loss_fn_inputs["weights"].data) for d in vdata)
                rec["val_loss_per_tok"] = vr.metrics["loss:sum"] / max(1, vt)
            rec["elapsed_s"] = round(time.time() - t0, 1)
            print(json.dumps(rec), flush=True); log.write(json.dumps(rec) + "\n"); log.flush(); step += 1
    name = "smoke" if a.smoke else f"md-cleanup-r{a.rank}-e{a.epochs}"
    res = await (await tc.save_weights_for_sampler_async(name, ttl_seconds=(1 if a.smoke else a.ttl_days) * 86400))
    print("SAMPLER_PATH", res.path)
    (ROOT / "results" / f"sampler_{name}.txt").write_text(res.path + "\n")

if __name__ == "__main__":
    (ROOT / "results").mkdir(exist_ok=True)
    asyncio.run(main())
