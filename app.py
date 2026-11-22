import html
import re
import time

import streamlit as st

from agents import build_reader_agent, build_search_agent, writer_chain, critic_chain

APP_NAME = "DeepDive-IN"
APP_TITLE = "Multi Agent Research System"

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title=f"{APP_NAME} · {APP_TITLE}",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def compact(markup: str) -> str:
    """Strip indentation and blank lines so Markdown never treats HTML as a code block."""
    return " ".join(line.strip() for line in markup.splitlines() if line.strip())


# ── Styles ───────────────────────────────────────────────────────────────────
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=Figtree:wght@300..700&display=swap');

:root {
    --bg: #0a0a0f;
    --ink: #f0ebe0;
    --body: #cdc8bf;
    --muted: #a09890;
    --dim: #605850;
    --orange: #ff8c32;
    --ember: #ff5a1a;
    --green: #50c878;
    --line: rgba(255,255,255,0.08);
    --display: 'Bricolage Grotesque', 'Segoe UI', sans-serif;
}

/* Base */
html, body, button, input, textarea, .stApp {
    font-family: 'Figtree', system-ui, sans-serif;
}
.stApp {
    background: #0a0a0f;
    background-image:
        radial-gradient(ellipse 80% 50% at 20% -10%, rgba(255,140,50,0.12) 0%, transparent 60%),
        radial-gradient(ellipse 60% 40% at 80% 110%, rgba(255,80,30,0.08) 0%, transparent 55%);
    color: #cdc8bf;
}
.stApp p, .stApp li, .stApp label { color: #cdc8bf; }
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 1.5rem 3rem 4rem; max-width: 1180px; }
button:focus-visible { outline: 2px solid #ff8c32 !important; outline-offset: 2px; }

/* Hero */
.hero {
    display: grid;
    grid-template-columns: 1fr auto;
    align-items: center;
    gap: 2rem;
    padding: 2rem 0 1.8rem;
}
.hero .hero-title {
    font-family: var(--display);
    font-size: clamp(3rem, 7.5vw, 6rem);
    font-weight: 800;
    letter-spacing: -0.04em;
    line-height: 0.95;
    color: #f0ebe0;
}
.hero .hero-name {
    font-family: var(--display);
    font-size: clamp(1.3rem, 2.6vw, 2rem);
    font-weight: 500;
    letter-spacing: -0.01em;
    color: #ff8c32;
    margin: 0.8rem 0 1.2rem;
}
.hero .hero-copy {
    max-width: 34rem;
    font-size: 1.05rem;
    font-weight: 300;
    line-height: 1.7;
    color: #a09890;
}
.hero .gauge { width: 150px; height: auto; }

/* Ask form */
[data-testid="stForm"] { border: 0 !important; padding: 0 !important; background: transparent !important; }
.stTextInput div[data-baseweb="input"] {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,140,50,0.3);
    border-radius: 12px;
    min-height: 3.5rem;
    transition: border-color 0.2s, box-shadow 0.2s;
}
.stTextInput div[data-baseweb="input"]:focus-within {
    border-color: #ff8c32;
    box-shadow: 0 0 0 3px rgba(255,140,50,0.14);
}
.stTextInput div[data-baseweb="base-input"] { background: transparent; }
.stTextInput input {
    background: transparent !important;
    color: #f0ebe0 !important;
    font-size: 1.05rem !important;
    padding: 0 1.1rem !important;
}
.stTextInput input::placeholder { color: #605850 !important; }
[data-testid="stFormSubmitButton"] button {
    width: 100%;
    height: 3.5rem;
    background: linear-gradient(135deg, #ff8c32 0%, #ff5a1a 100%);
    border: none;
    border-radius: 12px;
    box-shadow: 0 6px 24px rgba(255,140,50,0.28);
    transition: transform 0.15s, box-shadow 0.15s;
}
[data-testid="stFormSubmitButton"] button:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 30px rgba(255,140,50,0.4);
    border: none;
}
[data-testid="stFormSubmitButton"] button p {
    color: #0a0a0f;
    font-family: var(--display);
    font-weight: 700;
    font-size: 1rem;
}

/* Example chips */
.try-label { font-size: 0.85rem; color: #605850; margin: 0.9rem 0 0.4rem; }
.st-key-chips button {
    background: transparent;
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 999px;
    min-height: 0;
    padding: 0.3rem 0.95rem;
    transition: border-color 0.2s;
}
.st-key-chips button p { font-size: 0.82rem; color: #a09890; }
.st-key-chips button:hover { border-color: #ff8c32; background: rgba(255,140,50,0.06); }
.st-key-chips button:hover p { color: #ff8c32; }

/* Section headings */
.block-title {
    font-family: var(--display);
    font-size: 1.5rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #f0ebe0;
    margin: 2.6rem 0 0.2rem;
}
.block-sub { font-size: 0.95rem; color: #a09890; margin-bottom: 1.4rem; }

/* Pipeline stepper */
.dive { display: grid; grid-template-columns: repeat(4, 1fr); margin: 0.4rem 0 0.6rem; }
.dive-step { position: relative; padding-right: 1.4rem; }
.dive-step::after {
    content: '';
    position: absolute;
    top: 18px;
    left: 54px;
    right: 10px;
    height: 2px;
    border-radius: 2px;
    background: rgba(255,255,255,0.1);
}
.dive-step:last-child::after { display: none; }
.dive-step.done::after { background: #50c878; }
.dive-node {
    position: relative;
    z-index: 1;
    width: 38px;
    height: 38px;
    border-radius: 50%;
    display: grid;
    place-items: center;
    margin-bottom: 0.9rem;
    font-family: var(--display);
    font-weight: 700;
    font-size: 0.95rem;
    color: #605850;
    background: #0a0a0f;
    border: 2px solid rgba(255,255,255,0.14);
}
.dive-step.running .dive-node {
    color: #0a0a0f;
    background: #ff8c32;
    border-color: #ff8c32;
    animation: pulse 1.6s ease-out infinite;
}
.dive-step.done .dive-node { color: #0a0a0f; background: #50c878; border-color: #50c878; }
.dive-step.failed .dive-node { color: #0a0a0f; background: #ff5a1a; border-color: #ff5a1a; }
@keyframes pulse {
    0% { box-shadow: 0 0 0 0 rgba(255,140,50,0.5); }
    100% { box-shadow: 0 0 0 16px rgba(255,140,50,0); }
}
.dive-name { font-family: var(--display); font-weight: 700; font-size: 1.05rem; color: #f0ebe0; }
.dive-step.waiting .dive-name { color: #a09890; }
.dive-desc { font-size: 0.85rem; line-height: 1.5; color: #a09890; margin-top: 0.15rem; }
.dive-status { font-size: 0.82rem; font-weight: 500; margin-top: 0.55rem; }
.dive-step.waiting .dive-status { color: #605850; }
.dive-step.running .dive-status { color: #ff8c32; }
.dive-step.done .dive-status { color: #50c878; }
.dive-step.failed .dive-status { color: #ff5a1a; }

/* Key figures */
.figures { display: flex; flex-wrap: wrap; row-gap: 1rem; margin: 0.4rem 0 1.6rem; }
.figures .fig { padding: 0.2rem 2rem 0.2rem 0; margin-right: 2rem; border-right: 1px solid rgba(255,255,255,0.08); }
.figures .fig:last-child { border-right: none; }
.fig-num { font-family: var(--display); font-size: 2rem; font-weight: 700; line-height: 1.1; color: #f0ebe0; }
.fig-num.orange { color: #ff8c32; }
.fig-num.green { color: #50c878; }
.fig-label { font-size: 0.82rem; color: #a09890; margin-top: 0.2rem; }

/* Tabs */
[data-testid="stTabs"] [data-baseweb="tab-list"] { gap: 1.8rem; border-bottom: 1px solid rgba(255,255,255,0.08); }
[data-testid="stTabs"] [role="tab"] { padding: 0.8rem 0; background: transparent; height: auto; }
[data-testid="stTabs"] [role="tab"] p { font-family: var(--display); font-size: 1rem; font-weight: 600; color: #a09890; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p { color: #ff8c32; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"] { background: #ff8c32; height: 3px; }
[data-testid="stTabs"] [data-baseweb="tab-border"] { display: none; }

/* Report and critic documents */
.st-key-report { max-width: 50rem; padding: 1.2rem 0 1rem; }
.st-key-critic {
    max-width: 50rem;
    margin-top: 1.4rem;
    padding: 0.4rem 0 0.4rem 1.6rem;
    border-left: 3px solid #50c878;
}
.st-key-report h1, .st-key-report h2, .st-key-report h3,
.st-key-critic h1, .st-key-critic h2, .st-key-critic h3 {
    font-family: var(--display);
    color: #f0ebe0;
    letter-spacing: -0.02em;
}
.st-key-report h1, .st-key-critic h1 { font-size: 2rem; font-weight: 800; }
.st-key-report h2, .st-key-critic h2 { font-size: 1.45rem; font-weight: 700; padding-bottom: 0.4rem; margin-top: 1.4rem; }
.st-key-report h2 { border-bottom: 1px solid rgba(255,140,50,0.25); }
.st-key-critic h2 { border-bottom: 1px solid rgba(80,200,120,0.25); }
.st-key-report h3 { font-size: 1.1rem; color: #ff8c32; }
.st-key-critic h3 { font-size: 1.1rem; color: #50c878; }
.st-key-report p, .st-key-report li, .st-key-critic p, .st-key-critic li {
    font-size: 1rem;
    line-height: 1.8;
    color: #cdc8bf;
}
.st-key-report a { color: #ff8c32; }
.st-key-critic a { color: #50c878; }
.st-key-report blockquote {
    border-left: 3px solid #ff8c32;
    background: rgba(255,140,50,0.05);
    padding: 0.4rem 1.2rem;
    border-radius: 0 8px 8px 0;
}
.st-key-report code, .st-key-critic code { background: rgba(255,255,255,0.06); color: #f0ebe0; border-radius: 6px; }
.doc-meta { font-size: 0.95rem; color: #a09890; padding-top: 0.5rem; }
.doc-meta b { color: #f0ebe0; font-weight: 600; }
.score-line { font-family: var(--display); font-size: 1.1rem; font-weight: 700; color: #50c878; margin-bottom: 0.6rem; }

/* Download button */
[data-testid="stDownloadButton"] button {
    background: transparent;
    border: 1px solid #ff8c32;
    border-radius: 10px;
    width: 100%;
    transition: background 0.15s;
}
[data-testid="stDownloadButton"] button p { color: #ff8c32; font-weight: 600; }
[data-testid="stDownloadButton"] button:hover { background: rgba(255,140,50,0.1); border-color: #ff8c32; }

/* Expanders */
[data-testid="stExpander"] {
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px;
    background: rgba(255,255,255,0.02);
    margin-top: 0.8rem;
}
[data-testid="stExpander"] summary p { color: #f0ebe0; font-weight: 600; }

.site-foot { font-size: 0.8rem; color: #605850; margin-top: 3.5rem; }

@media (max-width: 760px) {
    .block-container { padding: 1rem 1.2rem 3rem; }
    .hero { grid-template-columns: 1fr; }
    .hero .gauge { display: none; }
    .dive { grid-template-columns: 1fr; row-gap: 1.4rem; }
    .dive-step::after { display: none; }
    .figures .fig { border-right: none; }
}
@media (prefers-reduced-motion: reduce) {
    .dive-step.running .dive-node { animation: none; }
}
</style>
"""
st.markdown(compact(CSS), unsafe_allow_html=True)


# ── Pieces of UI ─────────────────────────────────────────────────────────────
def gauge_svg() -> str:
    """Depth gauge for the hero: ticks that fade as they go deeper."""
    parts = [
        '<defs><linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="280">'
        '<stop offset="0" stop-color="#ff8c32" stop-opacity="0.95"/>'
        '<stop offset="1" stop-color="#ff5a1a" stop-opacity="0.08"/>'
        "</linearGradient></defs>",
        '<line x1="124" y1="0" x2="124" y2="280" stroke="url(#fade)" stroke-width="1.5"/>',
    ]
    for i in range(15):
        y = 12 + i * 18
        long_tick = i % 4 == 0
        x1 = 76 if long_tick else 100
        width = 2 if long_tick else 1.2
        parts.append(
            f'<line x1="{x1}" y1="{y}" x2="124" y2="{y}" stroke="url(#fade)" stroke-width="{width}"/>'
        )
        if long_tick:
            parts.append(
                f'<text x="66" y="{y + 4}" text-anchor="end" fill="url(#fade)" '
                f'font-size="11" font-family="Figtree, sans-serif">{i * 25} m</text>'
            )
    parts.append('<circle cx="124" cy="156" r="13" fill="none" stroke="#ff8c32" stroke-opacity="0.3"/>')
    parts.append('<circle cx="124" cy="156" r="6" fill="#ff8c32"/>')
    return f'<svg class="gauge" viewBox="0 0 140 280" aria-hidden="true">{"".join(parts)}</svg>'


STEPS = [
    ("search", "Search Agent", "Finds recent, reliable sources on the web"),
    ("reader", "Reader Agent", "Opens the best page and pulls out the detail"),
    ("writer", "Writer Chain", "Drafts the full research report"),
    ("critic", "Critic Chain", "Reviews the report and scores it"),
]
STEP_KEYS = [key for key, _, _ in STEPS]


def render_stepper(states: dict, times: dict) -> str:
    items = []
    for i, (key, name, desc) in enumerate(STEPS, start=1):
        state = states.get(key, "waiting")
        mark = str(i)
        if state == "done":
            mark, status = "✓", f"Done in {times.get(key, 0):.1f}s"
        elif state == "running":
            status = "Working…"
        elif state == "failed":
            mark, status = "!", "Failed"
        else:
            status = "Waiting"
        items.append(
            f'<div class="dive-step {state}">'
            f'<div class="dive-node">{mark}</div>'
            f'<div class="dive-name">{name}</div>'
            f'<div class="dive-desc">{desc}</div>'
            f'<div class="dive-status">{status}</div>'
            "</div>"
        )
    body = "".join(items)
    return compact(f'<div class="dive">{body}</div>')


def extract_score(text: str):
    """Return the critic's overall score (x/10) if it can be found without guessing."""
    overall = re.search(
        r"(?:overall|final|total)[^\n\d]{0,40}(\d{1,2}(?:\.\d+)?)\s*/\s*10\b", text, flags=re.I
    )
    if overall:
        return overall.group(1)
    found = re.findall(r"(\d{1,2}(?:\.\d+)?)\s*/\s*10\b", text)
    return found[0] if len(found) == 1 else None


def fmt_time(seconds: float) -> str:
    seconds = int(round(seconds))
    return f"{seconds // 60}m {seconds % 60}s" if seconds >= 60 else f"{seconds}s"


def figure(num: str, label: str, tone: str = "") -> str:
    return f'<div class="fig"><div class="fig-num {tone}">{num}</div><div class="fig-label">{label}</div></div>'


# ── Session state ────────────────────────────────────────────────────────────
st.session_state.setdefault("results", {})
st.session_state.setdefault("times", {})
st.session_state.setdefault("topic_used", "")
st.session_state.setdefault("topic_input", "")
st.session_state.setdefault("pending_run", False)

EXAMPLES = [
    "Agentic AI in 2026",
    "CRISPR gene editing",
    "Fusion energy progress",
    "India’s semiconductor mission",
]


def use_example(text: str) -> None:
    st.session_state.topic_input = text
    st.session_state.pending_run = True


# ── Pipeline runner ──────────────────────────────────────────────────────────
def run_pipeline(topic: str, slot) -> bool:
    results, times = {}, {}
    states = {key: "waiting" for key in STEP_KEYS}
    st.session_state.results = {}
    st.session_state.times = {}
    st.session_state.topic_used = topic

    def paint():
        slot.markdown(render_stepper(states, times), unsafe_allow_html=True)

    def begin(key: str) -> float:
        states[key] = "running"
        paint()
        return time.time()

    def finish(key: str, started: float, value) -> None:
        times[key] = time.time() - started
        results[key] = value
        states[key] = "done"
        st.session_state.results = dict(results)
        st.session_state.times = dict(times)
        paint()

    paint()
    try:
        # Step 1: Search
        t = begin("search")
        search_agent = build_search_agent()
        sr = search_agent.invoke({
            "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
        })
        finish("search", t, sr["messages"][-1].content)

        # Step 2: Reader
        t = begin("reader")
        reader_agent = build_reader_agent()
        rr = reader_agent.invoke({
            "messages": [("user",
                f"Based on the following search results about '{topic}', "
                f"pick the most relevant URL and scrape it for deeper content.\n\n"
                f"Search Results:\n{results['search'][:800]}"
            )]
        })
        finish("reader", t, rr["messages"][-1].content)

        # Step 3: Writer
        t = begin("writer")
        research_combined = (
            f"SEARCH RESULTS:\n{results['search']}\n\n"
            f"DETAILED SCRAPED CONTENT:\n{results['reader']}"
        )
        finish("writer", t, writer_chain.invoke({"topic": topic, "research": research_combined}))

        # Step 4: Critic
        t = begin("critic")
        finish("critic", t, critic_chain.invoke({"report": results["writer"]}))
    except Exception as exc:  # show which step broke instead of a raw traceback
        for key in STEP_KEYS:
            if states[key] == "running":
                states[key] = "failed"
        paint()
        st.error(f"The pipeline stopped before it finished: {exc}")
        return False
    return True


# ── Hero ─────────────────────────────────────────────────────────────────────
st.markdown(
    compact(f"""
    <div class="hero">
        <div>
            <div class="hero-title">{APP_NAME}</div>
            <div class="hero-name">{APP_TITLE}</div>
            <div class="hero-copy">
                Ask once. Four AI agents search the web, read the strongest source,
                write a full report and critique it before you see it.
            </div>
        </div>
        {gauge_svg()}
    </div>
    """),
    unsafe_allow_html=True,
)

# ── Ask form ─────────────────────────────────────────────────────────────────
with st.form("ask_form"):
    col_input, col_btn = st.columns([5, 1.35])
    with col_input:
        st.text_input(
            "Research topic",
            placeholder="e.g. India’s semiconductor mission progress",
            key="topic_input",
            label_visibility="collapsed",
        )
    with col_btn:
        submitted = st.form_submit_button("Start research", type="primary", use_container_width=True)

st.markdown('<div class="try-label">Or start from an example</div>', unsafe_allow_html=True)
with st.container(key="chips"):
    chip_cols = st.columns([1.15, 1.15, 1.3, 1.7, 1])
    for col, example in zip(chip_cols, EXAMPLES):
        with col:
            st.button(example, key=f"chip_{example}", on_click=use_example, args=(example,))

# ── Pipeline ─────────────────────────────────────────────────────────────────
st.markdown(
    '<div class="block-title">Research pipeline</div>'
    '<div class="block-sub">Each agent hands its work to the next one.</div>',
    unsafe_allow_html=True,
)
stepper_slot = st.empty()

start_run = submitted or st.session_state.pop("pending_run", False)
topic_now = st.session_state.topic_input.strip()

if start_run and not topic_now:
    st.warning("Enter a research topic to begin.")
    start_run = False

if start_run:
    run_pipeline(topic_now, stepper_slot)
else:
    idle_states = {key: ("done" if key in st.session_state.results else "waiting") for key in STEP_KEYS}
    stepper_slot.markdown(render_stepper(idle_states, st.session_state.times), unsafe_allow_html=True)

# ── Results ──────────────────────────────────────────────────────────────────
r = st.session_state.results
times = st.session_state.times

if r:
    topic_used = st.session_state.topic_used
    st.markdown(
        f'<div class="block-title">Results</div>'
        f'<div class="block-sub">Topic: {html.escape(topic_used)}</div>',
        unsafe_allow_html=True,
    )

    score = extract_score(r["critic"]) if "critic" in r else None

    if "writer" in r:
        report = r["writer"]
        words = len(report.split())
        sections = len(re.findall(r"^#{1,3}\s", report, flags=re.M))
        figs = [figure(f"{words:,}", "words in the report")]
        if sections:
            figs.append(figure(str(sections), "sections"))
        figs.append(figure(fmt_time(sum(times.values())), "total research time", "orange"))
        if score:
            figs.append(figure(f"{score}/10", "critic score", "green"))
        st.markdown(compact(f'<div class="figures">{"".join(figs)}</div>'), unsafe_allow_html=True)

    tab_report, tab_critic, tab_raw = st.tabs(["Report", "Critic review", "Sources and raw output"])

    with tab_report:
        if "writer" in r:
            meta_col, dl_col = st.columns([4, 1.4])
            with meta_col:
                st.markdown(
                    f'<div class="doc-meta">Final report on <b>{html.escape(topic_used)}</b></div>',
                    unsafe_allow_html=True,
                )
            with dl_col:
                slug = re.sub(r"[^a-z0-9]+", "-", topic_used.lower()).strip("-")[:40] or "report"
                st.download_button(
                    label="Download report (.md)",
                    data=r["writer"],
                    file_name=f"deepdive-in_{slug}.md",
                    mime="text/markdown",
                )
            with st.container(key="report"):
                st.markdown(r["writer"])
        else:
            st.info("The report appears here once the Writer Chain finishes.")

    with tab_critic:
        if "critic" in r:
            with st.container(key="critic"):
                if score:
                    st.markdown(f'<div class="score-line">Score: {score}/10</div>', unsafe_allow_html=True)
                st.markdown(r["critic"])
        else:
            st.info("The review appears here once the Critic Chain finishes.")

    with tab_raw:
        if "search" in r:
            with st.expander("Search Agent output", expanded=False):
                st.markdown(r["search"])
        if "reader" in r:
            with st.expander("Reader Agent output", expanded=False):
                st.markdown(r["reader"])

# ── Footer ───────────────────────────────────────────────────────────────────
st.markdown(
    f'<div class="site-foot">{APP_NAME} · {APP_TITLE} · LangChain agents on Streamlit</div>',
    unsafe_allow_html=True,
)