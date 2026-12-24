#!/bin/bash
# Round 10, second set of copies: more riders in caps read by eye, short training (long training did worse in 90), and heads blurred at random. Chosen by the rule in 82, then taught once more on everything.
set -e
base="--start final2 --bs 32 --police .15 --all --rain .05 --clips .11 --hard 4 --also more3,night_guess --nots .08 --weather .3 --workers 10 --caps 30 --jodhpur .05 --covers 25 --doubt .2"
declare -A V=([el_1]="--steps 2000 --lr 1e-5 --guesses .4 --fresh .12" [el_2]="--steps 2000 --lr 1e-5 --guesses .4 --fresh .12 --headblur .25" [el_3]="--steps 3000 --lr 1e-5 --guesses .25 --fresh .2 --headblur .25" [el_4]="--steps 1500 --lr 2e-5 --guesses .3 --fresh .2 --headblur .25")
for n in el_1 el_2 el_3 el_4; do [ -f local/rider/$n.pt ] || python -W ignore research/46_train_further.py $n $base ${V[$n]} --hold-covers; done
python -W ignore research/82_choose_caps.py choose final2 el_1 el_2 el_3 el_4 --ten
read -r best keep < <(python -c "import json; b = json.load(open('local/pass/caps_choice10.json'))['best']; print(*((b['name'], b['keep']) if b else ('none', 0)))")
echo "chosen $best $keep"; [ "$best" = none ] && { echo ALLDONE; exit 0; }
python -W ignore research/46_train_further.py el_all $base ${V[$best]}
python -W ignore research/82_choose_caps.py mix final2 el_all $keep el_new; chmod -R a+rX local/rider local/pass; echo ALLDONE
