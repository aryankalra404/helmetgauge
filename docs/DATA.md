# Data and licences

| What | From | Licence | In this repo? |
|---|---|---|---|
| UVH-26 traffic camera frames, Bengaluru, Feb 2025, 06:00 to 18:00 | IISc AIM, huggingface.co/datasets/iisc-aim/UVH-26, arXiv 2511.02563 | CC BY 4.0 | A few sample frames only, with credit |
| HELMET: 910 fixed-camera clips, 10 s each, 12 places in Myanmar, 2016. Every motorbike followed and labelled by its makers | Lin, Deng, Albers and Siebert (IEEE Access 2020), osf.io/4pwj8 | CC BY 4.0 | No, clips fetched as needed |
| IDS-JODHA: 4K video from a car in Jodhpur, dry and in rain | Pal, Tripathi and Mohan (2025), zenodo.org/records/17258045 | CC BY 4.0 | No, clips fetched as needed |
| Two-wheeler finder, YOLOv11-S trained on UVH-26 | huggingface.co/iisc-aim/UVH-26 | Apache 2.0 on its page (made with Ultralytics, AGPL-3.0) | No, downloaded |
| Person finder, YOLO11x-pose (round 1 used the smaller YOLO11m-pose) | Ultralytics | AGPL-3.0 | No, downloaded |
| DINOv2-base | Meta, huggingface.co/facebook/dinov2-base | Apache 2.0 | No, downloaded |
| CLIP ViT-B/16 | OpenAI, huggingface.co/openai/clip-vit-base-patch16 | MIT | No, downloaded |
| Overpass font | Red Hat, github.com/RedHatOfficial/Overpass | SIL Open Font Licence 1.1 | Yes, with its licence |
| Helmet labels | Made for this project | CC BY 4.0 | Yes |

Because the person finder is AGPL-3.0, this whole project is AGPL-3.0-or-later.
UVH-26 faces and number plates were already blurred by IISc.

## Which pictures were used for what

| Set | Pictures | Used for |
|---|---|---|
| First study | 100 train, 100 test | Training. The 100 test pictures are never scored again |
| `train2` | 700 | Training |
| Round 1 test | 160 | Tested once on 23 Dec 2026. After that, used for training |
| Round 2 test | 240 | Tested once. The example project is made from these |

All were drawn at random from the validation part of UVH-26, among pictures with three or more two-wheelers at least
150 pixels high. No picture is in two sets. UVH-26 says nothing about which camera took a picture, so two pictures from
one camera can land in different sets.

**Video.** HELMET clips are kept apart by town. Mandalay and Nyaung-U are for practice and training. Bago, Naypyitaw,
Pakokku, Pathein and Yangon (8 places) are only for the final video test. Its labels come from the dataset, not from us.

**What UVH-26 cannot show:** night, rain, villages, other cities, or real places and dates.
