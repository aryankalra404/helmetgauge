# HelmetGauge

**Every helmet counts. HelmetGauge helps police see helmet use on each road:** where riders go without them, where the next drive should go,
and whether it worked.

![The Find screen, with the example project](docs/pictures/find.png)

Entry for the Road Safety Hackathon 2027, IIT Madras.

## 1. Theme and problem

**Theme 2, two-wheeler safety.** In 2025, 59,161 people killed on Indian roads were not wearing a helmet: 43,236 drivers
and 15,925 passengers ([sources](docs/EVIDENCE.md)). Police know how many fines they gave. They rarely know how many
people wear helmets at each place, so they cannot tell where a drive is needed or whether it worked.

## 2. Solution overview

For a district road safety committee or traffic police, on one laptop:

- **Find** the helmet-wearing rate at each place, for drivers and passengers, with an error range.
- **Act:** see where the next drive should go, and which similar place to leave alone for comparison. Add how many riders
  were killed at each place in three years, and it ranks by **the deaths that helmets could prevent**.
- **Prove:** count again. The answer is *rose*, *fell* or *too small to tell*.

It reads no number plates, names nobody and fines nobody. **It misses some riders without helmets, so never use it for
fines.**

Who runs it after a pilot, and what it takes: [`docs/RUNNING-IT.md`](docs/RUNNING-IT.md). Privacy and limits: [`docs/PRIVACY.md`](docs/PRIVACY.md).

## 3. How it works

```
video or pictures -> two-wheelers, each followed and counted once -> driver and passenger -> chance of "no helmet" -> count
                                                                                    |
              a person labels a small sample, without seeing the answer  -> correction -> rate and range
                                                                                                  |
                                                                       plan the drive  <-  rank  -+-> before and after
```

1. A two-wheeler finder (YOLO11, trained by IISc on Indian traffic, then by us on night, dusk and rain photos) looks 8 times a second. Each two-wheeler is followed
   through the video, also behind a bus for a moment, so it is counted once. That also gives riders per hour.
2. One small model, trained for this project, takes up to five good looks at each two-wheeler and gives chances: is it
   ridden, by how many, who has no helmet.
3. A person labels a sample picked by chance, with riders and unsure cases picked more often. The sums allow for that. The tool
   finds the computer's average mistake there and takes it out of the full count. Statisticians call this double sampling, or prediction-powered inference.
4. Riders in one picture are alike, so the error range treats each picture, not each rider, as one piece of evidence.
5. Places are ranked by riders without helmets per hour, or by deaths helmets could prevent (riders killed there, traffic,
   helmet rate, and the 42% lower risk of dying with a helmet). The doubt is included. Before and after are compared with a
   place that had no drive.

The sums are in [`stats.py`](src/helmetgauge/stats.py), following in [`track.py`](src/helmetgauge/track.py), the rider
model in [`riders.py`](src/helmetgauge/riders.py).

## 4. Setup and run

**Easiest:** download this folder and double-click `start-mac.command` (Mac) or `start-windows.bat` (Windows, not tried
on a real Windows computer yet). It asks before it installs anything, then opens the example in your browser.

**By typing:** you need [uv](https://docs.astral.sh/uv/) and Python 3.11 to 3.13 (uv can fetch it).

**Try the example (about a minute, no camera models needed):**

```bash
uv sync
uv run helmetgauge demo
```

Your browser opens with six example places. Open **Check** and label 30 riders at Station Road to watch your
answers correct the computer. `uv run helmetgauge demo --fresh` starts over.

**See real places:** `uv run helmetgauge demo delhi` opens seven accident spots that Delhi Traffic Police listed for 2025
([sources](docs/EVIDENCE.md)). They say *not counted yet*, because we have not counted helmets there. A district starts the same
way: **Add a list of places** takes its own list as a CSV file.

**See all of India:** zoom out on the Find page, or press All India. It is one map, down to any street. Without internet it uses the streets saved for your places. It shows the people killed without a helmet in 2025, state by state, from the ministry's report
(59,161 in all). It shows how big the problem is. Which road to act on comes from your own counts.

**Count helmets in your own pictures or video:**

```bash
uv sync --extra vision
uv run helmetgauge count my_pictures/ --project my-town --place "Main Gate" --flow 600
uv run helmetgauge open my-town
uv run helmetgauge look one_picture.jpg      # draws what the computer sees, saved as look.jpg
```

Both models are in this folder (19 MB and 45 MB), so counting works without internet after setup. `--flow` is your guess of riders per hour. You can also add
pictures inside the app. In a video from a fixed camera it follows each
two-wheeler, counts it once, and measures the riders per hour itself.

**Watch a road live:**

```bash
uv run helmetgauge live road.mp4       # or 0 for the built-in camera, or rtsp://... for a street camera
```

Or press **Count a road** inside the app and choose *Watch it live*. It draws a box on each rider and keeps a running count, the same way as `count` does. Number plates are blurred.
In the app, say which place the camera is at and the map shows it live: a new dot for each rider without a helmet. Then save the count and check some riders, and the map uses the corrected number. The command above saves nothing.
On a laptop (Apple M4) it kept up with a busy street at normal speed. A street camera address has not been tried yet.

**No camera?** Open [`tools/tally.html`](tools/tally.html) on a phone, count by the road, then:

```bash
uv run helmetgauge tally my_count.csv --project my-town
uv run helmetgauge need --rate 60 --change 10
```

The last line says how many riders to count to notice a 10-point change.

**Tests:** `uv run pytest`. **Redo the numbers:** see [`docs/REPRODUCE.md`](docs/REPRODUCE.md).

*Mac with the folder in iCloud (Desktop or Documents):* if Python says a module is missing right after `uv sync`, iCloud
is moving hidden files. Keep the environment elsewhere: `export UV_PROJECT_ENVIRONMENT=~/.venvs/helmetgauge`.

## 5. Data or components

| What | Licence |
|---|---|
| [UVH-26](https://huggingface.co/datasets/iisc-aim/UVH-26) traffic pictures, Bengaluru, daytime, IISc | CC BY 4.0 |
| Starting point of the two-wheeler finder: YOLOv11-S trained on UVH-26, IISc | Apache 2.0 on its page |
| [Indian Road Dataset](https://huggingface.co/datasets/thirdeyelabs/indian-road-dataset), Delhi night, dusk and rain photos, ThirdEye Labs | CC BY 4.0 |
| [Police camera photos](https://doi.org/10.6084/m9.figshare.32310867), Kozhikode, Arun Natarajan and others, NIT Calicut | CC BY 4.0 |
| [HELMET](https://osf.io/4pwj8) labelled traffic video, Myanmar, Lin and others 2020 | CC BY 4.0 |
| Night, rain and village clips from [Pexels](https://www.pexels.com), about 50 to teach the rider model and others to test it. Every author and page is in `data/weather_sources.json` | Pexels License. The clips are not in this folder |
| For tests: [TrafficCAM](https://doi.org/10.6084/m9.figshare.25399681) (Indian city cameras), [IDS-JODHA](https://zenodo.org/records/17258045) (Jodhpur, rain; a part was used for teaching), and clear daytime photos listed in `data/clear_sources.json` | CC BY 4.0, and as listed |
| DINOv2-small, Meta: the starting point of the rider model | Apache 2.0 |
| Ultralytics, runs the finder | AGPL-3.0 |
| Helmet labels in `data/`, made for this project | CC BY 4.0 |

Details in [`docs/DATA.md`](docs/DATA.md). The code is AGPL-3.0-or-later. The example project uses real pictures, but its
places, dates, traffic and deaths are made up.

## 6. Results

<!-- results -->
**The last tests, final models: several Indian cities, night, rain, village roads**

| Test | Pass mark | Round 6, video from fixed cameras in Indian cities, 154 two-wheelers | Round 7, night, rain and village clips, 168 two-wheelers | Round 8, police cameras at night in Kerala, 341 photos |
|---|---|---|---|---|
| Riders found | 85 in 100 (round 7: night 75, rain 80, village 85) | 86.4, **met** | night 89.9, rain 93.0, village 95.5, **met** | 98.2, **met** |
| Single people judged right (balanced) | 85% or more | 90.6%, **met** | 94.4%, **met** | 88.6%, **met** |
| Its 95% range | | 85 to 95 | 90 to 98 | 85 to 92 |
| Bare heads right, helmets right | no mark set | 81.2%, 100.0% | 91.7%, 97.0% | 84.0%, 93.1% |
| Wearing rate, computer alone | within 7 points | +7.2 points, **missed** | -1.2 points, **met** | -2.3 points, **met** |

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
<!-- /results -->

**Conditions:** real traffic, new to the tool, each round run once, pass marks written first
([test plan](docs/TEST-PLAN.md)). The Indian labels were read by eye by an AI assistant before any model ran. The author labelled 50 of the
round 2 vehicles without seeing them, and agreed on 45 of the 46 heads both could judge. The Myanmar labels come with that dataset.

**What this shows:** the last tests used cameras and clips the tool had never seen: several Indian cities, night, rain, village roads and police
cameras. It found 86 to 98 in 100 of the riders and judged 89% to 94% of single people right (the average of bare heads found and helmets
right), and met 8 of 9 marks. On new Indian pictures the tool saw a 15-point rise 90% of the time with 100 human checks, and gave a false alarm 5% of
the time. It judged 91% to 93% of single Indian riders right (the average of bare heads found and helmets right). It put 8 new places
in almost exactly the right order of helmet wearing.

**Where it fails:**

- **Alone, it can be 5 to 8 points off:** too low in India, too high in Myanmar (14 points in the worst place). That is why the human
  check is part of the tool. After 100 checks the middle error in India was 2.2 points.
- **Where few people wear helmets, a rise is harder to see.** The 90% above is from pictures where 80% already wore one. Thinned to 68%,
  it was 61%. The mixed Myanmar test gave 73% and missed its mark. The app says how many checks and riders you need for your place. When it
  cannot tell, it says so.
- It misses about 12 in 100 single riders without helmets in Indian pictures, and 27 in 100 in the Myanmar video. **Use it for
  counting, never for fines.**
- **Caps, scarves and turbans.** Looked at after the last tests: it saw "no helmet" on 176 of 190 people with bare hair (93%), but on only
  28 of 45 people with a cap, scarf or turban (62%). The rest it took for helmets. On three fresh sets it was 72 of 118, about 6 in 10. We taught two copies to fix this.
  Both missed the marks we wrote first, so we did not use them. On clear daytime photos by new authors it got helmets 72 of 72 and bare hair 113 of 118.
- **Video from several Indian cities, computer alone: 7.2 points too high, mark 7, so missed.** It took 19 in 100 bare heads for helmets there.
- **Night, rain and village roads** work for riders that are close enough. At night it found 90 in 100, in rain 93, on village roads 96. Of
  smaller, far-off riders it found 61 in 100. Only 12 bare heads could be read in the night clips. The police cameras had 119, and it got 84% right.
- The rises were made from real pictures, not from a real drive.

![What the computer sees: a box on each two-wheeler, helmet or no helmet, driver and passenger, or "can't tell"](docs/pictures/look.jpg)

*Made with `helmetgauge look`. Picture: UVH-26, IISc, CC BY 4.0.* More in [`docs/RESULTS.md`](docs/RESULTS.md).

## 7. Demo and pitch links

- Demo video: *link to be added*
- Pitch deck: *link to be added* (also in [`submission/`](submission))

## 8. Team

**Aryan Kalra**: idea, choices and direction. The code, the first reading of the labels and the drafts were
made with an AI assistant (Claude).
