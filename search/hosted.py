"""Stateless hosted demo. User indexes are owned by the browser."""

import re
from functools import lru_cache
from pathlib import Path

from embedding.models import suspicious
from processing.text import chunks


@lru_cache
def samples():
    files = sorted((Path(__file__).resolve().parents[1] / "samples").glob("*.txt"))
    return [
        dict(doc_id=p.name, file_name=p.name, source="local", **row)
        for p in files
        for row in chunks(p.read_bytes(), "text/plain")
    ]


def terms(text):
    skip = set(
        "a an the our is what how to of in i do we are for can on when must my his her he she they it have get who what which where many much days".split()
    )
    return {
        w.removesuffix("s") for w in re.findall(r"\w+", text.lower()) if w not in skip
    }


def excerpt(query, rows):
    wanted = terms(query)
    best = None
    score = 0
    for row in rows:
        text = row["chunk_text"]
        if suspicious(text) or not wanted:
            continue
        matched = len(wanted & terms(text))
        if matched / len(wanted) >= 0.5 and matched > score:
            score, best = matched, row
    if not best or suspicious(query):
        return dict(
            answer="I couldn't find that in the indexed documents.",
            sources=[],
            citations=[],
        )
    quote = best["chunk_text"]
    return dict(
        answer=quote, sources=[best["file_name"]], citations=[dict(quote=quote, **best)]
    )
