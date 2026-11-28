
"""app.py - Streamlit screens and tabs."""
import html
import json

import streamlit as st
import streamlit.components.v1 as components

from config import LANGUAGES, LEVELS, COST_PER_INPUT_TOKEN, COST_PER_OUTPUT_TOKEN
from gemini_client import get_client, extract_notes, make_flashcards, make_quiz
from helpers import (youtube_id, validate_quiz, grade_quiz,
                     friendly_error, summarize_log)

STATE_DEFAULTS = {
    "link": None,
    "notes": None,
    "cards": None,
    "card_pos": 0,
    "flipped": False,
    "quiz": None,
    "quiz_problems": [],
    "quiz_submitted": False,
    "log": [],
}


# ----------------------------------------------------------------- styling
APP_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Poppins', 'Segoe UI', sans-serif; }

/* animated aurora background */
.stApp {
  background:
    radial-gradient(900px 500px at 8% 5%, rgba(99,102,241,.35), transparent 60%),
    radial-gradient(800px 500px at 95% 10%, rgba(236,72,153,.28), transparent 60%),
    radial-gradient(900px 600px at 50% 105%, rgba(20,184,166,.25), transparent 60%),
    #0b0a1f;
  background-attachment: fixed;
}
[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.2rem; max-width: 1200px; }

/* sidebar */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, rgba(30,27,75,.95), rgba(15,12,41,.95));
  border-right: 1px solid rgba(255,255,255,.08);
}
.brand { font-size: 26px; font-weight: 800; background: linear-gradient(90deg,#818cf8,#f472b6);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 2px; }
.brand-sub { color:#94a3b8; font-size: 12px; margin-bottom: 14px; }

/* hero */
.hero { text-align:center; padding: 34px 10px 10px; }
.hero h1 { font-size: clamp(38px, 6vw, 68px); font-weight: 800; margin: 0; line-height: 1.1;
  background: linear-gradient(90deg,#818cf8,#c084fc,#f472b6,#fb923c,#818cf8); background-size: 300% 100%;
  -webkit-background-clip: text; -webkit-text-fill-color: transparent; animation: flow 8s linear infinite; }
@keyframes flow { to { background-position: 300% 0; } }
.hero p { color:#cbd5e1; font-size: 18px; margin: 14px auto 0; max-width: 640px; }
.float { display:inline-block; animation: bob 3.2s ease-in-out infinite; }
@keyframes bob { 0%,100% { transform: translateY(0) rotate(-4deg);} 50% { transform: translateY(-12px) rotate(4deg);} }

.chips { display:flex; flex-wrap:wrap; gap:10px; justify-content:center; margin: 22px 0 8px; }
.chip { padding: 8px 16px; border-radius: 999px; font-size: 14px; font-weight: 600; color:#e2e8f0;
  background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.14); backdrop-filter: blur(8px); }

.steps { display:grid; grid-template-columns: repeat(auto-fit, minmax(200px,1fr)); gap:16px; margin: 26px 0 8px; }
.step { padding: 22px; border-radius: 20px; background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.1);
  backdrop-filter: blur(10px); transition: transform .3s, box-shadow .3s; }
.step:hover { transform: translateY(-8px) rotateX(4deg); box-shadow: 0 20px 40px rgba(99,102,241,.3); }
.step .n { width:38px; height:38px; border-radius:12px; display:flex; align-items:center; justify-content:center;
  font-weight:800; color:#fff; background: linear-gradient(135deg,#6366f1,#ec4899); margin-bottom:12px; }
.step h4 { margin:0 0 4px; color:#f8fafc; font-size:17px; }
.step span { color:#94a3b8; font-size:14px; }

/* inputs and buttons */
.stTextInput input { background: rgba(255,255,255,.07) !important; color:#f8fafc !important; border-radius: 14px !important;
  border: 1px solid rgba(255,255,255,.18) !important; padding: 14px 16px !important; font-size: 16px !important; }
.stTextInput input:focus { border-color:#a78bfa !important; box-shadow: 0 0 0 3px rgba(167,139,250,.3) !important; }
div.stButton > button, div.stDownloadButton > button, div[data-testid="stFormSubmitButton"] > button {
  border: 0; border-radius: 14px; padding: 12px 26px; font-weight: 700; font-size: 16px; color:#fff;
  background: linear-gradient(135deg,#6366f1,#a855f7 55%,#ec4899); box-shadow: 0 10px 24px rgba(139,92,246,.35);
  transition: transform .2s, box-shadow .2s, filter .2s; }
div.stButton > button:hover, div.stDownloadButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover {
  transform: translateY(-3px) scale(1.02); box-shadow: 0 16px 34px rgba(236,72,153,.4); filter: brightness(1.08); color:#fff; }

/* tabs */
.stTabs [data-baseweb="tab-list"] { gap: 8px; background: rgba(255,255,255,.05); padding: 6px; border-radius: 16px;
  border: 1px solid rgba(255,255,255,.08); }
.stTabs [data-baseweb="tab"] { border-radius: 12px; padding: 10px 20px; color:#cbd5e1; font-weight:600; }
.stTabs [aria-selected="true"] { background: linear-gradient(135deg,#6366f1,#ec4899); color:#fff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display:none; }

/* cards */
[data-testid="stMetric"] { background: rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.12);
  padding: 18px; border-radius: 18px; backdrop-filter: blur(8px); }
[data-testid="stMetricValue"] { background: linear-gradient(90deg,#818cf8,#f472b6); -webkit-background-clip:text;
  -webkit-text-fill-color: transparent; font-weight: 800; }
[data-testid="stExpander"] { background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.1) !important;
  border-radius: 14px; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 18px; }
[data-testid="stVideo"] video, [data-testid="stVideo"] iframe { border-radius: 20px; box-shadow: 0 20px 50px rgba(0,0,0,.5); }
[data-testid="stAlert"] { border-radius: 14px; }
[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; }

/* study header */
.study-title { font-size: clamp(26px, 3.4vw, 40px); font-weight: 800; line-height: 1.2; margin: 0 0 12px;
  background: linear-gradient(90deg,#a5b4fc,#f9a8d4); -webkit-background-clip:text; -webkit-text-fill-color: transparent; }
.glass { background: rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.12); border-radius: 18px;
  padding: 16px 18px; color:#e2e8f0; line-height: 1.6; backdrop-filter: blur(10px); }
.stat-row { display:flex; gap:10px; flex-wrap:wrap; margin-top: 12px; }
.stat { padding: 6px 14px; border-radius: 999px; font-size: 13px; font-weight: 600; color:#fff;
  background: linear-gradient(135deg,rgba(99,102,241,.7),rgba(236,72,153,.7)); }
.footer { text-align:center; color:#64748b; font-size: 13px; margin-top: 40px; }

/* ---- force readable text in any browser theme ---- */
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] *,
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] *,
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *,
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3, [data-testid="stSidebar"] span,
[data-testid="stSlider"] *, [data-testid="stRadio"] *, [data-testid="stExpander"] *,
[data-testid="stForm"] p, [data-testid="stForm"] label,
.stTabs [data-baseweb="tab"] p, [data-testid="stMetricLabel"] *, [data-testid="stAlert"] * {
  color: #f1f5f9;
}
[data-testid="stSidebar"] *, [data-testid="stSlider"] [data-testid="stSliderTickBarMin"],
[data-testid="stSlider"] [data-testid="stSliderTickBarMax"] { color: #e2e8f0; }
[data-testid="stSliderThumbValue"] { color: #f9a8d4 !important; font-weight: 700; }
[data-testid="stCaptionContainer"] * { color: #94a3b8; }

/* header icons (Share, star, menu) */
[data-testid="stToolbar"] *, [data-testid="stHeader"] * { color: #e2e8f0 !important; fill: #e2e8f0 !important; }

/* dropdowns: dark glass with light text */
[data-baseweb="select"] > div { background: rgba(255,255,255,.08) !important; border: 1px solid rgba(255,255,255,.18) !important;
  border-radius: 12px !important; }
[data-baseweb="select"] *, [data-baseweb="select"] input { color: #f8fafc !important; }
[data-baseweb="select"] svg { fill: #f8fafc !important; }
[data-testid="stSidebar"] button[kind="header"] *, [data-testid="stSidebarCollapseButton"] * { color:#e2e8f0 !important; }

/* alerts keep readable on dark */
[data-testid="stAlert"] { background: rgba(255,255,255,.08) !important; border: 1px solid rgba(255,255,255,.15); }

/* radio options in the quiz */
[data-testid="stRadio"] label { background: rgba(255,255,255,.05); border-radius: 12px; padding: 8px 12px;
  margin-bottom: 6px; border: 1px solid rgba(255,255,255,.08); }
[data-testid="stRadio"] label:hover { border-color: #a78bfa; }

/* keep gradient headings and buttons as designed */
.brand, .hero h1, .study-title, [data-testid="stMetricValue"], [data-testid="stMetricValue"] * {
  -webkit-text-fill-color: transparent; color: transparent !important; }
div.stButton > button *, div.stDownloadButton > button *, div[data-testid="stFormSubmitButton"] > button * { color: #fff !important; }
.stTabs [aria-selected="true"] p { color: #fff !important; }
.chip, .glass { color: #e2e8f0; }
.step h4 { color: #f8fafc; } .step span { color: #94a3b8; }
"""


def inject_css():
    st.markdown(f"<style>{APP_CSS}</style>", unsafe_allow_html=True)


def _fresh(value):
    return value.copy() if isinstance(value, list) else value


def init_state():
    for key, value in STATE_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = _fresh(value)


def reset_state():
    for key, value in STATE_DEFAULTS.items():
        st.session_state[key] = _fresh(value)
    for key in [k for k in st.session_state if str(k).startswith("q_")]:
        del st.session_state[key]
    st.rerun()


# ------------------------------------------------------------ input screen
def show_input_screen(client, level, language):
    st.markdown("""
    <div class="hero">
      <div class="float" style="font-size:64px">🎓</div>
      <h1>LectureLab</h1>
      <p>Paste a YouTube lecture and get notes, 3D flashcards and a self-grading quiz in seconds.</p>
      <div class="chips">
        <span class="chip">📝 Smart notes</span><span class="chip">🃏 3D flashcards</span>
        <span class="chip">🧠 Auto-graded quiz</span><span class="chip">📊 Usage tracker</span>
      </div>
    </div>
    <div class="steps">
      <div class="step"><div class="n">1</div><h4>Paste a link</h4><span>Any public YouTube lecture.</span></div>
      <div class="step"><div class="n">2</div><h4>AI watches it</h4><span>Gemini reads the video once.</span></div>
      <div class="step"><div class="n">3</div><h4>Start studying</h4><span>Notes, cards and a quiz are ready.</span></div>
    </div>
    """, unsafe_allow_html=True)
    st.write("")
    link = st.text_input("YouTube link", placeholder="https://www.youtube.com/watch?v=...")

    if st.button("Build Study Kit"):
        if client is None:
            st.error("API key missing. Add GEMINI_API_KEY to your .env file.")
            return
        video_id = youtube_id(link)
        if video_id is None:
            st.error("That doesn't look like a YouTube video link.")
            return
        st.session_state.link = "https://www.youtube.com/watch?v=" + video_id
        try:
            with st.spinner("Watching the lecture..."):
                st.session_state.notes = extract_notes(
                    client, st.session_state.link, level, language, st.session_state.log)
        except Exception as e:
            st.session_state.link = None
            st.error(friendly_error(e))
            return
        st.rerun()



# ------------------------------------------------------------------ notes
def notes_to_markdown(notes):
    lines = [f"# {notes['title']}", "", notes["summary"], ""]
    for ch in notes["chapters"]:
        lines.append(f"## {ch['start']} - {ch['heading']}")
        lines += [f"- {p}" for p in ch["key_points"]]
        lines.append("")
    lines.append("## Key terms")
    lines += [f"- **{t['term']}**: {t['definition']}" for t in notes["key_terms"]]
    return "\n".join(lines)


def show_notes_tab():
    notes = st.session_state.notes
    st.subheader("Summary")
    st.info(notes["summary"])

    st.subheader("Short notes")
    for ch in notes["chapters"]:
        with st.expander(f"⏱ {ch['start']}  ·  {ch['heading']}", expanded=False):
            for point in ch["key_points"]:
                st.markdown(f"- {point}")

    st.subheader("Key terms")
    for t in notes["key_terms"]:
        st.markdown(f"**{t['term']}** — {t['definition']}")

    st.download_button("⬇ Download notes (.md)", notes_to_markdown(notes),
                       file_name="lecture_notes.md", mime="text/markdown")


# ------------------------------------------------------- 3D flashcard deck
FLIP_HTML = r"""
<style>
  * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
  body { margin: 0; background: transparent; }
  .wrap { max-width: 720px; margin: 0 auto; padding: 8px 4px; }
  .meta { display:flex; justify-content:space-between; color:#94a3b8; font-size:14px; margin-bottom:8px; }
  .bar { height:6px; background:rgba(255,255,255,.15); border-radius:6px; overflow:hidden; margin-bottom:18px; }
  .bar i { display:block; height:100%; width:0; background:linear-gradient(90deg,#6366f1,#ec4899); transition:width .4s; }
  .scene { perspective: 1400px; height: 300px; position: relative; }
  .stack { position:absolute; inset:0; border-radius:20px; background:#c7d2fe; }
  .s1 { transform: translateY(10px) scale(.96); opacity:.55; }
  .s2 { transform: translateY(20px) scale(.92); opacity:.3; }
  .tilt { position:absolute; inset:0; transform-style:preserve-3d; transition: transform .15s ease-out; }
  .card { position:absolute; inset:0; transform-style:preserve-3d;
          transition: transform .75s cubic-bezier(.2,.8,.2,1); cursor:pointer; }
  .card.flipped { transform: rotateY(180deg); }
  .face { position:absolute; inset:0; border-radius:20px; padding:28px; display:flex; flex-direction:column;
          align-items:center; justify-content:center; text-align:center;
          backface-visibility:hidden; -webkit-backface-visibility:hidden; overflow:auto;
          box-shadow: 0 25px 45px rgba(79,70,229,.25), inset 0 1px 0 rgba(255,255,255,.4); }
  .front { background: linear-gradient(135deg,#6366f1,#8b5cf6 55%,#ec4899); color:#fff; }
  .back  { background: linear-gradient(135deg,#0ea5e9,#14b8a6); color:#fff; transform: rotateY(180deg); }
  .tag { position:absolute; top:16px; left:20px; font-size:12px; letter-spacing:2px; opacity:.85; font-weight:700; }
  .txt { font-size: clamp(18px, 2.6vw, 26px); font-weight:600; line-height:1.4; transform: translateZ(50px); }
  .hint { position:absolute; bottom:14px; font-size:12px; opacity:.75; }
  .card.enter { animation: enter .55s cubic-bezier(.2,.8,.2,1); }
  @keyframes enter { from { opacity:0; transform: translateX(60px) rotateY(-35deg) scale(.9); } to { opacity:1; transform:none; } }
  .btns { display:flex; gap:12px; justify-content:center; margin-top:34px; }
  button { border:0; padding:11px 26px; border-radius:12px; font-size:15px; font-weight:600; cursor:pointer;
           background:#4f46e5; color:#fff; box-shadow:0 6px 14px rgba(79,70,229,.3); transition:transform .15s; }
  button:hover { transform: translateY(-2px); }
  button.alt { background:#fff; color:#4f46e5; border:2px solid #4f46e5; box-shadow:none; }
</style>
<div class="wrap">
  <div class="meta"><span id="count"></span><span id="side"></span></div>
  <div class="bar"><i id="prog"></i></div>
  <div class="scene" id="scene">
    <div class="stack s2"></div><div class="stack s1"></div>
    <div class="tilt" id="tilt">
      <div class="card" id="card">
        <div class="face front"><div class="tag">QUESTION</div><div class="txt" id="front"></div><div class="hint">click to flip</div></div>
        <div class="face back"><div class="tag">ANSWER</div><div class="txt" id="back"></div><div class="hint">click to flip</div></div>
      </div>
    </div>
  </div>
  <div class="btns">
    <button class="alt" id="prev">◀ Prev</button>
    <button id="flip">Flip</button>
    <button id="next">Next ▶</button>
  </div>
</div>
<script>
  const cards = __CARDS__;
  let pos = 0, flipped = false;
  const $ = id => document.getElementById(id);
  const card = $("card"), tilt = $("tilt"), scene = $("scene");

  function render(animate) {
    const c = cards[pos];
    $("front").textContent = c.front;
    $("back").textContent = c.back;
    $("count").textContent = "Card " + (pos + 1) + " of " + cards.length;
    $("side").textContent = flipped ? "ANSWER" : "QUESTION";
    $("prog").style.width = ((pos + 1) / cards.length * 100) + "%";
    card.classList.toggle("flipped", flipped);
    if (animate) { card.classList.remove("enter"); void card.offsetWidth; card.classList.add("enter"); }
  }
  function flip() { flipped = !flipped; render(false); }
  function go(d) { pos = (pos + d + cards.length) % cards.length; flipped = false; render(true); }

  $("flip").onclick = flip;
  $("next").onclick = () => go(1);
  $("prev").onclick = () => go(-1);
  card.onclick = flip;
  document.addEventListener("keydown", e => {
    if (e.key === "ArrowRight") go(1);
    else if (e.key === "ArrowLeft") go(-1);
    else if (e.key === " ") { e.preventDefault(); flip(); }
  });

  /* 3D mouse tilt */
  scene.addEventListener("mousemove", e => {
    const r = scene.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - 0.5;
    const y = (e.clientY - r.top) / r.height - 0.5;
    tilt.style.transform = "rotateX(" + (-y * 14) + "deg) rotateY(" + (x * 18) + "deg)";
  });
  scene.addEventListener("mouseleave", () => { tilt.style.transform = "rotateX(0) rotateY(0)"; });

  render(true);
</script>
"""


def show_flip_deck(cards):
    safe = json.dumps(cards).replace("</", "<\\/")
    components.html(FLIP_HTML.replace("__CARDS__", safe), height=470)


# --------------------------------------------------------------- flashcards
def _flip():
    st.session_state.flipped = not st.session_state.flipped


def _next_card():
    st.session_state.card_pos += 1
    st.session_state.flipped = False


def show_flashcards_tab(client, count, language):
    if st.session_state.cards is None:
        if st.button("Generate flashcards"):
            try:
                with st.spinner("Making flashcards..."):
                    st.session_state.cards = make_flashcards(
                        client, st.session_state.notes, count, language, st.session_state.log)
                st.rerun()
            except Exception as e:
                st.error(friendly_error(e))
        return

    cards = st.session_state.cards
    if not cards:
        st.warning("No flashcards were returned. Try again.")
        return
    st.caption("Click the card to flip it · move your mouse over it for the 3D tilt · use ← → and Space keys")
    show_flip_deck(cards)


# --------------------------------------------------------------------- quiz
def _retake():
    st.session_state.quiz_submitted = False
    for key in [k for k in st.session_state if str(k).startswith("q_")]:
        del st.session_state[key]


def show_quiz_tab(client, count, language):
    if st.session_state.quiz is None:
        if st.button("Generate quiz"):
            try:
                with st.spinner("Writing the quiz..."):
                    questions = make_quiz(
                        client, st.session_state.notes, count, language, st.session_state.log)
                good, problems = validate_quiz(questions)
                st.session_state.quiz = good
                st.session_state.quiz_problems = problems
                st.rerun()
            except Exception as e:
                st.error(friendly_error(e))
        return

    quiz = st.session_state.quiz
    if st.session_state.quiz_problems:
        st.warning(f"{len(st.session_state.quiz_problems)} question(s) were dropped: "
                   + "; ".join(st.session_state.quiz_problems))
    if not quiz:
        st.error("No valid questions. Try generating again.")
        if st.button("Reset quiz"):
            st.session_state.quiz = None
            st.rerun()
        return

    submitted_state = st.session_state.quiz_submitted
    with st.form("quiz_form"):
        for i, q in enumerate(quiz):
            st.radio(f"{i + 1}. {q['question']}", q["options"], index=None,
                     key=f"q_{i}", disabled=submitted_state)
        submitted = st.form_submit_button("Submit answers", disabled=submitted_state)
    if submitted:
        st.session_state.quiz_submitted = True
        st.rerun()

    if st.session_state.quiz_submitted:
        answers = [st.session_state.get(f"q_{i}") for i in range(len(quiz))]
        score, results = grade_quiz(quiz, answers)
        for i, (q, r) in enumerate(zip(quiz, results), start=1):
            if r["is_correct"]:
                st.success(f"Q{i}: ✅ Correct — {r['correct']}")
            else:
                chosen = r["chosen"] if r["chosen"] is not None else "No answer"
                st.error(f"Q{i}: ❌ Wrong — you chose: {chosen}. Correct answer: {r['correct']}")
            st.caption(q["explanation"])
        percent = round(score / len(quiz) * 100)
        st.metric("Score", f"{score} / {len(quiz)} · {percent}%")
        st.button("Retake quiz", on_click=_retake)


# -------------------------------------------------------------------- usage
def show_usage_tab():
    log = st.session_state.log
    if not log:
        st.info("No AI calls yet.")
        return
    calls, tokens, seconds = summarize_log(log)
    c1, c2, c3 = st.columns(3)
    c1.metric("API calls", calls)
    c2.metric("Total tokens", tokens)
    c3.metric("Total time (s)", seconds)
    rows = [dict(e, cost=round(e["input_tokens"] * COST_PER_INPUT_TOKEN
                               + e["output_tokens"] * COST_PER_OUTPUT_TOKEN, 2))
            for e in log]
    st.dataframe(rows, use_container_width=True)
    st.caption("Cost assumed: 0.001 per input token, 0.002 per output token.")


# --------------------------------------------------------------- main code
st.set_page_config(page_title="LectureLab", page_icon="🎓", layout="wide")
inject_css()
init_state()
client = get_client()

with st.sidebar:
    st.markdown('<div class="brand">🎓 LectureLab</div><div class="brand-sub">YouTube lecture → study kit</div>', unsafe_allow_html=True)
    st.header("Settings")
    language = st.selectbox("Language", LANGUAGES)
    level = st.selectbox("Level", LEVELS)
    card_count = st.slider("Flashcards", 5, 20, 5)
    quiz_count = st.slider("Quiz questions", 3, 50, 5)
    if st.button("New video"):
        reset_state()

if st.session_state.notes is None:
    show_input_screen(client, level, language)
else:
    notes = st.session_state.notes
    left, right = st.columns(2)
    with left:
        st.video(st.session_state.link)
    with right:
        st.markdown(
            f'<div class="study-title">{html.escape(notes["title"])}</div>'
            f'<div class="glass">{html.escape(notes["summary"])}</div>'
            f'<div class="stat-row"><span class="stat">📚 {len(notes["chapters"])} chapters</span>'
            f'<span class="stat">🔑 {len(notes["key_terms"])} key terms</span></div>',
            unsafe_allow_html=True)
    tab_notes, tab_cards, tab_quiz, tab_usage = st.tabs(
        ["📝 Notes & Summary", "Flashcards", "Quiz", "Usage"])
    with tab_notes:
        show_notes_tab()
    with tab_cards:
        show_flashcards_tab(client, card_count, language)
    with tab_quiz:
        show_quiz_tab(client, quiz_count, language)
    with tab_usage:
        show_usage_tab()

st.markdown('<div class="footer">Built with Gemini + Streamlit · LectureLab</div>', unsafe_allow_html=True)
