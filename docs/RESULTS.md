# Results

Both test rounds, with the marks that were missed. The marks were written first ([`TEST-PLAN.md`](TEST-PLAN.md)), each
round ran once on pictures the tool had never seen, and round 2 used new pictures. Every number comes from `data/test2_results.json`,
`data/test3_results.json` and `data/second_reader.json`.

<!-- results -->
<!-- /results -->

ROUND2_WORDS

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
