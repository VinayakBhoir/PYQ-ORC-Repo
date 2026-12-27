import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

LANGUAGES = {"en": "English", "mr": "Marathi", "hi": "Hindi"}
FORMATS = ["direct", "statements", "match", "math", "series", "data", "figure"]
MAX_OPTIONS = 5
SLOTS = ["figure", "scan"] + [f"opt{i}" for i in range(1, MAX_OPTIONS + 1)]
IMAGE_NAME = re.compile(r"[0-9a-f]{32}\.(png|jpg|gif|webp)")


class Wording(BaseModel):
    stem: str = ""
    figure_text: str = ""
    statements: list[str] = []
    list1: list[str] = []
    list2: list[str] = []
    list2_title: str = ""
    closing: str = ""
    options: list[str] = []


class QuestionEntry(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    number: int = Field(gt=0)
    page: int | None = Field(None, gt=0)
    display_no: str | None = None
    section: str | None = None
    format: Literal["direct", "statements", "match", "math", "series", "data", "figure"]
    status: Literal["draft", "proofread", "verified"] = "draft"
    notes: str | None = None
    topic: str | None = None
    tags: str | None = None
    difficulty: Literal["easy", "moderate", "hard"] | None = None
    wording_mode: Literal["all", "keep"] | None = None
    correct: list[int] = []
    printed: list[Literal["en", "mr", "hi"]] = []
    wording: dict[str, Wording] = {}
    explanation: dict[str, str] = {}
    figure: str | None = None
    scan: str | None = None
    option_images: dict[int, str] = {}

    @model_validator(mode="before")
    @classmethod
    def from_form(cls, form):
        """Turn flat form fields (en_stem, en_opt1...) into nested data."""
        data = {k: v for k, v in form.items() if v != ""}
        data["wording"], data["explanation"] = {}, {}
        data["figure"] = form.get("img_figure") or None
        data["scan"] = form.get("img_scan") or None
        images = {i: form[f"img_opt{i}"] for i in range(1, MAX_OPTIONS + 1)
                  if form.get(f"img_opt{i}")}
        data["option_images"] = images
        fmt = form.get("format")

        for lang in LANGUAGES:
            def text(name):
                return str(form.get(f"{lang}_{name}", "")).replace("\r\n", "\n").strip()

            def lines(name):
                return [x.strip() for x in text(name).split("\n") if x.strip()]

            w = {"stem": text("stem"), "figure_text": text("figure_text")}
            if fmt == "statements":
                w["statements"] = lines("statements")
            if fmt == "match":
                w.update(list1=lines("list1"), list2=lines("list2"),
                         list2_title=text("list2_title"))
            if fmt in ("statements", "match"):
                w["closing"] = text("closing")
            options = [text(f"opt{i}") for i in range(1, MAX_OPTIONS + 1)]
            filled = max([i for i, o in enumerate(options, 1) if o], default=0)
            if any(w.values()) or filled:
                w["options"] = options[:max([filled, *images])]
                data["wording"][lang] = w
            if text("explanation"):
                data["explanation"][lang] = text("explanation")
        return data

    @model_validator(mode="after")
    def check(self):
        if not self.wording:
            raise ValueError("Enter the question in at least one language.")
        for lang, w in self.wording.items():
            name = LANGUAGES[lang]
            if not w.stem:
                raise ValueError(f"{name}: question text is missing.")
            filled = [o or i in self.option_images for i, o in enumerate(w.options, 1)]
            if len(filled) < 2 or not all(filled):
                raise ValueError(f"{name}: fill the options in order, without gaps.")
            if self.format == "statements" and not w.statements:
                raise ValueError(f"{name}: add the statements, one per line.")
            if self.format == "match" and not (w.list1 and w.list2):
                raise ValueError(f"{name}: fill both lists, one item per line.")
        counts = {len(w.options) for w in self.wording.values()}
        if len(counts) > 1:
            raise ValueError("All languages need the same number of options.")
        if any(c < 1 or c > min(counts) for c in self.correct):
            raise ValueError("The correct answer points to an empty option.")
        for name in [self.figure, self.scan, *self.option_images.values()]:
            if name and not IMAGE_NAME.fullmatch(name):
                raise ValueError("Invalid image name.")
        self.printed = self.printed or list(self.wording)
        return self