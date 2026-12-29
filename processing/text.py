import os
import re
import unicodedata
from io import BytesIO

from pypdf import PdfReader


def settings():
    size = int(os.getenv("CHUNK_WORDS", 180))
    overlap = int(os.getenv("OVERLAP_WORDS", 30))
    if not 0 <= overlap < size <= 512:
        raise ValueError("Invalid chunk settings")
    return size, overlap


def chunks(raw, mime):
    size, overlap = settings()
    if mime == "application/pdf":
        pages = (page.extract_text() or "" for page in PdfReader(BytesIO(raw)).pages)
    else:
        pages = [raw.decode("utf-8-sig")]
    for number, page in enumerate(pages, 1):
        words = unicodedata.normalize("NFC", page.replace("\x00", " ")).split()
        start = 0
        while start < len(words):
            end = min(start + size, len(words))
            if end < len(words):
                for i in range(end, start + max(size // 2, overlap), -1):
                    if re.search(r"[.!?]$", words[i - 1]):
                        end = i
                        break
            yield dict(
                page=number if mime == "application/pdf" else None,
                chunk_text=" ".join(words[start:end]),
            )
            if end == len(words):
                break
            start = end - overlap
