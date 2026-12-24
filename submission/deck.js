// The pitch deck. Pictures come from deck_pictures.py. Run: NODE_PATH=<node_modules> node submission/deck.js <apply_theme.js> <out.pptx>
const pptxgen = require("pptxgenjs"), React = require("react"), { renderToStaticMarkup } = require("react-dom/server"), sharp = require("sharp"), path = require("path");
const I = require("react-icons/fa"), { applyTheme } = require(process.argv[2]), OUT = process.argv[3], D = f => path.join(__dirname, "src/deck", f);
const THEME = { name: "HelmetGauge", headFontFace: "Arial", bodyFontFace: "Arial", colors: { dk1: "1B2430", lt1: "FFFFFF", dk2: "14294A", lt2: "F1F4F8", accent1: "1F5FA8", accent2: "D9361F", accent3: "EF8A26", accent4: "E0B23A", accent5: "5B6673", accent6: "A9B6C4", hlink: "1F5FA8", folHlink: "5B6673" } };
const pres = new pptxgen(); pres.layout = "LAYOUT_WIDE"; pres.title = "HelmetGauge pitch deck"; pres.author = "Aryan Kalra"; pres.theme = { headFontFace: "Arial", bodyFontFace: "Arial" };
const C = pres.SchemeColor, INK = C.text1, WHITE = C.background1, NAVY = C.text2, WASH = C.background2, BLUE = C.accent1, RED = C.accent2, GREY = C.accent5, PALE = C.accent6;
const number = color => ({ x: 12.23, y: 6.98, w: .5, h: .28, fontSize: 10, color, align: "right" });
const ph = (name, type, o, text = "") => ({ placeholder: { options: { name, type, margin: 0, ...o }, text } });
pres.defineSlideMaster({ title: "Content", background: { color: WHITE }, slideNumber: number(GREY), objects: [
  ph("title", "title", { x: .6, y: .42, w: 12.13, h: .75, fontSize: 32, bold: true, color: NAVY, align: "left", valign: "middle" }),
  ph("lead", "body", { x: .6, y: 1.17, w: 12.13, h: .42, fontSize: 16, color: GREY, align: "left", valign: "top" }),
  ph("source", "body", { x: .6, y: 6.86, w: 11.4, h: .42, fontSize: 10, color: GREY, align: "left", valign: "bottom" })] });
pres.defineSlideMaster({ title: "Dark", background: { color: NAVY }, slideNumber: number(PALE), objects: [
  ph("title", "title", { x: .6, y: .42, w: 12.13, h: .75, fontSize: 32, bold: true, color: WHITE, align: "left", valign: "middle" }),
  ph("lead", "body", { x: .6, y: 1.17, w: 12.13, h: .42, fontSize: 16, color: PALE, align: "left", valign: "top" }),
  ph("source", "body", { x: .6, y: 6.86, w: 11.4, h: .42, fontSize: 10, color: PALE, align: "left", valign: "bottom" })] });
pres.defineSlideMaster({ title: "Cover", background: { color: NAVY }, objects: [
  ph("title", "title", { x: .6, y: 1.4, w: 7.6, h: 1.6, fontSize: 40, bold: true, color: WHITE, align: "left", valign: "top" }),
  ph("lead", "body", { x: .6, y: 3.2, w: 6.6, h: 1.1, fontSize: 18, color: WHITE, align: "left", valign: "top" }),
  ph("source", "body", { x: .6, y: 6.86, w: 7.4, h: .42, fontSize: 10, color: PALE, align: "left", valign: "bottom" })] });

const text = (s, t, x, y, w, h, o = {}) => s.addText(t, { isTextBox: true, margin: 0, x, y, w, h, fontSize: 14, color: INK, align: "left", valign: "top", ...o });
const picture = (s, file, x, y, w, h, altText) => s.addImage({ path: D(file), x, y, w, h, altText });
const big = (s, n, t, rest, color = BLUE) => { text(s, n, .6, 2.05, 4.3, 1.05, { fontSize: 60, bold: true, color, valign: "middle" }); text(s, t, .6, 3.2, 3.9, 1.0, { fontSize: 20 }); if (rest) text(s, rest, .6, 4.75, 3.9, 1.6, { fontSize: 16, color: GREY }); };
const bars = (s, name, labels, values, hex, x, y, w, h, o) => { text(s, name, x + .1, y, w, .35, { fontSize: 16, bold: true, color: NAVY }); s.addChart(pres.charts.BAR, [{ name, labels, values }], { x, y: y + .4, w, h: h - .4, chartColors: hex, invertedColors: hex, barGapWidthPct: 55, showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 20, dataLabelFontBold: true, dataLabelColor: INK, dataLabelFontFace: "+mn-lt", catAxisLabelFontSize: 15, catAxisLabelColor: INK, catAxisLabelFontFace: "+mn-lt", valAxisHidden: true, valAxisMinVal: 0, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, showTitle: false, ...o }); };
const LINE = { type: "solid", pt: 1, color: "D5DBE3" }, NONE = { type: "none" }, cell = (t, o = {}) => ({ text: t, options: { fontSize: 18, valign: "middle", color: INK, border: [NONE, NONE, LINE, NONE], ...o } });
const slide = (masterName, sectionTitle, title, lead, source, notes) => { const s = pres.addSlide({ masterName, sectionTitle }); s.addText(title, { placeholder: "title" }); s.addText(lead || " ", { placeholder: "lead" }); s.addText(source || " ", { placeholder: "source" }); s.addNotes(notes); return s; };

(async () => {
  for (const title of ["Why", "What", "Proof", "Next"]) pres.addSection({ title });
  let s;

  // 1. Cover and novelty in one line
  s = slide("Cover", "Why", "Police count helmet fines.\nWe count helmets.", "HelmetGauge finds the roads where riders go without helmets, shows where the next helmet drive should go, and proves if it worked.",
    "Fines: State Transport Authority, in OrissaPOST / PTI, 3 Sep 2026. Rate: our search, 24 Dec 2026. Deaths: Road Accidents in India 2025, MoRTH. Map: Natural Earth.",
    "Odisha gave 33,061 helmet fines in one day. That tells us how many riders were caught. It does not tell us how many riders wear a helmet, or on which roads they do not. HelmetGauge counts that.\n\nThe dots are spread inside each state. They are not crash spots.");
  text(s, [{ text: "HelmetGauge", options: { bold: true, color: WHITE } }, { text: "   Road Safety Hackathon 2027, IIT Madras. Theme 2", options: { color: PALE } }], .6, .5, 7.6, .35, { fontSize: 14 });
  picture(s, "india_dark.png", 7.75, .35, 5.3, 5.97, "Map of India with one red dot for every 20 people killed without a helmet in 2025");
  text(s, "One dot: 20 people killed without a helmet in 2025", 7.95, 6.45, 4.8, .3, { color: PALE, fontSize: 12, align: "center" });
  text(s, "33,061", .6, 4.65, 3.2, .85, { fontSize: 48, bold: true, color: WHITE }); text(s, "helmet fines in Odisha in one day, 2 Sep 2026", .6, 5.5, 2.9, .6, { color: WHITE });
  text(s, "Unknown", 4.0, 4.65, 3.9, .85, { fontSize: 48, bold: true, color: C.accent3 }); text(s, "how many riders there wear a helmet: no published count found", 4.0, 5.5, 3.1, .6, { color: WHITE });

  // 2. Novelty
  s = slide("Content", "Why", "From helmet fines to a helmet plan", "What is new: four steps, one tool, from the first count to proof that it worked.", "Built on published research: Siebert and Lin 2020; prediction-powered inference.",
    "Fines show how many riders were caught, not how many wear a helmet. HelmetGauge joins the count, the human check, the choice of road and the proof of a drive in one tool.\n\nIf a judge asks about earlier work: computer helmet counting exists in research, for example Siebert and Lin 2020. Our new part is joining all four steps so police can act on the count.");
  s.addTable([[cell(""), cell("Today", { fontSize: 16, bold: true, color: GREY }), cell("With HelmetGauge", { fontSize: 16, bold: true, color: BLUE })], ...[["Find", "Fines show how many riders were caught", "Shows how many riders wear a helmet on each road"], ["Check", "A computer count hides its mistakes", "A person checks a few, the app corrects the whole count"], ["Act", "No helmet count to choose the next road", "Ranks roads by the deaths that helmets could prevent"], ["Prove", "Hard to say if a helmet drive worked", "Says it rose, fell or is too small to tell"]].map(([a, b, c]) => [cell(a, { fontSize: 24, bold: true, color: NAVY }), cell(b, { color: GREY }), cell(c, { bold: true })])], { x: .6, y: 1.9, w: 12.13, colW: [1.63, 4.7, 5.8], rowH: [.5, 1, 1, 1, 1], margin: [0, .15, 0, 0] });

  // 3. Problem
  s = slide("Content", "Why", "59,161 people were killed without a helmet in 2025", "India, one year. Two-wheeler drivers and their passengers.", "Road Accidents in India 2025, Ministry of Road Transport and Highways (table 3.3, annexures 29(c) and 37, pages 104 to 107 and 144). Police records. Map: Natural Earth.",
    "88,070 two-wheeler riders were killed. 59,161 of them had no helmet: 43,236 drivers and 15,925 passengers. More dots means more deaths, not that people there wear helmets least. Dots are spread inside each state. They are not crash spots. States may not all record helmets the same way.");
  big(s, "2 in 3", "two-wheeler riders killed had no helmet", "The report counts deaths by state. A helmet drive needs to know which road.", RED);
  picture(s, "india_light.png", 7.45, 1.12, 5.0, 5.635, "Map of India with one dot for every 20 people killed without a helmet, coloured by share of riders killed who had no helmet");
  text(s, "One dot: 20 people killed", 5.3, 4.5, 2.4, .3, { fontSize: 12, bold: true }); text(s, "Share of killed riders who had no helmet", 5.3, 4.78, 1.7, .42, { fontSize: 11, color: GREY });
  [["8F1414", "80% or more"], ["D9361F", "60 to 79%"], ["EF8A26", "40 to 59%"], ["E0B23A", "Under 40%"]].forEach(([c, t], i) => { const y = 5.35 + i * .27; s.addShape(pres.ShapeType.ellipse, { x: 5.3, y: y + .04, w: .14, h: .14, fill: { color: c }, line: { color: c, width: 0 } }); text(s, t, 5.53, y, 1.6, .24, { fontSize: 11, valign: "middle" }); });

  // 4. Solution
  s = slide("Content", "What", "Find, check, act, prove: one app, working today", "For traffic police and road safety committees. Runs on one laptop, reads no number plates, fines nobody.", "Real app, shown with example data (places, dates, traffic and deaths). Traffic pictures: UVH-26, IISc, CC BY 4.0. Maps: OpenFreeMap, OpenMapTiles, OpenStreetMap.",
    "Current stage: a working proof of concept. Upload a video or watch it live, check a few riders, see which road needs a drive, then count again. It also takes photos or a hand count, and works without internet after setup. Not done yet: a real street camera address, many cameras at once, and a real helmet drive before and after.");
  const frame = (f, x, y, w, h, alt) => { picture(s, f, x, y, w, h, alt); s.addShape(pres.ShapeType.rect, { x, y, w, h, fill: { color: WHITE, transparency: 100 }, line: { color: PALE, width: 1 } }); };
  frame("app_wide.png", .6, 1.8, 6.98, 4.503, "The Find page: a map of a city with one dot for every 5 riders an hour without a helmet"); text(s, [{ text: "Find  ", options: { bold: true, color: NAVY } }, { text: "helmet use on every road, on one map" }], .6, 6.4, 6.98, .35, { fontSize: 16 });
  [["check", "Check", "A person labels a few riders. The app corrects the count."], ["act", "Act", "Roads ranked by the deaths helmets could prevent."], ["prove", "Prove", "Count again. Did helmet use really rise?"]].forEach(([f, a, b], i) => { const y = 1.8 + i * 1.64; frame(`small_${f}.jpg`, 7.95, y, 2.02, 1.408, `The ${a} page`); text(s, [{ text: a, options: { bold: true, fontSize: 20, color: NAVY, breakLine: true } }, { text: b, options: { fontSize: 14 } }], 10.2, y, 2.5, 1.408, { valign: "middle" }); });

  // 5. Model
  s = slide("Content", "What", "The computer counts. A person checks", "How it works: from a street video to a helmet rate you can trust.", "Picture and YOLO11 starting weights: UVH-26, IISc (CC BY 4.0). DINOv2: Meta. Correction: prediction-powered inference. All model answers are chances, not just yes or no.",
    "Step 1: YOLO11 from IISc, trained further by us on 4,865 night, dusk and rain photos and 3,600 day photos. Step 2: our own tracker counts each two-wheeler once and keeps up to five good looks. Step 3: DINOv2-small, trained further on 36,542 two-wheelers. It answers seven questions. Most training labels came from our earlier models, the rest were read by eye or came with the datasets. Step 4: the person does not see the computer's answer. Step 5: the sample shows the computer's average mistake, and that is taken out of the full count.");
  picture(s, "street.jpg", .6, 2.72, 2.1, 2.283, "A Bengaluru street picture with the model's boxes and answers"); text(s, "Street video", .6, 5.1, 2.1, .3, { fontSize: 14, bold: true, color: NAVY, align: "center" });
  const box = (x, y, w, h, a, b, c, dark) => { s.addShape(pres.ShapeType.rect, { x, y, w, h, fill: { color: dark || WHITE }, line: { color: dark || BLUE, width: 1.5 } }); text(s, [{ text: a, options: { fontSize: 13, color: dark ? WHITE : GREY, breakLine: true } }, { text: b, options: { fontSize: 17, bold: true, color: dark ? WHITE : NAVY, breakLine: true } }, { text: c, options: { fontSize: 12, color: dark ? WHITE : INK } }], x + .08, y, w - .16, h, { align: "center", valign: "middle" }); };
  const link = (x1, y1, x2, y2, end = true) => s.addShape(pres.ShapeType.line, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), line: { color: GREY, width: 1.75, ...(end ? { endArrowType: "triangle" } : {}) } });
  const mid = 3.86, up = 2.6, down = 5.12, H = 1.6;
  box(3.05, mid - H / 2, 1.55, H, "Find", "YOLO11", "every two-wheeler"); box(4.95, mid - H / 2, 1.55, H, "Follow", "Tracker", "counts each once"); box(6.85, mid - H / 2, 1.55, H, "Judge", "DINOv2", "helmet or not, each rider");
  box(9.0, up - .7, 1.75, 1.4, "Computer", "Count of all", "every rider"); box(9.0, down - .7, 1.75, 1.4, "Person", "Checks 100", "vehicles, without seeing its answer", RED); box(11.18, mid - H / 2, 1.55, H, "Result", "Corrected", "rate with a likely range", NAVY);
  link(2.75, mid, 3.0, mid); link(4.63, mid, 4.92, mid); link(6.53, mid, 6.82, mid); link(8.4, mid, 8.7, mid, false); link(8.7, up, 8.7, down, false); link(8.7, up, 8.97, up); link(8.7, down, 8.97, down);
  link(10.75, up, 11.955, up, false); link(11.955, up, 11.955, mid - H / 2 - .03); link(10.75, down, 11.955, down, false); s.addShape(pres.ShapeType.line, { x: 11.955, y: mid + H / 2 + .03, w: 0, h: down - mid - H / 2 - .03, flipV: true, line: { color: GREY, width: 1.75, endArrowType: "triangle" } });
  text(s, [{ text: "Trained further by us: ", options: { bold: true, color: NAVY } }, { text: "YOLO11 on 8,465 photos, many at night and in rain. DINOv2 on 36,542 two-wheelers." }], .6, 6.2, 12.1, .4, { fontSize: 16 });

  // 6. Conditions
  s = slide("Content", "Proof", "Tested by day, at night, in rain and on village roads", "How often it judges a rider correctly. Boxes and answers are the model\u2019s own.", "Pictures are examples: UVH-26, IISc (CC BY 4.0); Samar L., Aamir Somewhere and Samar Layek on Pexels; NIT Calicut and Kozhikode Police (CC BY 4.0). Judged correctly: average of bare heads and helmets, on new pictures. 86 to 98 in 100 riders were found. Night: only 12 bare heads.",
    "Found: of the riders close enough to the camera, how many the computer found. Judged right: the average of bare heads right and helmets right, for people who could be read. Indian city video is round 6, night, rain and village are round 7, police cameras are round 8. Clear daytime photos from India, a separate test with 201 two-wheelers: 93% judged right.");
  const T = [["day.jpg", "Day", "Indian city video", "91%", "86", "154 two-wheelers"], ["night.jpg", "Night", "Street clips", "94%", "90", "109 two-wheelers"], ["rain.jpg", "Rain", "Street clips", "92%", "93", "43 two-wheelers"], ["village.jpg", "Village roads", "Rural clips", "97%", "96", "22 two-wheelers"], ["police.jpg", "Police cameras", "At night, Kerala", "89%", "98", "341 photos"]];
  T.forEach(([f, n, t, r, k, m], i) => { const x = .6 + i * 2.462, w = 2.282; picture(s, f, x, 1.8, w, 2.679, `${n}: the model's box and answer on a two-wheeler`); text(s, n, x, 4.62, w, .4, { fontSize: 18, bold: true, color: NAVY });
    text(s, r, x, 5.02, w, .72, { fontSize: 40, bold: true, color: BLUE, valign: "middle" }); text(s, "Test: " + m, x, 5.8, w, .3, { fontSize: 13, color: GREY }); });

  // 7. Results and limits
  s = slide("Content", "Proof", "We met 8 of 9 pass marks on new video and photos", "Our last three tests. We wrote the pass marks first, then tested on pictures and video the model had never seen.", "Left: 240 Bengaluru photos, 692 riders, model before the final one, typical error over 1,000 tries. Right: 154 two-wheelers; 168; 341 photos; caps, 72 of 118 from three tests. Helmets were judged correctly 93 to 100% of the time. The missed mark: city video, computer alone, 7.2 points off, mark 7.",
    "Left: the computer alone was 7.6 points off the true helmet rate. When a person checks 100 vehicles, the typical error falls to 2.2 points. Right: the hard part, people with no helmet. People with a helmet are read right 93 to 100 percent of the time. Caps, scarves and turbans are the weak spot: 61 percent. Far-off riders are the second weak spot: 61 in 100 found. So it is for counting, never for fines.");
  bars(s, "Points off the true rate (earlier test)", ["Computer alone", "100 checked"], [7.6, 2.2], ["A9B6C4", "1F5FA8"], .5, 1.9, 4.9, 4.1, { barDir: "col", valAxisMaxVal: 9, dataLabelFormatCode: "0.0", altText: "7.6 points off with the computer alone, 2.2 with 100 vehicles checked by a person" });
  bars(s, "Riders with no helmet, judged correctly", ["City video", "Night, rain, village", "Police cameras", "Caps, scarves, turbans"], [81, 92, 84, 61], ["1F5FA8", "1F5FA8", "1F5FA8", "EF8A26"], 6.1, 1.9, 6.6, 4.1, { barDir: "bar", catAxisOrientation: "maxMin", valAxisMaxVal: 110, dataLabelFormatCode: '0"%"', altText: "Riders with no helmet judged correctly: city video 81%, night, rain and village 92%, police cameras 84%, caps, scarves and turbans 61%" });
  text(s, [{ text: "Weak spots: ", options: { bold: true, color: NAVY } }, { text: "caps, scarves, turbans and far-off riders. That\u2019s why we have a human in the loop." }], .6, 6.2, 12.1, .4, { fontSize: 16 });

  // 8. Impact
  s = slide("Content", "Proof", "1 more helmet in every 10 could save 2,500 lives a year", "A helmet cuts a rider\u2019s risk of dying in a crash by 42%.", "42%: Cochrane review, Liu and others, 2008. 59,161: Road Accidents in India 2025, MoRTH. Our calculation: 59,161 \u00D7 0.10 \u00D7 0.42 = 2,485. Chart: 240 Bengaluru photos, about 100 vehicles checked per count, 2,000 tries, model before the final one.",
    "If 1 in 10 of the 59,161 people killed without a helmet had worn one, about 2,500 would have lived. This is a sum, not a forecast. If wearing on a road goes from 60 to 70 percent, rider deaths there fall by about 6 percent, with the same traffic. The app measures the rise against a similar road with no drive. In tests it saw a real 15-point rise 90 percent of the time, with a false alarm about 6 percent of the time. Smaller rises need more riders, and the app says how many.");
  big(s, "2,500", "fewer deaths a year if 1 in 10 of the 59,161 killed had worn a helmet", "", BLUE);
  text(s, [{ text: "Pilot target", options: { bold: true, color: NAVY, breakLine: true } }, { text: "10 points more helmets on roads that get a drive, compared with similar roads that do not." }], .6, 4.85, 3.9, 1.3, { fontSize: 16 });
  bars(s, "Can the app tell if a drive worked? How often it says \u201Crose\u201D", ["Helmet use really rose 15 points", "Nothing changed (false alarm)"], [90, 6], ["1F5FA8", "A9B6C4"], 5.3, 1.95, 7.4, 4.4, { barDir: "bar", catAxisOrientation: "maxMin", valAxisMaxVal: 110, dataLabelFormatCode: '0"%"', dataLabelFontSize: 24, altText: "The app says helmet use rose 90% of the time when it really rose 15 points, and 6% of the time when nothing changed" });

  // 9. Feasibility and scale
  s = slide("Content", "Next", "A pilot: ten roads in six weeks", "Run by the district road safety committee.", "Hours: our estimate for ten roads, without travel.",
    "Who deploys it: the district road safety committee, with one traffic police officer or city staff member. A college road safety group can film and check. If asked: we are looking for a partner, no police force has agreed yet. Hours for ten roads: filming 5, starting the counts 1, checking 3.5, reading the ranking 1. No server and no monthly fee. To grow: one more district runs its own copy, then a city's own cameras are linked.");
  { const R = [["Choose ten roads", 0, 1, BLUE], ["First count", 1, 1, BLUE], ["Helmet drive", 2, 1, RED], ["Count again", 3, 2, BLUE], ["Keep, move or stop", 5, 1, NAVY]];
    s.addTable([[cell(""), ...[1, 2, 3, 4, 5, 6].map(n => cell("Week " + n, { fontSize: 14, align: "center", color: GREY }))], ...R.map(([t, a, n, c]) => [cell(t), ...[0, 1, 2, 3, 4, 5].map(k => cell("", k >= a && k < a + n ? { fill: { color: c } } : {}))])], { x: .6, y: 1.75, w: 12.13, colW: [3.13, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5], rowH: [.4, .5, .5, .5, .5, .5], margin: 0 }); }
  [["10.5 hours", "of work a month for ten roads"], ["\u20B90", "for software. Needs one laptop and a phone"], ["1 officer", "can run it. A college group can help"], ["Then it grows", "One more district with its own copy, then a city\u2019s own cameras"]].forEach(([a, b], i) => { const x = .6 + i * 3.08; text(s, a, x, 5.1, 2.9, .6, { fontSize: 28, bold: true, color: BLUE, valign: "middle" }); text(s, b, x, 5.75, 2.7, .8, { fontSize: 15 }); });

  // 10. Team and roadmap
  s = slide("Dark", "Next", "We are ready for our first city", "The app works today. The next step is a real helmet drive.", "Code licence: AGPL-3.0. Every dataset and model we used is credited in docs/DATA.md.",
    "Support needed: camera video from ten roads, a few hours of one officer's time each week, and advice from the IIT Madras road safety team. We will publish the pilot result whichever way it goes.");
  s.addShape(pres.ShapeType.line, { x: .75, y: 2.2, w: 11.95, h: 0, line: { color: BLUE, width: 3, endArrowType: "triangle" } });
  [["Today", "Working app, tested on pictures and video from several Indian cities"], ["January 2027", "Find one city or district partner. Try a real street camera"], ["February to March", "Six-week pilot on ten roads: count, drive, count again"], ["April", "Publish the result, whichever way it goes"], ["After that", "Link city cameras. Train on more caps, scarves and turbans"]].forEach(([a, b], i) => { const x = .6 + i * 2.47; s.addShape(pres.ShapeType.ellipse, { x, y: 2.05, w: .3, h: .3, fill: { color: i ? BLUE : RED }, line: { color: WHITE, width: 2 } }); text(s, [{ text: a, options: { bold: true, fontSize: 16, breakLine: true } }, { text: b, options: { fontSize: 13 } }], x, 2.52, 2.25, 1.25, { color: WHITE }); });
  text(s, "What we ask for", .6, 4.1, 6, .4, { fontSize: 20, bold: true, color: WHITE });
  ["Camera video from ten roads", "A few hours of one officer\u2019s time each week", "Advice from the IIT Madras road safety team"].forEach((t, i) => text(s, t, .6, 4.68 + i * .5, 6, .4, { fontSize: 16, color: WHITE, valign: "middle" }));
  text(s, "Team", 8.01, 4.1, 4.7, .4, { fontSize: 20, bold: true, color: WHITE });
  text(s, "Aryan Kalra", 8.01, 4.68, 4.7, .4, { fontSize: 16, bold: true, color: WHITE, valign: "middle" });
  text(s, "The idea, the choices, the direction of the app and a second reading of the labels", 8.01, 5.12, 4.7, .55, { fontSize: 14, color: WHITE }); text(s, "Built with the help of an AI assistant (Claude): code, first labels and drafts", 8.01, 5.8, 4.7, .5, { fontSize: 13, color: PALE });

  await pres.writeFile({ fileName: OUT }); await applyTheme(OUT, THEME); console.log("saved", OUT);
})();
