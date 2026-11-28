#!/usr/bin/env bash
# End-to-end: $0 preflight -> smoke -> train -> eval (base, finetune, linters) -> postflight billing check.
# Key: set the TINKER_API_KEY environment variable. The key is never echoed.
set -euo pipefail
cd "$(dirname "$0")"
. .venv/bin/activate
[ -n "${TINKER_API_KEY:-}" ] || { echo "BLOCKED: no Tinker API key"; exit 2; }
python preflight.py
python train.py --smoke
python preflight.py
python train.py --epochs 2 --batch 16 --lr 3e-4 --rank 32 | tee results/train_stdout.txt
SAMPLER=$(cat results/sampler_md-cleanup-r32-e2.txt)
python eval.py --systems base
python eval.py --systems finetune --sampler "$SAMPLER"
python eval.py
python preflight.py --post
