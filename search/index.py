import json
import os
import re
from pathlib import Path

import faiss
import numpy as np

from embedding import models
from processing.text import chunks, ordinal_tokens, repair_pdf, settings


def normalized(values):
    matrix = np.array(values, dtype="float32")
    if (
        matrix.ndim != 2
        or not np.isfinite(matrix).all()
        or (np.linalg.norm(matrix, axis=1) == 0).any()
    ):
        raise ValueError("Invalid vectors")
    faiss.normalize_L2(matrix)
    return matrix


class Index:
    def __init__(self, path):
        self.path = Path(path)
        self.docs = json.loads(self.path.read_text()) if self.path.exists() else {}
        self.rows, self.index = self.build(self.docs)

    @staticmethod
    def build(docs):
        rows = [row for doc in docs.values() for row in doc["rows"]]
        if not rows:
            return [], None
        matrix = normalized([r["embedding"] for r in rows])
        index = faiss.IndexFlatIP(matrix.shape[1])
        index.add(matrix)
        return rows, index

    def sync(self, client, progress=lambda n: None):
        new, reused, empty, invalid = {}, 0, [], []
        config = [*settings(), 2]
        cache = {
            r["chunk_text"]: r["embedding"]
            for d in self.docs.values()
            if d["stamp"][3] == models.MODEL
            for r in d["rows"]
        }
        files = {f["id"]: f for f in client.files()}
        for n, (key, f) in enumerate(files.items(), 1):
            progress(n)
            stamp = [
                client.source,
                f["version"],
                f["name"],
                models.MODEL,
                config,
                f["mimeType"],
            ]
            old = self.docs.get(key)
            if old and old["stamp"] == stamp:
                new[key] = old
                reused += 1
                continue
            raw = client.read(f)
            try:
                rows = list(chunks(raw, f["mimeType"]))
            except Exception:
                invalid.append(f["name"])
                continue
            if not rows:
                empty.append(f["name"])
                continue
            missing = list(
                dict.fromkeys(
                    r["chunk_text"] for r in rows if r["chunk_text"] not in cache
                )
            )
            for i in range(0, len(missing), 16):
                batch = missing[i : i + 16]
                cache.update(zip(batch, models.embed(batch), strict=True))
            for row in rows:
                row.update(
                    doc_id=key,
                    file_name=f["name"],
                    source=client.source,
                    embedding=cache[row["chunk_text"]],
                )
            new[key] = dict(stamp=stamp, rows=rows)
        removed = len(self.docs.keys() - new.keys())
        if removed or len(new) != reused:
            rows, index = self.build(new)
            self.path.parent.mkdir(exist_ok=True, parents=True)
            temp = self.path.with_suffix(".tmp")
            temp.write_text(json.dumps(new))
            temp.replace(self.path)
            self.docs, self.rows, self.index = new, rows, index
        return dict(
            documents=len(new),
            chunks=len(self.rows),
            reused=reused,
            removed=removed,
            empty=empty,
            invalid=invalid,
        )

    def retrieve(self, question, file_name=None, k=4, doc_id=None):
        rows, index = self.rows, self.index
        if file_name or doc_id:
            rows, index = self.build(
                {
                    key: d
                    for key, d in self.docs.items()
                    if (not file_name or d["rows"][0]["file_name"] == file_name)
                    and (not doc_id or key == doc_id)
                }
            )
        if not rows:
            return []
        scores, ids = index.search(
            normalized(models.embed([question], query=True)), len(rows)
        )
        terms = tokens(question)
        anchors = ordinal_tokens(question)
        ranked = []
        for i, score in zip(ids[0], scores[0]):
            row = rows[i]
            words = tokens(row["chunk_text"])
            overlap = len(terms & words) / max(1, len(terms))
            relevance = 0.8 * float(score) + 0.2 * overlap
            # Long passages may answer short queries without repeating their words.
            if len(terms) <= 3 and len(row["chunk_text"].split()) > 40:
                relevance = max(relevance, 0.9 * float(score))
            if anchors & words:
                relevance = max(relevance, 0.60 + 0.15 * overlap)
            if relevance >= float(os.getenv("MIN_SCORE", ".45")):
                ranked.append((relevance, row))
        max_score = max((s for s, _ in ranked), default=0)
        seen = set()
        hits = []
        for score, row in sorted(ranked, key=lambda x: -x[0]):
            if score < max_score - 0.12:
                break
            if row["chunk_text"] not in seen:
                hits.append(row)
                seen.add(row["chunk_text"])
            if len(hits) >= k:
                break
        # Include adjacent context when a section spans chunks.
        if hits and len(hits) < k:
            leading = hits[0]
            group = self.docs[leading["doc_id"]]["rows"]
            pos = next(i for i, x in enumerate(group) if x is leading)
            for neighbor in group[pos + 1 : pos + 3] + group[max(0, pos - 1) : pos]:
                if len(hits) >= k:
                    break
                if (
                    neighbor["chunk_text"] not in seen
                    and neighbor["page"] == leading["page"]
                ):
                    hits.append(neighbor)
                    seen.add(neighbor["chunk_text"])
        return [
            dict(r, chunk_text=repair_pdf(r["chunk_text"])) if r.get("page") else r
            for r in hits
        ]


def tokens(text):
    return set(re.findall(r"\w+", text.casefold())) - set(
        "a an the our is what how to of in i do we are for can on when must my".split()
    )
