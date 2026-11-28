"""$0-cap checks. Run before any training/sampling and after (with --post) to read billed usage.
Never prints the API key."""
import argparse, datetime as dt, json, os, sys
from common import FREE_MODEL

def hour(t): return t.replace(minute=0, second=0, microsecond=0)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--post", action="store_true"); ap.add_argument("--hours", type=int, default=48)
    a = ap.parse_args()
    if not os.environ.get("TINKER_API_KEY"):
        sys.exit("BLOCKED: TINKER_API_KEY not set")
    import tinker
    rest = tinker.RestClient()
    caps = rest.get_server_capabilities().result()
    m = [x for x in caps.supported_models if x.model_name == FREE_MODEL]
    print("free model listed:", bool(m), m[0].model_dump() if m else "")
    if not m: sys.exit("STOP: free-tier model not offered to this account")
    st = rest.get_current_checkpoint_storage_usage().result()
    rate = st.effective_rate_usd_per_gigabyte_month or 0.0
    est = sum((i.estimated_monthly_cost_usd or 0) for i in st.data)
    print(f"checkpoint storage rate ${rate}/GB-mo, projected ${est:.4f}/mo, checkpoints {sum(i.checkpoint_count for i in st.data)}")
    now = hour(dt.datetime.now(dt.timezone.utc)) + dt.timedelta(hours=1)
    u = rest.get_billing_usage(now - dt.timedelta(hours=a.hours), now).result()
    cost = sum((e.estimated_cost_usd or 0) for e in u.data)
    nonfree = sorted({e.base_model for e in u.data if (e.estimated_cost_usd or 0) > 0})
    print(f"billing usage last {a.hours}h: ${cost:.6f} estimated; paid models used: {nonfree}")
    if rate > 0 or est > 0:
        sys.exit("STOP: organization is on paid checkpoint storage; saving checkpoints would cost money")
    if cost > 0:
        sys.exit("STOP: non-zero billed usage detected")
    print("OK: $0 checks passed")

if __name__ == "__main__":
    main()
