#!/bin/bash
# Round 9: train three copies with a quarter of the new labels kept out, choose by the rule in 82, then train the chosen setting once more on all of them.
set -e
base="--start final2 --bs 32 --police .16 --all --rain .05 --clips .12 --hard 4 --also more3,night_guess --nots .1 --weather .35 --workers 8 --caps 30 --jodhpur .06"
declare -A V=([caps_1]="--steps 2000 --lr 1e-5 --covers 60 --guesses .4" [caps_2]="--steps 3000 --lr 2e-5 --covers 120 --guesses .4" [caps_3]="--steps 2500 --lr 2e-5 --covers 200 --guesses .5")
[ -f local/rider/final2.safetensors ] || cp src/helmetgauge/riders.safetensors local/rider/final2.safetensors
for n in caps_1 caps_2 caps_3; do [ -f local/rider/$n.pt ] || python -W ignore research/46_train_further.py $n $base ${V[$n]} --hold-covers; done
python -W ignore research/82_choose_caps.py choose final2 caps_1 caps_2 caps_3
read -r best keep < <(python -c "import json; b = json.load(open('local/pass/caps_choice.json'))['best']; print(*( (b['name'], b['keep']) if b else ('none', 0)))")
echo "chosen $best $keep"; [ "$best" = none ] && exit 0
python -W ignore research/46_train_further.py caps_all $base ${V[$best]}
python -W ignore research/82_choose_caps.py mix final2 caps_all $keep caps_new; echo ALLDONE
