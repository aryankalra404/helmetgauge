# Results

All test rounds, with the marks that were missed. The marks were written first ([`TEST-PLAN.md`](TEST-PLAN.md)), each
round ran once on pictures or video the tool had never seen. Every number comes from the result files in [`data/`](../data).

<!-- results -->
**The last tests, final models: several Indian cities, night, rain, village roads**

| Test | Pass mark | Round 6, video from fixed cameras in Indian cities, 154 two-wheelers | Round 7, night, rain and village clips, 168 two-wheelers | Round 8, police cameras at night in Kerala, 341 photos |
|---|---|---|---|---|
| Riders found | 85 in 100 (round 7: night 75, rain 80, village 85) | 86.4, **met** | night 89.9, rain 93.0, village 95.5, **met** | 98.2, **met** |
| Single people judged right (balanced) | 85% or more | 90.6%, **met** | 94.4%, **met** | 88.6%, **met** |
| Its 95% range | | 85 to 95 | 90 to 98 | 85 to 92 |
| Bare heads right, helmets right | no mark set | 81.2%, 100.0% | 91.7%, 97.0% | 84.0%, 93.1% |
| Wearing rate, computer alone | within 7 points | +7.2 points, **missed** | -1.2 points, **met** | -2.3 points, **met** |

| Round 7, by kind | Two-wheelers | Found | Bare heads right | Helmets right |
|---|---|---|---|---|
| Night | 109 | 90 in 100 | 92% of 12 | 97% of 105 |
| Rain | 43 | 93 in 100 | 89% of 28 | 95% of 19 |
| Village roads | 22 | 96 in 100 | 93% of 15 | 100% of 11 |
| Smaller ones, 110 to 140 pixels | 28 | 61 in 100 | 100% of 1 | 95% of 19 |

| Looked at after the tests, all five rounds together | Seen as "no helmet" |
|---|---|
| Bare hair | 176 of 190 (93%) |
| Any cap, scarf or turban | 28 of 45 (62%) |
| of these: cap | 7 of 12 (58%) |
| of these: scarf | 19 of 30 (63%) |
| of these: turban | 2 of 3 (67%) |
| Cannot tell what is on the head | 17 of 27 (63%) |

**Seeing a rise, after changing which vehicles a person checks**

| Test | Pass mark | Round 4, Myanmar, 238 new clips | Round 5, India, 240 new pictures |
|---|---|---|---|
| A 15-point rise is seen, 100 checks | 80% or more | 73.0%, **missed** | 90.3%, **met** |
| The same, with as many checks and riders as the app advises | 80% or more | not tested | 89.7%, **met** |
| Nothing changed: false alarms | 7.5% or less | 6.4%, **met** | 6.2%, **met** |
| The range holds the truth | 92.5% or more | 94.8%, **met** | 94.7%, **met** |
| Typical error, against the older way of picking | 5% smaller or better | 10% smaller, **met** | 9% smaller, **met** |
| Earlier clips against later ones: the range holds the real change | 90% or more | 99.5% or more in each of 7 places, **met** | no times in this data |
| Wearing rate, computer alone | within 5 points | +6.6 points (no mark set) | -7.6 points, **missed** |
| Single riders judged right (balanced) | 85% or more | 79.4% (no mark set) | 91.3%, **met** |
| 100 vehicles checked: middle error | 3 points or less | not tested | 2.2 points, **met** |

**India, traffic pictures from Bengaluru**

| | Test | Pass mark | Round 1, 160 pictures | Round 2, 240 new pictures | Round 3, 120 new pictures, new model |
|---|---|---|---|---|---|
| T1 | Wearing rate, computer alone | within 5 points | +0.3 points, **met** | +1.1 points, **met** | -4.6 points, **met** |
| T2 | Single riders judged right (balanced) | 85% or more | 75.2%, **missed** | 84.9%, **missed** | 92.8%, **met** |
| T3 | 100 vehicles checked: middle error, and how often the range holds the truth | 3 points or less, 90% or more | 2.45 points, 99.5%, **met** | 2.55 points, 98.2%, **met** | 3.27 points, 99.1%, **missed** |
| T4 | Nothing changed: false alarms | 7.5% or less | 5.7%, **met** | 4.5%, **met** | 7.0%, **met** |
| T5 | A real 15-point rise is seen | 80% or more | 73.2%, **missed** | 74.6%, **missed** | 54.4%, **missed** |
| T6 | Passenger rate, computer alone | within 10 points | +17.7 points (no mark set) | +1.6 points, **met** | -1.4 points, **met** |

**Myanmar, roadside video, 8 places in 5 towns the tool had never seen**

| | Test | Pass mark | Round 3, 772 motorbikes |
|---|---|---|---|
| V1 | Two-wheelers counted once | within 10% | -3.0%, **met** |
| V2 | Wearing rate, all places, computer alone | within 5 points | +8.2 points, **missed** |
| V3 | Wearing rate of each place, computer alone, middle error | 5 points or less | 5.7 points, **missed** |
| V4 | After up to 100 checks: middle error, and how often the range holds the truth | 4 points or less, 90% or more | 2.1 points, 98% or more, **met** |
| V5 | Single riders judged right (balanced) | 85% or more | 82.2%, **missed** |
| V6 | The two places with the lowest wearing are in the tool's lowest three | both | both, **met** |

**Worked out after round 5, so not a test: a 15-point rise from different starting rates**

| Wearing before the drive | Seen with 100 checks, 240 pictures | The app advises, per count | Seen when following that |
|---|---|---|---|
| 40% | 34% to 45% | 240 checks, 1160 riders | 69% to 79% |
| 50% | 40% to 52% | 236 checks, 1136 riders | 76% to 90% |
| 60% | 51% to 60% | 212 checks, 1016 riders | 81% to 88% |
| 70% | 64% to 72% | 167 checks, 804 riders | 84% to 86% |
| 80% | 86% to 90% | 104 checks, 496 riders | 86% to 90% |

| Video, place | Motorbikes | Counted | Wearing, labelled | Computer alone | Middle error after up to 100 checks |
|---|---|---|---|---|---|
| Yangon II | 78 | 83 | 19% | 33% | 2.4 points |
| Pakokku urban | 222 | 163 | 30% | 40% | 3.9 points |
| Bago rural | 33 | 34 | 36% | 43% | 1.9 points |
| Bago highway | 100 | 113 | 54% | 57% | 2.2 points |
| Naypyitaw 1 | 55 | 54 | 61% | 64% | 0.9 points |
| Bago urban | 138 | 159 | 63% | 66% | 2.6 points |
| Naypyitaw 2 | 80 | 78 | 63% | 69% | 1.6 points |
| Pathein rural | 66 | 64 | 64% | 69% | 1.2 points |

| Round 3, India | By eye | Computer alone | Difference (95% range) |
|---|---|---|---|
| Everyone | 72.5% | 67.9% | -4.6 (-9.6 to -0.1) |
| Drivers | 76.6% | 70.4% | -6.2 (-10.6 to -2.3) |
| Passengers | 52.0% | 50.6% | -1.4 (-14.5 to +10.1) |

| Round 2, India | By eye | Computer alone | Difference (95% range) |
|---|---|---|---|
| Everyone | 67.9% | 69.0% | +1.1 (-2.0 to +4.0) |
| Drivers | 72.1% | 72.5% | +0.4 (-2.4 to +3.2) |
| Passengers | 47.7% | 49.3% | +1.6 (-7.5 to +10.1) |
<!-- /results -->

## The last tests in short (rounds 6 to 8, 24 Dec)

The final models, locked before the run, on clips and photos they had never seen. **8 of 9 marks met.**

Round 7 (night, rain, village) has 44 scored clips: 18 from India, 26 from Vietnam and six other Asian countries. Split afterwards (`research/102_round7_by_country.py`, not a mark): single riders judged right 95.6% on the Indian clips (43 two-wheelers), 90.8% on the others (125).

- **Missed: the wearing rate from the computer alone on video from several Indian cities, 7.2 points too high, mark 7.** It got every helmet right there, but took 19 in 100
  bare heads for helmets, so the rate reads too high. A miss is a miss, even by 0.2. It is the reason a person checks a sample at each place.
- **Night.** On clips it found 90 in 100 riders. Only 12 bare heads could be read there, too few to say much. The Kerala police cameras had 119, and it got
  84.0% of them right and 93.1% of helmets. On whole camera pictures alone, without the cut-outs, it was 78.9% and 93.0%.
- **Rain.** It found 93 in 100 and got 89% of 28 bare heads right. In a separate drive through real rain in Jodhpur (round 7c, no mark set) it got 14 of 17 bare
  heads and 17 of 17 helmets right.
- **Village roads.** Only 22 two-wheelers. It found 21 of them.
- **Single photos (round 7b, no mark set).** Mostly clear stock photos. It found 92.5 in 100 of 120 two-wheelers and got 97.4% of helmets right. Only 9 bare heads, 7 of them right.
- **Far-off riders.** Of two-wheelers 110 to 140 pixels high it found 61 in 100. Put the camera close to the road.
- **Caps, scarves and turbans are the clearest weakness.** After the tests, every bare head on a rider the tool had found was sorted by eye, without seeing its
  answers (`research/76_caps_look.py`). Bare hair: 93% right. Cap, scarf or turban: 62% right. Some people appear twice, so read it as a rough number.
  We then tried to fix it once (round 9). A copy was taught with 193 more pictures of covered heads and compared with the app's model on fresh, locked pictures from Bengaluru and Jodhpur.
  The copy got 25 of 33 covered heads right, the app's model 26 of 33 (79%). So the copy was not used.
  A second try (round 10, with corrected labels and more riders) was compared on 45 other fresh covered heads: 28 right against 23 with the app's model, mark 85%. It was also worse on the round 7 clips, so it was not used either.
  Over the three fresh sets the app's model got 72 of 118 covered heads right, about 6 in 10.
- **Sharp, clear daytime photos (round 11, passed).** 201 two-wheelers in openly licensed photos from India, by authors no model had seen: helmets 72 of 72, bare hair 113 of 118, caps, scarves and turbans 23 of 40. Balanced 93.0%, mark 85%.
- **One restart.** Round 6 stopped at a badly named picture before it scored anything, and was started again with only that fixed
  ([test plan](TEST-PLAN.md)).
- **How new were they?** Round 6 has cameras in Bengaluru and around Delhi, and the tool learned from other photos of those cities. For round 8, a few training
  pictures may come from one of the test cameras, with other riders.
- **Labels.** Rounds 6 and 7 were read by eye by an AI assistant before any model ran, with no second person. Round 8 has the labels of the dataset's own makers.

## Rounds 4 and 5 in short: seeing a rise

Round 3 saw a 15-point rise only 54% of the time. The cause we could fix was the way the app chose which vehicles a person checks.
The new way was tested on Myanmar clips (round 4, 4 of 5 marks met) and Indian pictures (round 5, 7 of 8 met), all new to the tool.

- **India: seen 90% of the time with 100 checks, mark 80%.** On the same pictures the older way of picking gets 84%.
- **Do not read that 90% as "always 90%".** In these pictures 80% of riders already wore a helmet, and a rise is easier to see near the
  top. Worked out after the test: thin the same pictures until 68% wear one, and it falls to 61% (`data/why_india.json`).
  Where fewer people wear helmets, 100 checks are not enough. The planner in the app asks for more there (see the table of starting rates above).
  At 40% to 50% even that is sometimes too few: 69% in the weakest case.
- **Myanmar: missed, 73%, mark 80%.** That test mixes seven places. Taken one place at a time, as in real use, it was 79% to 99%
  (no mark set).
- **Computer alone in India: missed, 7.6 points too low, mark 5.** It got 91% of single riders right, so most of the gap is elsewhere: in
  one two-wheeler out of four or so the reader could not see the heads well, and there the computer guesses "57% wear one". Nobody knows the
  truth for those. After 100 checks the middle error was 2.2 points.
- **Ranking places by deaths (a sum on made-up districts, not real ones).** 400 made-up districts of 20 places, where the truth is known. Picking
  the best 3 places from the death record alone finds 73% to 86% of the lives that could be saved, from riders without helmets alone 66% to 94%,
  and with the app's mix of both 90% to 94%, depending on how much places differ (`data/deaths_rule.json`).
- **Why India reads low, found after the test (practice, not a new score).** Two causes. First, the model took cycles and walkers for riders:
  on 134 pictures it had never seen, of things that are not motorbike riders, it said "rider" for 43%, among them 43 of 92 cycles. They mostly
  count as "no helmet". After learning from pictures of cycles, walkers and carts checked by eye, a newer model said it for 4%. Second, the
  photos come with blurred faces. By eye (not measured), bare heads look blurred more often than helmets, so our reader marked more of them "cannot tell".
  That would make the "true" rate of these photos a little too high.
- **Real time passing.** Earlier clips of each Myanmar place against later ones: the range held the real change 99.5% of the time or more.
- **The rises are made on the computer** from real pictures and clips. No real drive has been measured yet.
- **Labels.** The Indian labels were read twice by the same AI assistant, with no second person for this round.

## Round 3 in short

The new model met 4 of 6 marks in India and 3 of 6 on video from Myanmar.

**What works**

- **Single riders in India: 92.8% (95% range 87.8% to 97.5%), mark 85%.** Rounds 1 and 2 missed this mark. The tool got 88.9% of the 45 riders
  without a helmet right and 96.6% of the 148 with one. Six riders were missed, and those count as wrong.
- **The video count is close.** In 138 clips it counted 749 motorbikes where the labels have 772 (3% under). Part of that is
  luck: 64 were never followed and 53 were followed twice, and these partly cancel out.
- **It puts new places in the right order.** In 8 places in 5 towns it had never seen, its order and the true order of
  helmet wearing agree almost fully (rank agreement 0.98). That is what choosing the next drive needs.
- **The human check does its job.** The computer alone was up to 14 points off in Myanmar. After up to 100 checks the middle error was
  0.9 to 3.9 points in every place.

**What does not**

- **Alone, the computer reads too high where few people wear helmets.** Yangon: 19% true, 33% by the computer. All places
  together it was 8.2 points too high, passengers more (32% true, 43% by the computer). So a new place always needs a human check.
  After this test the app was changed: the range it shows for an unchecked place now allows for a typical computer error of
  7 points, not 5.
- **Single riders in the Myanmar video: 82.2%, mark 85%.** It got 73.0% of bare heads and 91.5% of helmets right; 47 of 435 riders were missed.
- **Busy streets.** In Pakokku it counted 163 of 222 motorbikes.
- **T3, 100 checks in India: 3.27 points, mark 3.** The same 100 checks without the computer would give 4.48.
- **T5, a 15-point rise seen: 54.4%, mark 80%.** The set was half as big as in round 2. Worked out after the test on older
  pictures: with 240 pictures it is 66%, with 120 it is 59% (`data/set_size.json`). So fewer pictures explain part of it, not all.
  To see a rise, count more pictures and check more riders. The tool never called a rise a fall.

**Read V4 with care.** Five of the eight places had 100 vehicles or fewer, so there a person checked all of them. The fair
evidence is the three bigger places: 2.2, 2.6 and 3.9 points.

## Rounds 1 and 2 in short

The count is close to the count by eye, for everyone, drivers and passengers. Two of the six marks were
missed in round 2, and the same two were missed in round 1.

- **T2, single riders: 84.9%, mark 85%.** A miss is a miss, even by 0.1. The tool got 84.7% of riders without a helmet and
  85.1% of riders with one right. 23 of 413 riders were not found, and those count as wrong. With the yes/no line at one half,
  as in round 1, it would have been 70.3% and 90.1%.
- **T5, real rises seen: 74.6%, mark 80%.** With 100 vehicles checked per count, the range is often too wide to be sure of a
  15-point rise. The tool then says "too small to tell". It never called a rise a fall.
- **What got better.** Passengers were 17.7 points off in round 1 and are 1.6 off now. Round 2 found 730 of 753 ridden
  two-wheelers (97%), round 1 found 435 of 520 (84%).

**Worked out after round 2, so not a test:** checking more vehicles helps. In the same sums, a 15-point rise is seen 72% of the time with
100 checked, 83% with 150, 88% with 200 and 93% with 300, with false alarms near 5% each time (`data/more_checks.json`). The app
now asks for 150.

**Choosing the place.** In eight pretend places with only 30 vehicles checked in each, the place with the most riders without
helmets was in the tool's top two 72% of the time. By luck alone it would be 25%.

## How good are the labels?

The Indian labels for all rounds were read by eye by an AI assistant before any model ran. The Myanmar labels come from the
makers of that dataset. That is a weak spot, so the author
labelled 50 vehicles of round 2 on a phone without seeing the first answers: 40 drawn at random from vehicles the first
reader could judge and 10 from those it could not.

- Where both could judge a head, they gave the same answer for **45 of 46** (98%). The one
  clash is a blurred passenger seen from behind, whose dark round head could be a black helmet or hair.
- The author judged 9 heads that the first reader had marked "cannot tell", and marked 4 as "cannot tell" that the first
  reader had judged. So they differ more on *which* heads can be read than on what they show.
- The locked labels were not changed after this check.

## What these tests do not show

- **A rise at night, in rain or outside Bengaluru.** Seeing a rise was tested on daylight pictures from Bengaluru and Myanmar only.
- **Long night videos.** The night and rain tests are short clips and single photos, so riders per hour at night is not tested.
- **New cameras.** Training and test pictures are different, but may come from the same cameras. A new city needs its own
  human check, which the tool asks for at every place.
- **A real helmet drive.** The rises in T5 were made by leaving out vehicles from real pictures.
- **Fines.** The tool misses some riders without helmets. It is for counting, never for fining.

## A look at blurred faces (24 Dec, no pass mark)

Most training photos are from Bengaluru, where the makers blurred the faces. So we asked if the model still works on clear cameras. We gave the current model the clear pictures of rounds 6, 7 and 8 again, then the same pictures with the head area blurred by us (`research/91_blur_check.py`).

| Pictures | Balanced, clear | Balanced, blurred |
|---|---|---|
| Round 6, city video | 89.0% | 91.8% |
| Round 7, night, rain, village clips | 95.9% | 85.9% |
| Round 8, police cameras at night | 89.3% | 78.3% |

Clear is better in two of three. In the city video, blurring made it catch more bare heads (73 of 82 instead of 64) and miss more helmets (105 of 111 instead of 111). So on clear city video it may miss a few more bare heads because it learned from blurred faces.
