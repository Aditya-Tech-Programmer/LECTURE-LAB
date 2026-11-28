
"""app.py - Streamlit screens and tabs."""
import streamlit as st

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
    pos = st.session_state.card_pos % len(cards)
    card = cards[pos]
    side = "ANSWER" if st.session_state.flipped else "QUESTION"
    st.caption(f"Card {pos + 1} of {len(cards)} · {side}")
    with st.container(border=True):
        text = card["back"] if st.session_state.flipped else card["front"]
        st.markdown(f"### {text}")
    col1, col2 = st.columns(2)
    col1.button("Flip", on_click=_flip, use_container_width=True)
    col2.button("Next", on_click=_next_card, use_container_width=True)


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
    card_count = st.slider("Flashcards", 5, 20, 10)
    quiz_count = st.slider("Quiz questions", 3, 15, 5)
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
    tab_cards, tab_quiz, tab_usage = st.tabs(["Flashcards", "Quiz", "Usage"])
    with tab_cards:
        show_flashcards_tab(client, card_count, language)
    with tab_quiz:
        show_quiz_tab(client, quiz_count, language)
    with tab_usage:
        show_usage_tab()
