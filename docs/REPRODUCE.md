# Redo the numbers

Everything heavy goes to `local/`, which is not in the repo. The `git worktree` steps below need the git history, which is not in the ZIP. The author can share it. Run from the repo folder after
`uv sync --extra vision --extra train`, with `PYTHONPATH=research uv run python research/NAME.py`.

## Rounds 4 and 5: seeing a rise

| Step | Scripts |
|---|---|
| Find a better way to choose who is checked | `36_picking_rule.py` |
| Round 4, new Myanmar clips: watch, then score | `24_watch_clips.py`, `37_score_rise_test.py` |
| Does the planner's advice hold? | `38_planner_promise.py` |
| Round 5, new Indian pictures: draw, lock labels, run once, score | `39` to `42` |
| Afterwards: why India came out as it did, and other starting rates | `43_why_india.py`, `44_advice_by_start.py` |

**To check round 5 without any models or pictures:** `PYTHONPATH=research uv run python research/42_score_india_rise.py`

## After round 5: a better rider model

| Step | Scripts |
|---|---|
| Cut training pictures from the used-up clips and photos | `45_more_training.py` |
| Get unlabelled Bengaluru photos and let the model label them | `48_unlabelled_photos.py`, `49_guess_labels.py` |
| Train further, with some towns kept out to compare | `46_train_further.py`, `47_compare_models.py` |

## Night, rain and police cameras

| Step | Scripts |
|---|---|
| Night photos from Delhi, and guesses for them by a bigger model | `57_night_photos.py`, `61_night_finder_photos.py`, `63_night_riders.py` |
| Train the finder on the dark, mend it, check it at night and by day | `62_train_finder.py`, `68_mend_finder.py`, `73_finder_by_day.py` |
| Riders from clips, the Jodhpur rain drive and Kerala police cameras | `65_weather_riders.py`, `59_rain_riders.py`, `69_police_cameras.py`, `70_police_day.py`, `71_rain_test.py split` |
| Train the rider model further and score it on practice pictures | `46_train_further.py`, `72_weather_practice.py` |
| Choose the finder by what the whole app counts | `74_choose_finder.py` |
| Does the tool know when its camera stands still? | `75_camera_still.py` |
| The tests, once each | `52_run_india_video.py final`, `66_run_weather.py final`, `66_run_weather.py stills`, `69_police_cameras.py final`, `71_rain_test.py final` |
| After the tests: caps, scarves and turbans | `76_caps_look.py` |
| One try at caps, scarves and turbans (round 9, not used) | `77_cap_photos.py` to `84_jodhpur_covers.py`, `81_cover_test.py final` |
| Second try at caps (round 10, not used) | `85_*.py` to `98_choose_closer.py`, `87_cover_test2.py final` |
| Clear daytime photos (round 11) | `93_clear_riders.py final` |
| Write the tables | `19_write_results.py`, `67_pitch_facts.py` |

The scripts of rounds 3 to 5 used the finder as IISc made it. To repeat those counts exactly: `git worktree add ../helmetgauge-round-5 round-5`.

## Round 3: video, and the new rider model

| Step | Scripts |
|---|---|
| Get video clips (`far.py` reads only the clips asked for) | `21_jodhpur_clips.py`, `22_myanmar_clips.py` |
| Try the following on practice towns | `23_follow_practice.py`, `29_real_riders.py` |
| Cut training pictures, train the rider model, pack it for the app | `26_make_crops.py`, `27_train_rider_model.py`, `28_pack_rider_model.py` |
| Video test: watch the clips as the app does, then score | `24_watch_clips.py`, `25_score_video.py` |
| New Indian test: draw pictures, lock labels, run once, score | `30` to `33` |
| Example project | `34_demo_predictions.py`, `16_make_demo.py` |
| Real Delhi accident spots, not counted yet | `96_delhi_places.py` |
| All of India on the map: people killed without a helmet by state | `99_india_map.py` |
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
