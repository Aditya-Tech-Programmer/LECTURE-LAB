
"""helpers.py - plain Python logic, no AI."""


def youtube_id(url):
    """Return the 11-character YouTube video ID, or None."""
    url = (url or "").strip()
    for marker in ("watch?v=", "youtu.be/", "/shorts/", "/live/"):
        if marker in url:
            video_id = url.split(marker)[1][:11]
            return video_id if len(video_id) == 11 else None
    return None


def validate_quiz(questions):
    """Drop broken questions. Returns (good_questions, problems)."""
    good_questions = []
    problems = []
    for number, q in enumerate(questions, start=1):
        options = q.get("options", [])
        if len(options) != 4:
            problems.append(f"Q{number}: has {len(options)} options (expected 4)")
            continue
        if q.get("correct_index") not in (0, 1, 2, 3):
            problems.append(f"Q{number}: correct_index {q.get('correct_index')} is out of range")
            continue
        if len({str(o).lower().strip() for o in options}) < 4:
            problems.append(f"Q{number}: duplicate options")
            continue
        good_questions.append(q)
    return good_questions, problems


def grade_quiz(questions, answers):
    """Compare chosen answers with the key. Returns (score, results)."""
    score = 0
    results = []
    for question, chosen in zip(questions, answers):
        correct = question["options"][question["correct_index"]]
        is_correct = chosen == correct
        if is_correct:
            score += 1
        results.append({"chosen": chosen, "correct": correct, "is_correct": is_correct})
    return score, results


def friendly_error(error):
    """Turn an exception into a message a normal user understands."""
    text = str(error).lower()
    if any(w in text for w in ["429", "quota", "resource_exhausted"]):
        return "Too many requests. Wait a minute and try again."
    if any(w in text for w in ["private", "unlisted", "permission", "not found", "400"]):
        return "Couldn't read this video. Make sure it's a public YouTube video."
    return "Something went wrong: " + str(error)


def summarize_log(log):
    """Returns (total_calls, total_tokens, total_seconds)."""
    total_calls = len(log)
    total_tokens = 0
    total_seconds = 0
    for entry in log:
        total_tokens += entry["input_tokens"] + entry["output_tokens"]
        total_seconds += entry["seconds"]
    return total_calls, total_tokens, round(total_seconds, 1)
