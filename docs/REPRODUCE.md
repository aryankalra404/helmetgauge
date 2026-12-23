# Redo the numbers

Everything heavy goes to `local/`, which is not in the repo. Run from the repo folder after
`uv sync --extra vision --extra train`, with `PYTHONPATH=research uv run python research/NAME.py`.

## Round 3: video, and the new rider model

| Step | Scripts |
|---|---|
| Get video clips (`far.py` reads only the clips asked for) | `21_jodhpur_clips.py`, `22_myanmar_clips.py` |
| Try the following on practice towns | `23_follow_practice.py`, `29_real_riders.py` |
| Cut training pictures, train the rider model, pack it for the app | `26_make_crops.py`, `27_train_rider_model.py`, `28_pack_rider_model.py` |
| Video test: watch the clips as the app does, then score | `24_watch_clips.py`, `25_score_video.py` |
| New Indian test: draw pictures, lock labels, run once, score | `30` to `33` |
| Example project | `34_demo_predictions.py`, `16_make_demo.py` |
| Does the number of pictures explain T5? | `35_set_size.py` |
| Copy all numbers into the docs | `19_write_results.py` |

**To check the Indian score without any models or pictures:** `uv run python research/33_score_fresh_india_test.py`. It
only needs the locked labels and the saved predictions in `data/`.

## Rounds 1 and 2: the older models

These scripts need the app as it was then. Get that version next to this one first:
`git worktree add ../helmetgauge-round-2 round-2`

| Step | Scripts |
|---|---|
| Get the pictures | `01_download.py`, `11_fresh_test.py` |
| Round 1: find and label heads, train, test once | `02` to `09` |
| Round 2: run the better finder, label two-up bikes and unsure heads, train | `10_find_again.py`, `13_pick_two_up.py`, `13_pick_unsure_heads.py`, `14_train_again.py` |
| Lock the new test labels, test once, score | `12_lock_fresh_labels.py`, `15_run_fresh_test.py`, `15_score_fresh_test.py` |
| Second reader page and agreement | `17_second_reader_page.py`, `18_second_reader_score.py` |

The training steps also use a few files from a first small study that is not in the repo, so retraining from zero gives
slightly different weights. The weights that were tested in round 2 are in that version, in `src/helmetgauge/weights.npz`.
