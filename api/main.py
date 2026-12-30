import asyncio
import json
import logging
import os
import time
from copy import copy
from functools import partial
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from connectors.drive import Drive, Samples, SelectedDrive
from embedding import models
from processing.text import chunks
from search import hosted
from search.index import Index

load_dotenv()
HOSTED = os.getenv("VERCEL") == "1"
app = FastAPI(title="Drive RAG")
stores = {} if HOSTED else {s: Index(f"data/{s}.json") for s in ("gdrive", "local")}
lock = asyncio.Lock()
status = dict(state="idle", processed=0)
log = logging.getLogger("uvicorn.error")


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    query: str = Field(min_length=1, max_length=1500)
    file_name: str | None = None
    doc_id: str | None = None
    previous_doc_id: str | None = Field(default=None, max_length=512)
    top_k: int = Field(4, ge=1, le=10)
    demo: bool = False


class Citation(BaseModel):
    doc_id: str
    file_name: str
    page: int | None
    source: str
    quote: str


class Answer(BaseModel):
    answer: str
    sources: list[str]
    citations: list[Citation]


class Passage(BaseModel):
    doc_id: str
    file_name: str
    source: str
    page: int | None
    chunk_text: str


class Sync(BaseModel):
    passages: list[Passage] | None = None
    documents: int
    chunks: int
    reused: int
    removed: int
    empty: list[str]
    invalid: list[str]


@app.middleware("http")
async def monitor(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    if HOSTED:
        response.headers["Cache-Control"] = "private, no-store"
    log.info(
        json.dumps(
            dict(
                path=request.url.path,
                status=response.status_code,
                ms=round((time.perf_counter() - start) * 1000),
            )
        )
    )
    return response


def store(demo):
    return stores["local" if demo else "gdrive"]


async def sync(factory):
    if lock.locked():
        raise HTTPException(409, "Sync in progress")
    async with lock:
        status.update(state="running", processed=0)

        def run():
            current = copy(stores[factory.source])
            result = current.sync(factory(), lambda n: status.update(processed=n))
            stores[factory.source] = current
            return result

        try:
            result = await asyncio.to_thread(run)
            status.update(state="complete")
            return result
        except Exception as exc:
            status.update(state="failed")
            log.error(json.dumps(dict(sync_error=type(exc).__name__)))
            raise HTTPException(
                502, "Sync failed. Check folder access, credentials and Ollama."
            ) from exc


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ids: list[Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,256}$")]] = Field(
        min_length=1, max_length=100
    )


@app.get("/browser-index.js", include_in_schema=False)
def browser_index():
    return FileResponse(
        Path(__file__).with_name("browser-index.js"), media_type="text/javascript"
    )


def extract_selected(token, ids):
    if len(ids) != 1:
        raise HTTPException(400, "Hosted sync processes one file per request.")
    try:
        drive = SelectedDrive(token, ids)
        item = next(drive.files())
        rows = []
        size = 0
        for part in chunks(drive.read(item), item["mimeType"]):
            size += len(part["chunk_text"].encode())
            if size > 2000000 or len(rows) >= 1500:
                raise HTTPException(413, "Document too large for hosted sync.")
            rows.append(
                Passage(
                    doc_id=item["id"], file_name=item["name"], source="gdrive", **part
                )
            )
        if not rows:
            raise HTTPException(422, "No readable text. Scanned documents need OCR.")
        return Sync(
            documents=1,
            chunks=len(rows),
            reused=0,
            removed=0,
            invalid=[],
            empty=[],
            passages=rows,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            502, "Cannot read the selected file. Check Drive access and sign in again."
        ) from exc


@app.get("/drive-picker", include_in_schema=False)
def picker():
    return FileResponse(Path(__file__).with_name("picker.html"))


@app.get("/drive-config")
def config() -> dict[str, str | bool]:
    return {
        "browser_index": HOSTED,
        "client_id": os.getenv("GOOGLE_CLIENT_ID", ""),
        "folder_sync": not HOSTED
        and bool(os.getenv("DRIVE_FOLDER_ID"))
        and Path(os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")).is_file(),
    }


@app.post("/sync-drive", response_model_exclude_unset=True)
async def sync_drive(
    selection: Selection | None = None,
    authorization: Annotated[str | None, Header()] = None,
) -> Sync:
    if selection is not None:
        if (
            not authorization
            or not authorization.startswith("Bearer ")
            or not authorization[7:].strip()
        ):
            raise HTTPException(401, "Connect Google Drive again.")
        if HOSTED:
            return await asyncio.to_thread(
                extract_selected, authorization[7:], selection.ids
            )
        factory = partial(SelectedDrive, authorization[7:], selection.ids)
        factory.source = "gdrive"
        return await sync(factory)
    if authorization:
        raise HTTPException(400, "Select files before syncing.")
    if HOSTED:
        raise HTTPException(400, "Choose files using the Drive picker.")
    return await sync(Drive)


@app.post("/sync-demo", response_model_exclude_unset=True)
async def sync_demo() -> Sync:
    if HOSTED:
        return Sync(
            **stats(True),
            reused=stats(True)["documents"],
            removed=0,
            empty=[],
            invalid=[],
        )
    return await sync(Samples)


@app.post("/ask")
def ask(body: Question) -> Answer:
    selected = []
    answer = ""
    if HOSTED:
        if not body.demo:
            return Answer(
                answer="Open the Drive collection in the browser that indexed your files.",
                sources=[],
                citations=[],
            )
        rows = [
            r
            for r in hosted.samples()
            if (not body.doc_id or body.doc_id == r["doc_id"])
            and (not body.file_name or body.file_name == r["file_name"])
        ]
        return Answer(**hosted.excerpt(body.query, rows))
    collection = store(body.demo)
    if not collection.rows:
        return Answer(
            answer="Sync the sample policies before asking a question."
            if body.demo
            else "No Drive documents are indexed on this server. Choose Drive files and sync them here first.",
            sources=[],
            citations=[],
        )
    query = models.clean_question(body.query)
    try:
        if query != "?" and not models.suspicious(query):
            hits = collection.retrieve(
                query,
                body.file_name,
                body.top_k,
                body.doc_id
                or (
                    body.previous_doc_id
                    if not body.file_name and models.followup(query)
                    else None
                ),
            )
            result = models.generate(query, hits)
            if result:
                answer, selected = result
    except Exception as exc:
        log.error(json.dumps(dict(query_error=type(exc).__name__)))
        raise HTTPException(
            502, "Query failed. Check Ollama and model availability."
        ) from exc
    citations = [
        Citation(
            quote=s, **{k: r[k] for k in ("file_name", "doc_id", "source", "page")}
        )
        for s, r in selected
    ]
    return Answer(
        answer=answer or "I couldn't find that in the indexed documents.",
        sources=list(dict.fromkeys(c.file_name for c in citations)),
        citations=citations,
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/sync-status")
def progress() -> dict:
    return status.copy()


@app.get("/documents")
def documents(demo: bool = False) -> list[dict]:
    if HOSTED:
        if not demo:
            return []
        counts = {}
        for row in hosted.samples():
            counts[row["doc_id"]] = counts.get(row["doc_id"], 0) + 1
        return [dict(doc_id=k, file_name=k, chunks=n) for k, n in counts.items()]
    return [
        dict(doc_id=k, file_name=d["stamp"][2], chunks=len(d["rows"]))
        for k, d in store(demo).docs.items()
    ]


@app.get("/stats")
def stats(demo: bool = False) -> dict[str, int]:
    if HOSTED:
        items = documents(demo)
        return dict(documents=len(items), chunks=sum(x["chunks"] for x in items))
    docs = store(demo).docs
    return dict(documents=len(docs), chunks=sum(len(d["rows"]) for d in docs.values()))


@app.get("/")
def home():
    return FileResponse(Path(__file__).with_name("index.html"))
