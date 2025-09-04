from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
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
    c.execute("""CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT,
                    text TEXT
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

@app.get("/documents/{doc_id}")
def get_doc(doc_id: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, filename, text FROM documents WHERE id=?", (doc_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"id": row[0], "filename": row[1], "text": row[2]}