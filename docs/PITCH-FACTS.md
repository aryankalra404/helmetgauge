# Pitch facts

Numbers and lines that are safe to use in the slides, report, video and pitch. The counted part is written by
`research/67_pitch_facts.py`, so run it again after any change. Details are in [RESULTS](RESULTS.md), [DATA](DATA.md) and [EVIDENCE](EVIDENCE.md).

**Status, 24 Dec 2026:** the night and rain model is still training. The counts below are the data collected for it.
Say "trained on" only after this line says the final model is in the app.

## The problem

- 88,070 two-wheeler riders were killed in India in 2025, 47.7% of all road deaths.
- 59,161 people killed were not wearing a helmet: 43,236 drivers and 15,925 passengers.
- A helmet cuts the risk of death in a crash by about 42%.
- If one in ten of them had worn one: about 2,500 fewer deaths a year. This is a sum, not a forecast.

**Odisha, where the finale is held** (strong opening for the pitch):

- **33,061 helmet fines in one day** (2 Sep 2026), and 7,89,015 helmet violations caught in 2024. 1,848 people without helmets still died in 2025.
- We found no published helmet-wearing rate for Bhubaneswar or Odisha for 2025 or 2026. Police can count every fine and still not know if more people wear helmets.

Sources in [EVIDENCE](EVIDENCE.md).

## The idea in three lines

- **Find** where helmets are worn least, for drivers and passengers, with an honest error range.
- **Act**: say where the next helmet drive should go.
- **Prove**: say if helmet use really rose, fell, or if it is too early to tell.

A person checks a small sample at each place, and that corrects the computer's count.

<!-- counted: start -->
## Data for the helmet model

| Source | Photos or clips | Two-wheelers | Pictures of them | Who labelled | Light |
|---|---|---|---|---|---|
| Bengaluru street cameras, read by eye | 1,242 | 4,451 | 4,451 | by eye | day |
| Myanmar street cameras, 2016 | 512 | 3,925 | 17,654 | by the dataset's makers | day |
| More Bengaluru street cameras | 7,000 | 25,073 | 25,073 | by our earlier model, hard heads by eye | day |
| Night and dusk roads, Delhi region | 1,249 | 1,353 | 1,353 | part by eye, rest by our model and corrected | night and dusk |
| Things that are not riders (cycles, walkers, carts) | 1,596 | 1,789 | 1,789 | by the dataset's makers | day |
| **All together** | | **34,802 two-wheelers and 1,789 other things** | **50,320** | | |

- Heads read by eye or by the dataset's makers in daylight: **5,017 with a helmet, 3,204 without** (2,805 in India, 5,416 in Myanmar).
- Caps, turbans and helmets that look like caps, read one by one: **208** (101 without a helmet, 107 helmets).
- Real night riders: **1,353** two-wheelers. 180 of them read by eye with no model answer in view (122 helmets, 28 bare heads), kept as a practice check.
- Practice clips from many people, 47 clips: 289 two-wheelers read by eye (264 helmets, 49 bare heads). By kind: night 214, rain 56, rural 30.
- For finding riders in the dark: **1,249** real night and dusk photos fetched, used together with 4,000 day photos.
- Night, rain and village footage collected: **263** clips and photo sources from 13 countries, 90 of them from India.

## Tests on pictures the model had not seen

| Test | What | Result |
|---|---|---|
| Round 4 | 238 new Myanmar clips | 4 of 5 marks met |
| Round 5 | 240 new Bengaluru photos | 7 of 8 marks met. Single riders judged right: 91.3%. After 100 checks the rate was typically 2.2 points off |
| Round 6 | 182 two-wheelers in short clips from Indian cities | labels locked, not run yet |
| Round 7 | 48 night, rain and village clips, 247 two-wheelers | labels locked, not run yet |
<!-- counted: end -->

## Say this honestly

- The computer alone was 7.6 points too low in round 5 (mark: 5). That is why a person checks a sample.
- The first study failed its test: 3 of 4 marks met, all were needed.
- On practice photos, today's app finds about half of the riders at night (54%), against 82% by day. The app warns when a video is dark.
- It counts, it does not fine. It misses some riders without helmets.
- Automatic helmet counting is published science. We did not invent it.

## Do not say

- "Better than other teams" or "works everywhere".
- A helmet rate for Bengaluru, Ahmedabad or any place seen in a demo clip.
- Practice scores as if they were test scores.
