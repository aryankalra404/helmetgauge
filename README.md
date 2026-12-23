# HelmetGauge

**Police count helmet fines. HelmetGauge counts helmets:** where riders go without them, where the next drive should go,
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
- **Act:** see where the next drive should go, and which similar place to leave alone for comparison.
- **Prove:** count again. The answer is *rose*, *fell* or *too small to tell*.

It reads no number plates, names nobody and fines nobody. **It misses some riders without helmets, so never use it for
fines.**

## 3. How it works

```
video or pictures -> two-wheelers, each followed and counted once -> driver and passenger -> chance of "no helmet" -> count
                                                                                    |
              a person labels a small sample, without seeing the answer  -> correction -> rate and range
                                                                                                  |
                                                                       plan the drive  <-  rank  -+-> before and after
```

1. A two-wheeler finder (YOLO11, trained by IISc on Indian traffic) looks 8 times a second. Each two-wheeler is followed
   through the video, also behind a bus for a moment, so it is counted once. That also gives riders per hour.
2. One small model, trained for this project, takes up to five good looks at each two-wheeler and gives chances: is it
   ridden, by how many, who has no helmet.
3. A person labels a sample picked by chance, with unsure riders picked more often. The sums allow for that. The tool
   finds the computer's average mistake there and takes it out of the full count. Statisticians call this double sampling, or prediction-powered inference.
4. Riders in one picture are alike, so the error range treats each picture, not each rider, as one piece of evidence.
5. Places are ranked by riders without helmets per hour, with the doubt included. Before and after are compared with a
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

**Count helmets in your own pictures or video:**

```bash
uv sync --extra vision
uv run helmetgauge count my_pictures/ --project my-town --place "Main Gate" --flow 600
uv run helmetgauge open my-town
uv run helmetgauge look one_picture.jpg      # draws what the computer sees, saved as look.jpg
```

The rider model (45 MB) is in this folder. The first count downloads the two-wheeler finder (57 MB). `--flow` is your guess of riders per hour. You can also add
pictures inside the app. In a video from a fixed camera it follows each
two-wheeler, counts it once, and measures the riders per hour itself.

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
| Two-wheeler finder, YOLOv11-S trained on UVH-26 | Apache 2.0 on its page |
| [HELMET](https://osf.io/4pwj8) labelled traffic video, Myanmar, Lin and others 2020 | CC BY 4.0 |
| DINOv2-small, Meta: the starting point of the rider model | Apache 2.0 |
| Ultralytics, runs the finder | AGPL-3.0 |
| Helmet labels in `data/`, made for this project | CC BY 4.0 |

Details in [`docs/DATA.md`](docs/DATA.md). The code is AGPL-3.0-or-later. The example project uses real pictures, but its
places, dates and traffic are made up.

## 6. Results

<!-- results -->
| | Test | Pass mark | Round 1, 160 pictures | Round 2, 240 new pictures |
|---|---|---|---|---|
| T1 | Wearing rate, computer alone | within 5 points | +0.3 points, **met** | +1.1 points, **met** |
| T2 | Single riders judged right (balanced) | 85% or more | 75.2%, **missed** | 84.9%, **missed** |
| T3 | 100 vehicles checked: middle error, and how often the range holds the truth | 3 points or less, 90% or more | 2.45 points, 99.5%, **met** | 2.55 points, 98.2%, **met** |
| T4 | Nothing changed: false alarms | 7.5% or less | 5.7%, **met** | 4.5%, **met** |
| T5 | A real 15-point rise is seen | 80% or more | 73.2%, **missed** | 74.6%, **missed** |
| T6 | Passenger rate, computer alone | within 10 points | +17.7 points (no mark set) | +1.6 points, **met** |
<!-- /results -->

**Conditions:** real Bengaluru traffic pictures, new to the tool, each round run once, pass marks written first
([test plan](docs/TEST-PLAN.md)). Labels were read by eye by an AI assistant before any model ran. The author labelled 50 of the round 2
vehicles without seeing them, and agreed on 45 of the 46 heads both could judge.

**Where it fails:**

- Two marks are missed. Single riders are 84.9% right (mark 85%), and with 100 vehicles checked a 15-point rise is seen 74.6% of
  the time (mark 80%). Worked out afterwards, checking 150 brings that to 83%, so the app asks for 150.
- It misses about 15 in 100 single riders without helmets. **Use it for counting, never for fines.**
- Night, rain, villages and other cities are untested. The rises were made from real pictures, not from a real drive.

![What the computer sees: a ring on each head, helmet or no helmet, driver and passenger](docs/pictures/look.jpg)

*Made with `helmetgauge look`. Picture: UVH-26, IISc, CC BY 4.0.* More in [`docs/RESULTS.md`](docs/RESULTS.md).

## 7. Demo and pitch links

- Demo video: *link to be added*
- Pitch deck: *link to be added* (also in [`submission/`](submission))

## 8. Team

**Aryan Kalra**, solo entry: idea, choices and direction. The code, the first reading of the labels and the drafts were
made with an AI assistant (Claude).
