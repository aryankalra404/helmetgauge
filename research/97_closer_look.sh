#!/bin/bash
# Round 10, fourth set: the recipe of tw_1 (95) with a closer look. hi = the same view in bigger pictures; hd = the heads only, bigger. Each once with practice riders kept out (to choose with 98) and once on everything.
set -e
base="--start clean_r --bs 32 --police .16 --all --rain .06 --hard 4 --also more3,night_guess --nots .08 --weather .3 --workers 11 --caps 30 --jodhpur .06 --covers 25 --doubt .2 --steps 5000 --lr 2e-5 --guesses .3 --fresh .12 --clear .12"
declare -A V=([hi]="--bigger 392" [hd]="--bigger 336 --low .36")
one() { python -W ignore research/46_train_further.py $1_1 $base ${V[$1]} --hold-covers; python -W ignore research/46_train_further.py $1_all $base ${V[$1]}; }
one hi > local/hi.log 2>&1 & a=$!; one hd > local/hd.log 2>&1 & b=$!
wait $a; wait $b
python - <<'P'
import importlib, json, numpy as np
from safetensors import safe_open
P28 = importlib.import_module("28_pack_rider_model")
with safe_open("local/rider/clean_r.safetensors", "pt") as f: fit = np.array(json.loads(f.metadata()["fit"]))
for n in ("hi_1", "hi_all", "hd_1", "hd_all"): P28.pack(n, fit, f"local/rider/{n}.safetensors")
P
chmod -R a+rX local; echo ALLDONE
