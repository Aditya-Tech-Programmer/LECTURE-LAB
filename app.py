
"""app.py - Streamlit screens and tabs."""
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
    st.title("🎓 LectureLab")
    st.write("Turn any public YouTube lecture into a study kit.")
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
  .meta { display:flex; justify-content:space-between; color:#6b7280; font-size:14px; margin-bottom:8px; }
  .bar { height:6px; background:#e5e7eb; border-radius:6px; overflow:hidden; margin-bottom:18px; }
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
init_state()
client = get_client()

with st.sidebar:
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
        st.title(notes["title"])
        st.write(notes["summary"])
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
