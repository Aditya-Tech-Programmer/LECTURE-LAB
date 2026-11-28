
"""gemini_client.py - every call to Gemini lives here."""
import json
import os
import time

from dotenv import load_dotenv
from google import genai

from config import (MODEL, NOTES_PROMPT, NOTES_SCHEMA, FLASHCARD_PROMPT,
                    FLASHCARD_SCHEMA, QUIZ_PROMPT, QUIZ_SCHEMA)


def get_client():
    """Gemini client from .env, or None if the key is missing/empty."""
    load_dotenv()
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    return genai.Client(api_key=key)


def video_part(youtube_link):
    return {"type": "video", "uri": youtube_link}


def call_gemini(client, contents, log, step, schema=None):
    """The only place that talks to Gemini."""
    start = time.time()
    if schema:
        interaction = client.interactions.create(
            model=MODEL,
            input=contents,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": schema,
            },
        )
    else:
        interaction = client.interactions.create(model=MODEL, input=contents)
    seconds = round(time.time() - start, 2)
    log.append({
        "step": step,
        "seconds": seconds,
        "input_tokens": interaction.usage.total_input_tokens,
        "output_tokens": interaction.usage.total_output_tokens,
    })
    if schema:
        return json.loads(interaction.output_text)
    return interaction.output_text


def extract_notes(client, youtube_link, level, language, log):
    prompt = NOTES_PROMPT.format(level=level, language=language)
    input_list = [video_part(youtube_link), {"type": "text", "text": prompt}]
    return call_gemini(client, input_list, log, "notes", NOTES_SCHEMA)


def make_flashcards(client, notes, count, language, log):
    prompt = FLASHCARD_PROMPT.format(count=count, language=language, notes=json.dumps(notes))
    result = call_gemini(client, prompt, log, "flashcards", FLASHCARD_SCHEMA)
    return result["cards"]


def make_quiz(client, notes, count, language, log):
    prompt = QUIZ_PROMPT.format(count=count, language=language, notes=json.dumps(notes))
    result = call_gemini(client, prompt, log, "quiz", QUIZ_SCHEMA)
    return result["questions"]
