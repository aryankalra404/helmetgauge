#let d = json("_facts.json")
#let navy = rgb("#14294A")
#let soft = rgb("#55606D")
#let red = rgb("#C2410C")
#set document(title: "HelmetGauge: Counting Helmets Road by Road to Guide and Test Helmet Drives", author: "Aryan Kalra")
#set text(font: "Libertinus Serif", size: 10.4pt, fill: rgb("#1B2430"), lang: "en", region: "GB")
#set par(justify: true, leading: .6em, spacing: .85em)
#set page(paper: "a4", margin: (x: 20mm, top: 20mm, bottom: 17mm),
  header: context if here().page() > 1 [#set text(8pt, font: "Arial", fill: soft)
    #text(style: "italic")[HelmetGauge: counting helmets road by road] #h(1fr) Road Safety Hackathon 2027 #v(-1.6mm) #line(length: 100%, stroke: .4pt + rgb("#B9C3CF"))],
  footer: context [#set text(8pt, font: "Arial", fill: soft); #h(1fr) Page #counter(page).display() of #counter(page).final().first() #h(1fr)])
#set heading(numbering: "1")
#show heading: it => block(above: 1.25em, below: .7em, sticky: true, width: 100%)[#set text(11pt, font: "Arial", fill: navy, weight: "bold")
  #if it.numbering != none [#counter(heading).display()#h(2.2mm)]#upper(it.body) #v(-2.6mm) #line(length: 100%, stroke: .5pt + rgb("#B9C3CF"))]
#set figure(gap: 2mm)
#show figure: set block(above: 1.25em, below: 1.25em)
#set figure.caption(separator: [. ])
#show figure.caption: it => block(width: 100%)[#set text(9pt); #set par(leading: .5em, justify: true); #align(left)[#text(font: "Arial", size: 8.4pt, weight: "bold", fill: navy)[#it.supplement #context it.counter.display().] #it.body]]
#show figure.where(kind: table): set figure.caption(position: top)
#show figure.where(kind: image): set figure(supplement: "Fig.")
#show table: set text(8.8pt, font: "Arial")
#show table: set par(justify: false, leading: .45em)
#show math.equation.where(block: true): set block(above: .85em, below: .85em)
#set enum(indent: 0mm, body-indent: 1.6mm, spacing: .6em)
#let rule = table.hline(stroke: .7pt + navy)
#let thin = table.hline(stroke: .35pt + rgb("#CBD3DC"))

#align(center)[
  #text(8pt, font: "Arial", fill: soft, tracking: .4pt)[ROAD SAFETY HACKATHON 2027, IIT MADRAS #h(2mm)|#h(2mm) IDEA DOCUMENT #h(2mm)|#h(2mm) THEME 2]
  #v(1mm)
  #text(19pt, weight: "bold", fill: navy)[HelmetGauge: Counting Helmets Road by Road\ to Guide and Test Helmet Drives]
  #v(.2mm)
  #text(10.4pt)[Aryan Kalra] #h(2mm) #text(9.4pt, fill: soft)[| #h(2mm) Working software, tested by day, at night and in rain #h(2mm) | #h(2mm) December 2026]
  #v(1mm)
  #block(width: 100%, fill: rgb("#EEF3F9"), stroke: .5pt + rgb("#B9C8DA"), inset: (x: 4mm, y: 3mm))[#set align(left); #set par(justify: true)
    #text(font: "Arial", size: 9.6pt, weight: "bold", fill: navy)[SUMMARY.] Every nine minutes, a rider without a helmet dies in India: 59,161 people in 2025 [1]. Police run helmet drives to prevent this, but they have no regular count of how many riders wear a helmet on each road. HelmetGauge gives them that count from an ordinary street video. AI counts the riders, a person checks a small sample to correct the result, and the tool shows which road needs a drive most and whether helmet use rose afterwards. In tests by day, at night, in rain and on village roads, it met *8 of the 9 pass marks* we set beforehand. On Bengaluru photos, with 100 human checks, its helmet rate was typically *#d.checked points* from the truth. We propose a six-week pilot on ten roads.]
  #v(1mm)
  #figure(grid(columns: 2, column-gutter: 3.5mm, box(stroke: .4pt + rgb("#B9C3CF"), image("deck/app_report.png", height: 51.6mm)), image("deck/boxes_report.jpg", height: 51.6mm)),
    caption: [*The problem and the tool.* Left: the India page of our app, with people killed without a helmet in 2025, from police records [1]. One dot is 20 people, spread inside the state. Darker red means that more of the riders killed there had no helmet. Right: HelmetGauge at work on a Bengaluru street photo [6]. It judges the driver and the passenger one by one, and says so when it can't tell. Faces and number plates are blurred. Maps: OpenFreeMap, OpenMapTiles, OpenStreetMap, Natural Earth.]) <see>
]

= Theme
Theme 2, protecting two-wheeler riders. This idea is about one habit: wearing a helmet on every trip.

= Problem definition
Police and road safety committees have no regular way to know what share of riders wear a helmet on each road. Fines show how much work the police do, such as 33,061 helmet fines in Odisha in a single day [2], but not how many riders pass with or without a helmet. So it is hard to choose the right road for the next drive, and hard to tell if the last one worked.

= Road users and place
*Who.* Two-wheeler drivers and their passengers. India lost 88,070 of them in 2025, and two in three were not wearing a helmet. Of the 59,161 without one, 15,925 were passengers [1].

*Where.* Almost every state (@see). Tamil Nadu (8,160), Maharashtra (7,485) and Madhya Pradesh (6,793) recorded the most. The tool works on single roads and junctions in cities, towns and villages, because that is where a drive takes place.

*When.* 6 pm to 9 pm is the most dangerous time, with 21% of all road accidents [1]. Part of it is after dark, so we tested at night too.

*Who will use it.* The district road safety committee and the traffic police, who decide where the next helmet drive goes.



#pagebreak()
= Proposed solution
HelmetGauge turns a street video into a helmet rate, and the rate into a decision, in four steps (@flow).

#let pic(f) = box(stroke: .4pt + rgb("#B9C3CF"), image(f, width: 39mm, height: 30mm))
#let ans(t, on: false) = box(width: 100%, inset: (y: 1.1mm), radius: .6mm, stroke: .4pt + rgb("#9FB0C3"), fill: if on { rgb("#1F5FA8") } else { white }, align(center, text(6.4pt, font: "Arial", fill: if on { white } else { navy }, t)))
#let step(n, name, body) = [#set par(justify: false, leading: .5em); #text(font: "Arial", size: 9.2pt, weight: "bold", fill: navy)[#n #h(.6mm) #name] #v(-1.3mm) #text(9.2pt, body)]
#let go = align(center + horizon, text(12pt, font: "Arial", fill: rgb("#8A97A6"), sym.arrow.r))
#figure(block(breakable: false, grid(columns: (39mm, 4.6mm, 39mm, 4.6mm, 39mm, 4.6mm, 39mm), row-gutter: 2.2mm, align: left,
  pic("deck/step_find.jpg"), go,
  box(width: 39mm, height: 30mm, stroke: .4pt + rgb("#B9C3CF"))[#image("deck/step_check.jpg", width: 39mm) #v(-2.6mm) #pad(x: 1mm, grid(columns: (1fr, 1.2fr, 1fr), column-gutter: .8mm, ans("Helmet"), ans("No helmet"), ans("Can't tell")))], go,
  pic("deck/step_act.jpg"), go, box(width: 39mm, height: 30mm, stroke: .4pt + rgb("#B9C3CF"), image("_prove.svg", width: 39mm)),
  step(1, "Find")[AI finds each two-wheeler in the video, counts it once, and judges the driver and the passenger.], [],
  step(2, "Check")[A person checks about 100 vehicles without seeing the AI's answers. This corrects the count.], [],
  step(3, "Act")[Roads are ranked by the lives a drive could save, from traffic, helmet use and past deaths.], [],
  step(4, "Prove")[After the drive, both roads are counted again: helmet use rose, fell, or it is too early to tell.])) + v(1.2mm),
  caption: [The four steps. Step 3 shows real accident spots in north Delhi [8], waiting for a first helmet count. Step 4 is an example.]) <flow>

#grid(columns: (1fr, 76mm), column-gutter: 7mm, [
*The human check is the key step.* The AI is fast, but it makes mistakes. The tool compares the person's answers with the AI's on the same vehicles, works out the average mistake, and corrects the full count by it.

On Bengaluru photos the AI alone was #d.alone points off. After 100 checks the error fell to *#d.checked points*, better than 200 checks by people without the AI (#d.hand200, @curve).

Every result comes with a 95% range, so police can see how sure it is. In trial runs, this range held the true rate #d.holds% of the time.
], [#figure(image("_checks.svg", width: 76mm), caption: [Typical error of the helmet rate. 240 photos, 692 riders, 1,000 random samples for each point; model just before the final one.]) <curve>])

*The models.* A YOLO11 model finds the two-wheelers. A DINOv2 model, trained on 36,542 of them, judges each rider. The tool runs on one laptop and the videos stay on it. It reads no number plates and recognises no faces. It is made for counting, not for fining. A road without a camera can use a phone video or a hand count.

= Novelty
A camera used for fines looks at one rider at a time. HelmetGauge measures the whole road, and then *tests the helmet drive itself*. In one tool it joins AI helmet detection [4], a correction from a small human sample [5], and a fair before and after comparison (@today).

#figure(table(columns: (1.05fr, 1fr, 1.2fr), stroke: none, inset: (x: 1mm, y: 1.25mm), align: left, rule,
  table.header([*Question*], [*Today*], [*With HelmetGauge*]), table.hline(stroke: .45pt + navy),
  [Which road needs a drive most?], [No regular count for each road], [Roads ranked by lives a drive could save], thin,
  [How many wear a helmet?], [Number of fines], [A rate with a likely range], thin,
  [Did the drive work?], [Hard to measure], [Rose, fell or unclear, against a similar road], rule),
  caption: [What police can know today, and with HelmetGauge.]) <today>

= Road safety impact
*Target.* In the pilot, we aim to raise helmet use by 15 percentage points on five roads that get a drive, compared with five similar roads that do not. A helmet lowers a rider's risk of dying in a crash by about 42% [3]. So if helmet use on a road goes from 60% to 75% and traffic stays the same, rider deaths there would fall by about 8%.

*Scale.* If one in ten of the people killed without a helmet in 2025 had worn one, *about 2,500 lives* could have been saved (59,161 #sym.times 10% #sym.times 42%). This shows the size of the problem and is not a forecast.

*How we measure it.* Each road is counted before and after, at the same hour and on the same weekday. In 2,000 trial runs on the 240 photos of @curve, the tool saw a 15-point rise #d.rise% of the time and gave a false alarm about #d.false% of the time. Where fewer riders wear helmets, it asks for more checks.



= Evidence
*The need.* The deaths come from the government's own yearly report [1]. A 2024 study counted 98,021 two-wheelers in Bengaluru by hand and recommends regular helmet monitoring [7].

*The tool.* We wrote down the pass marks before each test. In the last three tests it met 8 of 9 (@marks), and it judged 89% to 97% of riders correctly in every condition (@res).

#let mark(c) = if c.at(1) [#c.at(0)] else [#text(fill: red, weight: "bold")[#c.at(0), missed]]
#figure(table(columns: (1.2fr, 1fr, 1.1fr, 1.2fr, 1fr), stroke: none, inset: (x: .8mm, y: 1.25mm), align: (left, left, right, right, right), rule,
  table.header([*Measure*], [*Pass mark*], [*City video*], [*Night, rain, village*], [*Police cameras*]), table.hline(stroke: .45pt + navy),
  ..d.marks.map(r => ([#r.at(0)], [#r.at(1)], mark(r.at(2)), mark(r.at(3)), mark(r.at(4)))).intersperse((thin,)).flatten(), rule),
  caption: [Pass marks set before testing, and results. \*In the second test: 75 at night, 80 in rain, 85 in villages.]) <marks>

#v(-2mm)
#figure(image("_conditions.svg", width: 100%), caption: [Riders judged correctly, by the final models on pictures and video they had never seen. Average is the mean of helmet and no helmet. City and police camera tests are from India. Night, rain and village clips are from India and seven other Asian countries; on the Indian ones alone the average was #d.india%. The night clips had only 12 riders without a helmet, and the village test is small.]) <res>

*Where it is weak.* It was right for only 61% of riders in caps, scarves and turbans, and it found 61 in 100 riders far from the camera. The human check is there to correct these mistakes.

*Who set the right answers.* For the police cameras, the makers of that dataset. For the other tests, they were read from enlarged pictures with an AI assistant before our models ran.

= Feasibility
*Who runs it.* One traffic police officer or city staff member, for the district road safety committee.

*Cost.* One ordinary laptop, a phone or an existing camera, and permission to film. The software is free and open source, with no server and no monthly fee. If a laptop must be bought, the kind we tested on (Apple M4) costs about ₹1.1 lakh. The main cost is time: we estimate 10.5 hours for one count of ten roads, without travel (5 to film, 1 to start the counts, 3.5 to check, 1 to read the ranking). A new district runs its own copy of the tool.

*Pilot.* Six weeks on ten roads (@pilot). It succeeds if every road gets a count, the work takes no longer than estimated, and the ranking guides at least one real decision. To start, we need one city or district partner.

#figure(table(columns: (auto, 1.25fr, 1fr, 1.25fr), stroke: none, inset: (x: 1mm, y: 1.15mm), align: left, rule,
  table.header([*Week*], [*Work*], [*Who*], [*Result*]), table.hline(stroke: .45pt + navy),
  [1], [Choose ten roads, in similar pairs], [Road safety committee], [Five roads for a drive, five to compare], thin,
  [2], [First count on all ten], [Officer or city staff], [A helmet rate and range for each road], thin,
  [3], [Helmet drive on five roads], [Traffic police], [Drive dates noted, other five unchanged], thin,
  [4 to 5], [Count all ten again], [Officer or city staff], [Rose, fell or too early to tell], thin,
  [6], [Compare and decide], [Road safety committee], [Keep, move or stop each drive], rule),
  caption: [Pilot plan. Second counts use the same weekday and hour as the first.]) <pilot>

#heading(numbering: none)[References]
#[#set text(8.6pt); #set par(leading: .45em, justify: false, spacing: .42em); #set enum(numbering: "[1]", spacing: .42em)
+ Ministry of Road Transport and Highways, _Road Accidents in India 2025_, pp. 81, 104 to 107, 144, 230. States may record it differently.
+ State Transport Authority, Odisha, reported by OrissaPOST and PTI, 3 September 2026.
+ B. Liu and others, "Helmets for preventing injury in motorcycle riders," _Cochrane Database Syst. Rev._, 2008.
+ F. Siebert and H. Lin, "Detecting motorcycle helmet use with deep learning," _Accid. Anal. Prev._, 2020.
+ A. Angelopoulos and others, "Prediction-powered inference," _Science_, 2023.
+ UVH-26 dataset, Indian Institute of Science, Bengaluru, CC BY 4.0. Boxes and answers added by our model.
+ "Helmet use in Bengaluru," _Int. J. Inj. Control Saf. Promot._, 2024, doi 10.1080/17457300.2024.2394484 (abstract).
+ Delhi Traffic Police list for 2025, reported by The Hans India, 22 October 2026. All road users; spots placed by hand.
]
