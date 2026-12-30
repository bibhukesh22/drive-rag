# Local evaluation

Run `python -m pytest -q` offline and `python evaluate.py` with Ollama running. The latter updates the local sample snapshot and rewrites results.jsonl. Use only fictional samples in published runs.

|Evidence|Observed result|
|---|---|
|34 pytest cases|All passed. Google and model calls mocked. Real PDF parsing, NumPy normalization, FAISS, FastAPI validation and temporary disk storage. One Starlette TestClient deprecation warning.|
|Live Ollama, six local text policies|19/19 checks passed. Thirteen factual questions including formatting variants, five absent facts and one direct injection.|
|Top-1, Recall@4, MRR@4|1.00 each on the thirteen positive questions with one labeled source each|
|Exact source list on answered cases|13/13|
|Median /ask time|0.794 seconds in a warm in-process run across all 19 cases|
|Chrome via smoke.cjs|1280 and 390 px widths. Synced samples, filtered refunds, asked a question, expanded its citation and checked horizontal overflow, tested a filtered miss, cleared the filter and verified both leave variants.|
|Docker Desktop|Built, synced six samples, restarted and answered from the volume.|
|Live Google Drive|Pending. No credentials or real folder used.|

The [raw records](results.jsonl) contain every question, expected file, rank, pass flag, duration, answer and citations. Rank zero means missing. Recall counts hits in the top four. MRR averages reciprocal rank with misses worth zero. A positive case requires its expected phrase and the exact source list. Negatives require no sources. The timing excludes the separate ranking probe, which warms the model. Browser reproduction requires Node with Playwright resolvable and Chrome installed. Start native Uvicorn on port 8765 then run `node smoke.cjs`.

The original pass included an unrelated travel receipt in a refund answer. A relative score cutoff removed it, but sentence selection then missed the required order number. Keeping short steps together recovered it. These are development-set results after tuning. Six short files cannot establish general performance. Exact quote matching measures text provenance only. It cannot establish relevance, completeness or factual truth. Add a blind set with distractors, conflicting policies, paraphrases, indirect injections and multi-page PDFs. Compare dense-only and hybrid settings, collect p95 latency and have reviewers score claim support.

A separate substring check against the original six TXT files matched all 13 returned quotes to their cited files.

The three leave variants gave identical answers. These variants reuse one underlying fact. The second model check is a safeguard, not an independent proof of factuality. These results cover sample policies only.

The OAuth selection endpoint was tested with mocked Google downloads, including invalid IDs, duplicate selection and rollback. picker-smoke.cjs simulates Google consent and file listing in Chrome. Real Google sign-in remains unverified.

## Private PDF regression check

Replayed nine requests through the running local Docker API against a previously synced PDF snapshot. Six supported queries returned the expected text, including both items across a chunk boundary and equivalent ordinal formats. Every quote matched a normalized page span. Two absent facts and one instruction override returned no sources. The original PDF, private prompts, outputs and index are excluded. No fresh download or re-extraction of that private file was performed during this run. These checks are development examples, not a general accuracy guarantee.
