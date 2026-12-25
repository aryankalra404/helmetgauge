# HelmetGauge

**Every nine minutes, someone without a helmet dies on an Indian road. HelmetGauge shows police which road needs a helmet drive first, and whether the last drive worked.**

![The Find screen, with the example project](docs/pictures/find.png)

Entry for the Road Safety Hackathon 2027, IIT Madras. **Working software, tested on real Indian traffic by day, at night, in rain and on village roads.**

| Want to | Go to |
|---|---|
| See it run in about a minute | [4. Setup and run](#4-setup-and-run) |
| See how well it works, and where it fails | [6. Results](#6-results) |
| Watch it | [7. Demo and pitch links](#7-demo-and-pitch-links) |

## 1. Theme and problem

**Theme 2: Protecting Two-Wheeler Riders and Pedestrians.** It protects two-wheeler drivers and their passengers.

In 2025, **59,161 people killed on Indian roads were not wearing a helmet**: 43,236 drivers and 15,925 passengers. Police
know how many fines they gave. They rarely know how many riders wear a helmet on each road, so they cannot tell where a
drive is needed most, or whether the last one worked.

Odisha shows the gap. The state gave 33,061 helmet fines in one day in September 2026. We searched and found no published
helmet-wearing rate for the state for 2025 or 2026. Every source is in [`docs/EVIDENCE.md`](docs/EVIDENCE.md).

## 2. Solution overview

**Who uses it:** a district road safety committee or the traffic police, on one ordinary laptop.

- **Find** the helmet-wearing rate on each road, for drivers and passengers, with an error range.
- **Act.** See which road should get the next drive, and which similar road to leave alone for comparison. Add the riders
  killed at each place in three years, and it ranks roads by **the deaths that helmets could prevent**.
- **Prove.** Count again after the drive. The answer is *rose*, *fell* or *too small to tell*.

It reads no number plates, names nobody and fines nobody. **It misses some riders without helmets, so never use it for fines.**

**What is new.** Computers have counted helmets before (Siebert and Lin, 2020), and we do not claim that part. New is
joining four things in one free tool: the computer's count, a small human check that corrects it, the choice of the next
road, and an honest before-and-after answer that says "too small to tell" when it is.

| | Today | With HelmetGauge |
|---|---|---|
| What is known | Fines given | Share of riders wearing a helmet, road by road |
| Where the next drive goes | Often experience, or places with many fines | Where helmets could prevent the most deaths |
| Did it work? | More or fewer fines | Rose, fell or too small to tell, against a road with no drive |

**Road safety impact**

- A helmet cuts a rider's risk of dying in a crash by about 42% (Cochrane review, 2008).
- If 1 in 10 of those 59,161 people had worn one, about **2,500 would have lived** (59,161 × 10% × 42%). This shows the size of the
  problem. It is not a forecast.
- **Pilot target:** raise helmet use by 15 points on five roads with a drive, against five similar roads without one. Going from
  60% to 75% would cut rider deaths on a road by about 8%, if traffic stays the same.
- **How it is measured:** the same roads, weekday and hour, counted before and after.

**Cost and pilot.** The software is free. There is no server and no monthly fee, and it can use a phone or a camera the city
already has. If a laptop must be bought, the kind we tested on costs about ₹1.1 lakh. We estimate 10.5 hours of people's time to count
ten roads once, plus travel. The six-week pilot, who runs it afterwards and how it grows to more districts are in
[`docs/RUNNING-IT.md`](docs/RUNNING-IT.md). Privacy rules are in [`docs/PRIVACY.md`](docs/PRIVACY.md).

## 3. How it works

```
video or pictures -> find two-wheelers -> follow each, count it once -> driver and passenger: helmet or not?
                                                                                      |
          a person checks a small sample, without seeing the computer's answer -> correct the count
                                                                                      |
                                before and after a drive  <-  rank the roads  <-  rate and error range
```

1. **Find and follow.** A two-wheeler finder (YOLO11, trained by IISc on Indian traffic, then by us on night, dusk and rain photos) looks 8
   times a second. Each two-wheeler is followed, even behind a bus for a moment, so it is counted once.
2. **Judge.** One small model, trained for this project, takes up to five good looks at each two-wheeler. It says if it is
   ridden, by how many, and who has no helmet.
3. **Correct.** A person labels a sample picked by chance, with riders and unsure cases picked more often. The sums allow for that. The
   computer's average mistake there is taken out of the full count. Statisticians call this double sampling, or prediction-powered inference.
4. **Be honest about doubt.** Riders in one picture are alike, so the error range treats each picture, not each rider, as one
   piece of evidence.
5. **Rank and compare.** Roads are ranked by riders without helmets per hour, or by the deaths helmets could prevent. Before
   and after are compared with a road that had no drive.

Code: sums in [`stats.py`](src/helmetgauge/stats.py), following in [`track.py`](src/helmetgauge/track.py), rider model in
[`riders.py`](src/helmetgauge/riders.py), the app in [`server.py`](src/helmetgauge/server.py) and [`web/`](src/helmetgauge/web).

## 4. Setup and run

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), a free tool that also fetches Python if it is missing. Run
everything from this folder.

**Step 1. Open the example** (about a minute, small download):

```bash
uv sync
uv run helmetgauge demo
```

Your browser opens with six example places. Open **Check** and label 30 riders at Station Road to watch your answers correct the
computer. Stop with Ctrl+C. `uv run helmetgauge demo --fresh` starts over.

**Step 2. Count helmets in a real video** (adds the camera part, about 3 GB, once):

```bash
uv sync --extra vision
uv run helmetgauge count examples/sample-road.mp4 --project my-town --place "Sample road"
uv run helmetgauge open my-town
```

The clip is 14 seconds of a real Bengaluru road. The tool counts about 11 two-wheelers, and the range is very wide because nobody has
checked them yet. Put your own video or a folder of pictures in place of the clip. Both models are included, so counting works
without internet after setup.

**Step 3. Watch it live**, with a box on each rider and number plates blurred:

```bash
uv run helmetgauge live examples/sample-road.mp4
```

Use `0` for the built-in camera, or an `rtsp://` address for a street camera. In the app, **Count a road** does the same and adds dots to
the map as riders pass. On an Apple M4 laptop it kept up with a busy street. We have not tried a real street camera address yet.

**Step 4. Run the tests:**

```bash
uv run pytest
```

All of them run after step 2. After step 1 alone, those that need the camera part are skipped.

<details>
<summary><b>More: no typing, real Delhi accident spots, all of India, counting by hand, common problems</b></summary>

- **No typing:** double-click `start-mac.command` (Mac) or `start-windows.bat` (Windows, not tried on a real Windows computer yet). It asks before
  it installs anything.
- **Real places:** `uv run helmetgauge demo delhi` opens seven accident spots that Delhi Traffic Police listed for 2025. They say *not
  counted yet*, because we have not counted helmets there. A district loads its own list the same way, with **Add a list of places**.
- **All of India:** zoom out on the Find page to see the people killed without a helmet in 2025, state by state, from the ministry's report.
- **One picture:** `uv run helmetgauge look one_picture.jpg` draws what the computer sees and saves it as `look.jpg`.
- **No camera:** open [`tools/tally.html`](tools/tally.html) on a phone, count by the road, then run
  `uv run helmetgauge tally my_count.csv --project my-town`.
- **How many riders are enough?** `uv run helmetgauge need --rate 60 --change 10` says how many to count to notice a 10-point change.
- **Mac with this folder in iCloud** (Desktop or Documents): if Python says a module is missing right after `uv sync`, keep the environment
  elsewhere with `export UV_PROJECT_ENVIRONMENT=~/.venvs/helmetgauge`, then run `uv sync` again.

</details>

## 5. Data or components

| What | Used for | Licence |
|---|---|---|
| [UVH-26](https://huggingface.co/datasets/iisc-aim/UVH-26), Bengaluru traffic pictures by day, IISc | Teaching, tests, example | CC BY 4.0 |
| YOLOv11-S trained on UVH-26, IISc | Starting point of the finder | Apache 2.0 on its page |
| [Indian Road Dataset](https://huggingface.co/datasets/thirdeyelabs/indian-road-dataset), Delhi at night, dusk and in rain, ThirdEye Labs | Teaching | CC BY 4.0 |
| [Police camera photos](https://doi.org/10.6084/m9.figshare.32310867), Kozhikode, Arun Natarajan and others, NIT Calicut | Teaching, tests | CC BY 4.0 |
| [HELMET](https://osf.io/4pwj8), labelled traffic video, Myanmar, Lin and others 2020 | Teaching, tests | CC BY 4.0 |
| [IDS-JODHA](https://zenodo.org/records/17258045), a rain drive in Jodhpur | Teaching, tests | CC BY 4.0 |
| [TrafficCAM](https://doi.org/10.6084/m9.figshare.25399681), Indian city cameras | Tests | CC BY 4.0 |
| Night, rain and village clips from [Pexels](https://www.pexels.com), every author in `data/weather_sources.json` | Teaching, tests | Pexels License, clips not included |
| Clear daytime photos, every author in `data/clear_sources.json` | Tests | As listed there |
| [Sample clip](examples/CREDIT.md), Dr. Rajkumar Road, Bengaluru, by Gpkp, Wikimedia Commons | Trying the tool | CC BY-SA 4.0 |
| Helmet labels in `data/`, made for this project | Teaching, tests | CC BY 4.0 |
| DINOv2-small, Meta | Starting point of the rider model | Apache 2.0 |
| [Ultralytics](https://github.com/ultralytics/ultralytics) | Runs the finder | AGPL-3.0 |
| [MapLibre GL JS](https://maplibre.org), [OpenFreeMap](https://openfreemap.org), [OpenStreetMap](https://www.openstreetmap.org/copyright), [Natural Earth](https://www.naturalearthdata.com), Noto Sans | The map | BSD 3-Clause, free tiles, ODbL, public domain, OFL 1.1 |

No model was tested on a picture it had learned from. How each set was split is in [`docs/DATA.md`](docs/DATA.md). Our code is AGPL-3.0-or-later.
**The example project uses real pictures, but its places, dates, traffic and deaths are made up.**

## 6. Results

**In short:** in the last three tests the tool met **8 of the 9 marks we had written down first**. The computer alone can be several
points off, so a person checks a small sample. After 100 checks, the typical error was 2.2 points.

<!-- results -->
**Finding and judging riders, final models**

| Condition | Where | Size of the test | Riders found | People judged right* |
|---|---|---|---|---|
| City video | Fixed cameras, several Indian cities | 154 two-wheelers | 86 in 100 | 91% |
| Night, police cameras | Kerala | 341 photos | 98 in 100 | 89% |
| Night, clips | India and other Asian countries | 109 two-wheelers | 90 in 100 | 94% |
| Rain, clips | India and other Asian countries | 43 two-wheelers | 93 in 100 | 92% |
| Village roads, clips | India and other Asian countries | 22 two-wheelers | 96 in 100 | 97% |

*\*The average of bare heads judged right and helmets judged right.*

**Measuring a road and seeing a change, 240 new Bengaluru pictures by day (round 5)**

| Question | Pass mark | Result |
|---|---|---|
| How far off is the helmet rate after a person checks 100 vehicles? | 3 points or less | 2.2 points, **met** |
| How far off is the computer alone? | 5 points or less | 7.6 points, **missed** |
| How often does it see a real 15-point rise? | 80% or more | 90%, **met** |
| How often does it claim a change when there is none? | 7.5% or less | 6.2%, **met** |
<!-- /results -->

**Test conditions.** Real traffic, new to the tool. Each round was run once, with the [pass marks](docs/TEST-PLAN.md) written first. An AI
assistant read the labels of the Indian pictures and clips by eye before any model ran, except the Kerala police cameras, whose labels come
with the dataset, as do the Myanmar ones. As a check, the author labelled 50 vehicles of an early round without seeing its answers, and they agreed on 45 of the 46
heads both could judge.

### Where it fails

- **The one mark missed in the last tests:** on video from several Indian cities, the computer alone read the helmet rate 7.2 points too high. The mark
  was 7. It took 19 in 100 bare heads for helmets there.
- **The computer alone is not enough.** It was 7.6 points too low in Bengaluru and up to 14 too high at one place in Myanmar. That is why the human check is part of
  the tool.
- **Caps, scarves and turbans.** It saw "no helmet" on 93% of people with bare hair, but only on 62% of those with a cap, scarf or turban
  (28 of 45). We taught two new copies to fix this. Both missed our marks, so we did not use them.
- **Small samples in hard conditions.** Only 18 of the 44 night, rain and village clips are from India. The rest are from seven other Asian
  countries. The night clips had just 12 bare heads, and the village clips just 22 two-wheelers.
- **Far-off riders.** It found only 61 in 100 of the smaller ones.
- **Where few people wear helmets, a rise is harder to see.** The 90% in the table is from pictures where 80% wore one. Thinned to 68%, it was 61%. In
  Myanmar it was 73% and missed the mark. The app says how many checks a place needs.
- **Not tested yet:** a real helmet drive. The rises were made from real daytime pictures, with the rider model from before the final one.

![What the computer sees: a box on each two-wheeler, helmet or no helmet, driver and passenger, or "can't tell"](docs/pictures/look.jpg)

*Made with `helmetgauge look`. Picture: UVH-26, IISc, CC BY 4.0.*

**All 11 rounds**, with every mark met or missed: [`docs/RESULTS.md`](docs/RESULTS.md). To score two of them again from the saved labels and answers,
without any pictures or models:

```bash
uv run python research/33_score_fresh_india_test.py
PYTHONPATH=research uv run python research/42_score_india_rise.py
```

The script behind every other number is in [`docs/REPRODUCE.md`](docs/REPRODUCE.md).

## 7. Demo and pitch links

- **Demo video** (2 minutes): [watch on Google Drive](https://drive.google.com/file/d/16Vj_8OrWWcxDvxiiz4EKGp_5rfzqtsY1/view?usp=sharing)
- **Pitch deck** (PDF): [open on Google Drive](https://drive.google.com/file/d/1L1dqs_iTh7Svy26PFUrbcr672Ye-HE1O/view?usp=sharing)

## 8. Team

**Aryan Kalra**: idea, choices and direction, and the second reading of the labels. The code, the first reading of the labels and the drafts were made
with an AI assistant (Claude).
