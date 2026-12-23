# Data and licences

| What | From | Licence | In this repo? |
|---|---|---|---|
| UVH-26 traffic camera frames, Bengaluru, Feb 2025, 06:00 to 18:00 | IISc AIM, huggingface.co/datasets/iisc-aim/UVH-26, arXiv 2511.02563 | CC BY 4.0 | A few sample frames only, with credit |
| HELMET: 910 fixed-camera clips, 10 s each, 12 places in Myanmar, 2016. Every motorbike followed and labelled by its makers | Lin, Deng, Albers and Siebert (IEEE Access 2020), osf.io/4pwj8 | CC BY 4.0 | No, clips fetched as needed |
| IDS-JODHA: 4K video from a car in Jodhpur, dry and in rain | Pal, Tripathi and Mohan (2025), zenodo.org/records/17258045 | CC BY 4.0 | No, clips fetched as needed |
| Two-wheeler finder, YOLOv11-S trained on UVH-26 | huggingface.co/iisc-aim/UVH-26 | Apache 2.0 on its page (made with Ultralytics, AGPL-3.0) | No, downloaded |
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

**Demo clips.** Only to show the tool working. No helmet rate is quoted from them, and the model never trained on them.
Main one: Dr. Rajkumar Road, Bengaluru (2025), by Gpkp on Wikimedia Commons, CC BY-SA 4.0, filmed from above like a street camera.
Second: Pexels video 15328413, a bridge in Ahmedabad, Pexels licence.

**What UVH-26 cannot show:** night, rain, villages, other cities, or real places and dates.

## Street map in the example

Streets, street and area names, parks and water around the made-up places: OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright), fetched 23 Dec 2026 through the Overpass API and kept in `src/helmetgauge/demo/streets.json`. For your own project the app fetches the streets once, when you say where the places are. Only the edges of the area are sent.
