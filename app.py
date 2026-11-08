"""Confluence UI. Run: streamlit run app.py"""
import csv
import html
import io
import urllib.parse
import streamlit as st
from grantscout.service import Service
from grantscout import osbm, rationale
from grantscout.coordination import STATUSES
from grantscout.feedback import REASONS

st.set_page_config(page_title="Confluence", layout="wide")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
:root {--ink:#1B1B1F; --muted:#6B6F76; --line:#E6E6E9; --soft:#FAFAFB; --accent:#2563EB;
       --red:#D9483B; --amber:#C9871F; --green:#2F9E6E; --blue:#3D7BE0;}
/* Force light mode no matter what theme the browser has saved or what the OS prefers */
:root, html, body {color-scheme:light !important; background:#fff !important;}
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] {background:#fff !important; color:var(--ink) !important;}
section[data-testid="stSidebar"], section[data-testid="stSidebar"] > div {background:var(--soft) !important;}
.stApp p, .stApp label, .stApp span, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp div[data-testid="stMarkdownContainer"] {color:var(--ink);}
.stApp .sub, .stApp .cmeta, .stApp .kpi-l, .stApp .row .m, .stApp .sec {color:var(--muted) !important;}
.stApp input, .stApp textarea, .stApp [data-baseweb="select"] *, .stApp [data-baseweb="input"] * {color:var(--ink) !important; -webkit-text-fill-color:var(--ink);}
div[data-baseweb="popover"] *, div[data-baseweb="menu"] * {background:#fff !important; color:var(--ink) !important;}
.stApp a {color:var(--accent);}
.stApp div[data-baseweb="input"], .stApp div[data-baseweb="base-input"], .stApp textarea {background:#fff !important; border-color:var(--line) !important;}
.stApp input::placeholder, .stApp textarea::placeholder {color:#9A9AA2 !important; -webkit-text-fill-color:#9A9AA2 !important; opacity:1;}
div[data-baseweb="progress-bar"] > div > div {background:#E6E6E9 !important; border-radius:4px;}
div[data-baseweb="progress-bar"] > div > div > div {background:var(--accent) !important; border-radius:4px;}
label[data-baseweb="checkbox"] > div:first-child {background:#D4D4D8 !important;}
label[data-baseweb="checkbox"]:has(input[aria-checked="true"]) > div:first-child {background:var(--accent) !important;}
label[data-baseweb="checkbox"] > div:first-child > div {background:#fff !important; box-shadow:0 1px 2px rgba(0,0,0,.25);}
html, body, [class*="css"], .stApp {font-family:'Inter',-apple-system,'Segoe UI',sans-serif; color:var(--ink); font-size:14px;}
header[data-testid="stHeader"], .stDeployButton, #MainMenu, footer {display:none !important;}
.block-container {padding:2.2rem 3rem 3rem 3rem; max-width:100% !important;}
section[data-testid="stSidebar"] {background:var(--soft); border-right:1px solid var(--line);}
section[data-testid="stSidebar"] .block-container {padding-top:1.6rem;}
h1,h2,h3 {letter-spacing:-0.01em; font-weight:600;}
h3 {font-size:1.05rem !important; margin-top:.4rem;}
/* tabs */
button[role="tab"] {font-size:13px; font-weight:500; color:var(--muted); padding:8px 4px; margin-right:18px;}
button[role="tab"][aria-selected="true"] {color:var(--ink);}
div[data-baseweb="tab-highlight"] {background:var(--accent) !important; height:2px;}
div[data-baseweb="tab-border"] {background:var(--line) !important;}
/* bordered containers become flat cards */
div[data-testid="stVerticalBlockBorderWrapper"] {border-color:var(--line) !important; border-radius:8px !important; box-shadow:none !important;}
div[data-testid="stVerticalBlockBorderWrapper"]:hover {border-color:#CFCFD4 !important;}
div[data-testid="stExpander"], div[data-testid="stExpander"] details {border:none !important; background:transparent !important; box-shadow:none !important;}
div[data-testid="stExpander"] summary {font-size:13px; color:var(--muted); padding-left:0;}
/* inputs and buttons */
div[data-baseweb="input"], div[data-baseweb="select"] > div, textarea {border-radius:6px !important; border-color:var(--line) !important; background:#fff !important;}
.stButton > button, .stDownloadButton > button, .stLinkButton > a {border-radius:6px; border:1px solid var(--line); background:#fff; color:var(--ink); font-weight:500; box-shadow:none;}
.stButton > button:hover, .stDownloadButton > button:hover {border-color:#B8B8BF; color:var(--ink);}
.stButton > button[kind="primary"] {background:var(--accent); border-color:var(--accent); color:#fff;}
/* custom pieces */
.wordmark {font-weight:600; font-size:15px; letter-spacing:-0.01em;}
.sub {color:var(--muted); font-size:12.5px;}
.hero {font-size:22px; font-weight:600; letter-spacing:-0.015em; margin:0 0 14px 0;}
.kpis {display:grid; grid-template-columns:repeat(4,1fr); border:1px solid var(--line); border-radius:8px; margin-bottom:18px; background:#fff;}
.kpi {padding:12px 16px; border-right:1px solid var(--line);} .kpi:last-child {border-right:none;}
.kpi-n {font-size:24px; font-weight:600; letter-spacing:-0.02em; line-height:1.1;}
.kpi-l {color:var(--muted); font-size:12px; margin-top:3px;}
.kpis3 {grid-template-columns:repeat(3,1fr);}
.tag {display:inline-flex; align-items:center; gap:6px; padding:1px 8px; margin:0 6px 4px 0; border:1px solid var(--line);
      border-radius:5px; font-size:12px; color:#3A3A41; background:#fff; white-space:nowrap;}
.dot {width:6px; height:6px; border-radius:50%; display:inline-block; background:#B8B8BF;}
.dot.red{background:var(--red)} .dot.amber{background:var(--amber)} .dot.green{background:var(--green)}
.dot.blue{background:var(--blue)} .dot.accent{background:var(--accent)}
.ctitle {font-size:15px; font-weight:600; line-height:1.35; letter-spacing:-0.005em; margin:0 0 2px 0;}
.cmeta {font-size:12.5px; color:var(--muted); margin-bottom:8px;}
.rat {font-size:14px; color:#3A3A41; margin:2px 0 6px 0;}
.crit {display:flex; gap:10px; align-items:baseline; padding:5px 0; border-bottom:1px solid var(--line);}
.crit:last-child {border-bottom:none;} .crit .n {font-weight:600; min-width:150px;}
.why {font-size:13px; color:#3A3A41; border-left:2px solid var(--line); padding-left:10px; margin:6px 0 2px 0;}
.why b {font-weight:600; color:var(--ink);} .why .sub {margin-left:4px;}
.row {display:flex; justify-content:space-between; gap:16px; align-items:baseline; padding:11px 0; border-bottom:1px solid var(--line);}
.row:last-child {border-bottom:none;} .row .t {font-weight:500;} .row .m {color:var(--muted); font-size:12.5px; margin-top:2px;}
.row .r {white-space:nowrap; font-size:12.5px; font-weight:500;}
.sec {font-size:11.5px; font-weight:600; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); margin:18px 0 4px 0;}
/* sidebar is always open; no collapse control */
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"], button[kind="header"] {display:none !important;}
section[data-testid="stSidebar"] {min-width:300px !important; transform:none !important;}
/* never dim the page while a rerun is in flight */
[data-stale="true"], .stApp [data-stale="true"] * {opacity:1 !important; filter:none !important;}
div[data-testid="stAppViewContainer"] {opacity:1 !important;}
/* a tab's own content wrapper is never a card */
html body [role="tabpanel"][role="tabpanel"][role="tabpanel"][role="tabpanel"][role="tabpanel"][role="tabpanel"] > div[data-testid="stVerticalBlockBorderWrapper"][data-testid="stVerticalBlockBorderWrapper"] {border:none !important; box-shadow:none !important; background:transparent !important; transform:none !important;}
/* polish: warmer, more inviting */
html body [data-testid="stMainBlockContainer"] > div[data-testid="stVerticalBlockBorderWrapper"],
div[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stTabs"]), div[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stColumn"]), div[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stVerticalBlockBorderWrapper"]), [data-testid="stSidebar"] div[data-testid="stVerticalBlockBorderWrapper"], div[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stTextInput"]), div[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stSelectbox"]) {border:none !important; box-shadow:none !important; background:transparent !important; transform:none !important; border-radius:0 !important;}
.stApp {background:linear-gradient(180deg,#F3F7FF 0,#fff 260px) !important;}
.hero {font-size:26px; font-weight:600; background:linear-gradient(90deg,#1D4ED8,#3B82F6); -webkit-background-clip:text; background-clip:text; color:transparent !important; -webkit-text-fill-color:transparent;}
.kpis {gap:12px; border:none; background:transparent;}
.kpi {border:1px solid #DCE6FA; border-radius:12px; background:#fff; box-shadow:0 1px 3px rgba(37,99,235,.08); border-top:3px solid var(--accent); transition:transform .15s, box-shadow .15s;}
.kpi:last-child {border-right:1px solid #DCE6FA;}
.kpi:hover {transform:translateY(-2px); box-shadow:0 6px 16px rgba(37,99,235,.14);}
.kpi-n {font-size:30px; color:var(--accent);}
div[data-testid="stVerticalBlockBorderWrapper"]:not(:has([data-testid="stVerticalBlockBorderWrapper"])):not(:has([data-testid="stTabs"])):not(:has([data-testid="stColumn"])):not(:has([data-testid="stTextInput"])) {border-radius:12px !important; border-color:#E3EAF8 !important; background:#fff; box-shadow:0 1px 3px rgba(20,40,100,.06) !important; transition:transform .15s, box-shadow .15s, border-color .15s;}
div[data-testid="stVerticalBlockBorderWrapper"]:not(:has([data-testid="stVerticalBlockBorderWrapper"])):not(:has([data-testid="stTabs"])):not(:has([data-testid="stColumn"])):not(:has([data-testid="stTextInput"])):hover {border-color:#93B4F5 !important; box-shadow:0 8px 20px rgba(37,99,235,.13) !important; transform:translateY(-2px);}
.tag {border-radius:999px; padding:2px 10px; background:#F6F8FD; border-color:#E3EAF8;}
.ctitle {font-size:16px;}
.stButton > button, .stDownloadButton > button {border-radius:8px; transition:all .15s;}
.stButton > button:hover, .stDownloadButton > button:hover {border-color:var(--accent); color:var(--accent); background:#F3F7FF;}
.stButton > button[kind="primary"]:hover {background:#1D4ED8; color:#fff;}
button[role="tab"][aria-selected="true"] {color:var(--accent); font-weight:600;}
button[role="tab"]:hover {color:var(--accent);}
section[data-testid="stSidebar"] {background:#F3F7FF !important;}
.wordmark {font-size:18px; color:var(--accent);}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_resource
def svc() -> Service:
    sv = Service()
    sv.results()          # compute once at startup so the first page view and later reruns are quick
    return sv


S = svc()
res = S.results()
names = {c: p.name for c, p in S.profiles.items()}


def tag(text, kind=""):
    dot = f'<i class="dot {kind}"></i>' if kind else ""
    return f'<span class="tag">{dot}{html.escape(str(text))}</span>'


def deadline_tag(m):
    if m.days_left is None:
        o = m.opportunity
        when = f"est. {o.effective_close:%b %Y}" if o.effective_close and o.effective_close.year < 2090 else "date TBD"
        return tag(f"Forecast, {when}", "blue")
    kind = "red" if m.days_left <= 14 else "amber" if m.days_left <= 45 else ""
    return tag("Closes today" if m.days_left == 0 else f"{m.days_left} days left", kind)


def source_tag(m):
    if m.via == "history":
        return tag(f"Track record, {m.history_wins} prior awards", "green")
    if m.via == "both":
        return tag(f"Plan fit and track record ({m.history_wins})", "green")
    if m.via == "feedback":
        return tag("Staff-approved program", "green")
    return tag("Plan fit")


def status_tag(r):
    return tag("Apply", "green") if r.status == "Apply" else tag("Confirm rules", "amber")


def when_label(m):
    o = m.opportunity
    if m.days_left is None:
        d = o.effective_close
        return f"Forecast, {d:%b %Y}" if d and d.year < 2090 else "Forecast"
    return f"{o.effective_close:%b %d, %Y}"


def rat(m):
    return rationale.build(m, m.agency)


def money(o):
    return "$" + format(int(o.award_ceiling), ",") if o.award_ceiling else "Award not stated"


def kpis(items, cls=""):
    cells = "".join(f'<div class="kpi"><div class="kpi-n">{n}</div><div class="kpi-l">{html.escape(l)}</div></div>' for n, l in items)
    st.markdown(f'<div class="kpis {cls}">{cells}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown('<div class="wordmark">Confluence</div><div class="sub" style="margin-bottom:18px">Federal grants for NC state agencies</div>',
                unsafe_allow_html=True)
    who = st.text_input("Your name", value=st.session_state.get("who", ""), placeholder="Required to vote or claim")
    st.session_state["who"] = who
    codes = list(names)
    agency = st.selectbox("Agency", codes, index=codes.index("DACS") if "DACS" in codes else 0, format_func=lambda c: f"{c}  {names[c]}")
    st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sub"><b>Data</b><br>{html.escape(S.source_note)}, {len(S.live)} open or forecast grants. '
                f'As of {S.today:%b %d, %Y}.</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub" style="margin-top:12px">Humans make the final decision on every application. '
                'Nothing is sent to OSBM from this tool.</div>', unsafe_allow_html=True)

ms_all = res[agency]
unclaimed = [m for m in ms_all if m.tier == "recommend" and agency not in {c.agency for c in S.claims.for_opp(m.opportunity.id)}]
closing = [m for m in ms_all if m.days_left is not None and m.days_left <= 30]
verify = [m for m in ms_all if m.needs_verification]

st.markdown(f'<div class="hero">{html.escape(names[agency])}</div>', unsafe_allow_html=True)
kpis([(sum(m.tier == "recommend" for m in ms_all), "Recommended"), (len(closing), "Closing within 30 days"),
      (len(unclaimed), "Recommended and unclaimed"), (len(verify), "Need requirement checks")])

if st.session_state.get("flash"):
    st.success(st.session_state.pop("flash"))

t_match, t_coord, t_alert, t_acc, t_need, t_osbm, t_add = st.tabs(["All matches", "Coordination", "Alerts", "Accuracy", "Project needs", "OSBM notification", "Add an entry"])

# ---------------------------------------------------------------- matches
with t_match:
    f1, f2, f3, f4 = st.columns([3, 2, 2, 2])
    q = f1.text_input("Search", placeholder="Search title or funder", label_visibility="collapsed")
    sort = f2.selectbox("Sort", ["Best fit", "Soonest deadline"], label_visibility="collapsed")
    only_rec = f3.toggle("Recommended only")
    hide_verify = f4.toggle("Hide unverified")
    routing = S.routing()
    ms = [m for m in ms_all if (not only_rec or m.tier == "recommend") and not (hide_verify and m.needs_verification)
          and (not q or q.lower() in (m.opportunity.title + m.opportunity.funder).lower())]
    if sort.startswith("Soonest"):
        ms.sort(key=lambda m: (m.days_left is None, m.days_left if m.days_left is not None else 0))
    st.markdown(f'<div class="sub" style="margin:4px 0 10px">{len(ms)} of {len(ms_all)} shown</div>', unsafe_allow_html=True)
    if not ms:
        st.markdown('<div class="sub">No matches for these filters.</div>', unsafe_allow_html=True)
    for idx, m in enumerate(ms):
        o = m.opportunity
        cur = {c.agency: c for c in S.claims.for_opp(o.id)}
        with st.container(border=True):
            R = rat(m)
            tags = ""
            if m.tier == "recommend":
                tags += tag("Recommended", "accent")
            tags += status_tag(R) + deadline_tag(m) + source_tag(m)
            if o.source == "manual":
                tags += tag("Added by staff", "blue")
            if o.id in routing and agency in [routing[o.id].lead] + routing[o.id].partners:
                r = routing[o.id]
                tags += tag("You lead" if r.lead == agency else f"Also fits {r.lead}", "blue")
            if agency in cur:
                tags += tag(f"Status: {cur[agency].status}")
            st.markdown(f"<div class='ctitle'>{html.escape(o.title[:140])}</div>"
                        f"<div class='cmeta'>{html.escape(o.funder)} &middot; {html.escape(o.number)} &middot; {money(o)} &middot; "
                        f"match {'required' if o.cost_sharing else 'not required' if o.cost_sharing is False else 'unknown'}</div>{tags}",
                        unsafe_allow_html=True)
            st.markdown(f"<div class='rat'>{html.escape(R.line)}</div>", unsafe_allow_html=True)
            with st.expander("Evidence, requirements and actions"):
                a, b = st.columns([3, 2])
                with a:
                    st.markdown(f"[Open the full announcement]({o.full_announcement_url or o.url})")
                    st.write((o.summary[:600] + "...") if len(o.summary) > 600 else o.summary)
                    st.markdown('<div class="sec">The five criteria</div>', unsafe_allow_html=True)
                    st.markdown("".join(f'<div class="crit"><span class="n"><i class="dot {"green" if c.status == "ok" else "amber" if c.status == "watch" else ""}"></i>&nbsp; {c.name}</span>'
                                        f'<span>{html.escape(c.text)}</span></div>' for c in R.criteria), unsafe_allow_html=True)
                    st.markdown('<div class="sec">Evidence</div>', unsafe_allow_html=True)
                    for e in m.evidence:
                        label = {"grant": "The grant says", "plan": "Agency plan", "need": "Project need", "history": "Track record", "feedback": "Staff feedback"}[e.source]
                        st.markdown(f"- *{label}* ({e.where}): “{e.quote}”")
                    if o.id in routing and agency in [routing[o.id].lead] + routing[o.id].partners:
                        r = routing[o.id]
                        st.markdown(f'<div class="sub">{html.escape(r.note)}'
                                    f'{" Possible STAMP scope (BIL/CHIPS/IRA): confirm with OSBM." if r.stamp_hint else ""}</div>', unsafe_allow_html=True)
                with b:
                    st.markdown('<div class="sec" style="margin-top:0">Verify before applying</div>', unsafe_allow_html=True)
                    if m.needs_verification:
                        for v in m.needs_verification:
                            st.markdown(f"- {v}")
                    else:
                        st.markdown('<div class="sub">No blocking requirement found in the source text.</div>', unsafe_allow_html=True)
                    soft = [x for x in m.blockers if x.severity == "soft"]
                    if soft:
                        st.markdown(f'<div class="sub">Also note: {html.escape("; ".join(x.message for x in soft))}</div>', unsafe_allow_html=True)
                    if m.missing_fields:
                        st.markdown(f'<div class="sub">Not in source: {html.escape(", ".join(m.missing_fields))}</div>', unsafe_allow_html=True)
                    others = [f"{c.agency}: {c.status}" for k, c in cur.items() if k != agency]
                    if others:
                        st.markdown(f'<div class="sub">Other agencies: {html.escape(", ".join(others))}</div>', unsafe_allow_html=True)
                    st.markdown('<div class="sec">Your team</div>', unsafe_allow_html=True)
                    opts = ["(none)"] + list(STATUSES)
                    status = st.selectbox("Status", opts, key=f"st{idx}{o.id}{agency}", index=opts.index(cur[agency].status) if agency in cur else 0)
                    if status != "(none)" and (agency not in cur or cur[agency].status != status) and who:
                        S.claim(o.id, agency, status, who); st.session_state["flash"] = f"Input saved: status set to {status}."; st.rerun()
                    g, bd = st.columns(2)
                    if g.button("Good match", key=f"g{idx}{o.id}{agency}", disabled=not who, use_container_width=True):
                        S.vote(m, "good", who); st.session_state["flash"] = f"Input saved: marked \"{o.title[:70]}\" as a good match."; st.rerun()
                    reason = bd.selectbox("Reason if not", REASONS, key=f"r{idx}{o.id}{agency}", label_visibility="collapsed")
                    if bd.button("Not a match", key=f"b{idx}{o.id}{agency}", disabled=not who, use_container_width=True):
                        S.vote(m, "bad", who, reason); st.session_state["flash"] = f"Input saved: marked \"{o.title[:70]}\" as not a match. Future recommendations will reflect it."; st.rerun()
                    if not who:
                        st.markdown('<div class="sub">Add your name in the sidebar to vote or claim.</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- coordination
with t_coord:
    st.markdown("### One grant, several agencies")
    st.markdown('<div class="sub" style="margin-bottom:10px">NC\'s STAMP guidelines describe no joint-agency application: each agency files its own request. '
                'This shows who else a grant fits, a suggested lead, and who is already pursuing it.</div>', unsafe_allow_html=True)
    rows = S.routing()
    conf = S.claims.conflicts()
    if conf:
        st.markdown("".join(f'<div class="row"><div><div class="t">{html.escape(k[:8])}</div><div class="m">Possible duplicated effort</div></div>'
                            f'<div class="r">{html.escape(", ".join(v))}</div></div>' for k, v in conf.items()), unsafe_allow_html=True)
    for r in rows.values():
        with st.container(border=True):
            st.markdown(f"<div class='ctitle'>{html.escape(r.title[:140])}</div>", unsafe_allow_html=True)
            st.markdown(tag(f"Suggested lead: {r.lead}", "accent") + "".join(tag(f"Partner: {p}", "blue") for p in r.partners)
                        + (tag("Possible STAMP scope", "amber") if r.stamp_hint else ""), unsafe_allow_html=True)
            st.markdown(f'<div class="sub">{html.escape(r.note)}</div>', unsafe_allow_html=True)
    if not rows:
        st.markdown('<div class="sub">No grant currently fits more than one agency.</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- alerts
with t_alert:
    st.markdown("### Deadline alerts")
    al = [a for a in S.alerts() if a.agency == agency]
    groups = [("URGENT", "Closes within 3 days", "red"), ("HIGH", "Closes within 14 days", "amber"),
              ("NOTICE", "Closes within 30 days", ""), ("FORECAST", "Forecast: plan ahead, not open yet", "blue")]
    for key, label, kind in groups:
        items = [a for a in al if a.level == key]
        if items:
            st.markdown(f'<div class="sec">{label}</div>', unsafe_allow_html=True)
            st.markdown("".join(
                f'<div class="row"><div><div class="t"><i class="dot {kind}"></i>&nbsp; {html.escape(a.title[:95])}</div>'
                f'<div class="m">{html.escape(a.message)}</div></div>'
                f'<div class="r">{"" if a.days_left is None else f"{a.days_left} days"}</div></div>' for a in items), unsafe_allow_html=True)
    if not al:
        st.markdown('<div class="sub">Nothing needs attention right now.</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- accuracy
with t_acc:
    cov = S.coverage().get(agency, {})
    st.markdown("### What the tool is finding today")
    if cov:
        kpis([(cov["surfaced"], "Grants surfaced"), (cov["new_to_agency"], "New to this agency"), (cov["verify_flagged"], "Need requirement checks")], "kpis3")
        st.markdown('<div class="sub" style="margin-top:-8px">"New to this agency" means programs it has never won, which a routine of watching only past programs would miss.</div>',
                    unsafe_allow_html=True)
    ev = S.eval_summary()
    st.markdown("### How accurate is it?")
    if ev:
        t = ev["text_plus_history"][agency]["test"]
        t0 = ev["text_only"][agency]["test"]
        sx = ev.get("strict_exact_opportunity", {}).get(agency)
        pct = lambda v: "No data" if v is None else f"{v:.0%}"
        st.markdown(f'<div class="sub" style="margin-bottom:10px">We replayed {ev["method"]["test_years"][0]} to {ev["method"]["test_years"][1]} as if it were live, '
                    f'tuning only on {ev["method"]["tune_years"][0]} to {ev["method"]["tune_years"][1]}, and checked against federal awards this agency actually won.</div>',
                    unsafe_allow_html=True)
        kpis([(pct(t["recall"]), "Later wins we would have flagged"), (pct(t0["new_program_recall"]), "First-time wins found by text alone"),
              (f"{sx['surfaced']} of {sx['confirmed_in_pool']}" if sx and sx["confirmed_in_pool"] else "No data", "Exactly-confirmed wins flagged")], "kpis3")
        with st.expander("Where it got things wrong"):
            st.markdown('<div class="sec" style="margin-top:0">Missed wins</div>', unsafe_allow_html=True)
            for title, aln, amt in t["missed_examples"]:
                st.markdown(f"- {title[:90]} ({', '.join(aln)}), ${amt:,.0f}")
            st.markdown('<div class="sec">Flagged but not won (may still have been good matches)</div>', unsafe_allow_html=True)
            for title, score, via in t["false_alarm_examples"]:
                st.markdown(f"- {title[:90]} (score {score:.2f}, via {via})")
        with st.expander("How to read these numbers"):
            for cv in ev["method"]["caveats"]:
                st.markdown(f"- {cv}")
    else:
        st.markdown('<div class="sub">Run <code>PYTHONPATH=. python -m grantscout.build_eval</code> to generate accuracy numbers.</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- project needs
with t_need:
    st.markdown("### Tell us what you actually need funded")
    st.markdown('<div class="sub" style="margin-bottom:8px">Strategic plans are broad. A concrete project need is matched alongside the plan and weighted slightly higher.</div>',
                unsafe_allow_html=True)
    txt = st.text_area("Project need", placeholder="Example: Replace aging cold storage at the western NC farmers market damaged by Helene", height=100)
    if st.button("Add need", type="primary", disabled=not (who and txt.strip())):
        S.add_need(agency, txt.strip(), who); st.session_state["flash"] = "Input saved: project need added."; st.rerun()
    if not who:
        st.markdown('<div class="sub">Add your name in the sidebar first.</div>', unsafe_allow_html=True)
    needs = [i for i in S.profiles[agency].items if i.kind == "project_need"]
    st.markdown(f'<div class="sec">Current needs for {agency} ({len(needs)})</div>', unsafe_allow_html=True)
    st.markdown("".join(f'<div class="row"><div><div class="t">{html.escape(i.text)}</div><div class="m">{html.escape(i.source)}</div></div></div>' for i in needs)
                or '<div class="sub">None yet.</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- OSBM
SECTIONS = [("Contact (you complete)", [2, 3, 4, 5]),
            ("The grant (auto-filled, please check)", [6, 7, 8, 9, 10, 11, 16, 28, 29]),
            ("Budget and funding (you complete)", [14, 15, 19, 20, 21]),
            ("Pass-through, continuation, staffing (you complete)", [22, 23, 24, 25, 26, 27]),
            ("Purpose", [30])]
with t_osbm:
    st.markdown("### OSBM Notification of Grant Application/Awards")
    st.markdown('<div class="sub" style="margin-bottom:10px">A pre-filled draft. A person completes the human lines and emails it to the agency\'s OSBM Budget Execution Analyst '
                'after internal sign-offs. Nothing is sent from here.</div>', unsafe_allow_html=True)
    pick = {f"{m.opportunity.title[:80]}  ({m.days_left if m.days_left is not None else 'forecast'}d)": m for m in ms_all}
    if not pick:
        st.markdown('<div class="sub">No matches to draft for this agency.</div>', unsafe_allow_html=True)
    else:
        m = pick[st.selectbox("Opportunity", list(pick))]
        key = f"draft{m.opportunity.id}{agency}"
        if key not in st.session_state:
            st.session_state[key] = osbm.prefill(m.opportunity, agency)
        d = st.session_state[key]
        awarded = st.toggle("Award received (resubmit with the awarded amount on line 29)")
        human_lines = [n for n, ln in d.lines.items() if ln.origin == "human"]
        done = sum(bool(d.lines[n].value.strip()) for n in human_lines)
        st.progress(done / len(human_lines), text=f"{done} of {len(human_lines)} human lines complete")
        for title, nums in SECTIONS:
            with st.container(border=True):
                st.markdown(f'<div class="sec" style="margin-top:0">{title}</div>', unsafe_allow_html=True)
                cols = st.columns(2)
                shown = [n for n in nums if n in d.lines and not (n == 29 and not awarded)]
                for i, n in enumerate(shown):
                    ln = d.lines[n]
                    with cols[i % 2] if n != 30 else st.container():
                        if n == 30:
                            ln.value = st.text_area(f"{n}. {ln.label}", value=ln.value, key=f"{key}-{n}", height=110)
                        else:
                            ln.value = st.text_input(f"{n}. {ln.label}", value=ln.value, key=f"{key}-{n}", help=ln.note or None)
        d.signoff_confirmed = st.checkbox("Internal sign-offs are complete (the email must say so)", value=d.signoff_confirmed, key=f"{key}-so")
        probs = d.problems(awarded)
        if probs:
            with st.expander(f"Not ready to send: {len(probs)} item(s) left"):
                for p in probs:
                    st.markdown(f"- {p}")
        else:
            st.markdown(tag("Ready for a human to send", "green"), unsafe_allow_html=True)
        body = d.render() + ("\n\nInternal sign-offs have been completed." if d.signoff_confirmed else "")
        b1, b2 = st.columns(2)
        b1.download_button("Download draft (.txt)", body, file_name=f"osbm_notification_{agency}_{m.opportunity.number or 'draft'}.txt",
                           use_container_width=True)
        b2.link_button("Open email draft", "mailto:?subject=" + urllib.parse.quote(f"Notification of Grant Application: {m.opportunity.title[:80]}")
                       + "&body=" + urllib.parse.quote(body[:1500]), use_container_width=True,
                       help="Add your Budget Execution Analyst as recipient and confirm OSBM's subject format.")

# ---------------------------------------------------------------- add an entry
with t_add:
    st.markdown("### Add a grant we missed")
    st.markdown('<div class="sub" style="margin-bottom:10px">Found a grant somewhere else that is not in the feed? Add it here. It is saved, matched against every agency '
                'the same way as any other grant, and counted as something the feed missed.</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    e_title = c1.text_input("Grant title *", key="e_title")
    e_funder = c2.text_input("Funder", key="e_funder", placeholder="Example: USDA, FEMA, EPA")
    e_sum = st.text_area("What is it for? *", key="e_sum", height=110, placeholder="Paste the description from the notice. Matching reads this text.")
    c3, c4, c5 = st.columns(3)
    e_date = c3.date_input("Closing date", value=None, key="e_date")
    e_amt = c4.number_input("Award ceiling ($)", min_value=0, value=0, step=10000, key="e_amt")
    e_url = c5.text_input("Link", key="e_url")
    e_elig = st.text_area("Who can apply (optional)", key="e_elig", height=70, placeholder="Paste the eligibility text if you have it, so blockers can be checked.")
    ready = bool(who and e_title.strip() and e_sum.strip())
    if st.button("Add entry", type="primary", disabled=not ready, key="e_go"):
        oid = S.add_entry(who, agency, e_title, e_funder, e_sum, e_date, float(e_amt) or None, e_url, e_elig)
        hit = S.entry_outcome(oid)
        where = ", ".join(f"{a} ({'recommended' if t == 'recommend' else 'worth a look'})" for a, t in hit.items())
        st.session_state["flash"] = ("Input saved: entry added. " + (f"Matches: {where}." if hit else "It did not clear the matching bar for any agency, so it is listed here only."))
        st.rerun()
    if not who:
        st.markdown('<div class="sub">Add your name in the sidebar first.</div>', unsafe_allow_html=True)
    ents = S.entries
    st.markdown(f'<div class="sec">Entries added by staff ({len(ents)})</div>', unsafe_allow_html=True)
    if ents:
        out = S.results()
        rows_html = ""
        for o, ag, who_ in reversed(ents):
            hit = {a: m.tier for a, ms in out.items() for m in ms if m.opportunity.id == o.id}
            verdict = ", ".join(f"{a}: {'recommended' if t == 'recommend' else 'worth a look'}" for a, t in hit.items()) or "No match for any agency"
            rows_html += (f'<div class="row"><div><div class="t">{html.escape(o.title[:120])}</div>'
                          f'<div class="m">Added by {html.escape(who_)} for {html.escape(ag)}</div></div><div class="r">{html.escape(verdict)}</div></div>')
        st.markdown(rows_html, unsafe_allow_html=True)
        n_hit = sum(1 for o, _, _ in ents if any(m.opportunity.id == o.id for ms in out.values() for m in ms))
        st.markdown(f'<div class="sub" style="margin-top:8px">{n_hit} of {len(ents)} entries were also matched by the tool.</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="sub">None yet.</div>', unsafe_allow_html=True)
