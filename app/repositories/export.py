import json

TABLES = ["paper", "topic", "passage", "question", "appearance", "question_answer",
          "appearance_key", "tag", "question_tag"]
JSON_COLUMNS = {"content", "explanation", "printed"}


def everything(conn) -> dict:
    data = {}
    for table in TABLES:
        data[table] = [
            {k: json.loads(v) if k in JSON_COLUMNS and v else v
             for k, v in dict(row).items()}
            for row in conn.execute(f"SELECT * FROM {table}")]
    return data