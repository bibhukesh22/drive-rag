# Design and boundaries

```mermaid
sequenceDiagram
  actor U as User
  participant A as FastAPI
  participant D as Drive
  participant O as Ollama
  participant I as Index
  U->>A: POST /sync-drive
  A->>D: List every page
  D-->>A: IDs, names, versions, MIME types
  loop Changed files
    A->>D: Export or download
    A->>O: Embed uncached chunks in groups of 16
  end
  A->>I: Replace complete snapshot
  U->>A: POST /ask
  A->>O: Embed query
  A->>I: Filter and rank
  I-->>A: Up to k passages
  A->>O: Select evidence IDs
  A-->>U: Validated quotes and source metadata
```

## Write path

The connectors share files() and read(). The Drive connector requests read-only scope and paginates non-trashed direct children. Google Docs export as plain text. PDF and TXT use binary downloads. A retry adapter handles transient GET failures. Processing uses NFC, collapses whitespace and keeps PDF pages separate. A 180-word window looks back for sentence endings, then repeats 30 words. These are word counts, not tokenizer limits.

Index.sync collapses repeated IDs, compares source, version, name, embedding model, window settings and MIME type, and reuses unchanged rows. A per-collection text dictionary reuses vectors from current documents. Deleting the last copy drops that cache entry on the next run. Empty or unreadable replacements are reported and excluded. A transport or embedding exception aborts publication. A full successful listing is authoritative for removals.

One process runs a single writer using an asyncio lock and a worker thread. The writer works on a shallow copy, builds new rows without mutating reused records, writes a temporary JSON file and replaces the old path before swapping the in-memory reference. Readers can finish on the prior snapshot. A no-change sync skips rebuilding. Restart reconstructs IndexFlatIP from persisted vectors and metadata. There is no transaction across processes or power-loss durability guarantee.

## Read path

Filters constrain candidates before scoring. Optional file filters build a temporary flat index. Vectors are normalized to unit length. Score = 0.8 × cosine + 0.2 × fraction of non-stopword query terms present. The default minimum is 0.45. Discard results more than 0.12 behind the best survivor, remove exact duplicates and cap at k. Long chunks are split into sentences. Short passages of at most 40 words stay together. Simple suspicious phrases are screened. Llama 3.2 drafts a concise answer and selects up to three numbered passages in JSON. The server normalizes pasted question markers, uses a fixed seed, validates IDs, expands uniquely matching short fragments and rejects new numeric quantities. A second structured call checks support against the cited text. This adds latency and the same model can repeat an error. Original quotes remain visible in the source cards. Missing evidence produces an explicit abstention. Bad IDs cannot invent filenames. Selection can still be wrong.

## Trade-offs

FAISS fits a laptop and gives exact dense comparisons. JSON is easy to inspect but expensive in memory. Rebuilding on changes costs O(Nd) for N chunks of dimension d plus serialization. Query time also includes all token scans and sorting up to N hits, O(Nd + total words + N log N), plus model inference. Increasing k increases prompt cost. No cross-encoder was justified by the tiny dataset. The browser passes the previous single cited document ID for pronoun follow-ups. No previous instructions are added to model prompts. The UI uses same-origin HTML, CSS and JavaScript to avoid a second build system.

The single folder is a shared trust boundary. No per-user ACLs, authentication, OCR, nested traversal, shared-drive guarantees or scheduled refresh. Large PDFs, long contexts, malformed files and prompt attacks need stronger controls. Local snapshots contain plaintext. Restrict host and volume access. Model tags can change in place, so rebuild in fresh storage after changing embedding weights. For production add file and token limits, sandboxed parsing, access checks before retrieval, versioned embeddings, a Drive change cursor with reconciliation, durable jobs and a permission-aware search service. Benchmark held-out questions before tuning.

## PDF-specific retrieval

The English dictionary bundled with pyspellchecker helps join split fragments and separate fused words. These are heuristic repairs. PDF citations use this normalized text. Existing snapshots receive cleanup on read. The next sync reprocesses files under a new pipeline version.

Ordinal forms can match Roman numerals in the index. When a single matching numbered label is present, the reader focuses on that entry before the next peer label. Adjacent same-page chunks may fill unused top-k slots to recover lists crossing a chunk boundary. A separate PDF prompt keeps the page structure together and asks for all matching items. IDs, numeric quantities and a second model judgment are checked. Exact multiword spans can shorten quotes. This approach can still miss long lists, ambiguous labels or information in images.
