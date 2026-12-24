# Test plan, written before the final test was run

Written 23 Dec 2026. At this point no model had been run on the test frames.

**Fresh test set.** 160 frames drawn at random (seed 20261223) from UVH-26-Val, each with 3 or more two-wheelers at
least 150 pixels high. None was used in the first study. They hold 752 two-wheelers, 520 of them ridden. The labels were
read by eye by an AI assistant from enlarged crops, before any model ran, and locked in `data/test2_labels.json`
(sha256 starts `cddbfb9f`). By eye, 73.1% of 453 readable people wore helmets: 76.8% of drivers, 55.1% of passengers.

**What is tested.** The whole tool, frozen: it gets full frames only. It must find the two-wheelers itself. Its helmet
model was trained on other frames (`research/07_train.py`). Same city cameras, so this does not show it works elsewhere.

Rule for matching: a found two-wheeler matches a labelled one if their boxes overlap by half or more (IoU 0.5).

| Test | What | Pass mark |
|---|---|---|
| **T1 Count** (the checkpoint) | Wearing rate from the computer alone, against the eye labels | Within 5 points |
| **T2 Single riders** | On one-person vehicles, balanced accuracy at saying helmet or no helmet. A missed rider counts as wrong | 85% or more |
| **T3 Human check** | A person checks 100 random vehicles out of all those the tool matched. Repeat 1,000 times with different random picks | Middle error 3 points or less, **and** the 95% range holds the true rate at least 90% of the time |
| **T4 No false victories** | Two surveys resampled from the same frames, so nothing changed. 1,000 pairs, 100 vehicles checked in each | Says "rose" or "fell" 7.5% of the time or less |
| **T5 Real rises are seen** | As T4, but the second survey has a true rise of about 15 points, made by leaving out some vehicles with bare heads | Says "rose" 80% of the time or more |

Reported without a mark: drivers and passengers apart, share of two-wheelers found, how often the plan picks the right
two of eight pretend places, and accuracy by head size.

**If a test fails** it is reported as failed. The marks will not be changed, and these frames will not be used to improve
the tool and then quoted again. T1 failing means recommending the backup idea.

**What T3 to T5 do not show.** The pretend surveys reuse real riders from real frames, but the change is made by us. They
test the sums, not a real helmet drive.

---

# Round 2, also written before its run

Written 23 Dec 2026, after round 1 and before any model saw the new frames.

**What round 1 showed.** T1, T3 and T4 passed. T2 and T5 failed (`docs/RESULTS.md`). The tool missed 1 in 6 riders,
missed about half of all passengers, and sometimes took a neighbour for a passenger. The round 1 frames are now used up:
they were used to fix this, and no score on them will be quoted for the new version.

**What was changed.** The two-wheeler finder now runs at the picture size it was trained at. A stronger pose model finds the
people. Two new small models judge "is it ridden" and "is there a second rider". The helmet model was retrained with the
round 1 labels added.

**New test set.** 240 frames drawn at random (seed 20261224) from UVH-26-Val with the same rule, none used before. They hold
1,084 two-wheelers, 753 of them ridden. Labels were read by eye by an AI assistant from enlarged crops, before any model
ran, and locked in `data/test3_labels.json` (sha256 starts `88cced27`). By eye, 67.9% of 639 readable people wore helmets:
72.1% of 530 drivers, 47.7% of 109 passengers.

*Correction, 23 Dec, before any model ran on these frames:* the first locked file (sha256 `f179fe63`, still in the git
history) had 22 vehicles between 700 and 909 typed in differently from the notes made while looking at the pictures. They
were put back to the notes and the file was locked again. The rate by eye moved from 68.1% to 67.9%.

**Marks.** T1 to T5 are the same tests with the same pass marks. One more, because passengers were the weak spot:

| Test | What | Pass mark |
|---|---|---|
| **T6 Passengers** | Passenger wearing rate from the computer alone, against the eye labels | Within 10 points |

How T2 is judged now: on a one-person vehicle the tool's answer is that of the clearest person it found, "no helmet" if that
chance is above one quarter (see below). If the vehicle was not found, has no person, or the tool thinks nobody is riding (chance under
one half), the rider counts as missed, and a miss counts as wrong. The scoring script is
`research/15_score_fresh_test.py`, saved before the run.

**Two rules changed on 23 Dec, still before any model ran on the new frames.** Both were chosen on used-up frames only.

- *Yes/no line.* Round 1 said "no helmet" above one half. The line is now one quarter, because about one rider in four has no
  helmet and T2 weighs both mistakes alike. The app's marked pictures use the same line. The wearing rate never uses a line:
  it adds up chances. The score at one half is reported too.
- *Which vehicles people check.* Round 1 picked the 100 checked vehicles all alike. The app now picks unsure vehicles more
  often, and the sums allow for it. T3, T4 and T5 use the app's rule. On used-up frames, with 100 checks, this moved T5 from about
  69% to 80%, right at the mark, so it may still fail.

What the used-up frames suggest for T2 is about 82%, below the mark. The mark stays at 85%.

The training labels had one mistake too: 32 of 302 newly labelled vehicles were saved differently from the notes made while
looking at the pictures. They were put back to the notes and the models were trained again.

The test runs once. Round 1 and round 2 are both reported.

---

# Video test (round 3), written before its run

Written 23 Dec 2026, while the test clips were still downloading and before any of them was opened or run.

**What is new.** The tool now follows each two-wheeler through a video and counts it once, puts several looks at a rider
together, and measures riders per hour. The helmet model is trained on two countries.

**Test set.** The HELMET dataset (`docs/DATA.md`): real roadside cameras in Myanmar, 10-second clips, with every motorbike
followed and labelled by the people who made the dataset, not by us. Mandalay and Nyaung-U were used for practice and
training. The test uses five other towns, 8 places: Bago (3), Naypyitaw (2), Pakokku, Pathein and Yangon. Up to 18 clips for
each place, picked at random (`research/22_myanmar_clips.py`). By the labels, the share of bare-headed drivers in these places runs from about
21% to 66%, so there is something to rank.

**Who counts as there.** Every labelled motorbike that is at least 140 pixels high at its best and labelled for half a second
or more. Everyone on it counts, children too. Scoring: `research/25_score_video.py`.

| Test | What | Pass mark |
|---|---|---|
| **V1 Counted once** | Two-wheelers counted, against the labels, all places together | Within 10% |
| **V2 Wearing rate, all places** | Computer alone, nobody checking | Within 5 points |
| **V3 Wearing rate, each place** | Computer alone, middle error over the 8 places | 5 points or less |
| **V4 After 100 checks** | Middle error over the places, and how often the 95% range holds the truth | 4 points or less, and 90% or more |
| **V5 Single riders** | Average of "bare heads found" and "helmets right"; a rider never followed counts as wrong | 85% or more |
| **V6 Where to go** | The two places with the lowest wearing rate by the labels are in the tool's lowest three | Both |

It is run once. A mark that is missed is reported as missed. If something is changed afterwards, these clips are used up.

**What it cannot show:** India (Myanmar's traffic and helmets are alike but not the same), night, or a real before and after.

---

# India photo test (round 3), written before its run

Written 23 Dec 2026, before any model saw the new frames.

**What changed since round 2.** One small model now looks at the whole two-wheeler and answers every question at once: is
it ridden, how many people, who has no helmet. It was trained on the used-up Indian frames of rounds 1 and 2 and on
practice clips from Mandalay and Nyaung-U. The round 2 frames are now used up, and no score on them will be quoted for the new model.

**New test set.** 120 frames drawn at random (seed 20261225) from UVH-26-Val with the same rule, none used before. They hold
588 two-wheelers, 386 of them ridden. Labels were read by eye by an AI assistant from enlarged crops, before any model ran,
and locked in `data/test4_labels.json` (sha256 starts `e3413d50`). By eye, 72.5% of 302 readable people wore helmets:
76.6% of 252 drivers, 52.0% of 50 passengers. The set is half the size of round 2, so its ranges are wider.

**Marks.** T1 to T6 again, with the same pass marks. For T2 the tool says "no helmet" when that chance is above one half,
because the new model's chances were trained to be right at one half. A rider not found, or judged "nobody riding", counts as wrong.

It is run once, with the final model. A missed mark is reported as missed.

**Frozen for both round 3 tests (video and India photos), 23 Dec 2026, 17:12 IST:** `src/helmetgauge/riders.safetensors`, sha256 starts `4144a69a`,
with the code of the commit that adds this line. On a practice town the earlier practice model reached 75.9% on single riders, so V5 may
well be missed. The mark stays at 85%.

---

# Seeing a rise (round 4), written before its run

Written 23 Dec 2026, while the clips were still downloading and before any of them was opened or run.

**Why.** Round 3 saw a real 15-point rise only 54% of the time (mark 80%). Used-up data showed one clear cause we could fix: the
older rule for *which vehicles a person checks* leaned too hard on the computer being right about clear cases. With the newer
model it was no better than picking all vehicles alike (`research/36_picking_rule.py`, `data/picking_rule.json`). The other
cause cannot be fixed by sums: with few pictures there are few riders, so more pictures or video are needed.

**What changed.** Only the picking rule (`who_to_check` in `stats.py`), and advice in the app on whether more checks or
more pictures would help. The helmet model, the tracker and the sums are the same as in round 3.

**Test set.** All the clips from the eight Myanmar test places that round 3 did not use, about 240. Labels by the makers of the
dataset. The places are the same as in round 3, so this is new footage but not new places.

**How.** A "before" and an "after" count are drawn from the clips by chance, 120 clips each (20 minutes of video). In the
"after" count, vehicles with a bare head are left out by chance until wearing is 15 points higher. In each count 100 vehicles are
checked, using the makers' labels as the person's answers. 2,000 tries. Scoring: `research/37_score_rise_test.py`.

| Test | What | Pass mark |
|---|---|---|
| **R1 Sees a rise** | A real 15-point rise is called "rose" | 80% or more |
| **R2 No false alarm** | No change, but called "rose" or "fell" | 7.5% or less |
| **R3 Range holds** | The 95% range of a single count holds the labelled rate | 92.5% or more |
| **R4 Better than the older rule** | Typical error after 100 checks, new rule against the older one, same clips | At least 5% smaller |
| **R5 Real time passing** | Each place's earlier clips against its later ones, as filmed: the range for the change holds the labelled change | 90% or more, all places together |

Also reported, with no mark (added 23 Dec 2026, still before any clip was opened): R1 to R3 one place at a time, with "before" and
"after" drawn from that place's own clips. That is closer to real use, because R1 mixes eight places, and riders from
different places differ more.

V1, V2, V3 and V5 are also worked out again on the new clips and reported, with no new marks: nothing about them changed.

On used-up clips R1 came out at 83%, so it can go either way. It is run once. A missed mark is reported as missed.

**What it cannot show:** India, night, or a real drive. The rise is made on the computer.

---

# Seeing a rise in India (round 5), written before its run

Written 23 Dec 2026, after round 4 was scored and before any model saw the new photos.

**What changed since round 4.** Nothing in the tool. This asks the same question on Indian roads.

**Test set.** 240 photos drawn at random (seed 20261226) from UVH-26-Val with the same rule, none used before. Labels were
read by eye by an AI assistant from enlarged crops, then checked a second time side by side by the same assistant, and locked in
`data/test5_labels.json` (sha256 starts `00023e79`).

| Test | What | Pass mark |
|---|---|---|
| **I1 Sees a rise, 100 checks** | "Before" and "after" of 240 photos each, a real 15-point rise is called "rose" | 80% or more |
| **I2 Sees a rise, following the app's advice** | The same, with as many checks and riders as the app's planner says for a 15-point rise | 80% or more |
| **I3 No false alarm** | No change, but called "rose" or "fell", in both I1 and I2 | 7.5% or less |
| **I4 Range holds** | The 95% range of a single count holds the labelled rate, 100 checks | 92.5% or more |
| **I5 Better than the older rule** | Typical error after 100 checks, new picking rule against the older one | At least 5% smaller |
| **I6 Computer alone** | Wearing rate, nobody checking | Within 5 points |
| **I7 Single riders** | Average of "bare heads found" and "helmets right" | 85% or more |
| **I8 After 100 checks** | Middle error on these photos | 3 points or less |

On used-up photos I1 came out near 73%, so it will probably be missed. The mark stays at 80%. Scoring: `research/42_score_india_rise.py`.
It is run once. A missed mark is reported as missed. The rise is made on the computer: these photos carry no place or time, so this
is not a real before and after. Night, rain and villages are still not tested.

---

# Indian video (round 6a): Indian video (TrafficCAM), locked 23 Dec before anybody looked at the pictures

**What:** short clips (about 2 seconds) from fixed cameras in several Indian cities. [TrafficCAM](https://doi.org/10.6084/m9.figshare.25399681), CC BY 4.0. It has no helmet labels, so they are made by eye, by an AI assistant from enlarged crops, before any model runs on the clips.

**Who is in it:** every motorbike at least 140 pixels high in the first picture of a clip, by the sizes in the dataset's own labels. Clips of one camera start at least 8 seconds apart. Two clips seen while searching for data are left out. That gives 188 two-wheelers on 13 cameras (`research/50_india_video_riders.py`). Repeats of a waiting bike, parked bikes and heads nobody can read are marked by eye and left out.

**How:** the final model runs once, following each two-wheeler through its clip as the app does.

| | Pass mark |
|---|---|
| C1 | Of the riders we can read by eye, the app finds at least 85 in 100 |
| C2 | Single answers: average of "bare heads found" and "helmets right" at least 85% |
| C3 | Wearing rate from the computer alone within 7 points of the rate by eye |

**Limits known now:** few riders, so each number has a wide range and it will be shown. Some clips are dark or grainy. Clips of 2 seconds cannot test counting over a long video. No clip may be used for training or tuning before this test has run.

**Labels locked 23 Dec** in `data/test6_labels.json` (sha256 starts `31c9d1b0`): 182 two-wheelers, 193 people who can be read, 57.5% with a helmet. 48 people cannot be read and are left out. Caps, turbans, scarves and a helmet on the arm count as no helmet. (Sikh riders who wear a turban are exempt by law; the count does not judge that.) C1 counts two-wheelers with at least one readable person. C2 and C3 use the readable people on the two-wheelers that were found. Scoring: `research/52_run_india_video.py final`, which refuses to run twice.

---

# Night, rain and village roads (round 7), locked 24 Dec before any helmet model saw these clips

**What:** 51 short openly licensed street clips by many different people: 23 at night, 15 in rain, 14 on village and country roads (one is both), mostly India and Vietnam, also Indonesia, the Philippines, Thailand, Nepal, Bangladesh, Pakistan and Sri Lanka. Authors and licences: `data/weather_sources.json`. Clips by the same person or of the same place are all in the test or all in training, never both.

**Who is in it:** at up to three moments of a clip, every two-wheeler that any of three finders proposed with a low bar (`research/65_weather_riders.py`), so that riders the app misses are in it too. A rider that all three miss is not in it, so finding is a little flattered. Helmets were read by eye by an AI assistant, unclear heads a second time enlarged, with no model answers in view. Parked bikes, bicycles, repeats and mistakes were taken out.

**Labels:** `data/test7_labels.json` (sha256 starts `f464cb9f`). The marks count two-wheelers at least 140 pixels high with a head that can be read: 109 at night, 43 in rain, 22 on village roads. Smaller ones are shown next to them.

**How:** the final model and finder run once on the 3 seconds around each moment, following riders as the app does.

| | Pass mark |
|---|---|
| W1 Finding | At least 75 in 100 at night, 80 in rain, 85 on village roads |
| W2 Single answers | All three together: average of "bare heads found" and "helmets right" at least 85% |
| W3 Computer alone | All three together: wearing rate within 7 points of the rate by eye |

**Limits known now:** only 15 readable bare heads at night, so that number alone will have a very wide range. These clips were made to look good and are sharper than many road cameras. They say nothing about the wearing rate of any place.
Scoring: `research/66_run_weather.py final`, which refuses to run twice.

---

# Real police cameras at night (round 8), locked 24 Dec before any model saw these photos

**What:** night photos from fixed police cameras at several junctions in Kozhikode district, Kerala, most of them in grey night mode. [Motorcycle Safety Violation Dataset](https://doi.org/10.6084/m9.figshare.32310867), Arun Natarajan and others, NIT Calicut, with permission of the Kozhikode District Police, CC BY 4.0. The helmet labels were made by its authors, not by us.

**Split by camera** (`data/police_cameras.json`, sha256 starts `3a394867`, made by `research/69_police_cameras.py split` from the empty road in each photo): camera A and seven roads of cut-outs, 544 photos, may be used for practice and training. The test has every other camera and three roads of cut-outs: 341 photos, 369 heads with a helmet and 121 without. 220 cut-outs that could not be told apart are left out. Any other photo of a test road is kept out of training too.

**How:** the final model and finder run once on each photo. A head counts as found if it sits on a two-wheeler that the app counts.

| | Pass mark |
|---|---|
| P1 | At least 85 in 100 labelled heads are found |
| P2 | Average of "bare heads found" and "helmets right" at least 85% |
| P3 | Wearing rate from the computer alone within 7 points of the labels |

**Limits known now:** the cut-outs are riders the police picked out for riding without a helmet, so the share of bare heads here says nothing about Kozhikode. A few training cut-outs may come from one test camera (D), with other riders. When one of two people on a two-wheeler is bare, the score does not check which one. The same rider can be in two photos.
Scoring: `research/69_police_cameras.py final`, which refuses to run twice.

---

# Round 7b: single photos at night, in rain and on village roads, locked 24 Dec before any helmet model saw them

64 photos and 5 clips from 69 more public sources (`data/test7b_labels.json`, sha256 starts `fe2b85f9`), read by eye by an AI assistant.
Two-wheelers at least 140 pixels high: night 124 (93 readable heads, all with helmets), rain 52 (37 with, 9 without), village 13 (12 with, 4 without). One photo can count in two groups.

**No pass mark, and always reported apart from round 7.** These are mostly clear stock photos, many from Vietnam, so they are easier than a street camera. They can show
that helmets are still seen in the dark. They cannot show how many bare heads are found at night, since there are none. Round 8 can.

# Round 7c: one real rain drive in Jodhpur, locked 24 Dec before any helmet model saw it

IDS-JODHA rain drive, filmed from a car, CC BY 4.0. Minutes 0 to 4:30 may be used for training, from minute 5 on only for this test, the half minute between is left out.
We first planned to split at 45% of the time. Nearly all riders came in the first ten minutes, so the split was moved before anything was labelled or run.
29 two-wheelers, each scored once from up to five of its pictures: 34 readable people, 17 with helmets and 17 without (`data/test7c_rain_labels.json`, sha256 starts `09ac6f1b`, read by eye by an AI assistant).
**No pass mark: too few people for one.** It is the same drive and camera as the training part, with other riders. Scoring: `research/71_rain_test.py final`.

# Changes to the app before the last tests, 24 Dec

Rounds 6, 7, 7b, 7c and 8 had not been run, and their pictures had not been used, when these were made.

- New finder and rider model, trained on night, dusk, rain and police camera photos as well.
- A new way to tell if the camera moves. Bright cars at night made a still camera look like a moving one, so parked bikes could count as riders. Found on a demo clip, checked on practice clips (`research/75_camera_still.py`).

**Frozen for rounds 6a, 7, 7b, 7c and 8, 24 Dec 2026, 10:25 IST:** `src/helmetgauge/riders.safetensors`, sha256 starts `c862c3dd`, and
`src/helmetgauge/finder.pt`, sha256 starts `1ddc3404`. All label files match the fingerprints above and no test clip or photo is in the training data. No model changes after this.

**Round 6a needed a second start.** At 10:25 its script stopped at a picture called `frame10_.jpg` (a stray underscore in the dataset), before it scored, saved or showed anything.
Only the reading of that file name was changed. The models, labels and marks are the same.

# Round 9: caps, scarves and turbans, one try at a better model. Written 24 Dec before any of its photos were opened

**Why:** the last tests showed one clear weakness. The model took 17 of 45 caps, scarves and turbans for helmets. The earlier cap labels were of drivers only, so it was never taught passengers in scarves.
This is an exception to "no model changes after this" above. A copy is trained. The results of rounds 6 to 8 stay as they are and belong to the model that was tested.

**Fresh pictures, for the test only:**

- *Bengaluru:* UVH-26-Val photos with two or more two-wheelers at least 150 pixels high that no round and no training has used (1,207 photos; the first count here said 1,307, before the photos of the first study were taken out).
- *Jodhpur:* the dry-weather drive of IDS-JODHA. The first 60% of the time may be used for training, the last 35% only for the test, the 5% between is left out.

**Who is in it:** (a) *Covered heads:* two-wheelers put forward by a general picture model that knows nothing of our models' answers (SigLIP 2, asked for caps, scarves and turbans),
then read by eye with no model answers in view. (b) *Ordinary riders:* two-wheelers drawn at random from the same pictures, read the same way. Both models then answer once for the same people.

**The new model replaces the old one only if all four hold:**

| | Mark |
|---|---|
| R1 Covered heads seen as "no helmet" | at least 75%, and at least 10 points better than the old model |
| R2 Ordinary riders, balanced (average of bare heads right and helmets right) | not more than 2 points below the old model |
| R3 Ordinary riders, helmets right | not more than 2 points below the old model |
| R4 The pictures of rounds 6, 7 and 8 again | balanced score not more than 2 points below the old model in any of the three |

R4 is only a check that nothing broke. Those pictures have been used once, so the new model's numbers on them are not test scores.
If any mark is missed, the app keeps the old model and this is written down as a try that did not work.

**Test set, locked 24 Dec before any model answered on it** (`data/test9_labels.json`, sha256 `668947624e244396bc8e23abb21b5254b2855076b3d6fc4e84ab9a9186bec414`):

| | Caps, scarves, turbans | Other bare heads | Helmets |
|---|---|---|---|
| Covered heads (put forward by SigLIP 2) | 33 (21 Bengaluru, 12 Jodhpur), these count for R1 | not part of a mark | not part of a mark |
| Ordinary riders (random) | counted as bare heads | 71 bare heads in all (8 of them covered) | 244 |

How it was read: small pictures first, then bigger views of everything unclear. A head that stayed unclear is marked "?" and is not scored, so the test is on heads a person can tell.
Several riders came up in both groups; both readings agreed every time. In Jodhpur a rider stays in view for a while, so each is kept once. Two random draws were taken from Bengaluru (240 and 360) to get enough riders.
A bare head in a pair is asked of the right seat: driver or passenger.

## Result, 24 Dec 2026: 3 of 4 marks met, so the old model stays

Run once, `data/test9_results.json`. Old = the model in the app (`final2`), new = the copy taught with caps, scarves and turbans (`caps_new`).

| | Old | New | Mark | |
|---|---|---|---|---|
| R1 Covered heads seen as "no helmet" (33) | 78.8% (26) | 75.8% (25) | 75% and 10 points better | **missed** |
| R2 Ordinary riders, balanced | 96.4% | 96.8% | not more than 2 below | met |
| R3 Ordinary riders, helmets right (244) | 98.4% | 99.2% | not more than 2 below | met |
| R4 Rounds 6, 7, 8 again, balanced | 89.0 / 95.9 / 89.3 | 91.5 / 94.8 / 87.5 | not more than 2 below in any | met |

- **What this says:** on practice pictures the copy went from 72% to 87% of covered heads. On fresh people it was no better. The practice pictures came from the same cameras and the same drive as its
  lessons, so they were too easy a check. This is why the test was locked first.
- **The old model did better here than in the look after round 8** (26 of 33 against 28 of 45). These pictures are clearer: a head a person could not read was left out. With 33 people the 95% range is about 62% to 89%, so the two agree.
- **R2 and R3 are fresh numbers for the model in the app, but not a new headline.** They are single pictures by day with clear heads, and the Bengaluru cameras belong to the network it learned from.
- As written before, a missed mark means no switch. This was the one try. `data/caps_choice.json` has how the copy was chosen.

# Round 10: second and last try at caps, scarves and turbans. Written 24 Dec before any of its photos were opened

**Why again:** after round 9 we looked at what went wrong. Scarves were mostly right; turbans, prayer caps and peaked caps were not, even on big, clear riders. And the cause was found: about 25,000 training
pictures carry labels guessed by an earlier model of ours. On covered heads read by eye those guesses were right only 51 of 80 times. The model was being taught that a cap is a helmet, and 193 right answers could not outweigh that.

**What changes:** a bigger general picture model (SigLIP 2 so400m) is taught with the heads read by eye, and corrects those guesses. The app's model is then taught again with the corrected labels and with new riders.
The pictures of round 9 are used up and now count as practice.

**Fresh pictures:** all UVH-26 photos with a two-wheeler at least 150 pixels high that no round and no training has used: 5,632 photos. A fixed rule splits them before they are opened: the test gets all from UVH-26-Val and a
quarter of the rest (2,191 photos, 2,891 two-wheelers), training gets the others. Test riders that look the same as a training picture are taken out.

**Who is in the test:** as in round 9. Covered heads are put forward by the general model with text only (no teaching by us), ordinary riders are drawn at random, both are read by eye with no model answers, and unclear heads are left out.
At least 40 covered heads are needed, or the test does not count.

**The new model replaces the old one only if all four hold:**

| | Mark |
|---|---|
| S1 Covered heads seen as "no helmet" | at least 85%, at least 6 points better than the old model, and more fixed than broken by more than luck (one-sided sign test below 5%) |
| S2 Ordinary riders, balanced | not more than 2 points below the old model |
| S3 Ordinary riders, helmets right | not more than 2 points below the old model |
| S4 The pictures of rounds 6, 7 and 8 again, balanced | not more than 2 points below the old model in any of the three |

**More candidates (added 24 Dec, before any model answered):** the first 720 candidates gave 37 clear covered heads, 3 short. So the next 480 on the same list are read too, all of them, whatever they show. The first reader reads them alone and leaves out unclear heads.
In the first 720, 82 heads the first reader was unsure about were answered by a second person, who said they were not always sure. The result is therefore also given without the heads only that person decided; the marks use all heads.

The third part of S1 is there because this is a second try, and two tries make a lucky pass easier. There is no third try before the entry closes.

**Locked 24 Dec, before any model answered:** 45 covered heads and 151 heads of ordinary riders in `data/test10_labels.json` (sha256 starts `b90925adef79ee77`).

**24 Dec, 15:40, test still closed:** the first copies were not good enough on practice pictures (covered heads 60.3% with the old model, 74.4% with the best copy, `data/caps_choice2.json`), so the locked test was not run on them.
Longer training did worse, so the copies need more different people, not more steps. More training riders are read by eye and clear daytime pictures may be added, then a copy is chosen on practice pictures again.
The marks and the locked labels do not change, and the test is still run once, on one new model.

**24 Dec, before the second set of copies was trained:** the app's model learned from about 50 Pexels clips. Pexels does not allow automatic collecting for machine learning, so the new copies start from an earlier copy made before those clips and see none of them.
Practice therefore leaves the Pexels clips out. Heads are also blurred at random in training, because the Bengaluru photos have blurred faces and clear city video does not. Round 7 is made of Pexels clips too; S4 stays as written, although the old model learned from that kind of clip and the new one did not.
These photos are by day from the camera network the model learned from, so this test says if caps got better, not how the tool does in a new city.

**24 Dec, a third set of copies, before any of them was trained:** 314 sharp daytime two-wheelers (102 covered heads, from the practice side of round 11) are added to the lessons (`research/94`, `research/95`). 104 others, by the same photographers but not the same people, join the practice pictures.
The choosing rule stays the same and covers the second and third set together. Only the one chosen copy meets the locked test, once.

**24 Dec, 20:05, test still closed:** the best of the second and third sets gets 70.1% of the practice covered heads right (old model 54.3%), with helmets 0.8 points lower (`data/caps_choice3.json`). That is better, but well short of 85%, so the locked test was not run on it.
A fourth set is trained (`research/97`): the same recipe with bigger pictures, and with a closer look at the heads only. `research/98` chooses, alone or two together, with the same practice pictures and a rule written before they had finished. The marks do not change.

**24 Dec, 21:20, before the locked test is opened:** the fourth set did not help. Its rule picks two models together at 70.7% of the practice covered heads, against 70.1% for the best single one (`data/caps_choice4.json`). Two models take twice the time for half a point, so the single one (`tw_new`) is the final candidate.
No more copies will be made before the entry closes, so the locked test is run now, once, on `final2` (in the app) and `tw_new`. On practice it is below the 85% of S1, so a fail there is expected and will be reported as a fail. The marks do not change.
Round 11 was run a few minutes earlier with the same two models, and its result was known when this was written.

# Round 11: sharp, clear daytime pictures. Written 24 Dec before any of its riders were seen

**Why:** the Bengaluru and Delhi photos have faces blurred by their makers. A normal road camera is sharp. The model must work there too.

**Pictures:** openly licensed photos and one video from India, found by another session (`local/clear/sources.json`: author, page and licence of each). No Pexels or Pixabay.
Test side: 182 photos of DATS_2022 (CC BY 4.0) and 23 Wikimedia Commons files by 19 authors. Practice side: EdgeVision and IMVTD (CC BY 4.0). No author is on both sides. The DATS photos were first meant for teaching and were moved to the test before anyone looked at a rider, because the test side was too small.

**Riders:** two-wheelers at least 150 pixels high, put forward by the public finders with a low bar, at most 3 from one picture. Heads are read by eye with no model answers. Unclear heads are left out. The labels are locked before any model answers.

**Models:** the one now in the app and the one chosen in round 10, asked once each.

| | Mark for the model that goes into the app |
|---|---|
| C1 Balanced, all clear heads | at least 85% |
| C2 Against the model now in the app, balanced | not more than 2 points lower |

At least 40 bare or covered heads and 40 helmets are needed, or it is only a look. Many Commons photos were found by searching for helmets, so **no helmet rate** comes from this round, only how often a single rider is judged right.

**Locked 24 Dec, before any model answered:** 161 two-wheelers from 112 pictures by 7 authors, `data/clear_labels.json` (sha256 starts `f24c4bc3e00083d2`): 54 helmets, 93 bare heads, 35 covered heads. Most are from DATS_2022.
On the practice side (102 two-wheelers), the model in the app got 43 of 43 helmets, 54 of 58 bare heads and 15 of 23 covered heads right. So sharp faces are not the problem, covered heads are.

**24 Dec, 17:18, a second part, before any model answered and before its riders were seen:** the search found more openly licensed Commons photos after the first part was locked (`data/clear_later.json`), so the test would no longer rest mostly on one author. They are read the same way and locked as `data/clear_labels2.json`.
The marks stay the same and use both parts together. The result is also given for each part alone.
Locked 24 Dec, 17:19, before any model answered: 40 more two-wheelers by 26 authors (`data/clear_labels2.json`, sha256 starts `8a224a70ee2957c1`): 18 helmets, 25 bare heads, 5 covered heads. Unclear heads and repeats of the same rider were left out.

# Results of rounds 10 and 11, 24 Dec

**Round 10: not passed, 2 of 4 marks. The model in the app stays** (`data/test10_results.json`).

| | In the app | New one | Mark | |
|---|---|---|---|---|
| S1 Covered heads | 23 of 45 (51%) | 28 of 45 (62%), 7 fixed and 2 broken (chance of luck 9%) | 85%, and luck below 5% | missed |
| S2 Ordinary riders, balanced | 96.6% | 98.1% | not 2 lower | met |
| S3 Ordinary riders, helmets | 82 of 84 | 82 of 84 | not 2 lower | met |
| S4 Rounds 6, 7, 8 again, balanced | 89.0, 95.9, 89.3% | 93.5, 91.7, 88.4% | none 2 lower | missed on round 7 |

Without the heads only the second person decided: 17 against 20 of 26. Round 7 is made of the kind of clips the old model learned from and the new one did not see, as written before the test. The mark was written anyway, so it counts.

**Round 11: passed for the model in the app** (`data/clear_results.json`). 201 two-wheelers, clear daytime photos by authors no model had seen.

| | In the app | New one, not used |
|---|---|---|
| Helmets | 72 of 72 | 72 of 72 |
| Bare hair | 113 of 118 (96%) | 114 of 118 |
| Caps, scarves, turbans | 23 of 40 (58%) | 33 of 40 |
| C1 balanced, mark 85% | **93.0%** | 96.5% |

The new one is better on clear photos and worse on the round 7 clips. Its marks were written first and it missed two, so it is not used.
