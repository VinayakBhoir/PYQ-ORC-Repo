import json
import os
import urllib.request
import base64

URL = "http://127.0.0.1:11434/api/chat"
MODEL = os.environ.get("PYQ_AI_MODEL", "gemma3:4b")

TEXT = {"type": "string"}
LIST = {"type": "array", "items": TEXT}
SCHEMA = {
    "type": "object",
    "properties": {
        "format": {"type": "string",
                   "enum": ["direct", "statements", "match", "math", "series"]},
        "stem": TEXT, "statements": LIST, "list1": LIST, "list2": LIST,
        "list2_title": TEXT, "closing": TEXT, "options": LIST,
        "topic": TEXT, "tags": LIST,
    },
    "required": ["format", "stem", "statements", "list1", "list2",
                 "list2_title", "closing", "options", "topic", "tags"],
}

PROMPT = """Split the OCR text of one exam question into JSON fields.
Copy the wording exactly. Do not correct, translate, solve or add anything.
stem: the question without its number. statements: lettered statements, keeping labels.
list1, list2: the two lists of a match question. options: without (1), (2) labels.
closing: text between the statements or lists and the options.
Use "" or [] for anything absent.
topic: "Subject > Topic", reusing an existing one if it fits. tags: up to 3.
Existing topics: {topics}"""


def call(system: str, text: str) -> dict:
    body = json.dumps({
        "model": MODEL, "stream": False, "format": SCHEMA,
        "options": {"temperature": 0},
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": text}],
    }).encode()
    request = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.loads(json.load(response)["message"]["content"])


def new_words(fields: dict, raw: str) -> list[str]:
    """Words the model wrote that the OCR text does not contain."""
    def words(text):
        return [w.strip(".,;:?!()[]\"'“”‘’") for w in text.split()]

    seen = set(words(raw))
    parts = [fields["stem"], fields["closing"], fields["list2_title"],
             *fields["statements"], *fields["list1"], *fields["list2"],
             *fields["options"]]
    return [w for p in parts for w in words(p) if w and w not in seen][:10]

ONLINE_MODEL = os.environ.get("PYQ_ONLINE_MODEL", "gemini-3.8-flash")


def call_online(system: str, image: bytes) -> dict:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise ValueError("GEMINI_API_KEY is not set")
    mime = "image/jpeg" if image.startswith(b"\xff\xd8") else "image/png"
    body = json.dumps({
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"parts": [
            {"text": "Read the question in this image."},
            {"inline_data": {"mime_type": mime,
                             "data": base64.b64encode(image).decode()}}]}],
        "generationConfig": {"responseMimeType": "application/json",
                             "responseJsonSchema": SCHEMA},
    }).encode()
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           f"{ONLINE_MODEL}:generateContent")
    request = urllib.request.Request(
        url, body, {"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(request, timeout=120) as response:
        parts = json.load(response)["candidates"][0]["content"]["parts"]
    return json.loads("".join(p.get("text", "") for p in parts if not p.get("thought")))

def structure(raw: str, topics: list[str], image: bytes | None = None) -> dict:
    system = PROMPT.replace("{topics}", "; ".join(topics[:100]))
    fields = call_online(system, image) if image else call(system, raw)
    for name, spec in SCHEMA["properties"].items():
        value = fields.get(name)
        if spec["type"] == "array":
            fields[name] = [str(x) for x in value] if isinstance(value, list) else []
        else:
            fields[name] = str(value or "")
    extra = new_words(fields, raw)
    fields["warning"] = "Check these words: " + ", ".join(extra) if extra else ""
    for name in ("statements", "list1", "list2"):
        fields[name] = "\n".join(fields[name])
    fields["tags"] = ", ".join(fields["tags"])
    return fields