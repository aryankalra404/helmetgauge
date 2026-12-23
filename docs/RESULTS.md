# Results

Both test rounds, with the marks that were missed. The marks were written first ([`TEST-PLAN.md`](TEST-PLAN.md)), each
round ran once on pictures the tool had never seen. Every number comes from the result files in [`data/`](../data).

<!-- results -->
| | Test | Pass mark | Round 1, 160 pictures | Round 2, 240 new pictures |
|---|---|---|---|---|
| T1 | Wearing rate, computer alone | within 5 points | +0.3 points, **met** | +1.1 points, **met** |
| T2 | Single riders judged right (balanced) | 85% or more | 75.2%, **missed** | 84.9%, **missed** |
| T3 | 100 vehicles checked: middle error, and how often the range holds the truth | 3 points or less, 90% or more | 2.45 points, 99.5%, **met** | 2.55 points, 98.2%, **met** |
| T4 | Nothing changed: false alarms | 7.5% or less | 5.7%, **met** | 4.5%, **met** |
| T5 | A real 15-point rise is seen | 80% or more | 73.2%, **missed** | 74.6%, **missed** |
| T6 | Passenger rate, computer alone | within 10 points | +17.7 points (no mark set) | +1.6 points, **met** |

| Round 2 | By eye | Computer alone | Difference (95% range) |
|---|---|---|---|
| Everyone | 67.9% | 69.0% | +1.1 (-2.0 to +4.0) |
| Drivers | 72.1% | 72.5% | +0.4 (-2.4 to +3.2) |
| Passengers | 47.7% | 49.3% | +1.6 (-7.5 to +10.1) |
<!-- /results -->

**In short.** The count is close to the count by eye, for everyone, drivers and passengers. Two of the six marks were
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

The labels for both rounds were read by eye by an AI assistant before any model ran. That is a weak spot, so the author
labelled 50 vehicles of round 2 on a phone without seeing the first answers: 40 drawn at random from vehicles the first
reader could judge and 10 from those it could not.

- Where both could judge a head, they gave the same answer for **45 of 46** (98%). The one
  clash is a blurred passenger seen from behind, whose dark round head could be a black helmet or hair.
- The author judged 9 heads that the first reader had marked "cannot tell", and marked 4 as "cannot tell" that the first
  reader had judged. So they differ more on *which* heads can be read than on what they show.
- The locked labels were not changed after this check.

## What these tests do not show

- **Night, rain, villages, other cities.** All pictures are from Bengaluru city cameras, mostly in daylight.
- **New cameras.** Training and test pictures are different, but may come from the same cameras. A new city needs its own
  human check, which the tool asks for at every place.
- **A real helmet drive.** The rises in T5 were made by leaving out vehicles from real pictures.
- **Fines.** The tool misses some riders without helmets. It is for counting, never for fining.
