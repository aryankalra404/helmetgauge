#!/bin/bash
# Round 10, second set of copies. They start from small_r, the last copy made before any Pexels clip was used, and see no Pexels picture (Pexels does not allow automatic collecting for machine learning).
# More riders in caps read by eye, and heads blurred at random. Chosen by the rule in 82 (--ten --clean), then taught once more on everything.
set -e
base="--start small_r --bs 32 --police .17 --all --rain .06 --hard 4 --also more3,night_guess --nots .08 --weather .35 --workers 10 --caps 30 --jodhpur .06 --covers 25 --doubt .2"
declare -A V=([el_1]="--steps 6000 --lr 2e-5 --guesses .35 --fresh .12" [el_2]="--steps 6000 --lr 2e-5 --guesses .35 --fresh .12 --headblur .25" [el_3]="--steps 4000 --lr 2e-5 --guesses .25 --fresh .2 --headblur .25" [el_4]="--steps 3000 --lr 1e-5 --guesses .3 --fresh .2 --headblur .15")
for n in el_1 el_2 el_3 el_4; do [ -f local/rider/$n.pt ] || python -W ignore research/46_train_further.py $n $base ${V[$n]} --hold-covers; done
python -W ignore research/82_choose_caps.py choose final2 el_1 el_2 el_3 el_4 --ten --clean
read -r best keep < <(python -c "import json; b = json.load(open('local/pass/caps_choice10.json'))['best']; print(*((b['name'], b['keep']) if b else ('none', 0)))")
echo "chosen $best $keep"; [ "$best" = none ] && { echo ALLDONE; exit 0; }
python -W ignore research/46_train_further.py el_all $base ${V[$best]}
python -W ignore research/82_choose_caps.py mix small_r el_all $keep el_new; chmod -R a+rX local/rider local/pass; echo ALLDONE
