import hashlib
from pathlib import Path
import fitz  
import docx
import pandas as pd
from bs4 import BeautifulSoup


def file_sha256(file_path: str) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_document(file_path: str) -> str:
    ext = Path(file_path).suffix.lower()

    if ext == ".pdf":
        doc = fitz.open(file_path)
        return "\n".join(page.get_text("text") for page in doc)
    elif ext == ".docx":
        d = docx.Document(file_path)
        return "\n".join(p.text for p in d.paragraphs if p.text.strip())
    elif ext in (".xlsx", ".xls"):
        sheets = pd.read_excel(file_path, sheet_name=None)
        return "\n".join(f"--- Sheet: {name} ---\n{df.to_csv(index=False)}" for name, df in sheets.items())
    elif ext == ".csv":
        return pd.read_csv(file_path).to_csv(index=False)
    elif ext in (".html", ".htm"):
        html = Path(file_path).read_text(encoding="utf-8", errors="ignore")
        return BeautifulSoup(html, "html.parser").get_text(separator="\n", strip=True)
    else:
        return Path(file_path).read_text(encoding="utf-8", errors="ignore")


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end].strip())
        start += chunk_size - overlap
    return [c for c in chunks if c]