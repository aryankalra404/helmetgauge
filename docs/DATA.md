# Data and licences

| What | From | Licence | In this repo? |
|---|---|---|---|
| UVH-26 traffic camera frames, Bengaluru, Feb 2025, 06:00 to 18:00 | IISc AIM, huggingface.co/datasets/iisc-aim/UVH-26, arXiv 2511.02563 | CC BY 4.0 | A few sample frames only, with credit |
| HELMET: 910 fixed-camera clips, 10 s each, 12 places in Myanmar, 2016. Every motorbike followed and labelled by its makers | Lin, Deng, Albers and Siebert (IEEE Access 2020), osf.io/4pwj8 | CC BY 4.0 | No, clips fetched as needed |
| IDS-JODHA: 4K video from a car in Jodhpur, dry and in rain | Pal, Tripathi and Mohan (2025), zenodo.org/records/17258045 | CC BY 4.0 | No, clips fetched as needed |
| Indian Road Dataset and Indian Road Detection Benchmark: photos from cars in Delhi NCR by day, dusk, night, rain and fog | ThirdEye Labs, huggingface.co/datasets/thirdeyelabs/indian-road-dataset | CC BY 4.0 | No, single photos fetched as needed. Only our labels |
| Motorcycle Safety Violation Dataset: police cameras in Kozhikode, Kerala, 3,927 photos, 1,105 of them at night | Arun Natarajan and others, NIT Calicut, with the Kozhikode District Police, doi.org/10.6084/m9.figshare.32310867 | CC BY 4.0 | No. Only the list of which photo is used for what |
| 262 photos and clips of night, rain and village roads by many people | Pexels and others, each with author and page in `data/weather_sources.json` | Pexels License, some CC | No. Only our labels |
| TrafficCAM: fixed traffic cameras in Indian cities. Kept for a final test only | Deng and others, "TrafficCAM: A Versatile Dataset for Traffic Flow Segmentation", doi.org/10.6084/m9.figshare.25399681 | CC BY 4.0 | No |
| Clear daytime photos from India for the last test (round 11): DATS_2022 and Wikimedia Commons. Practice only: EdgeVision and IMVTD | Each photo with its author, licence and page in `data/clear_sources.json` | CC BY, CC BY-SA, CC0 or public domain, as listed there | No. Only our labels |
| Starting point of the two-wheeler finder: YOLOv11-S trained on UVH-26 | huggingface.co/iisc-aim/UVH-26 | Apache 2.0 on its page (made with Ultralytics, AGPL-3.0) | Yes, trained further on Delhi night, dusk and rain photos, as `finder.pt` |
| Ultralytics, runs the finder | github.com/ultralytics/ultralytics | AGPL-3.0 | No, installed |
| DINOv2-small, the starting point of the rider model | Meta, huggingface.co/facebook/dinov2-small | Apache 2.0 | Yes, trained further, as `riders.safetensors` |
| Rounds 1 and 2 only: YOLO11 pose, DINOv2-base, CLIP ViT-B/16 | Ultralytics, Meta, OpenAI | AGPL-3.0, Apache 2.0, MIT | No, not used any more |
| Helmet labels | Made for this project | CC BY 4.0 | Yes |

Because Ultralytics is AGPL-3.0, this whole project is AGPL-3.0-or-later.
UVH-26 faces and number plates were already blurred by IISc.

## Which pictures were used for what

| Set | Pictures | Used for |
|---|---|---|
| First study | 100 train, 100 test | Training. The 100 test pictures are never scored again |
| `train2` | 700 | Training |
| Round 1 test | 160 | Tested once on 23 Dec 2026. After that, used for training |
| Round 2 test | 240 | Tested once on 23 Dec 2026. The example project is made from these. After that, used for training |
| Round 3 test | 120 | Tested once |
| Round 5 test | 240 | Tested once on 23 Dec 2026 |

All were drawn at random from the validation part of UVH-26, among pictures with three or more two-wheelers at least
150 pixels high. No picture is in two sets. UVH-26 says nothing about which camera took a picture, so two pictures from
one camera can land in different sets.

**Video.** HELMET clips are kept apart by town. Mandalay and Nyaung-U are for practice and training. Bago, Naypyitaw,
Pakokku, Pathein and Yangon (8 places) are only for the final video test. Its labels come from the dataset, not from us.

**Night, rain and villages.** Each source is on one side only, training or final test, and the split was written down before any helmet model saw the test side.

| Set | Training | Final test only |
|---|---|---|
| Delhi, night, dusk and rain | drives that are not in the makers' benchmark; the benchmark's practice half only to choose settings | none: the makers keep the answers of their test half private, so it cannot be scored |
| Kerala police cameras | one camera and seven other roads, plus 855 daylight photos | every other camera and three roads. Daylight photos of those roads are thrown out too |
| Jodhpur rain drive | minutes 0 to 4:30 | from minute 5 on |
| Night, rain and village clips and photos | those marked `train` | those marked `test` |

Labels of the Kerala heads were made by its authors. The others were read by eye by an AI assistant, or guessed by the model and then checked in part.

**Demo clips.** Only to show the tool working. No helmet rate is quoted from them, and the model never trained on them.
Main one: Dr. Rajkumar Road, Bengaluru (2025), by Gpkp on Wikimedia Commons, CC BY-SA 4.0, filmed from above like a street camera. 14 seconds of it are in `examples/`, to try the tool.
Second: Pexels video 15328413, a bridge in Ahmedabad, Pexels licence.

**What UVH-26 cannot show:** night, rain, villages, other cities, or real places and dates. The sets above fill the first three. Dates and real drives are still missing.

## The map

One map, from all of India down to a street. Drawn with [MapLibre GL JS](https://maplibre.org) 5.24.2 (BSD 3-Clause, kept in `src/helmetgauge/web/`).
**With internet:** tiles from [OpenFreeMap](https://openfreemap.org) (free, no key, no sign-up), made with [OpenMapTiles](https://www.openmaptiles.org) from OpenStreetMap (ODbL). The style is its Positron style, a little changed: names in English, disputed border lines left out, India's outline drawn from Natural Earth as India draws it.
**Without internet:** India's shape and the streets saved in the project folder. Letters: Noto Sans (SIL Open Font License 1.1).

The real Delhi project (`src/helmetgauge/delhi/`) uses the same source, fetched 24 Dec 2026.

All of India on the map (`src/helmetgauge/web/india.json`, made by `research/99_india_map.py`): numbers from Annexures 29(c) and 37 of [Road Accidents in India 2025](https://morth.gov.in/backend/documents/uploaded/Road%20Accidents%20in%20India%202025.pdf), Ministry of Road Transport and Highways.
Shapes from [Natural Earth](https://www.naturalearthdata.com) 1:10m (public domain): countries as India draws them (`ne_10m_admin_0_countries_ind`) and states (`ne_10m_admin_1_states_provinces`). Fetched 24 Dec 2026.

Streets, street and area names, parks and water around the made-up places: OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright), fetched 23 Dec 2026 through the Overpass API and kept in `src/helmetgauge/demo/streets.json`. For your own project the app also saves the streets once, when you say where the places are. Only the edges of the area are sent.
