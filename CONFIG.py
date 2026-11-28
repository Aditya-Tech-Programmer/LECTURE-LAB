

"""config.py - constants only, no functions."""

MODEL = "gemini-flash-lite-latest"
LANGUAGES = ["English", "Hindi", "Hinglish"]
LEVELS = ["Beginner", "Intermediate", "Advanced"]

# Assumed cost used by the Usage tab (Phase 7)
COST_PER_INPUT_TOKEN = 0.001
COST_PER_OUTPUT_TOKEN = 0.002

# ---------------------------------------------------------------- NOTES
NOTES_PROMPT = """You are a study assistant. Watch this lecture video and write structured notes.

Rules:
- Use both what is said and what is shown (slides, code, whiteboard).
- Split the video into chapters in time order. Give the real start time of each chapter as MM:SS or HH:MM:SS.
- Write 3 to 6 short key points per chapter.
- List the key terms with a one-line definition each.
- Write for a {level} audience in {language}.
- Include only what is in the video. Do not add outside information."""

NOTES_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "Title of the lecture."},
        "summary": {"type": "string", "description": "A short summary of the lecture."},
        "chapters": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "start": {"type": "string", "description": "Start time, MM:SS or HH:MM:SS."},
                    "heading": {"type": "string"},
                    "key_points": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["start", "heading", "key_points"],
            },
        },
        "key_terms": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "term": {"type": "string"},
                    "definition": {"type": "string"},
                },
                "required": ["term", "definition"],
            },
        },
    },
    "required": ["title", "summary", "chapters", "key_terms"],
}

# ----------------------------------------------------------- FLASHCARDS
FLASHCARD_PROMPT = """Create {count} flashcards in {language} from the lecture notes below.
The front of each card is a short question. The back is a 1-2 line answer.
Use only the information in the notes.

NOTES:
{notes}"""

FLASHCARD_SCHEMA = {
    "type": "object",
    "properties": {
        "cards": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "front": {"type": "string"},
                    "back": {"type": "string"},
                },
                "required": ["front", "back"],
            },
        }
    },
    "required": ["cards"],
}

# ----------------------------------------------------------------- QUIZ
QUIZ_PROMPT = """Create a {count}-question multiple-choice quiz in {language} from the lecture notes below.

Rules:
- Each question has exactly 4 options.
- Exactly one option is correct.
- correct_index is the position of the correct option, starting at 0.
- Wrong options must be believable.
- Add a 1-2 line explanation for each question.
- Use only the information in the notes.

NOTES:
{notes}"""

QUIZ_SCHEMA = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "question": {"type": "string"},
                    "options": {"type": "array", "items": {"type": "string"}},
                    "correct_index": {"type": "integer"},
                    "explanation": {"type": "string"},
                },
                "required": ["question", "options", "correct_index", "explanation"],
            },
        }
    },
    "required": ["questions"],
}
