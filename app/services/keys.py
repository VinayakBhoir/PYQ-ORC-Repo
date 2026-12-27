from app.repositories import keys as repo
from app.repositories import questions


def save(conn, paper_id: str, key_type: str, text: str) -> int:
    if key_type not in ("first", "final"):
        raise ValueError("Unknown key type.")
    count = 0
    with conn:  # one bad line cancels the whole save
        for line in text.splitlines():
            if not line.strip():
                continue
            try:
                number_text, answer = line.split(maxsplit=1)
                number = int(number_text)
                cancelled = answer.strip().upper() == "X"
                options = [] if cancelled else sorted({int(x) for x in answer.split(",")})
            except ValueError:
                raise ValueError(f"Cannot read this line: {line}")
            info = repo.question_info(conn, paper_id, number)
            if not info:
                raise ValueError(f"Question {number} has not been entered yet.")
            question_id, total = info
            if any(n < 1 or n > total for n in options):
                raise ValueError(f"Question {number} has only {total} options.")
            if cancelled and key_type == "first":
                raise ValueError("Use X only in the final key.")

            repo.set_key(conn, paper_id, number, key_type, options)
            if key_type == "final":
                repo.set_cancelled(conn, paper_id, number, int(cancelled))
            # Final key updates the answer; first key only fills a blank one
            if (options and questions.times_used(conn, question_id) == 1
                    and (key_type == "final" or not questions.answers(conn, question_id))):
                questions.set_answers(conn, question_id, options)
            count += 1
    return count