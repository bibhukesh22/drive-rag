# Setup and troubleshooting

Use the directory containing this file as your working directory. On this Mac the Docker app uses port 8000. Run only one instance per storage directory.

## Python path

Python 3.12 was used for the verified native run. In this workspace activate the existing environment with `source .venv/bin/activate`. For a fresh checkout with Python 3.12 installed, use the following.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install pytest
python -m pip check
python -m pytest -q
ollama list
python evaluate.py
python -m uvicorn api.main:app --host 127.0.0.1 --port 8001
```

Start Ollama in its app or via `ollama serve` if offline. Pull both models as in README. Open http://127.0.0.1:8001 and sync. In VS Code choose the interpreter under drive-rag/.venv/bin/python. Virtual environments contain absolute paths. Recreate them when moving a checkout.

The reported FastAPI error was reproduced when DNS failed for pypi.org. With network access the original range installed FastAPI 0.170.1. This does not establish the cause of every earlier terminal failure. Inspect warnings before the last line. Check `python -V`, `python -m pip --version`, `python -m pip index versions fastapi` and your approved proxy or package index. Retry after restoring network access. Avoid disabling TLS. Native FAISS and NumPy wheels also depend on Python version and architecture.

## Google Drive

1. In Google Cloud select a project, enable Google Drive API and create a dedicated service account. It needs no project-wide administrator role. If your organization permits JSON keys, download one privately.
2. Create a private folder in My Drive. Share it with the service account email as Viewer. Put a small text PDF, a Google Doc and a UTF-8 TXT file directly inside. Use non-sensitive test content.
3. Create `credentials` locally, place the downloaded key at `credentials/key.json` and restrict access to the account running the application. For containers the non-root rag user must have read access. Keep the mount read-only. Never paste or commit the key.
4. On first setup run `cp -n .env.example .env`. Set DRIVE_FOLDER_ID to just the ID after /folders/ in the URL. For native use GOOGLE_APPLICATION_CREDENTIALS points to credentials/key.json. Compose mounts this directory at /run/credentials. Restart the native server or run `docker compose up -d --build --force-recreate`.
5. POST /sync-drive. Inspect /documents and ask without demo. Sync again to check reuse. Edit a fact, resync and confirm the new answer. Move a test file outside the folder and resync to confirm removal. These steps are the outstanding live acceptance test.

A 502 during sync can indicate missing config, denied sharing, missing API enablement, export errors or an unreachable model. Look at the error class in the server log. An empty successful listing replaces the previous collection. A failed listing preserves it. Stop serving old data immediately if permissions change.

## Docker Desktop

Use README commands. The model server runs on the host. The container reaches it through host.docker.internal. Keep Ollama private. The named volume persists across `docker compose down`. Use `docker compose logs --tail 30` to debug. Restart with `docker compose up -d`. Source or sample changes require rebuilding. For Linux add an appropriate host gateway or use the native installation. No public deployment is configured.
