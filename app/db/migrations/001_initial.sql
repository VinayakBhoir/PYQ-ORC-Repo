-- PYQ database schema (SQLite 3.38+)
PRAGMA foreign_keys = ON;   -- must be set on every connection

-- One row per exam paper
CREATE TABLE paper (
  id                 TEXT PRIMARY KEY,          -- MPSC-RS-PRE-2024-GS1
  exam               TEXT NOT NULL,             -- MPSC Rajyaseva
  stage              TEXT,                      -- Prelims, Mains
  year               INTEGER NOT NULL,
  exam_date          TEXT,                      -- YYYY-MM-DD
  name               TEXT NOT NULL,             -- General Studies I
  booklet_set        TEXT,                      -- A, B, C, D
  total_questions    INTEGER CHECK (total_questions > 0),
  duration_mins      INTEGER CHECK (duration_mins IS NULL OR duration_mins > 0),
  mode               TEXT CHECK (mode IN ('omr','cbt','descriptive')),
  shift              TEXT,                      -- Shift 1, Morning
  is_qualifying      INTEGER NOT NULL DEFAULT 0 CHECK (is_qualifying IN (0,1)),
  total_marks        REAL CHECK (total_marks > 0),
  marks_per_question REAL CHECK (marks_per_question >= 0),
  negative_marks     REAL CHECK (negative_marks >= 0),  -- marks lost per wrong answer
  source_file        TEXT,                      -- path to the original PDF
  source_url         TEXT
);

-- Subject > Topic > Subtopic
CREATE TABLE topic (
  id        INTEGER PRIMARY KEY,
  parent_id INTEGER REFERENCES topic(id),       -- NULL for a subject
  name      TEXT NOT NULL COLLATE NOCASE,
  CHECK (parent_id IS NULL OR parent_id != id)
);
CREATE UNIQUE INDEX topic_unique ON topic (IFNULL(parent_id, 0), name);

-- A passage or data set shared by several questions
CREATE TABLE passage (
  id      INTEGER PRIMARY KEY,
  content TEXT NOT NULL CHECK (json_valid(content) AND json_type(content) = 'object' AND json(content) != '{}')
);

-- Each unique question, stored once
CREATE TABLE question (
  id             INTEGER PRIMARY KEY,
  format         TEXT NOT NULL CHECK (format IN
                   ('direct','statements','match','math','series','data','figure','descriptive','essay','case_study',
                    'numerical','other')),
  -- {"en": {"source": "official", "blocks": [], "options": []}, "mr": {}}
  content        TEXT NOT NULL CHECK (json_valid(content) AND json_type(content) = 'object' AND json(content) != '{}'),
  explanation    TEXT CHECK (explanation IS NULL OR
                   (json_valid(explanation) AND json_type(explanation) = 'object')),  -- {"en": "", "mr": ""}
  numerical_answer TEXT,                        -- '42.5' or '42.4..42.6'
  passage_id     INTEGER REFERENCES passage(id),
  topic_id       INTEGER REFERENCES topic(id),  -- most specific level known
  difficulty     TEXT CHECK (difficulty IN ('easy','moderate','hard')),
  created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- A question exactly as printed in one paper
CREATE TABLE appearance (
  paper_id          TEXT    NOT NULL REFERENCES paper(id),
  number            INTEGER NOT NULL CHECK (number > 0),  -- running order, unique in paper
  display_no        TEXT,                       -- printed label such as 1(a)
  section           TEXT,
  question_id       INTEGER NOT NULL REFERENCES question(id),
  page              INTEGER CHECK (page IS NULL OR page > 0),
  marks             REAL CHECK (marks >= 0),           -- NULL = paper.marks_per_question
  negative_marks    REAL CHECK (negative_marks >= 0),  -- NULL = paper.negative_marks
  word_limit        INTEGER CHECK (word_limit > 0),
  is_optional       INTEGER NOT NULL DEFAULT 0 CHECK (is_optional IN (0,1)),
  printed           TEXT CHECK (printed IS NULL OR json_valid(printed)),  -- NULL = same as question.content
  printed_languages TEXT    NOT NULL,           -- 'en,mr'
  image_file        TEXT,                       -- crop of the scan
  cancelled         INTEGER NOT NULL DEFAULT 0 CHECK (cancelled IN (0,1)),
  status            TEXT    NOT NULL DEFAULT 'draft'
                      CHECK (status IN ('draft','proofread','verified')),
  notes             TEXT,                       -- printing errors, doubts
  PRIMARY KEY (paper_id, number),
  UNIQUE (paper_id, question_id)               -- same question only once per paper
);
CREATE INDEX appearance_question ON appearance (question_id);

CREATE TABLE tag (
  id   INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE COLLATE NOCASE
);
CREATE TABLE question_tag (
  question_id INTEGER NOT NULL REFERENCES question(id) ON DELETE CASCADE,
  tag_id      INTEGER NOT NULL REFERENCES tag(id) ON DELETE CASCADE,
  PRIMARY KEY (question_id, tag_id)
);

-- Full-text search: the app adds one row per question per language.
-- The categories setting keeps Marathi/Hindi vowel signs inside words.
CREATE VIRTUAL TABLE question_search USING fts5 (
  question_id UNINDEXED,
  language    UNINDEXED,
  body,
  tokenize = "unicode61 categories 'L* M* N* Co'"
);

-- How many times each question was asked, and where
CREATE VIEW question_history AS
SELECT a.question_id,
       COUNT(*) AS times_asked,
       GROUP_CONCAT(p.exam || IFNULL(' ' || p.stage, '') || ' ' || p.year || ' ' || p.name || ' Q' || COALESCE(a.display_no, CAST(a.number AS TEXT)), '; ') AS asked_in
FROM appearance a
JOIN paper p ON p.id = a.paper_id
GROUP BY a.question_id;

-- Correct options for the clean question: one row per accepted option
CREATE TABLE question_answer (
  question_id INTEGER NOT NULL REFERENCES question(id) ON DELETE CASCADE,
  option_no   INTEGER NOT NULL CHECK (option_no BETWEEN 1 AND 10),
  PRIMARY KEY (question_id, option_no)
);

-- Official keys, using the printed option numbers
CREATE TABLE appearance_key (
  paper_id  TEXT    NOT NULL,
  number    INTEGER NOT NULL,
  key_type  TEXT    NOT NULL CHECK (key_type IN ('first','final')),
  option_no INTEGER NOT NULL CHECK (option_no BETWEEN 1 AND 10),
  PRIMARY KEY (paper_id, number, key_type, option_no),
  FOREIGN KEY (paper_id, number) REFERENCES appearance(paper_id, number)
    ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TRIGGER question_touch AFTER UPDATE ON question
WHEN NEW.updated_at = OLD.updated_at
BEGIN
  UPDATE question SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE INDEX question_topic     ON question (topic_id);
CREATE INDEX question_format    ON question (format);
CREATE INDEX question_passage   ON question (passage_id) WHERE passage_id IS NOT NULL;
CREATE INDEX question_tag_tag   ON question_tag (tag_id, question_id);
CREATE INDEX topic_parent       ON topic (parent_id);

-- content needs at least one language object, keyed by a 2-3 letter code
CREATE TRIGGER question_language_insert BEFORE INSERT ON question
WHEN json_valid(NEW.content)
 AND NOT EXISTS (SELECT 1 FROM json_each(NEW.content)
                 WHERE type = 'object' AND length(key) IN (2,3) AND key NOT GLOB '*[^a-z]*')
BEGIN SELECT RAISE(ABORT, 'content needs a language'); END;

CREATE TRIGGER question_language_update BEFORE UPDATE OF content ON question
WHEN json_valid(NEW.content)
 AND NOT EXISTS (SELECT 1 FROM json_each(NEW.content)
                 WHERE type = 'object' AND length(key) IN (2,3) AND key NOT GLOB '*[^a-z]*')
BEGIN SELECT RAISE(ABORT, 'content needs a language'); END;

-- No longer topic cycles (A > B > A)
CREATE TRIGGER topic_no_cycle BEFORE UPDATE OF parent_id ON topic
WHEN NEW.parent_id IS NOT NULL AND EXISTS (WITH RECURSIVE up(id) AS (
               SELECT NEW.parent_id
               UNION SELECT t.parent_id FROM topic t JOIN up ON t.id = up.id)
             SELECT 1 FROM up WHERE id = OLD.id)
BEGIN SELECT RAISE(ABORT, 'topic cycle'); END;

-- No trigger on content edits: the app asks whether to keep the old wording
-- in appearance.printed for linked papers (see keep_printed_on_relink below).

CREATE TRIGGER keep_printed_on_relink AFTER UPDATE OF question_id ON appearance
WHEN NEW.question_id != OLD.question_id
 AND OLD.printed IS NULL AND NEW.printed IS NULL
 AND OLD.status != 'draft'
BEGIN
  UPDATE appearance SET printed = (SELECT content FROM question WHERE id = OLD.question_id)
  WHERE paper_id = NEW.paper_id AND number = NEW.number;
END;
