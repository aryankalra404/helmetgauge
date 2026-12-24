#!/bin/bash
# Round 10, third set of copies: as 92, plus sharp daytime riders read by eye (94). Practice now has sharp riders too, and the copies of 92 stand in the same choice (rule in 82).
set -e
while pgrep -f 92_caps_run3 > /dev/null; do sleep 10; done
base="--start clean_r --bs 32 --police .16 --all --rain .06 --hard 4 --also more3,night_guess --nots .08 --weather .3 --workers 10 --caps 30 --jodhpur .06 --covers 25 --doubt .2"
declare -A V=([tw_1]="--steps 5000 --lr 2e-5 --guesses .3 --fresh .12 --clear .12" [tw_2]="--steps 5000 --lr 2e-5 --guesses .25 --fresh .15 --clear .15 --headblur .2" [tw_3]="--steps 3000 --lr 2e-5 --guesses .3 --fresh .15 --clear .2")
for n in tw_1 tw_2 tw_3; do [ -f local/rider/$n.pt ] || python -W ignore research/46_train_further.py $n $base ${V[$n]} --hold-covers; done
python -W ignore research/82_choose_caps.py choose final2 tw_1 tw_2 tw_3 el_1 el_2 el_3 el_4 --ten --clean
read -r best keep < <(python -c "import json; b = json.load(open('local/pass/caps_choice10.json'))['best']; print(*((b['name'], b['keep']) if b else ('none', 0)))")
echo "chosen $best $keep"; [ "$best" = none ] && { echo ALLDONE; exit 0; }
if [[ $best == el_* ]]; then  # a copy of 92 won: its own recipe, on everything
  eval "$(grep '^base=' research/92_caps_run3.sh)"; eval "$(grep '^declare' research/92_caps_run3.sh)"
fi
python -W ignore research/46_train_further.py tw_all $base ${V[$best]}
python -W ignore research/82_choose_caps.py mix clean_r tw_all $keep tw_new
chmod -R a+rX local/rider local/pass; echo ALLDONE
