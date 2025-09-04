import sqlite3
import uuid

DB_PATH = "documents.db"

def save_entities(doc_id, entities):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    for e in entities:
        c.execute(
            "INSERT INTO entities (id, doc_id, field, value) VALUES (?, ?, ?, ?)",
            (str(uuid.uuid4()), doc_id, e["field"], e["value"])
        )
    conn.commit()
    conn.close()