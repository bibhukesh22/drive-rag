# Folio interview practice

## Introduction

Folio searches a designated collection of company documents and returns concise answers with traceable sources. The central design question is how to keep answers current, relevant and verifiable on a laptop.

## Two-minute explanation

“Imagine someone asks how to get a refund. A language model may know typical refund policies, but this employee needs the exact company rule. Folio separates finding evidence from deciding which evidence answers the question.

A FastAPI sync endpoint lists the files in a shared Drive folder with a read-only service account. It exports Docs, downloads PDFs and text files, and turns them into chunks with identifiers and page information. Unchanged files skip processing. New text becomes vectors using Nomic through local Ollama. FAISS provides exact vector search, and a JSON snapshot lets me recover the index after a restart.

For each question I combine semantic similarity with keyword overlap. Llama 3.2 drafts an answer and selects numbered passages. The server checks IDs and quantities, requests a second support judgment and returns the stored quotes, so the user can inspect the source. If the evidence is missing the application can abstain.

One test exposed a useful distinction between ranking and answering. The correct file ranked first, yet an unrelated travel instruction appeared. Tightening the candidate range helped, then keeping short procedures together preserved the order-number requirement. All nineteen local checks passed after tuning. Drive calls were mocked, so the next acceptance step is a real shared folder with an edit and deletion. Before a shared deployment I would also add authorization and evaluate unseen policies.”

## Five-minute technical walkthrough and demo script

|Time|Show|Explain and demonstrate|
|---|---|---|
|0–1 min|README diagram and samples/refunds.txt|Identify the user, the exact expected rule and how a wrong but plausible answer would cause harm. Explain the two paths.|
|1–2 min|connectors/drive.py and processing/text.py|Trace a Google Doc export and a paginated list. Explain why the stable ID matters. Contrast PDF page numbers with plain text. Draw a 180-word window moving 150 words. State that live Google permissions are pending.|
|2–3 min|Sample policies and /stats?demo=true|Click sync twice. Point out the reused count. Show Index.sync and the temporary snapshot. Explain why a failed listing cannot be interpreted as deletion.|
|3–4 min|Browser and /docs|Ask the refund question, expand refunds.txt, then filter to compliance and ask about breach reporting. Explain unit normalization, hybrid score, numbered selections and the server-side citation check. Clear the filter.|
|4–5 min|results.jsonl and EVALUATION.md|Ask about a dental premium. Explain abstention, show the measured cases and discuss the refund failure. Close with live Drive verification, held-out testing and authorization. If Ollama is unavailable, label the saved records as a previous run.|

## Technology choices, challenges and complexity

FastAPI unifies validation, routing and API documentation. The Google authentication library handles credentials while direct HTTP keeps pagination visible. FAISS avoids operating a search cluster for a small folder. Local Ollama keeps sample inference on the machine. A second support check costs extra inference time and reduces the risk of unsupported paraphrases. A flat snapshot trades cheap recovery logic for expensive full rewrites.

For F files, N chunks, d coordinates and W words, listing is O(F). Changed text extraction depends on file size. Embedding cost depends on model and token length. A rebuilt matrix takes O(Nd) time and space. Additional text and metadata cost O(W + F + N). The current query scans vectors and tokens, then sorts survivors, costing O(Nd + W + N log N) plus inference. Filtered searches may allocate another matrix. During updates old and new copies coexist.

## Scaling and deployment

At one million documents, estimate chunks and bytes before choosing infrastructure. Ten chunks per file at 768 dimensions occupy about 30.72 GB for one float32 matrix alone. Partition by tenant, persist versioned chunks and ACLs in durable storage, use idempotent jobs and a Drive change cursor with periodic reconciliation. Benchmark approximate vector retrieval plus an inverted keyword index. Measure Recall@K against exact search on a sample. Use separate ingestion and serving capacity, bounded model queues, per-user quotas, encrypted storage, secret rotation and audit logs. Block stale permissions before retrieval. Monitor sync lag, failed documents, p95 latency, source accuracy and abstentions. Stage new embedding versions in parallel and switch only after validation.

## 50 technical questions and answers

1. **What makes this task successful?** A user can find the correct current rule and inspect its source, or learn that evidence is missing.

2. **Where does company knowledge live?** The stored chunks provide evidence. The model supplies language understanding.

3. **Why separate read and write paths?** Embedding every file on each question would repeat costly work and increase latency.

4. **Why use python -m pip?** It uses the pip associated with the interpreter you selected.

5. **How would you add another file source?** Implement files and read, provide a separate source and snapshot, then register a route and tests.

6. **What does 422 mean here?** The submitted input failed request validation.

7. **Does the read-only scope grant access to every folder?** No. The service account still needs access to the actual resources.

8. **Why check incompleteSearch?** A partial listing is unsafe evidence for deletion.

9. **Why prefer sentence endings?** A complete sentence often preserves a condition and its consequence together.

10. **Why batch requests?** Several texts share one HTTP and inference setup cost.

11. **Why normalize both sides?** It makes the dot product equal to cosine and keeps relevance thresholds comparable.

12. **Why can top_k=4 return one hit?** Thresholds, filters and duplicate removal can leave fewer than four passages.

13. **Why ask for IDs instead of unrestricted text?** A small output space lets the server verify each selection against known evidence.

14. **Why use a timeout?** An unavailable dependency should not occupy a request indefinitely.

15. **How do you isolate a retrieval issue?** Call Index.retrieve with the question and check whether the labeled file appears.

16. **Can exact quotes be misleading?** Yes. The selected policy may apply to another group or be outdated.

17. **Is the FAISS update incremental?** Ingestion and embeddings are incremental. Changed snapshots rebuild the flat index.

18. **Why is ask declared with def?** FastAPI can run blocking synchronous handlers in its thread pool.

19. **Why send doc_id?** Two files can share a name. The ID narrows retrieval to one.

20. **Can retrieval be perfect while answers fail?** Yes. The first refund experiments retrieved the right source but returned extra or incomplete steps.

21. **What survives container replacement?** The mounted volume and external credentials survive independently of the container.

22. **Why is a read-only key insufficient protection?** It may still read sensitive documents and the local API does not authenticate its callers.

23. **What happens after restart?** The constructor loads the JSON snapshot and rebuilds the matrix before accepting questions.

24. **What would you do next?** Verify real Drive edit and deletion behavior, evaluate unseen questions and enforce per-user authorization before shared use.

25. **How does a Drive ID differ from a version?** The ID identifies the file across edits. The version signals that the same file changed.

26. **What does a missing ID mean after a successful full listing?** The file is no longer in the supported visible set. It could be moved, trashed or inaccessible.

27. **How does duplicate prevention work?** A dictionary collapses repeated file IDs. Text caching avoids redundant embeddings and retrieval suppresses identical chunks.

28. **Why keep duplicate text under separate file IDs?** Each copy has independent provenance and can be changed or removed separately.

29. **What happens to an unreadable replacement?** It is reported as invalid and excluded so the previous version does not masquerade as current.

30. **What if Google times out halfway through download?** A failed transport after retries aborts publication and preserves the prior snapshot.

31. **Why reject truncated embedding inputs?** A vector for partial text could be incorrectly paired with the full quoted passage.

32. **Why use float32?** It is the representation used here for FAISS and uses four bytes per coordinate.

33. **What is the range of cosine similarity?** For nonzero real vectors it lies between minus one and one.

34. **What is an inverted index?** It maps each term to matching documents so sparse retrieval can skip unrelated text.

35. **How is the keyword score different from BM25?** It counts the fraction of distinct query terms present. BM25 also accounts for corpus rarity, term frequency and length.

36. **How would you choose k?** Sweep candidate counts on unseen questions and compare recall, noise, latency and prompt size.

37. **When might a cross-encoder help?** If relevant candidates arrive but are poorly ordered, scoring question and passage together may improve ordering at added inference cost.

38. **What is a false abstention?** The system declines a question for which suitable evidence exists.

39. **How would you test indirect injection?** Put malicious instructions beside real facts in a controlled document. Verify that answers stay relevant and no instructions trigger actions.

40. **What does a 409 response signify?** A sync already owns the writer lock. Check status before retrying.

41. **What does liveness miss?** A running process may still lack valid Drive credentials, a reachable model or useful indexed data.

42. **Why not store only vectors?** Users need readable evidence. Vector coordinates cannot reliably reconstruct the exact original passage.

43. **What does atomic replacement guarantee?** Readers opening the final path see the previous or replacement file. It does not coordinate competing writers or guarantee disk durability.

44. **When could the embedding cache become stale?** An embedding model tag could point to different weights. Use immutable versions or rebuild the snapshot.

45. **How would you handle scanned PDFs?** Detect pages with no usable text, run OCR with page tracking and review low-confidence results before indexing.

46. **Why can high Recall@4 coexist with low MRR?** Many correct results may appear fourth. Each counts as a hit but contributes only 0.25 to reciprocal rank.

47. **How would you evaluate grounding beyond quote matching?** Have reviewers label whether each claim is supported, current, applicable and complete for the question.

48. **Why avoid public exposure of the current API?** Any reachable client can read indexed documents and trigger expensive work without authentication.

49. **What is the main limitation of file-name filtering?** Names need not be unique. Use the stable document ID for precise selection.

50. **How would you handle conflicting versions across different policies?** Preserve authority and effective dates, identify conflicts, present both sources and abstain from choosing without an explicit precedence rule.
