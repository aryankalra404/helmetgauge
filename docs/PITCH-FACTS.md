# Pitch facts

**Making slides? Start with [SLIDES](SLIDES.md): everything in slide order.**

Numbers and lines that are safe to use in the slides, report, video and pitch. The counted part is written by
`research/67_pitch_facts.py`, so run it again after any change. Details are in [RESULTS](RESULTS.md), [DATA](DATA.md) and [EVIDENCE](EVIDENCE.md).

**Status, 24 Dec 2026:** the final models are in the app and all tests are done. The models do not change any more, so these numbers are final.

## Lines for the pitch

- "We tested it on cameras and clips it had never seen: several Indian cities, night, rain, village roads and police cameras. It met 8 of 9 pass marks we wrote down first."
- "At night it found 90 in 100 riders, in rain 93, on village roads 96." (close enough to the camera; the village number is from only 22)
- "On real police cameras at night in Kerala it judged 89% of single people right."
- "By day in Bengaluru it judged 91% right, and after a person checks 100 vehicles the helmet rate is about 2 points off." (round 5, the model before the final one)
- "The mark it missed: on video from several Indian cities the computer alone was 7.2 points off, and our mark was 7. That is why a person checks a small sample."
- "Its weak spot is caps, scarves and turbans: 62% right, against 93% for bare hair." (on three fresh sets 72 of 118, about 6 in 10)
- "On clear daytime photos from India by people whose pictures it had never seen, it judged 93% right: all 72 helmets and 113 of 118 bare heads."
- "We tried to fix it twice. The second copy got 28 of 45 caps right instead of 23, but our mark was 85% and it got worse on night, rain and village clips, so we did not use it. We only switch when a locked test says so."

"Judged right" is always the average of bare heads right and helmets right.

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
| Night, dusk and rain roads, Delhi region | 1,030 | 1,095 | 1,095 | by our earlier models | night, dusk, rain |
| Police cameras, Kozhikode, Kerala | 1,350 | 1,489 | 1,489 | heads by the dataset's makers | night and day |
| Night, rain and village clips from many people | 47 | 289 | 289 | by eye | night, rain, day |
| Rain drive, Jodhpur (one drive) | 1 | 220 | 220 | by eye | rain |
| Things that are not riders (cycles, walkers, carts, parked bikes) | 1,642 | 2,105 | 2,105 | by the dataset's makers or by eye | mostly day |
| **All together** | | **36,542 two-wheelers and 2,105 other things** | **52,376** | | |

- Heads read by eye or by the dataset's makers in daylight: **5,017 with a helmet, 3,204 without** (2,805 in India, 5,416 in Myanmar).
- Caps, turbans and helmets that look like caps, read one by one: **208** (101 without a helmet, 107 helmets).
- Police cameras in Kerala: **1,387 heads with a helmet, 667 without**, in 1,350 photos, 507 of them at night. Head boxes by the dataset's makers.
- Rain drive in Jodhpur: 74 heads with a helmet, 97 without.
- Practice clips from many people, 47 clips: 289 two-wheelers read by eye (264 helmets, 49 bare heads). By kind: night 214, rain 56, rural 30.
- For finding riders: **4,865** real night, dusk and rain photos, used together with 3,600 day photos.
- Night, rain and village footage collected: **263** clips and photo sources from 13 countries, 90 of them from India.

## Tests on pictures the model had not seen

| Test | What | Result |
|---|---|---|
| Round 4 | 238 new Myanmar clips | 4 of 5 marks met |
| Round 5 | 240 new Bengaluru photos | 7 of 8 marks met. Single riders judged right: 91.3%. After 100 checks the rate was typically 2.2 points off |
| Round 6, several Indian cities | 154 two-wheelers in short clips from fixed cameras | 2 of 3 marks met. Found 86 in 100, single people judged right 91%, rate +7.2 points off (mark 7) |
| Round 7, night, rain, village roads | 168 two-wheelers in 44 clips, 18 from India and 26 from seven other Asian countries | 3 of 3 marks met. Found at night 90, in rain 93, on village roads 96 in 100. Single people judged right 94%, rate -1.2 points off |
| Round 7b, clear night, rain and village photos | 120 two-wheelers | no mark set. Found 92 in 100, helmets right 97%, only 9 bare heads |
| Round 7c, real rain drive, Jodhpur | 29 two-wheelers | no mark set. 14 of 17 bare heads and 17 of 17 helmets right |
| Round 8, police cameras at night, Kerala | 341 photos, 490 heads | 3 of 3 marks met. Found 98 in 100, single people judged right 89%, rate -2.3 points off |
| Caps, scarves, turbans (looked at after the tests) | 45 people | 62% seen as no helmet, against 93% of people with bare hair |
| Round 9, one try at caps, scarves and turbans | 33 covered heads, fresh | 26 right with the app's model, 25 with the copy taught for it, so the copy was not used |
| Round 10, second try at caps | 45 covered heads, fresh | 23 right with the app's model, 28 with the new copy. It missed 2 of 4 marks, so it was not used |
| Round 11, clear daytime photos from India | 201 two-wheelers by new authors | mark met. Single people judged right 93%: helmets 72 of 72, bare hair 113 of 118, caps, scarves and turbans 23 of 40 |
<!-- counted: end -->

## Say this honestly

- The computer alone was 7.6 points too low in round 5 (mark: 5). That is why a person checks a sample.
- The first study failed its test: 3 of 4 marks met, all were needed.
- Far-off riders are often missed: 61 in 100 found when small in the picture. Most of the last tests are short clips, not hours of video.
- Night is still harder than day. On practice photos from moving cars in Delhi, the app now counts 59% of the bigger two-wheelers at night (43% with the old finder), against 79% by day. The app notes on a saved count that it was filmed at night.
- It counts, it does not fine. It misses some riders without helmets.
- Automatic helmet counting is published science. We did not invent it.

## Do not say

- "Tested on Indian roads at night, in rain and in villages" for round 7. 26 of its 44 scored clips are from other Asian countries. On the 18 Indian ones alone it judged 96% right (43 two-wheelers), looked at after the test.
- "Better than other teams" or "works everywhere".
- A helmet rate for Bengaluru, Ahmedabad or any place seen in a demo clip.
- A helmet rate for the real Delhi spots. We have not counted there. The crash numbers there are of all road users, not riders.
- Practice scores as if they were test scores.
- "90% at night" as if it were helmets judged right. It is riders found.

## What to say about the map

**One map:** zoom from all of India down to a street, like any map app. Far out, a dot is people killed without a helmet (real, government). Close in, a dot is riders counted without a helmet at your places. It works without internet too, with the saved streets.

**All of India (real numbers):** "Each dot is 20 people killed without a helmet in 2025, from the government's own report. 59,161 in one year, most in Tamil Nadu: 8,160." Dots are spread inside each state and are not crash spots. Do not say Tamil Nadu wears helmets least; it means most deaths.

Colour: darker red means more of the riders killed there had no helmet (Chhattisgarh 97%, Kerala 11%, all of India 67%). States may not all record this the same way, so say "in police records".

**How the pages fit:** "59,161 people died without a helmet in one year. Nobody can say which roads to act on. HelmetGauge counts it." All India (the big map in Find) shows deaths, the problem. The city map shows riders on the road now without a helmet (what our tool counts).

**City map:** "The helmet numbers on this example city are made up, to show how the map works. The danger spots on the Delhi map are real, from the police's 2025 list as reported in the news, and are waiting to be counted. In real use, each count from a camera video, or by hand, updates its place on the map."

- One dot stands for a few riders without a helmet each hour (the key on the map says how many). Dots are spread around the place where they were counted, so a dot is not one rider's exact position.
- **Live dots (works today):** press Count a road, choose a video or camera and its place. A new dot appears at that place for each rider counted without a helmet. Then a person saves the count, checks some riders, and the map uses the corrected number.
- Do not say that many cameras already update the map by themselves. Today it watches one camera or video at a time, and a person saves the count to its place. A real street camera address has not been tried yet.
