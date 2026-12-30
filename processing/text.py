import os
import re
import unicodedata
from functools import lru_cache
from io import BytesIO

from pypdf import PdfReader
from spellchecker import SpellChecker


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
        if mime == "application/pdf":
            page = repair_pdf(page)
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


@lru_cache(maxsize=1)
def dictionary():
    return SpellChecker(language="en")


def join_fragments(match):
    left, right = match.groups()
    lex = dictionary()
    if lex[left + right] and not lex[right] and (len(left) == 1 or not lex[left]):
        return left + right
    return match.group()


def split_glued(match):
    word = match.group()
    lex = dictionary()
    if lex[word]:
        return word
    candidates = [
        i
        for i in range(5, len(word) - 4)
        if lex[word[:i]] >= 1000 and lex[word[i:]] >= 1000
    ]
    if len(candidates) == 1:
        i = candidates[0]
        return word[:i] + " " + word[i:]
    return word


def repair_pdf(text):
    """Conservative repairs for spacing artifacts in extracted PDF text."""
    text = re.sub(r"[\x80-\x9f]", " ", text)
    text = re.sub(r"\b([A-Z]) +([a-z]{3,})\b", join_fragments, text)
    text = re.sub(r"\b([A-Z]{3,}) +([A-Z]{3,})\b", join_fragments, text)
    text = re.sub(r"\b[A-Z][a-z]{9,35}\b", split_glued, text)
    text = re.sub(r"(?<=[a-z])(?=[A-Z][a-z]{2,}:)", " ", text)
    text = re.sub(r"(?<=\w)\(", " (", text)
    text = re.sub(r"\( +", "(", text)
    text = re.sub(r":(?=[A-Za-z])", ": ", text)
    return " ".join(text.split())


def roman(n):
    out = ""
    for value, symbol in [
        (90, "XC"),
        (50, "L"),
        (40, "XL"),
        (10, "X"),
        (9, "IX"),
        (5, "V"),
        (4, "IV"),
        (1, "I"),
    ]:
        count, n = divmod(n, value)
        out += symbol * count
    return out


def ordinal_tokens(question):
    explicit = {
        s.lower()
        for s in re.findall(r"\b[IVX][IVX]*\b", question)
        if s != "I" and len(s) <= 8
    }
    return explicit | {
        roman(int(n)).lower()
        for n in re.findall(r"\b([1-9]\d?)\s*(?:st|nd|rd|th)\b", question, re.I)
    }
