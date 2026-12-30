# HTTP reference

Base URL http://127.0.0.1:8000 for Compose. Use application/json for questions. Swagger is at /docs and the machine-readable schema is at /openapi.json.

|Method and path|Input|Result|
|---|---|---|
|POST /sync-drive|No body|Synchronize configured folder and wait for completion|
|POST /sync-demo|No body|Synchronize samples in a separate snapshot|
|POST /ask|Question object|Answer, unique source names and detailed citations|
|GET /documents|Optional demo=true|Array of doc_id, file_name and chunks|
|GET /stats|Optional demo=true|Document and chunk counts|
|GET /health|None|Process liveness only|
|GET /sync-status|None|Global state idle, running, complete or failed, and processed file counter including the current file|
|GET /|None|Browser interface|

Question fields are query (required, trimmed, 1–1500 characters), demo (default false), top_k (1–10, default 4), doc_id and file_name (optional exact matches combined with AND). Use doc_id to distinguish repeated names. Optional previous_doc_id supplies a document hint for pronoun follow-ups. Explicit filters take precedence. The browser clears the hint on a filter or collection change.

```sh
curl -X POST http://127.0.0.1:8000/sync-drive
curl http://127.0.0.1:8000/ask -H 'Content-Type: application/json' -d '{"query":"What are our company policies on compliance?"}'
curl 'http://127.0.0.1:8000/documents?demo=true'
```

Observed first Docker sample sync and subsequent query after restart

```json
{"documents":6,"chunks":6,"reused":0,"removed":0,"empty":[],"invalid":[]}
```

```json
{"answer":"We allow customers to request a refund within 14 days of purchase by emailing support with their order number.","sources":["refunds.txt"],"citations":[{"doc_id":"refunds.txt","file_name":"refunds.txt","page":null,"source":"local","quote":"Our refund policy allows customers to request a refund within 14 days of purchase. Email support with your order number."}]}
```

PDF pages are one-based. Other formats return null. An unanswered question returns HTTP 200, an explicit missing-information message and empty arrays. A concurrent sync returns 409. Invalid questions return 422. Dependency or sync errors return 502 with detail. A successful sync may list invalid or empty filenames. Removed counts previously indexed IDs absent in the next snapshot.

## OAuth selection

GET /drive-picker serves the selection page. GET /drive-config returns only the optional public client_id. POST /sync-drive without a body keeps the service-account workflow. Alternatively send an Authorization Bearer access token with Drive read scope and a JSON body such as `{"ids":["fileIdA","fileIdB"]}`. Supply the complete desired collection, 1 to 100 IDs. Metadata is fetched from Google. A missing token for this mode returns 401. Do not log or commit tokens.

### Hosted mode

When /drive-config returns browser_index=true, the public API serves sample data with demo=true. Drive sync accepts one selected ID per request and returns passages for browser persistence. No Drive index is saved on the server. GET /stats and /documents without demo=true cannot see browser data. The hosted UI queries the browser snapshot directly. Local Docker keeps the original full API behavior.
