# Evidence: who is hurt, where, when

All from *Road Accidents in India 2025*, Ministry of Road Transport and Highways, unless said otherwise.
[PDF](https://morth.gov.in/backend/documents/uploaded/Road%20Accidents%20in%20India%202025.pdf), read 23 Dec 2026.

| Fact | Where in the PDF |
|---|---|
| 88,070 two-wheeler riders were killed in 2025, 47.7% of all road deaths, up 7.7% on 2024 | pages 104, 105, 107 |
| 59,161 people killed were not wearing a helmet: 43,236 drivers and 15,925 passengers | page 81, table 3.3 |
| Another 1,09,365 people without helmets were injured | page 81, table 3.3 |
| Tamil Nadu: 8,160 helmetless deaths. Karnataka: 3,806. Odisha: 1,848 | page 230 |
| 18:00 to 21:00 has the most accidents of any three hours: 1,06,981, or 21.2% | page 144 |

| Fact | Source |
|---|---|
| A helmet cuts the risk of death in a crash by about 42% | [Cochrane review, Liu 2008](https://pubmed.ncbi.nlm.nih.gov/18254047/) |
| A hand count of 98,021 two-wheelers in Bengaluru recommends routine helmet monitoring in the city | [2024 paper](https://www.tandfonline.com/doi/full/10.1080/17457300.2024.2394484), abstract only |

## Odisha: the fines are counted, the helmets are not

| Fact | Source |
|---|---|
| 33,061 fines for riding without a helmet in **one day**, 2 Sep 2026, during the state's "Zero Fatality Week" | State Transport Authority, in [OrissaPOST / PTI, 3 Sep 2026](https://www.orissapost.com/odisha-sta-issues-over-60000-e-challans-for-traffic-norm-violation-in-one-day/) |
| 7,89,015 helmet violations caught in 2024. 1,696 riders without helmets died that year | Commerce and Transport department, in [OrissaPOST, 11 Sep 2025](https://www.orissapost.com/helmetless-riding-claimed-1696-lives-last-year-report/) |
| 1,848 people without helmets died in 2025 | *Road Accidents in India 2025*, page 230 |

A fine shows that one rider was caught. It does not show whether more people now wear helmets, or at which places. We searched
on 24 Dec 2026 and found no published helmet-wearing rate for Bhubaneswar or Odisha for 2025 or 2026. One may exist that we did not find.
The 2024 and 2025 deaths come from different reports, so do not quote the difference as a trend.

**Sum, not a forecast.** If one in ten of the 59,161 had worn a helmet, a 42% lower risk means about 2,500 fewer deaths a
year (59,161 × 0.10 × 0.42 = 2,485).

**Careful with two things.** 59,161 out of 88,070 is about two in three, but both are police records. And the worst hours
are partly after dark. The tool has now been tested on night clips and night police cameras ([results](RESULTS.md)), but it still works best by day.

## By state

People killed without a helmet in 2025 (Annexure 37 of the same report): Tamil Nadu 8,160, Maharashtra 7,485, Madhya Pradesh 6,793, Uttar Pradesh 5,934, Chhattisgarh 4,406. All 36 states and territories are on the map in the app, zoomed out to India, and they add up to 59,161.
These are police records of deaths. They do not say where helmets are worn least: states with more riders have more deaths.

The dot colour on that page is the share of all two-wheeler riders killed (Annexure 29(c), 88,070 in all) who had no helmet: Chhattisgarh 97%, Maharashtra 83%, Gujarat 83%, Andhra Pradesh 82%, Tamil Nadu 69%, Delhi 13%, Kerala 11%.
This is about riders who were killed, not all riders on the road, and states may not all record helmets the same way.

## Real accident spots, north Delhi

Used in the real-places project (`uv run helmetgauge demo delhi`). Delhi Traffic Police listed 153 accident spots. Fatal crashes in
2025: Swaroop Nagar 13, ISBT Kashmere Gate 8, Mukarba Chowk 7, Libaspur bus stand 7, Bhalswa Chowk 7, Haiderpur metro
station 7, Azadpur Chowk 6. Singhu Border (7) is left out because it is too far for the same map.
Sources, both quoting the police: [The Hans India, 22 Oct 2026](https://www.thehansindia.com/news/cities/new-delhi/mathura-road-orr-among-most-dangerous-gt-road-stretches-1134340),
[Construction World, 27 Oct 2026](https://www.constructionworld.in/transport-infrastructure/highways-and-roads-infrastructure/delhi-identifies-153-accident-black-spots-across-capital/99384). We did not find the police list itself.

These are crashes of **all road users**, so the tool shows them as words and does not use them in its sums. We have not
counted helmets there, and we make no claim about helmet use there. We placed the spots by hand from OpenStreetMap, so some are approximate.
