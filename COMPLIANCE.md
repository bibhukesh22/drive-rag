# Assignment review

|PDF criterion|Implementation and verification|
|---|---|
|Drive access, supported files and POST /sync-drive|Read-only OAuth selection or service account, paginated listing, Docs export, TXT and PDF downloads. Mocked protocol and endpoint tests. Live folder still pending.|
|Process and store documents|Normalized extracted text stored by ID with filename, source and optional page. Real generated two-page PDF tested. Originals stay in Drive.|
|Embeddings and storage|Batched nomic-embed-text, JSON persistence and FAISS. Real local inference and Docker restart tested.|
|POST /ask and grounded output|Query embedding, hybrid ranking and Llama-generated answers with verified source IDs, answer plus sources and citations. Local workflow verified.|
|Modular architecture|connectors, processing, embedding, search and api packages. Swagger and typed answer models.|
|Exceptional criteria|Version-based reuse, chunk cache, exact filters, async sync worker. Tests cover edits, deletion, duplicate IDs, rollback and cache reuse. Full listing and selective ingestion with full FAISS rebuild on changes.|
|Deliverables|Local Git repository, README, Mermaid design, example inputs and recorded results, Docker, learning and interview guides. Public GitHub repository and [Vercel deployment](https://drive-rag-eight.vercel.app/).|
|Additional review|Checked Git exclusions, localhost port binding, non-root image, conservative source validation and mobile workflow. UI uses plain JavaScript. Follow-ups use the last single cited document ID. No learned reranker.|

Before submitting, complete the live acceptance test in SETUP.md and review the file list. Publish only after explicit authorization. Redact private data from any new evaluation artifacts.
