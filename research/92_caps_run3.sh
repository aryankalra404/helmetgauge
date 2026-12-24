#!/bin/bash
# Round 10, second set of copies. They start from small_p, a copy made before any Pexels clip was used, taught police cameras and rain again (clean_r), and see no Pexels picture (Pexels does not allow automatic collecting for machine learning).
# More riders in caps read by eye, and heads blurred at random. Chosen by the rule in 82 (--ten --clean), then taught once more on everything.
set -e
if [ ! -f local/rider/clean_r.safetensors ]; then
  python -W ignore research/46_train_further.py clean_r --start small_p --steps 7000 --bs 32 --lr 2.5e-5 --police .18 --all --rain .06 --hard 4 --also more3,night_guess --guesses .4 --nots .1 --weather .35 --workers 10
  python -W ignore -c "import importlib, numpy as np; importlib.import_module('28_pack_rider_model').pack('clean_r', np.array([[1.667081136170087, 0.17157213799291424, -1.5262620893217744], [1.4298246529971501, -0.0016879789747738633, 0.06503062262569989], [1.733624496390379, -0.6878550595189665, -1.1533412832940235], [1.1160925224972802, 0.08484488149598297, 0.32007474746035147], [0.9913412318287366, 0.34390113530853716, 0.15006435066494994], [1.0255454201980134, 1.2144248028232514, -0.4831172022699841], [0.7723751949774262, 1.2498270805366296, -0.9867582959877169]]), 'local/rider/clean_r.safetensors')"
fi
base="--start clean_r --bs 32 --police .17 --all --rain .06 --hard 4 --also more3,night_guess --nots .08 --weather .35 --workers 10 --caps 30 --jodhpur .06 --covers 25 --doubt .2"
declare -A V=([el_1]="--steps 6000 --lr 2e-5 --guesses .35 --fresh .12" [el_2]="--steps 6000 --lr 2e-5 --guesses .35 --fresh .12 --headblur .25" [el_3]="--steps 4000 --lr 2e-5 --guesses .25 --fresh .2 --headblur .25" [el_4]="--steps 3000 --lr 1e-5 --guesses .3 --fresh .2 --headblur .15")
for n in el_1 el_2 el_3 el_4; do [ -f local/rider/$n.pt ] || python -W ignore research/46_train_further.py $n $base ${V[$n]} --hold-covers; done
python -W ignore research/82_choose_caps.py choose final2 el_1 el_2 el_3 el_4 --ten --clean
read -r best keep < <(python -c "import json; b = json.load(open('local/pass/caps_choice10.json'))['best']; print(*((b['name'], b['keep']) if b else ('none', 0)))")
echo "chosen $best $keep"; [ "$best" = none ] && { echo ALLDONE; exit 0; }
python -W ignore research/46_train_further.py el_all $base ${V[$best]}
python -W ignore research/82_choose_caps.py mix clean_r el_all $keep el_new; chmod -R a+rX local/rider local/pass; echo ALLDONE
