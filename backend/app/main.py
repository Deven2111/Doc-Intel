from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.utils.ner import extract_entities
from app.utils.db_entities import save_entities
from fastapi import HTTPException
import shutil, os, uuid
import pdfplumber
import pytesseract
from PIL import Image
import sqlite3

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
DB_PATH = "documents.db"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# DB init
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    #documents table
    c.execute("""CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT,
                    text TEXT
                )""")
    #entities table
    c.execute("""CREATE TABLE IF NOT EXISTS entities (
                    id TEXT PRIMARY KEY,
                    doc_id TEXT,
                    field TEXT,
                    value TEXT
                )""")
    conn.commit()
    conn.close()

init_db()

def extract_text(path: str) -> str:
    text = ""
    if path.lower().endswith(".pdf"):
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                text += page.extract_text() or ""
    else:
        img = Image.open(path)
        text = pytesseract.image_to_string(img)
    return text.strip()

@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        text = extract_text(file_path)
        entities = extract_entities(text)
        save_entities(file_id, entities)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {e}")

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO documents VALUES (?, ?, ?)", (file_id, file.filename, text))
    conn.commit()
    conn.close()

    return {"id": file_id, "filename": file.filename, "text_length": len(text)}

@app.get("/documents")
def list_docs():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, filename FROM documents")
    docs = [{"id": row[0], "filename": row[1]} for row in c.fetchall()]
    conn.close()
    return docs

@app.get("/documents/{doc_id}/entities")
def get_entities(doc_id: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT field, value FROM entities WHERE doc_id=?", (doc_id,))
    rows = c.fetchall()
    conn.close()
    return [{"field": r[0], "value": r[1]} for r in rows]


@app.delete("/documents/{doc_id}")
def delete_document(doc_id: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Get the file path
    c.execute("SELECT filename FROM documents WHERE id=?", (doc_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = os.path.join(UPLOAD_DIR, row[0])

    # Delete file from uploads folder
    if os.path.exists(file_path):
        os.remove(file_path)

    # Delete entities linked to the document
    c.execute("DELETE FROM entities WHERE doc_id=?", (doc_id,))
    # Delete document record
    c.execute("DELETE FROM documents WHERE id=?", (doc_id,))

    conn.commit()
    conn.close()

    return {"message": "Document and related entities deleted successfully."}