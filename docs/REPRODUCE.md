# Redo the numbers

Everything heavy goes to `local/`, which is not in the repo. Run from the repo folder after
`uv sync --extra vision --extra train`, with `uv run python research/NAME.py`.

| Step | Scripts |
|---|---|
| Get the pictures | `01_download.py`, `11_fresh_test.py` |
| Round 1: find and label heads, train, test once | `02` to `09` |
| Round 2: run the better finder, label two-up bikes and unsure heads, train | `10_find_again.py`, `13_pick_two_up.py`, `13_pick_unsure_heads.py`, `14_train_again.py` |
| Lock the new test labels, test once, score | `12_lock_fresh_labels.py`, `15_run_fresh_test.py`, `15_score_fresh_test.py` |
| Example project | `16_make_demo.py` |
| Second reader page and agreement | `17_second_reader_page.py`, `18_second_reader_score.py` |

**To check the score without any models or pictures:** `uv run python research/15_score_fresh_test.py`. It only needs
the locked labels and the saved predictions in `data/`.

The training steps also use a few files from a first small study that is not in the repo, so retraining from zero gives
slightly different weights. The weights that were tested are in `src/helmetgauge/weights.npz`.
