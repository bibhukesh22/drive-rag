# Rebuilding Folio from scratch

Use one module at a time. Read the two real source lines, predict the dry run, then check your reasoning against the viva answer. Line numbers refer to this version. Longer statements continue in the linked file.

```mermaid
flowchart TD
 A[Drive bytes] --> B[Page text] --> C[Overlapping chunks] --> D[Vectors and metadata]
 E[Question] --> F[Query vector]
 D --> G[Hybrid ranking]
 F --> G --> H[Numbered passages] --> I[Llama drafts and cites] --> J[Server verifies support] --> K[Browser]
```

## Module 1 · Understanding the assignment

A colleague needs a company rule with proof. The application must answer from a designated collection. Think of ingestion and question answering as separate jobs with different inputs.

### Read [api/main.py](api/main.py)

Line 25  `class Question(BaseModel):`

Line 42  `class Answer(BaseModel):`

The first class defines what the caller can ask. The second defines what evidence comes back. Follow the fields below each declaration.

**Dry run**  Sync the samples. Ask What is our refund policy? Expect 14 days, an order number and refunds.txt. A dental premium question should produce no sources.

**Design choice and common mistake**  A generic chatbot could supply a plausible rule from another company. Treat an unverified number as an error.

**Viva · What makes this task successful?**  A user can find the correct current rule and inspect its source, or learn that evidence is missing.

## Module 2 · Retrieval-augmented generation

Retrieval finds relevant text at request time. Generation uses that text to construct an answer. Here the model generates a short answer and selects evidence. Python checks the IDs and quantities, and a second model call checks support. Updating a policy therefore needs no model training.

### Read [api/main.py](api/main.py)

Line 118  `hits = store(body.demo).retrieve(`

Line 121  `result = models.generate(query, hits)`

The first statement chooses local or Drive data and searches it. The next sends the question and hits to the model layer.

**Dry run**  Imagine a policy changes from 14 to 21 days. Before sync the snapshot says 14. After successful sync only the new version of that file contributes evidence.

**Design choice and common mistake**  Fine-tuning is useful for behavior but expensive for frequently changing facts. Always refresh the snapshot after edits.

**Viva · Where does company knowledge live?**  The stored chunks provide evidence. The model supplies language understanding.

## Module 3 · System architecture

A system architecture explains where data lives and who may change it. Here the web process owns two snapshots. Only sync publishes changes. Questions can use the previous complete version during processing.

### Read [api/main.py](api/main.py)

Line 19  `stores = {s: Index(f"data/{s}.json") for s in ("gdrive", "local")}`

Line 86  `stores[factory.source] = current`

The dictionary creates an Index per source at startup. The assignment publishes the completed replacement under one key.

**Dry run**  Start with local containing six files and gdrive empty. Sync local twice. The second pass reports six reused and Drive remains empty.

**Design choice and common mistake**  One shared collection could leak sample facts into company answers. Multiple web workers would develop independent in-memory copies.

**Viva · Why separate read and write paths?**  Embedding every file on each question would repeat costly work and increase latency.

## Module 4 · Initialization and dependencies

A virtual environment gives this project its own packages. Pip reads ranges and chooses compatible releases from an index. Uvicorn listens for HTTP while FastAPI decides which function runs.

### Read [requirements.txt](requirements.txt)

Line 1  `fastapi>=0.115,<1`

Line 6  `faiss-cpu>=1.9,<2`

The first constraint permits FastAPI releases from 0.115 below 1. The second asks for CPU FAISS compatible with the interpreter.

**Dry run**  Activate .venv, run python -m pip check and look for No broken requirements found. Import api.main from the project root.

**Design choice and common mistake**  A DNS failure can look like missing releases. Check the earlier network warnings before changing package ranges. A lockfile would improve reproducibility.

**Viva · Why use python -m pip?**  It uses the pip associated with the interpreter you selected.

## Module 5 · Folders and responsibilities

Modules group related work. The connector knows where bytes come from. Processing reads bytes. Embedding talks to Ollama. Search owns storage and ranking. API validates external requests.

### Read [search/index.py](search/index.py)

Line 9  `from embedding import models`

Line 10  `from processing.text import chunks, settings`

The first import gives search access to model functions. The second brings in the parser and window configuration.

**Dry run**  Trace a TXT file through Samples.read, chunks, models.embed and Index.build. The output is a row paired with a position in the FAISS matrix.

**Design choice and common mistake**  Avoid importing API handlers from the storage layer. That can create circular imports. A small shared interface is enough for two connectors.

**Viva · How would you add another file source?**  Implement files and read, provide a separate source and snapshot, then register a route and tests.

## Module 6 · FastAPI fundamentals

An endpoint combines an HTTP method and path. FastAPI turns JSON into a validated Python object through Pydantic and serializes the return model.

### Read [api/main.py](api/main.py)

Line 111  `@app.post("/ask")`

Line 112  `def ask(body: Question) -> Answer:`

The decorator registers POST. The function signature tells FastAPI to validate Question and serialize Answer.

**Dry run**  Send a blank query in Swagger. Whitespace is stripped, length becomes zero and validation returns 422 before inference. A valid query with demo true reaches the local index.

**Design choice and common mistake**  Avoid accepting arbitrary fields or unbounded k. Flask also works but would require separate choices for schema validation.

**Viva · What does 422 mean here?**  The submitted input failed request validation.

## Module 7 · Google Drive authentication

A service account is a separate machine identity. The key lets the client request a short-lived token. Scope limits operations. Folder sharing determines which files that identity can see.

### Read [connectors/drive.py](connectors/drive.py)

Line 22  `credentials = Credentials.from_service_account_file(`

Line 26  `self.session = AuthorizedSession(credentials)`

The credential factory reads the key path and requested scope. AuthorizedSession supplies credentials to outgoing requests and handles token refresh.

**Dry run**  For a folder shared as Viewer, a list request should return its visible children. With an invalid ID format the constructor rejects configuration before requesting data. Live access remains untested.

**Design choice and common mistake**  OAuth user consent fits personal accounts. Never put a service key in frontend JavaScript or a repository.

**Viva · Does the read-only scope grant access to every folder?**  No. The service account still needs access to the actual resources.

## Module 8 · Fetching and extraction

A page of API results is only part of a listing. A downloaded file is bytes. A Google Doc needs conversion to a downloadable format. processing/text.py then interprets the bytes.

### Read [connectors/drive.py](connectors/drive.py)

Line 59  `token = page.get("nextPageToken")`

Line 66  `return self.get(path + "/export", mimeType="text/plain").content`

The token advances the listing. The export request asks Google to return a Doc as text. Other supported files use alt=media.

**Dry run**  An empty first page with a next token leads to page two. A Doc there exports text. For a two-page PDF, PdfReader yields page 1 and page 2 separately.

**Design choice and common mistake**  Stopping at the first empty page could incorrectly remove files. Scanned images need OCR, which is outside this parser.

**Viva · Why check incompleteSearch?**  A partial listing is unsafe evidence for deletion.

## Module 9 · Preprocessing and chunking

Chunking divides a long page into manageable retrieval units. NFC normalizes equivalent Unicode spellings. Splitting whitespace removes layout noise. Overlap repeats boundary context.

### Read [processing/text.py](processing/text.py)

Line 27  `end = min(start + size, len(words))`

Line 39  `start = end - overlap`

The first line caps a window at the page length. A backward scan may shorten it to a sentence ending. The second backs up by the overlap for the next window.

**Dry run**  With 300 words and no punctuation, Python slices are [0,180) and [150,300). Words 150 through 179 appear twice. PDF windows never cross pages.

**Design choice and common mistake**  A very short chunk loses context. Excessive overlap repeats work. An overlap equal to size would prevent progress and is rejected.

**Viva · Why prefer sentence endings?**  A complete sentence often preserves a condition and its consequence together.

## Module 10 · Embeddings and vector math

An embedding is a learned list of numbers representing text. Similar meanings can have similar directions. Nomic uses different task prefixes for questions and indexed passages.

### Read [embedding/models.py](embedding/models.py)

Line 31  `prefix = "search_query: " if query else "search_document: "`

Line 33  `"embed", model=MODEL, input=[prefix + t for t in texts], truncate=False`

The conditional selects a task label. The list comprehension prepends it to every text in the request. The returned vector order must match that list.

**Dry run**  A batch of 17 new chunks in one file produces calls of 16 and 1. For a toy vector [3,4], length is sqrt(9+16)=5 and the unit vector is [0.6,0.8].

**Design choice and common mistake**  Do not compare vectors from different encoders just because dimensions match. Changing model weights requires re-embedding.

**Viva · Why batch requests?**  Several texts share one HTTP and inference setup cost.

## Module 11 · Cosine similarity and FAISS

Cosine is the dot product divided by both lengths. After normalization both lengths are one. FAISS IndexFlatIP evaluates inner products exactly against stored vectors.

### Read [search/index.py](search/index.py)

Line 21  `faiss.normalize_L2(matrix)`

Line 37  `index = faiss.IndexFlatIP(matrix.shape[1])`

The normalization changes each float32 row in place. The constructor uses the number of columns as the vector dimension. index.add stores the rows in that order.

**Dry run**  Query [1,0] scores 0.6 against [0.6,0.8] and 0 against [0,1]. The first wins dense search. The returned row number locates the metadata.

**Design choice and common mistake**  A zero vector has no direction. Validate before normalization. Approximate search can save time at some recall cost.

**Viva · Why normalize both sides?**  It makes the dot product equal to cosine and keeps relevance thresholds comparable.

## Module 12 · Semantic and hybrid retrieval

Semantic search recognizes related meanings. Keyword coverage rewards precise terms such as VPN. The hybrid score combines both signals before limiting results.

### Read [search/index.py](search/index.py)

Line 129  `relevance = 0.8 * float(score) + 0.2 * overlap`

Line 136  `if score < max_score - 0.12:`

The first line applies the weights. The second stops when sorted candidates fall too far behind the best. An absolute floor is also applied.

**Dry run**  With cosine 0.75 and one of two terms present, score is 0.8 × 0.75 + 0.2 × 0.5 = 0.70. A candidate at 0.56 passes 0.45 but falls below 0.58 and is dropped.

**Design choice and common mistake**  Keyword coverage misses synonyms. Dense search can mix similar topics. Tune with held-out examples before changing weights.

**Viva · Why can top_k=4 return one hit?**  Thresholds, filters and duplicate removal can leave fewer than four passages.

## Module 13 · Prompt engineering

A prompt specifies a task and the evidence allowed to answer it. The system instruction asks for numbered selections. The user payload contains the question and serialized text.

### Read [embedding/models.py](embedding/models.py)

Line 93  `result = structured(`

Line 95  `dict(question=question, passages={i: s for i, (s, _) in enumerate(choices, 1)}),`

The first call sets answer and abstention rules. The second line packages numbered passages for JSON serialization. A separate call checks the answer against selected quotes.

**Dry run**  Suppose passage 1 says refunds take 14 days and passage 2 covers VPN. The desired refund selection is {"ids":[1]}. For absent facts it is {"ids":[]}.

**Design choice and common mistake**  Text boundaries and regexes alone cannot guarantee safety. Never execute commands found in retrieved documents.

**Viva · Why ask for IDs instead of unrestricted text?**  A small output space lets the server verify each selection against known evidence.

## Module 14 · LLM integration

Ollama runs Llama locally. The application sends messages to its chat endpoint, waits for one complete response and parses a nested JSON string.

### Read [embedding/models.py](embedding/models.py)

Line 61  `format={`

Line 101  `ids = result.get("ids")`

The format setting requests machine-readable output. The parser reads message content and extracts ids. Validation checks type, count and range afterward.

**Dry run**  A message containing {"ids":[2]} with two options selects the second. Invalid JSON produces no answer. A transport failure may be retried, then reported as 502.

**Design choice and common mistake**  Low temperature reduces randomness but cannot guarantee factuality. Streaming would complicate validation before display.

**Viva · Why use a timeout?**  An unavailable dependency should not occupy a request indefinitely.

## Module 15 · Complete RAG pipeline

A pipeline passes one stage’s output into the next. The question is screened, embedded, ranked and combined with evidence. The proposed answer is checked against the selected records.

### Read [api/main.py](api/main.py)

Line 117  `if query != "?" and not models.suspicious(query):`

Line 129  `citations = [`

The guard blocks known attack patterns. The citation comprehension copies trusted metadata from each selected hit.

**Dry run**  Ask when to report a suspected data breach. The compliance chunk ranks first. Its selected quote supplies 24 hours and compliance.txt.

**Design choice and common mistake**  If answers are wrong, inspect retrieval before changing the prompt. A model cannot select a missing passage.

**Viva · How do you isolate a retrieval issue?**  Call Index.retrieve with the question and check whether the labeled file appears.

## Module 16 · Citations and hallucination prevention

A citation links a claim to inspectable evidence. Hallucination is an unsupported claim. The server rejects unknown IDs and new numeric quantities. It expands a bare fragment like 20 to the matching source sentence when unique. A second model judgment helps reject unsupported claims but can still miss errors.

### Read [embedding/models.py](embedding/models.py)

Line 105  `or len(ids) > 3`

Line 109  `selected = [choices[i - 1] for i in sorted(set(ids))]`

The length check rejects overlong selections. The selection line deduplicates IDs, orders them and converts one-based IDs to zero-based indexes.

**Dry run**  Two candidates and ids [2,2] yield one excerpt. ID 3 is rejected. Boolean true is rejected even though Python treats bool as a subtype of int.

**Design choice and common mistake**  A real filename alone proves little. Check the quote and whether it answers the question. Free paraphrasing needs stronger claim verification.

**Viva · Can exact quotes be misleading?**  Yes. The selected policy may apply to another group or be outdated.

## Module 17 · Incremental sync and caching

Incremental processing reuses work when a document stamp matches. A second cache maps exact chunk text to stored embeddings. A new snapshot represents the complete current listing.

### Read [search/index.py](search/index.py)

Line 62  `if old and old["stamp"] == stamp:`

Line 97  `temp.replace(self.path)`

The first check skips reading unchanged files. The second publishes a complete temporary file under the stable path after successful processing.

**Dry run**  Start with A and B. Rename A with the same text, remove B and add C. A reuses its vector, B disappears and only new text from C needs inference.

**Design choice and common mistake**  A filename is a poor identity because names repeat and change. Full listing is simple but a change feed would reduce metadata requests.

**Viva · Is the FAISS update incremental?**  Ingestion and embeddings are incremental. Changed snapshots rebuild the flat index.

## Module 18 · Asynchronous programming

An event loop schedules coroutines while they wait. Blocking HTTP and parsing inside the event loop would delay unrelated requests. A worker thread performs sync.

### Read [api/main.py](api/main.py)

Line 80  `async with lock:`

Line 90  `result = await asyncio.to_thread(run)`

The lock admits one sync. The await suspends that coroutine while the worker runs. The HTTP caller waits for completion.

**Dry run**  During a long sync, poll /sync-status. Another sync gets 409. An ask can use the previous snapshot until publication.

**Design choice and common mistake**  A thread is not a durable background job. A process crash interrupts work. Multiple servers require coordinated writers.

**Viva · Why is ask declared with def?**  FastAPI can run blocking synchronous handlers in its thread pool.

## Module 19 · Frontend integration

The page sends JSON to the same host and renders the returned answer. A browser session displays earlier messages while the API receives independent questions.

### Read [api/index.html](api/index.html)

Line 20  `const res=await fetch('/'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})`

Line 55  `const r=await api('ask',{query,demo:mode.value==='true',doc_id:filter})`

The fetch wrapper chooses a method and parses the response. The ask call includes the current question, collection and document filter.

**Dry run**  Choose Sample policies, click refunds.txt, ask about refunds and expand the citation. Select the file again to clear the filter.

**Design choice and common mistake**  Use textContent for untrusted names and quotes. A framework could help with larger state, but this page needs no build step.

**Viva · Why send doc_id?**  Two files can share a name. The ID narrows retrieval to one.

## Module 20 · Testing and evaluation

Unit tests isolate logic. Integration tests check components together. Evaluation measures output quality against labeled examples.

### Read [evaluate.py](evaluate.py)

Line 38  `names = [r["file_name"] for r in store(True).retrieve(q)]`

Line 42  `elapsed = perf_counter() - start`

The names list records retrieval order. Elapsed time covers the subsequent API call. The separate search probe is outside that timer.

**Dry run**  For ranks 1, 2 and missing, Recall@4 = 2/3 and MRR@4 = (1+0.5+0)/3 = 0.5. Compare with results.jsonl.

**Design choice and common mistake**  A tiny tuned set may overestimate quality. Mocks cannot verify Google permissions. Add fresh questions and hard negatives.

**Viva · Can retrieval be perfect while answers fail?**  Yes. The first refund experiments retrieved the right source but returned extra or incomplete steps.

## Module 21 · Docker and deployment

An image bundles Python, native libraries and source. A container runs the image. Compose mounts persistent storage and routes traffic to the service.

### Read [Dockerfile](Dockerfile)

Line 12  `USER rag`

Line 14  `CMD ["uvicorn","api.main:app","--host","0.0.0.0"]`

USER selects an unprivileged account. CMD launches Uvicorn on the container interface. Compose publishes only the host loopback port.

**Dry run**  Sync six samples, run docker compose restart and ask again. The named volume supplies JSON to reconstruct FAISS. This workflow was tested.

**Design choice and common mistake**  Inside a container localhost refers to that container. Use host.docker.internal for host Ollama on Docker Desktop. Keep secrets outside images.

**Viva · What survives container replacement?**  The mounted volume and external credentials survive independently of the container.

## Module 22 · Security, scalability and optimization

Least privilege limits what credentials can do. Bounded retries reduce transient failures. Capacity planning estimates the work and memory required before growth.

### Read [connectors/drive.py](connectors/drive.py)

Line 24  `scopes=["https://www.googleapis.com/auth/drive.readonly"],`

Line 35  `allowed_methods={"GET"},`

The scope requests read access. The retry adapter limits status retries to GET operations. The application still needs user authorization before public use.

**Dry run**  One million files at ten chunks each and 768 float32 coordinates need 10,000,000 × 768 × 4 = 30.72 GB for one raw vector copy. JSON and Python need additional memory.

**Design choice and common mistake**  Protect snapshots like original files. Add per-user ACL filters, approximate indexes, queues and resource limits before scaling.

**Viva · Why is a read-only key insufficient protection?**  It may still read sensitive documents and the local API does not authenticate its callers.

## Module 23 · End-to-end execution

Follow one record through both paths. A file is identified, fetched, cleaned and represented numerically. At question time a matching number leads back to the stored text.

### Read [search/index.py](search/index.py)

Line 66  `raw = client.read(f)`

Line 38  `index.add(matrix)`

The reader obtains bytes for changed files. The add call gives the matrix to FAISS. Rows retain the original ID, page, source, name and text.

**Dry run**  Imagine Drive ID X with a refund PDF on page 2. After sync, ask with doc_id X. A matching vector points to the chunk. Llama selects it. The browser displays its quote, filename and page 2. This Drive example is hypothetical.

**Design choice and common mistake**  Check that matrix and row order remain aligned. Sorting one independently can attach the wrong citation. Trace the sample request in API_DOCUMENTATION.md.

**Viva · What happens after restart?**  The constructor loads the JSON snapshot and rebuilds the matrix before accepting questions.

## Module 24 · Interview and viva practice

A defensible demo connects claims to reproducible observations. Separate retrieval success, answer completeness and source correctness. State what you actually exercised.

### Read [evaluate.py](evaluate.py)

Line 57  `positive = [r for r in records if r["expected"]]`

Line 58  `cited = [r for r in records if r["sources"]]`

The first subset defines the positive retrieval denominator. The second defines the answered-source denominator. Mixing them can misreport quality.

**Dry run**  Explain thirteen factual cases and six abstentions. Show the original refund failure, the relative cutoff and the change to short passages. Then show the live local demo.

**Design choice and common mistake**  Avoid promising production accuracy from nineteen examples. Disclose mocked Drive testing and explain how to complete the live check.

**Viva · What would you do next?**  Verify real Drive edit and deletion behavior, evaluate unseen questions and enforce per-user authorization before shared use.
