"""LoRA SFT for easy-reading restyle on the FREE Inkling 2 Mini only ($0 cap)."""
import argparse, asyncio, json, math, os, pathlib, random, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
from common_er import FREE_MODEL, EFFORT, assert_free, messages, renderer

def to_datum(rend, row, ver="v1"):
    from tinker_cookbook.supervised.common import datum_from_model_input_weights
    mi, w = rend.build_supervised_example(messages(row["input"], row["target"], ver), effort=EFFORT)
    return datum_from_model_input_weights(mi, w)

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=2); ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--rank", type=int, default=32)
    ap.add_argument("--ttl_days", type=int, default=7); ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--name", default="easyread-r32-e2"); ap.add_argument("--data", default="data"); ap.add_argument("--ver", default="v1"); ap.add_argument("--export", action="store_true")
    a = ap.parse_args(); assert_free(FREE_MODEL)
    if not os.environ.get("TINKER_API_KEY"): sys.exit("BLOCKED: no key")
    import tinker
    from tinker import types
    rend = renderer()
    train = [json.loads(l) for l in open(HERE / a.data / "train.jsonl")][: a.limit]
    val = [json.loads(l) for l in open(HERE / a.data / "val.jsonl")][:32]
    sc = tinker.ServiceClient()
    tc = await sc.create_lora_training_client_async(base_model=FREE_MODEL, rank=a.rank, seed=0, user_metadata={"project": "eazyreader-easyread"})
    vdata = [to_datum(rend, r, a.ver) for r in val]; vt = sum(sum(d.loss_fn_inputs["weights"].data) for d in vdata)
    total = math.ceil(len(train) / a.batch) * a.epochs
    (HERE / "results").mkdir(exist_ok=True); log = open(HERE / f"results/train_log_{a.name}.jsonl", "a"); step = 0; t0 = time.time(); rng = random.Random(0)
    for ep in range(a.epochs):
        order = train[:]; rng.shuffle(order)
        for i in range(0, len(order), a.batch):
            batch = [to_datum(rend, r, a.ver) for r in order[i:i + a.batch]]
            lr = a.lr * (1 - step / total)
            fb = await tc.forward_backward_async(batch, "cross_entropy"); op = await tc.optim_step_async(types.AdamParams(learning_rate=lr))
            fbr = await fb; await op
            ntok = sum(sum(d.loss_fn_inputs["weights"].data) for d in batch)
            rec = {"step": step, "epoch": ep, "lr": round(lr, 7), "train_loss_per_tok": fbr.metrics["loss:sum"] / max(1, ntok)}
            if step % 12 == 0 or step == 1 or step == total - 1:
                vr = await (await tc.forward_async(vdata, "cross_entropy")); rec["val_loss_per_tok"] = vr.metrics["loss:sum"] / max(1, vt)
            rec["elapsed_s"] = round(time.time() - t0, 1); print(json.dumps(rec), flush=True); log.write(json.dumps(rec) + "\n"); log.flush(); step += 1
    res = await (await tc.save_weights_for_sampler_async(a.name, ttl_seconds=a.ttl_days * 86400))
    print("SAMPLER_PATH", res.path)
    if a.export:
        st = await (await tc.save_state_async(a.name + "-state", ttl_seconds=a.ttl_days * 86400)); print("STATE_PATH", st.path)
        ex = await (await tc.save_weights_external_async(a.name + "-hf", ttl_seconds=a.ttl_days * 86400)); print("EXTERNAL_PATH", ex.path)
        (HERE / "results" / f"external_{a.name}.txt").write_text(ex.path + "\n"); (HERE / "results" / f"sampler_{a.name}.txt").write_text(res.path + "\n")
    print("EXPIRES_AT", __import__("datetime").datetime.now(__import__("datetime").timezone.utc) + __import__("datetime").timedelta(days=a.ttl_days))

if __name__ == "__main__": asyncio.run(main())
