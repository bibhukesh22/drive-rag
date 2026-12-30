# Folio · Google Drive policy Q&A

**[Open Folio on Vercel](https://drive-rag-eight.vercel.app/)** · **[Watch the demo video](https://drive.google.com/file/d/1H8afUzXbSO1E0TNvkc3F5Vmm7HSKaRbr/view?usp=sharing)**

The hosted demo includes six searchable policies. Try “What is our refund policy?” or use **Import TXT** to test your own file. Vercel uses cited keyword excerpts and a browser-specific index. The local Docker version uses Ollama and FAISS. Use non-sensitive test files on the public demo.

A single-user FastAPI application for the Highwatch AI assignment. Sync a folder, ask a question and inspect the exact passage behind the answer. The six fictional sample policies work without Google credentials.

```mermaid
flowchart LR
  D[Drive or samples] --> P[Extract and chunk] --> E[Nomic via Ollama] --> S[JSON snapshot and FAISS]
  Q[Browser or POST /ask] --> R[Hybrid retrieval]
  S --> R --> L[Llama 3.2 answer and evidence check] --> A[Verified answer and citations]
```

## Run on a Mac

Start Ollama and Docker Desktop, then run from this directory.

```sh
ollama pull nomic-embed-text
ollama pull llama3.2
docker compose up --build -d
curl -X POST http://127.0.0.1:8000/sync-demo
curl http://127.0.0.1:8000/ask -H 'Content-Type: application/json' -d '{"query":"What is our refund policy?","demo":true}'
```

Open [Folio](http://127.0.0.1:8000) or [Swagger](http://127.0.0.1:8000/docs). Choose Sample policies, sync and ask. The observed answer was “We allow customers to request a refund within 14 days of purchase by emailing support with their order number.” Source `refunds.txt`. See [all measured outputs](results.jsonl).

For interactive selection open [Connect Google Drive](http://localhost:8000/drive-picker). Follow the [OAuth setup](SETUP.md#choose-drive-files-with-google-sign-in). This option shares the same local Drive index as folder sync.

For Drive, enable the Drive API, put a service account key in `credentials/key.json`, share a dedicated folder as Viewer with its service account, set DRIVE_FOLDER_ID in .env and recreate the container. Choose Google Drive and sync. [Full setup and native Python](SETUP.md).

**Local use only.** Anyone who can reach the API can query the entire indexed collection. Local Google sign-in and selected-file sync have been exercised. Service-account sync still needs live verification. Docker and native runs use separate storage. Never upload keys, snapshots or confidential samples.

[Architecture](ARCHITECTURE.md) · [HTTP reference](API_DOCUMENTATION.md) · [Evaluation](EVALUATION.md) · [Compliance](COMPLIANCE.md) · [Learning guide](LEARNING_GUIDE.md) · [Interview practice](INTERVIEW_PREPARATION.md)
