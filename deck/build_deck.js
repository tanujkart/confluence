// Build Confluence_Presentation.pptx. Run: node deck/build_deck.js   (numbers are read from data/eval_summary.json)
const path = require("path");
const fs = require("fs");
// Dependencies load from NM (a folder containing node_modules contents) so a stray global react/react-dom can't conflict.
const NM = process.env.NM || "";
const need = m => require(NM ? path.join(NM, m) : m);
const pptxgen = need("pptxgenjs");
const React = need("react");
const ReactDOMServer = need("react-dom/server");
const sharp = need("sharp");
const fa = need("react-icons/fa");
const SKILL = "/Users/keyaa/.claude/skills/synced/b188e4fd-4348-484c-a099-4786d2f59d06_6eefa58d-1b09-494e-9d79-4a5da60368fc/pptx";
const { applyTheme } = require(path.join(SKILL, "scripts/apply_theme.js"));

const ROOT = path.join(__dirname, "..");
const OUT = path.join(ROOT, "Confluence", "Confluence_Presentation.pptx");
const ev = JSON.parse(fs.readFileSync(path.join(ROOT, "data/eval_summary.json"), "utf8"));
const ex = JSON.parse(fs.readFileSync(path.join(__dirname, "example_match.json"), "utf8"));   // real match + rationale from the app

// ---- numbers straight from the eval file
const T = ev.text_plus_history;
const ag = Object.keys(T);
const cov = ev.coverage_test;
const ftW = ag.reduce((x, a) => x + cov[a].first_time_wins, 0);
const ftC = ag.reduce((x, a) => x + Math.round((cov[a].first_time_recall || 0) * cov[a].first_time_wins), 0);
const caught = ag.map(a => Math.round(T[a].test.recall * T[a].test.positives));
const wins = ag.map(a => T[a].test.positives);
const sumC = caught.reduce((x, y) => x + y, 0), sumW = wins.reduce((x, y) => x + y, 0);
const sx = ag.map(a => ev.strict_exact_opportunity[a]);
const strictC = sx.reduce((x, y) => x + y.surfaced, 0), strictW = sx.reduce((x, y) => x + y.confirmed_in_pool, 0);
const lifts = ag.map(a => T[a].test.precision_lower_bound / T[a].test.base_rate);
const liftLo = Math.round(Math.min(...lifts)), liftHi = Math.round(Math.max(...lifts));
const recLo = Math.round(Math.min(...ag.map(a => T[a].test.recall)) * 100), recHi = Math.round(Math.max(...ag.map(a => T[a].test.recall)) * 100);
const preLo = Math.round(Math.min(...ag.map(a => T[a].test.precision_lower_bound)) * 100), preHi = Math.round(Math.max(...ag.map(a => T[a].test.precision_lower_bound)) * 100);
const minW = Math.min(...wins), maxW = Math.max(...wins);
console.log({ caught, wins, sumC, sumW, strictC, strictW, liftLo, liftHi, recLo, recHi, preLo, preHi });

const THEME = {
  name: "Confluence Blue", headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: { dk1: "1E293B", lt1: "FFFFFF", dk2: "0B2A6F", lt2: "EEF4FF", accent1: "2563EB", accent2: "60A5FA",
            accent3: "93C5FD", accent4: "1E40AF", accent5: "DBEAFE", accent6: "64748B", hlink: "2563EB", folHlink: "1E40AF" },
};

async function icon(Comp, hex) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + hex, size: "256" }));
  const buf = await sharp(Buffer.from(svg)).resize(256, 256).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
  pres.title = "Confluence";
  pres.author = "Team OverTime";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  // ---- layouts
  pres.defineSlideMaster({
    title: "TITLE", background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.45, w: 6.4, h: 1.0, fontSize: 54, bold: true, color: C.background1, align: "left", valign: "middle", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 2.6, w: 5.6, h: 1.0, fontSize: 22, color: C.accent3, align: "left", valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTENT", background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.35, w: 9, h: 0.75, fontSize: 38, bold: true, color: C.text2, align: "left", valign: "middle", margin: 0 }, text: "" } },
      { text: { text: "Confluence  |  Team OverTime", options: { x: 0.5, y: 5.2, w: 4, h: 0.25, fontSize: 10, color: C.accent6, margin: 0, isTextBox: true } } },
    ],
    slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.25, fontSize: 10, color: C.accent6, align: "right" },
  });

  const circleIcon = async (slide, Comp, x, y, d, name) => {
    slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: C.accent5 }, line: { color: C.accent5, width: 0 }, objectName: name + " circle" });
    const pad = d * 0.27;
    slide.addImage({ data: await icon(Comp, "2563EB"), x: x + pad, y: y + pad, w: d - 2 * pad, h: d - 2 * pad, objectName: name + " icon", altText: name });
  };
  const card = (slide, x, y, w, h, name, fill) =>
    slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill || C.background2 }, line: { color: C.accent5, width: 0.75 }, objectName: name });

  // =============== 1. Title
  pres.addSection({ title: "Opening" });
  let s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Opening" });
  s.addText("Confluence", { placeholder: "title" });
  s.addText("Finding federal grants NC state agencies can actually win", { placeholder: "body" });
  s.addText("Names: Tanuj Karthikeyan and Ophir Avsian", { x: 0.7, y: 4.3, w: 7, h: 0.3, fontSize: 16, bold: true, color: C.background1, margin: 0, isTextBox: true, objectName: "Names line" });
  s.addText("Team OverTime  |  UNC Solve-a-thon", { x: 0.7, y: 4.7, w: 7, h: 0.3, fontSize: 14, color: C.accent3, margin: 0, isTextBox: true, objectName: "Team line" });
  [[7.0, 0.9, 3.6], [7.7, 1.6, 2.2], [8.3, 2.2, 1.0]].forEach(([x, y, d], i) =>
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: C.accent1, transparency: 70 + i * 8 }, line: { color: C.accent2, width: 0.75, transparency: 50 }, objectName: "Ring " + (i + 1) }));
  s.addNotes("[0:10] Hi, we're Team OverTime. Confluence helps North Carolina state agencies find the federal grants they can actually win, and shows exactly why.");

  // =============== 2. User and problem
  pres.addSection({ title: "Problem" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Problem" });
  s.addText("The user and the problem", { placeholder: "title" });
  s.addText([
    { text: "A grants lead at an NC state agency", options: { bold: true, color: C.accent1, breakLine: true } },
    { text: "decides which federal grants deserve staff time.", options: { color: C.text2 } },
  ], { x: 0.5, y: 1.5, w: 4.3, h: 2.6, fontSize: 28, valign: "top", margin: 0, isTextBox: true, objectName: "User statement" });
  const probs = [
    [fa.FaSearch, "Thousands of notices to sift"],
    [fa.FaExclamationTriangle, "One buried rule can void an application"],
    [fa.FaFileAlt, "Every application must be reported to OSBM"],
    [fa.FaCopy, "Agencies can chase the same grant"],
  ];
  for (let i = 0; i < probs.length; i++) {
    const y = 1.35 + i * 0.92;
    card(s, 5.3, y, 4.2, 0.8, "Problem card " + (i + 1));
    await circleIcon(s, probs[i][0], 5.45, y + 0.14, 0.52, probs[i][1]);
    s.addText(probs[i][1], { x: 6.15, y, w: 3.25, h: 0.8, fontSize: 16, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "Problem text " + (i + 1) });
  }
  s.addNotes("[0:25] Our user is the grants lead at a state agency, who chooses which federal grants deserve staff time. That is hard: thousands of notices, one buried rule can void an application, every application must be reported to OSBM, and agencies can chase the same grant without knowing.");

  // =============== 3. What they need
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Problem" });
  s.addText("What they need", { placeholder: "title" });
  const reqs = [
    [fa.FaBullseye, "Accuracy", "Only grants they can win, nothing assumed"],
    [fa.FaMousePointer, "Ease of access", "One screen, no training"],
    [fa.FaQuoteLeft, "Trust", "Every match shows its evidence"],
    [fa.FaClock, "Timeliness", "Deadline alerts"],
    [fa.FaUsers, "Coordination", "See who else is applying"],
  ];
  for (let i = 0; i < reqs.length; i++) {
    const x = 0.5 + i * 1.83;
    card(s, x, 1.4, 1.7, 3.2, "Need card " + (i + 1));
    await circleIcon(s, reqs[i][0], x + 0.45, 1.65, 0.8, reqs[i][1]);
    s.addText(reqs[i][1], { x: x + 0.1, y: 2.65, w: 1.5, h: 0.55, fontSize: 18, bold: true, color: C.text2, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "Need title " + (i + 1) });
    s.addText(reqs[i][2], { x: x + 0.12, y: 3.25, w: 1.46, h: 1.25, fontSize: 16, color: C.text1, align: "center", valign: "top", margin: 0, isTextBox: true, objectName: "Need text " + (i + 1) });
  }
  s.addNotes("[0:25] We grouped what they need into five categories. Accuracy: only grants the agency can win. Ease of access: one screen, no training. Trust: every match shows its evidence. Timeliness: deadline alerts. Coordination: see who else is applying, with the OSBM notice pre-filled.");

  // =============== 4. How it works (FLOW)
  pres.addSection({ title: "Solution" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Solution" });
  s.addText("Confluence FLOWs", { placeholder: "title" });
  const steps = [
    ["F", "Find", "Live feed of open grants"],
    ["L", "Look", "Rules and blockers, quoted"],
    ["O", "Overlay", "On plan, needs, past awards"],
    ["W", "Work it", "Claim, alert, OSBM draft"],
  ];
  for (let i = 0; i < steps.length; i++) {
    const x = 0.5 + i * 2.3;
    card(s, x, 1.4, 2.15, 2.5, "Step card " + (i + 1));
    s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: 1.6, w: 0.8, h: 0.8, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 }, objectName: "Letter circle " + (i + 1) });
    s.addText(steps[i][0], { x: x + 0.2, y: 1.6, w: 0.8, h: 0.8, fontSize: 36, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "Letter " + (i + 1) });
    s.addText(steps[i][1], { x: x + 0.2, y: 2.5, w: 1.8, h: 0.45, fontSize: 24, bold: true, color: C.text2, margin: 0, isTextBox: true, objectName: "Step title " + (i + 1) });
    s.addText(steps[i][2], { x: x + 0.2, y: 3.0, w: 1.8, h: 0.8, fontSize: 16, color: C.text1, valign: "top", margin: 0, isTextBox: true, objectName: "Step text " + (i + 1) });
  }
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 4.15, w: 9, h: 0.75, rectRadius: 0.08, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 }, objectName: "Learning band" });
  s.addText("And it learns from staff feedback", { x: 0.75, y: 4.15, w: 8.5, h: 0.75, fontSize: 20, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true, objectName: "Learning text" });
  s.addNotes("[0:25] Confluence is where many streams meet, so it flows in four steps. F, Find: a live feed of grants open to state governments, 834 today. L, Look: rules flag who can apply, cost share and prerequisites, and we quote the exact words. O, Overlay: we lay each grant over the agency's plan, its project needs and what it has won before. W, Work it: claim it, get deadline alerts, and a pre-filled OSBM draft. Staff feedback keeps improving it.");

  // =============== How we decide
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Solution" });
  s.addText("How we decide what to recommend", { placeholder: "title" });
  const rules = [
    ["Eligible", "Pass or fail", "Closed, research, or not open to states: removed"],
    ["Fits a priority", "Evidence required", "Must match a plan goal or past award, with the quote shown"],
    ["Low barriers", "Flagged, not hidden", "Match, multi-state team, prerequisites: shown first"],
    ["Workable deadline", "Labeled", "Closed removed; forecasts kept as plan-ahead"],
    ["Worth the money", "Shown, not used", "No dollar cutoff picks the list"],
  ];
  rules.forEach(([name, how, body], i) => {
    const y = 1.25 + i * 0.6;
    card(s, 0.5, y, 9, 0.52, "Rule row " + (i + 1));
    s.addText(name, { x: 0.7, y, w: 2.2, h: 0.52, fontSize: 16, bold: true, color: C.text2, valign: "middle", margin: 0, isTextBox: true, objectName: "Rule name " + (i + 1) });
    s.addText(how, { x: 2.95, y, w: 1.9, h: 0.52, fontSize: 14, bold: true, color: C.accent1, valign: "middle", margin: 0, isTextBox: true, objectName: "Rule how " + (i + 1) });
    s.addText(body, { x: 4.9, y, w: 4.5, h: 0.52, fontSize: 14, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "Rule text " + (i + 1) });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 4.4, w: 9, h: 0.65, rectRadius: 0.08, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 }, objectName: "Principles band" });
  s.addText("Criteria written before the data  |  Tuned on 2022-23 only  |  No forced count", { x: 0.75, y: 4.4, w: 8.5, h: 0.65, fontSize: 16, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true, objectName: "Principles text" });
  s.addNotes("[0:25] We wrote our five criteria before looking at the data and never bent them to fit the grants we found. Only eligibility is pass or fail. Barriers like a match or multi-state team are flagged, not hidden. Closed grants go, forecasts stay and are labeled, and there is no fixed count. Thresholds were set on 2022 and 2023 only.");

  // =============== People decide
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Solution" });
  s.addText("We support judgment, not replace it", { placeholder: "title" });
  const cols = [
    [fa.FaCogs, "Confluence does", ["Finds and checks grants", "Quotes the evidence", "Flags rules to confirm", "Drafts the OSBM form"], C.background2],
    [fa.FaUserCheck, "People decide", ["Whether to apply", "Whether a flagged rule is a problem", "Good or bad match, with a reason", "Sends everything themselves"], C.background1],
  ];
  for (let i = 0; i < cols.length; i++) {
    const x = 0.5 + i * 4.6;
    card(s, x, 1.3, 4.4, 2.8, "Role card " + (i + 1), cols[i][3]);
    await circleIcon(s, cols[i][0], x + 0.3, 1.5, 0.7, cols[i][1]);
    s.addText(cols[i][1], { x: x + 1.2, y: 1.5, w: 3.0, h: 0.7, fontSize: 24, bold: true, color: C.text2, valign: "middle", margin: 0, isTextBox: true, objectName: "Role title " + (i + 1) });
    s.addText(cols[i][2].map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < cols[i][2].length - 1, paraSpaceAfter: 6 } })),
      { x: x + 0.35, y: 2.4, w: 3.8, h: 1.6, fontSize: 17, color: C.text1, valign: "top", margin: 0, isTextBox: true, objectName: "Role items " + (i + 1) });
  }
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 4.3, w: 9, h: 0.7, rectRadius: 0.08, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 }, objectName: "Human band" });
  s.addText("Nothing is sent, filed, or decided by the tool", { x: 0.75, y: 4.3, w: 8.5, h: 0.7, fontSize: 20, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true, objectName: "Human band text" });
  s.addNotes("[0:20] One thing we want to be clear about: Confluence supports human judgment, it does not replace it. It finds and checks grants, quotes the evidence and drafts the OSBM form. People decide whether to apply, whether a flagged rule is a real problem, and whether a match was good or bad. Contact and budget lines on the OSBM form are left blank for a person, and nothing is ever sent by the tool.");

  // =============== 5. Demo (a real match, with its one-line rationale and five criteria)
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Solution" });
  s.addText("See it work", { placeholder: "title" });
  card(s, 0.5, 1.3, 5.5, 3.7, "Example match card", C.background1);
  const confirm = ex.status === "Confirm rules";
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.75, y: 1.5, w: 1.6, h: 0.36, rectRadius: 0.06, fill: { color: confirm ? C.background2 : C.accent1 }, line: { color: confirm ? C.accent3 : C.accent1, width: 0.75 }, objectName: "Status chip" });
  s.addText(ex.status, { x: 0.75, y: 1.5, w: 1.6, h: 0.36, fontSize: 14, bold: true, color: confirm ? C.text2 : C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "Status chip text" });
  s.addText(ex.days_left == null ? "Forecast" : `${ex.days_left} days left`, { x: 2.5, y: 1.5, w: 2.0, h: 0.36, fontSize: 14, color: C.accent6, valign: "middle", margin: 0, isTextBox: true, objectName: "Days left" });
  s.addText(ex.title, { x: 0.75, y: 2.0, w: 5.0, h: 0.75, fontSize: 20, bold: true, color: C.text2, valign: "top", margin: 0, isTextBox: true, objectName: "Card title" });
  card(s, 0.75, 2.85, 5.0, 1.95, "Rationale box");
  s.addText(ex.line, { x: 0.95, y: 2.85, w: 4.6, h: 1.95, fontSize: 16, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "Rationale line" });
  s.addText("Checked on five criteria", { x: 6.3, y: 1.3, w: 3.2, h: 0.4, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true, objectName: "Criteria heading" });
  ex.criteria.forEach((c, i) => {
    const y = 1.85 + i * 0.64, ok = c.status === "ok";
    s.addShape(pres.shapes.OVAL, { x: 6.3, y: y + 0.07, w: 0.16, h: 0.16, fill: { color: ok ? C.accent1 : "D97706" }, line: { color: ok ? C.accent1 : "D97706", width: 0 }, objectName: "Criterion dot " + (i + 1) });
    s.addText([
      { text: c.name, options: { bold: true, fontSize: 14, color: C.text2, breakLine: true } },
      { text: c.short, options: { fontSize: 14, color: C.text1 } },
    ], { x: 6.6, y, w: 2.9, h: 0.58, valign: "top", margin: 0, isTextBox: true, objectName: "Criterion " + (i + 1) });
  });
  s.addNotes("[0:45] LIVE DEMO. Open All matches for DACS. Each card has a one-line rationale and a status: Apply means no blocking requirement found, Confirm rules means a person checks first. This Specialty Crop grant fits the DACS plan, is worth up to a million dollars and has 26 days left, but needs partners in multiple states and its eligibility text is missing, so it says Confirm rules. Expand a card for the five criteria and exact quotes, then show claiming and the OSBM tab. If the live demo fails, this slide shows the same example.");

  // =============== 6. Evidence
  // =============== Reach, clock, feedback
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Solution" });
  s.addText("Reach, deadlines, and learning", { placeholder: "title" });
  const feats = [
    [fa.FaBinoculars, "Measure your reach", `${ftC} of ${ftW}`, "first-time wins found that watching past programs would miss"],
    [fa.FaStopwatch, "Race the clock", `${ex.alerts.count} alerts`, `today, e.g. "${ex.alerts.example}"`],
    [fa.FaThumbsUp, "Learn from users", "7 to 18", "real winners per 100 suggestions, after 230 simulated good/bad votes"],
  ];
  for (let i = 0; i < feats.length; i++) {
    const x = 0.5 + i * 3.05;
    card(s, x, 1.4, 2.9, 3.3, "Feature card " + (i + 1));
    await circleIcon(s, feats[i][0], x + 0.25, 1.6, 0.7, feats[i][1]);
    s.addText(feats[i][1], { x: x + 0.25, y: 2.4, w: 2.5, h: 0.4, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true, objectName: "Feature title " + (i + 1) });
    s.addText(feats[i][2], { x: x + 0.25, y: 2.8, w: 2.5, h: 0.65, fontSize: 32, bold: true, color: C.accent1, margin: 0, valign: "middle", isTextBox: true, objectName: "Feature stat " + (i + 1) });
    s.addText(feats[i][3], { x: x + 0.25, y: 3.5, w: 2.5, h: 1.1, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "Feature text " + (i + 1) });
  }
  s.addText("Reach is measured against a stated baseline. Feedback numbers use simulated votes, not real staff yet.", { x: 0.5, y: 4.8, w: 9, h: 0.3, fontSize: 11, color: C.accent6, margin: 0, isTextBox: true, objectName: "Feature note" });
  s.addNotes(`[0:20] Three more things. Reach: against a baseline of watching only past programs, Confluence found ${ftC} of ${ftW} first-time wins in the replay. Deadlines: ${ex.alerts.count} alerts today, skipping anything claimed. Learning: staff mark matches good or bad and rankings adjust.`);

  // =============== What makes us unique
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Evidence" });
  s.addText("What makes Confluence different", { placeholder: "title" });
  const uniq = [
    [fa.FaQuoteLeft, "Shows its work", "Quotes from the grant and from the agency's own plan, on every match"],
    [fa.FaHistory, "Tested on the past", "Replayed 2024-25 against real federal awards, with the numbers shown"],
    [fa.FaProjectDiagram, "Built for many agencies", "See who else a grant fits, who is pursuing it, and avoid duplicate work"],
    [fa.FaFileSignature, "Ready for the paperwork", "Pre-fills the OSBM notification, leaving the human lines to people"],
  ];
  for (let i = 0; i < uniq.length; i++) {
    const col = i % 2, row = Math.floor(i / 2);
    const x = 0.5 + col * 4.6, y = 1.3 + row * 1.9;
    card(s, x, y, 4.4, 1.7, "Unique card " + (i + 1));
    await circleIcon(s, uniq[i][0], x + 0.25, y + 0.5, 0.7, uniq[i][1]);
    s.addText([
      { text: uniq[i][1], options: { bold: true, fontSize: 20, color: C.text2, breakLine: true, paraSpaceAfter: 3 } },
      { text: uniq[i][2], options: { fontSize: 14, color: C.text1 } },
    ], { x: x + 1.15, y, w: 3.1, h: 1.7, valign: "middle", margin: 0, isTextBox: true, objectName: "Unique text " + (i + 1) });
  }
  s.addNotes("[0:15] What makes us different. Confluence shows its work, with quotes from the grant and from the agency's own plan. It was tested on the past, against real awards, and we show the numbers. It is built for many agencies at once, so teams see who else a grant fits and avoid duplicate work. And it prepares the OSBM paperwork while leaving the human lines to people.");

  pres.addSection({ title: "Evidence" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Evidence" });
  s.addText("Evidence it works", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [
    { name: "Flagged in advance", labels: ag, values: caught },
  ], {
    x: 0.4, y: 1.2, w: 4.9, h: 3.4, barDir: "bar", barGrouping: "clustered", chartColors: ["2563EB"],
    showTitle: true, title: "Later wins flagged in advance, by agency", titleFontSize: 14, titleColor: "0B2A6F", titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelColor: "1E293B", dataLabelFontSize: 13, dataLabelFontFace: "+mn-lt",
    showLegend: false,
    catAxisLabelColor: "1E293B", catAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt", catAxisOrientation: "maxMin",
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, barGapWidthPct: 45,
  });
  s.addText(`${sumC}`, { x: 5.5, y: 1.35, w: 4, h: 1.0, fontSize: 66, bold: true, color: C.accent1, valign: "middle", margin: 0, isTextBox: true, objectName: "Hero stat" });
  s.addText("grants the agencies later won, flagged before they were awarded", { x: 5.5, y: 2.35, w: 4, h: 0.7, fontSize: 18, color: C.text2, margin: 0, valign: "top", isTextBox: true, objectName: "Hero stat label" });
  s.addText([
    { text: `${strictC}`, options: { bold: true, color: C.accent1 } }, { text: "  confirmed on the strictest check, which names the exact grant", options: { color: C.text1, breakLine: true } },
    { text: `${liftLo}-${liftHi}x`, options: { bold: true, color: C.accent1 } }, { text: "  more likely than a random pick to be a winner", options: { color: C.text1 } },
  ], { x: 5.5, y: 3.25, w: 4, h: 1.5, fontSize: 16, paraSpaceAfter: 8, valign: "top", margin: 0, isTextBox: true, objectName: "Supporting stats" });
  s.addText("2024-25 replay vs. federal awards each agency actually won", { x: 0.5, y: 4.75, w: 9, h: 0.3, fontSize: 12, color: C.accent6, margin: 0, isTextBox: true, objectName: "Method note" });
  s.addNotes(`[0:35] To test it, we replayed 2024 and 2025 as if live, after tuning only on 2022 and 2023, and checked against federal awards each agency actually won. The tool flagged ${sumC} of those wins before they were awarded. On the strictest check, awards that name the exact funding opportunity, ${strictC} were confirmed. Its picks were ${liftLo} to ${liftHi} times more likely than random picks to be winners. IF ASKED about misses: it missed ${sumW - sumC} of the ${sumW} later wins, so recall is ${recLo} to ${recHi} percent, and the answer key only contains wins, so we cannot see grants an agency applied for and lost.`);

  // =============== 7. Where it doesn't work
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Evidence" });
  s.addText("Where it doesn't work", { placeholder: "title" });
  const limits = [
    [fa.FaFlask, "Small samples", `We tested on ${minW} to ${maxW} later wins per agency. That shows a pattern, not exact results. A pilot with real staff is the real test.`],
    [fa.FaFileAlt, "Reads summaries", "The grant feed gives a short summary, not the full document. A rule buried in the full notice can be missed, so the tool flags missing details and links the full announcement."],
  ];
  for (let i = 0; i < limits.length; i++) {
    const y = 1.3 + i * 1.9;
    card(s, 0.5, y, 9, 1.7, "Limit card " + (i + 1));
    await circleIcon(s, limits[i][0], 0.8, y + 0.45, 0.8, limits[i][1]);
    s.addText([
      { text: limits[i][1], options: { bold: true, fontSize: 24, color: C.text2, breakLine: true, paraSpaceAfter: 4 } },
      { text: limits[i][2], options: { fontSize: 16, color: C.text1 } },
    ], { x: 1.9, y, w: 7.3, h: 1.7, valign: "middle", margin: 0, isTextBox: true, objectName: "Limit text " + (i + 1) });
  }
  s.addNotes(`[0:35] Two things to know. First, small samples: we tested on ${minW} to ${maxW} later wins per agency, which shows a pattern but not exact results, so the pilot with real staff is the real test. Second, we read grant summaries, not full documents, so a rule buried deep in a notice can be missed. When details are missing we say so and link the full announcement, and reading full documents is our first next step. IF ASKED about misses: it missed ${sumW - sumC} of ${sumW} later wins, recall ${recLo} to ${recHi} percent, and DEQ's first-time programs were missed entirely. Precision looks low, ${preLo} to ${preHi} percent, but only wins are public, so a good suggestion that lost or was never filed counts against us. Every miss and false alarm is listed in the Accuracy tab.`);

  // =============== Risks and what we did
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Evidence" });
  s.addText("Four risks, and what we did", { placeholder: "title" });
  const risks = [
    [fa.FaTimesCircle, "Bad matches", ["Thresholds tuned on 2022-23 only", "Category filter cut false alarms, no wins lost", "Quoted evidence and a human decides"]],
    [fa.FaSearchMinus, "Missed grants", ["Recall measured and published", "Track-record signal adds missed programs", "Every miss listed in the app"]],
    [fa.FaFileAlt, "Uneven documents", ["One profile template, quotes checked against the plan", `Same template onboarded ${ex.agencies} agencies`, "Thin plans flagged"]],
    [fa.FaDatabase, "Inconsistent data", ["Public federal data, same for every agency", "Missing facts flagged, never guessed", "OSBM draft checks formats"]],
  ];
  for (let i = 0; i < risks.length; i++) {
    const col = i % 2, row = Math.floor(i / 2);
    const x = 0.5 + col * 4.6, y = 1.3 + row * 1.75;
    card(s, x, y, 4.4, 1.6, "Risk card " + (i + 1));
    await circleIcon(s, risks[i][0], x + 0.2, y + 0.2, 0.55, risks[i][1]);
    s.addText(risks[i][1], { x: x + 0.9, y: y + 0.12, w: 3.4, h: 0.4, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true, objectName: "Risk title " + (i + 1) });
    s.addText(risks[i][2].map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < risks[i][2].length - 1 } })),
      { x: x + 0.9, y: y + 0.55, w: 3.4, h: 1.0, fontSize: 12.5, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "Risk items " + (i + 1) });
  }
  s.addNotes(`[0:30] Four risks and what we built. Bad matches: thresholds tuned on 2022-23 only, a category filter that removed false alarms without losing wins, quoted evidence, a human decides. Missed grants: we publish recall and list every miss; the pilot keeps manual monitoring. Uneven documents: one profile template, ${ex.agencies} agencies onboarded, thin plans flagged. Data quality: public federal data, missing facts flagged, never guessed.`);

  // =============== Pilot and roadmap (one slide)
  pres.addSection({ title: "Next" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Next" });
  s.addText("Pilot and roadmap", { placeholder: "title" });
  s.addText("A 10-week pilot", { x: 0.5, y: 1.2, w: 4, h: 0.3, fontSize: 16, bold: true, color: C.accent1, margin: 0, isTextBox: true, objectName: "Pilot heading" });
  const phases = [
    ["Weeks 1-2", "Set up", "Sign-in, real project needs"],
    ["Weeks 3-8", "Run alongside", "Staff vote on every match"],
    ["Weeks 9-10", "Decide", "Compare to manual monitoring"],
  ];
  phases.forEach(([wk, title, body], i) => {
    const x = 0.5 + i * 3.05;
    card(s, x, 1.55, 2.9, 1.15, "Phase card " + (i + 1));
    s.addText([
      { text: wk + "  ", options: { bold: true, fontSize: 12, color: C.accent1 } },
      { text: title, options: { bold: true, fontSize: 18, color: C.text2, breakLine: true } },
      { text: body, options: { fontSize: 14, color: C.text1 } },
    ], { x: x + 0.2, y: 1.55, w: 2.55, h: 1.15, valign: "middle", margin: 0, isTextBox: true, objectName: "Phase text " + (i + 1) });
  });
  s.addText("Where it goes next", { x: 0.5, y: 2.85, w: 4, h: 0.3, fontSize: 16, bold: true, color: C.accent1, margin: 0, isTextBox: true, objectName: "Roadmap heading" });
  const road = [
    ["Now", "Quoted evidence, co-routing, alerts, OSBM draft, live on Azure"],
    ["Next 3 months", "Read full documents, sign-in, scheduled refresh"],
    ["Later", "More agencies, STAMP-TA prefill, statewide rollout"],
  ];
  road.forEach(([h, body], i) => {
    const x = 0.5 + i * 3.05;
    card(s, x, 3.2, 2.9, 1.0, "Roadmap card " + (i + 1), i === 0 ? C.accent5 : C.background2);
    s.addText([
      { text: h, options: { bold: true, fontSize: 14, color: C.accent1, breakLine: true } },
      { text: body, options: { fontSize: 13, color: C.text1 } },
    ], { x: x + 0.2, y: 3.2, w: 2.55, h: 1.0, valign: "middle", margin: 0, isTextBox: true, objectName: "Roadmap text " + (i + 1) });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 4.4, w: 9, h: 0.6, rectRadius: 0.08, fill: { color: C.text2 }, line: { color: C.text2, width: 0 }, objectName: "Ask band" });
  s.addText("The ask: a 10-week pilot with three agencies", { x: 0.75, y: 4.4, w: 8.5, h: 0.6, fontSize: 20, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true, objectName: "Ask text" });
  s.addNotes("[0:45] A pilot would run ten weeks with two or three agencies plus an OSBM contact. Weeks one and two: sign-in and real project needs. Weeks three to eight: staff use it next to their current monitoring and mark every match useful or not. Weeks nine and ten: compare with manual monitoring and decide. We would measure usefulness ratings, grants found that manual monitoring missed, and time saved on OSBM notices. Next: read full grant documents and add sign-in. Our ask: a ten-week pilot with three agencies.");

  // =============== Thank you
  s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Next" });
  s.addText("Thank you", { placeholder: "title" });
  s.addText("Confluence  |  Team OverTime", { placeholder: "body" });
  [[7.0, 0.9, 3.6], [7.7, 1.6, 2.2], [8.3, 2.2, 1.0]].forEach(([x, y, d], i) =>
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: C.accent1, transparency: 70 + i * 8 }, line: { color: C.accent2, width: 0.75, transparency: 50 }, objectName: "Ring " + (i + 1) }));
  s.addNotes("[0:05] Thank you. We're happy to take questions.");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})().catch(e => { console.error(e); process.exit(1); });
