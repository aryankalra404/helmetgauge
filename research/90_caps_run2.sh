#!/bin/bash
# Round 10: as 83, with the wrong guesses put right, doubted guesses counting little, and new riders. Four settings with a quarter kept out, one chosen by the rule in 82, then once more on everything.
set -e
base="--start final2 --bs 32 --police .15 --all --rain .05 --clips .11 --hard 4 --also more3,night_guess --nots .08 --weather .3 --workers 10 --caps 30 --jodhpur .05 --guesses .4"
declare -A V=([ten_1]="--steps 2000 --lr 1e-5 --covers 25 --fresh .08 --doubt .2" [ten_2]="--steps 3000 --lr 2e-5 --covers 25 --fresh .08 --doubt .2" [ten_3]="--steps 4000 --lr 2e-5 --covers 50 --fresh .12 --doubt .2" [ten_4]="--steps 4000 --lr 3e-5 --covers 25 --fresh .12 --doubt 0")
for n in ten_1 ten_2 ten_3 ten_4; do [ -f local/rider/$n.pt ] || python -W ignore research/46_train_further.py $n $base ${V[$n]} --hold-covers; done
python -W ignore research/82_choose_caps.py choose final2 ten_1 ten_2 ten_3 ten_4 --ten
read -r best keep < <(python -c "import json; b = json.load(open('local/pass/caps_choice10.json'))['best']; print(*((b['name'], b['keep']) if b else ('none', 0)))")
echo "chosen $best $keep"; [ "$best" = none ] && { echo ALLDONE; exit 0; }
python -W ignore research/46_train_further.py ten_all $base ${V[$best]}
python -W ignore research/82_choose_caps.py mix final2 ten_all $keep ten_new; chmod -R a+rX local/rider local/pass; echo ALLDONE
