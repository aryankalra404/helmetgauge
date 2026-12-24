# What to put on the slides

The guidelines ask for eight topics, starting with novelty, in 10 slides or fewer (PDF or PPT, up to 50 MB). They are below in that order, with two
more slides that earn marks: the problem and the results. Every number is safe to quote. Longer lists: [PITCH-FACTS](PITCH-FACTS.md). Sources: [EVIDENCE](EVIDENCE.md).

Pictures are in `docs/pictures/`. Write "Example data" under every app picture except `india.png`, which shows real numbers.

| Slide | Topic they ask for | Marks it helps |
|---|---|---|
| 1 | Novelty | Novelty 10 |
| 2 | The problem | Problem and evidence 10 |
| 3 and 4 | The solution | Technical 10 |
| 5 | Current stage | Working PoC 20 |
| 6 | Results and where it fails | Working PoC 20, technical 10 |
| 7 | Road safety impact | Impact 25 |
| 8 | Feasibility and adoption | Feasibility 10 |
| 9 | Scalability | Scalability and cost 5 |
| 10 | Team and roadmap | |

## 1. Novelty

**Every 9 minutes, a rider without a helmet dies in India.** (59,161 in 2025, one every 8.9 minutes on average, from police records.)

**Every helmet counts.** HelmetGauge shows police which roads need a helmet drive most, and if the drive worked.

| Today | HelmetGauge |
|---|---|
| Fines show how many riders were caught | Shows how many riders really wear a helmet, drivers and passengers apart |
| A computer count hides its mistakes | A person checks a small sample, which corrects the count and gives an error range |
| Drives go to the usual places | Names the road where helmets could prevent the most deaths |
| "The drive was a success" | Says rose, fell, or too small to tell |

Say it plainly: counting helmets by computer is known science (Siebert and Lin, 2020). New is joining the count, the human check, the choice of road and the proof in one tool.

Theme 2, two-wheeler safety. Road users: two-wheeler drivers and their passengers.

## 2. The problem

Picture: `india.png`

- **59,161** people killed in India in 2025 were not wearing a helmet: 43,236 drivers and 15,925 passengers. More than 1 in 4 were passengers.
- 88,070 two-wheeler riders were killed, 47.7% of all road deaths.
- 6 pm to 9 pm has the most accidents of any three hours (21.2%, all road users).
- **Odisha, where the finale is:** 33,061 helmet fines in one day (2 Sep 2026). 1,848 people without helmets still died in 2025. We found no published helmet-wearing rate for the state.

Source line: *Road Accidents in India 2025*, MoRTH. Odisha fines: State Transport Authority, in OrissaPOST / PTI, 3 Sep 2026.

## 3. The solution, in four steps

Pictures: `find.png`, `check.png`, `act.png`, `prove.png`

1. **Find:** count riders with and without helmets on each road, from a video or camera.
2. **Check:** a person looks at a small sample and the app corrects the count.
3. **Act:** see which road needs the next helmet drive.
4. **Prove:** count again, compare with a similar road that had no drive.

Who uses it: district road safety committee or traffic police, on one laptop. It reads no number plates and fines nobody.

## 4. How it works

Picture: `look.jpg` (credit: UVH-26, IISc, CC BY 4.0)

Video → find each two-wheeler → follow it, count it once → driver and passenger, helmet or not → person checks a sample → corrected rate with a range → map.

- Finder: YOLO11 from IISc, trained further on 4,865 night, dusk and rain photos and 3,600 day photos.
- Helmet model: DINOv2-small, trained on 36,542 two-wheelers (52,376 pictures of them). Most were labelled by our earlier models, the rest by eye or by the datasets' makers.
- Runs on a laptop, without internet after setup.

## 5. Current stage

**Working PoC.** Works today: count a video, watch it live with dots on the map, check, choose, compare. Also takes a hand count from a phone.

Not done yet: a real street camera address, many cameras at once, and a real helmet drive before and after.

## 6. Results and where it fails

Picture: `results.png`

| Condition | Riders found | Judged right |
|---|---|---|
| Night clips | 90 in 100 | 94% (only 12 bare heads) |
| Rain clips | 93 in 100 | 92% |
| Village roads | 96 in 100 (only 22 two-wheelers) | 97% (only 26 people) |
| Police cameras at night, Kerala | 98 in 100 | 89% |
| Video from Indian city cameras | 86 in 100 | 91% |
| Clear daytime photos, India | not measured | 93% |

- "Judged right" is the average of bare heads right and helmets right. The model had never seen these pictures.
- Pass marks were written first. In the last three big tests it met **8 of 9**. The miss: on Indian city video the computer alone was 7.2 points off, mark 7.
- With 100 vehicles checked by a person, the helmet rate was typically **2.2 points off**. A real 15-point rise was seen **90%** of the time, with a false alarm about 6% of the time (Bengaluru photos, the model before the final one).

**Where it fails:** caps, scarves and turbans, 72 of 118 right (61%). Far-off riders, 61 in 100 found. It misses some riders without helmets, so never use it for fines.

## 7. Road safety impact

- A helmet cuts the risk of dying in a crash by about **42%** (Cochrane review, 2008).
- If 1 in 10 of the 59,161 had worn one: about **2,500 fewer deaths a year**. This is a sum, not a forecast.
- **Target for the pilot:** helmet use up 15 points on five roads that get a drive, next to five similar roads that do not. That is the size our tests show the app can see. It needs about 420 riders checked for each group of roads in each count, so 100 on each of five roads is enough. A 10-point rise needs about 1,000.
- What that is worth: going from 60% to 75% means about **8% fewer rider deaths** on that road, if traffic stays the same. Also a sum, not a forecast.
- **How we measure it:** the app itself, with a count before and after on both roads.

## 8. Feasibility and adoption

- **Who:** the district road safety committee owns it. One officer or city staff member runs it. A college group can film and check.
- **Cost:** free, open software. One ordinary laptop and a phone on a stand, or a camera already on the road. No server, no monthly fee.
- **Time:** about 10.5 hours a month for ten roads, plus travel. This is our estimate, to be measured in the pilot.
- **Pilot, 6 weeks:** week 1 choose 10 roads. Week 2 count. Week 3 drive on five of them, none on five similar ones. Weeks 4 and 5 count again. Week 6 the committee decides.
- No police force has agreed yet. A pilot partner is what we ask for.

## 9. Scalability

- Each new road costs one 30-minute video and about 20 minutes of checking (our estimate).
- Works from a video, photos, or a hand count where there is no camera. Tested on day, night, rain and village pictures.
- The human check goes along to every new city, so the count is corrected for local cameras and light.
- Each district runs its own copy. **Next step:** link a city's cameras so the map fills by itself.

## 10. Team and roadmap

- Aryan Kalra: idea, choices and direction. Code, first labels and drafts were made with an AI assistant (Claude).
- January 2027: find one city or district partner. February: six-week pilot. After that: publish the result, whichever way it goes.
- Also next: a better model for caps. One we trained did better by day but worse on night, rain and village clips, so we did not use it. We will test using one by day and one at night.
- Support needed: camera video from ten roads, a few hours of one officer's time each week, and advice from the IIT Madras road safety team.

## Do not put on a slide

- "Better than others", "works everywhere" or "100% accurate".
- A helmet rate for a real road that we did not count properly.
- "Every camera updates the map by itself". That is the next step.
