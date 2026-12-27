import json

from app.models.question import QuestionEntry
from app.repositories import questions as repo
from app.repositories import classify, questions as repo
from app.repositories import duplicates


def build_content(entry: QuestionEntry) -> dict:
    content = {}
    for lang, w in entry.wording.items():
        blocks = [{"type": "text", "value": w.stem}]
        if entry.figure:
            blocks.append({"type": "image", "file": entry.figure, "alt": w.figure_text})
        if entry.format == "statements":
            blocks.append({"type": "list", "items": w.statements})
        if entry.format == "match":
            blocks.append({"type": "list", "items": w.list1})
            blocks.append({"type": "list", "title": w.list2_title, "items": w.list2})
        if w.closing:
            blocks.append({"type": "text", "value": w.closing})
        options = [
            {"type": "image", "file": entry.option_images[i], "value": text}
            if i in entry.option_images else text
            for i, text in enumerate(w.options, 1)
        ]
        source = "official" if lang in entry.printed else "manual"
        content[lang] = {"source": source, "blocks": blocks, "options": options}
    return content


def search_text(wording: dict) -> str:
    parts = []
    for block in wording["blocks"]:
        if block["type"] == "list":
            parts += [block.get("title", ""), *block["items"]]
        else:
            parts.append(block.get("value") or block.get("alt", ""))
    parts += [o if isinstance(o, str) else o["value"] for o in wording["options"]]
    return "\n".join(p for p in parts if p)


def to_form(row: dict, correct: list[int]) -> dict:
    """Stored row -> flat values for the edit form."""
    values = {k: row[k] for k in
              ("number", "page", "display_no", "section", "status", "notes", "format")}
    values["correct"] = [str(n) for n in correct]
    values["printed"] = row["printed_languages"].split(",")
    values["img_scan"] = row["image_file"]
    for lang, w in json.loads(row["content"]).items():
        first, *rest = w["blocks"]
        values[f"{lang}_stem"] = first["value"]
        lists = []
        for block in rest:
            if block["type"] == "image":
                values["img_figure"] = block["file"]
                values[f"{lang}_figure_text"] = block.get("alt", "")
            elif block["type"] == "list":
                lists.append(block)
            else:
                values[f"{lang}_closing"] = block["value"]
        if row["format"] == "statements" and lists:
            values[f"{lang}_statements"] = "\n".join(lists[0]["items"])
        if row["format"] == "match" and len(lists) == 2:
            values[f"{lang}_list1"] = "\n".join(lists[0]["items"])
            values[f"{lang}_list2"] = "\n".join(lists[1]["items"])
            values[f"{lang}_list2_title"] = lists[1].get("title", "")
        for i, option in enumerate(w["options"], 1):
            if isinstance(option, str):
                values[f"{lang}_opt{i}"] = option
            else:
                values[f"img_opt{i}"] = option["file"]
                values[f"{lang}_opt{i}"] = option["value"]
    for lang, text in json.loads(row["explanation"] or "{}").items():
        values[f"{lang}_explanation"] = text
    return values


def save(conn, paper_id: str, entry: QuestionEntry, old_number: int | None = None):
    content = build_content(entry)
    content_json = json.dumps(content, ensure_ascii=False)
    explanation = (json.dumps(entry.explanation, ensure_ascii=False)
                   if entry.explanation else None)
    data = entry.model_dump(include={"number", "page", "display_no", "section",
                                     "status", "notes"})
    data.update(paper_id=paper_id, printed_languages=",".join(entry.printed),
                image_file=entry.scan)

    with conn:  # everything is saved, or nothing
        taken = repo.get(conn, paper_id, entry.number)
        if taken and entry.number != old_number:
            raise ValueError(f"Question {entry.number} already exists in this paper.")
        if old_number is None:
            question_id = repo.insert_question(conn, entry.format, content_json, explanation)
            repo.insert_appearance(conn, {**data, "question_id": question_id})
        else:
            row = repo.get(conn, paper_id, old_number)
            question_id = row["question_id"]
            if (repo.times_used(conn, question_id) > 1
                    and json.loads(row["content"]) != content):
                if not entry.wording_mode:
                    raise ValueError("Shared question: choose how to apply the change.")
                if entry.wording_mode == "keep":
                    duplicates.keep_old_wording(conn, question_id, row["content"],
                                                paper_id, old_number)   
            repo.update_question(conn, question_id, entry.format, content_json, explanation)
            repo.update_appearance(conn, old_number, data)
        repo.set_answers(conn, question_id, entry.correct)
        classify.apply(conn, question_id, entry.topic, entry.tags, entry.difficulty)
        repo.index_for_search(conn, question_id,
                              {lang: search_text(w) for lang, w in content.items()})