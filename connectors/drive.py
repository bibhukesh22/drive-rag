import os
import re
from pathlib import Path

from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE = "https://www.googleapis.com/drive/v3/files"
DOC = "application/vnd.google-apps.document"


class Drive:
    source = "gdrive"

    def __init__(self):
        folder = os.getenv("DRIVE_FOLDER_ID", "")
        if not re.fullmatch(r"[\w-]+", folder):
            raise ValueError("Set DRIVE_FOLDER_ID to the folder ID")
        self.folder = folder
        credentials = Credentials.from_service_account_file(
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"],
            scopes=["https://www.googleapis.com/auth/drive.readonly"],
        )
        self.session = AuthorizedSession(credentials)

        self.session.mount(
            "https://",
            HTTPAdapter(
                max_retries=Retry(
                    total=3,
                    backoff_factor=0.5,
                    status_forcelist=[429, 500, 502, 503, 504],
                    allowed_methods={"GET"},
                )
            ),
        )

    def get(self, path="", **params):
        result = self.session.get(BASE + path, params=params, timeout=45)
        result.raise_for_status()
        return result

    def files(self):
        token = None
        while True:
            page = self.get(
                q=f"'{self.folder}' in parents and trashed=false",
                fields="nextPageToken,incompleteSearch,files(id,name,mimeType,version)",
                pageToken=token,
                pageSize=100,
            ).json()
            if page.get("incompleteSearch"):
                raise RuntimeError("Incomplete Drive listing")
            for item in page["files"]:
                if item["mimeType"] in (DOC, "text/plain", "application/pdf"):
                    yield item
            token = page.get("nextPageToken")
            if not token:
                break

    def read(self, item):
        path = "/" + item["id"]
        if item["mimeType"] == DOC:
            return self.get(path + "/export", mimeType="text/plain").content
        return self.get(path, alt="media").content


class Samples:
    source = "local"

    def files(self):
        for path in sorted(Path("samples").iterdir()):
            if path.suffix in (".txt", ".pdf"):
                yield dict(
                    id=path.name,
                    name=path.name,
                    version=str(path.stat().st_mtime_ns),
                    mimeType="application/pdf"
                    if path.suffix == ".pdf"
                    else "text/plain",
                )

    def read(self, item):
        return (Path("samples") / item["name"]).read_bytes()


class SelectedDrive(Drive):
    """Fetch metadata from Google for the user's explicit selection."""

    def __init__(self, token, ids):
        from google.oauth2.credentials import Credentials as UserCredentials

        self.ids = list(dict.fromkeys(ids))
        self.session = AuthorizedSession(UserCredentials(token), max_refresh_attempts=0)
        self.session.mount(
            "https://",
            HTTPAdapter(
                max_retries=Retry(
                    total=3,
                    backoff_factor=0.5,
                    status_forcelist=[429, 500, 502, 503, 504],
                    allowed_methods={"GET"},
                )
            ),
        )

    def files(self):
        for file_id in self.ids:
            item = self.get(
                "/" + file_id, fields="id,name,mimeType,version,trashed"
            ).json()
            if item["id"] != file_id:
                raise ValueError("Unexpected Drive file")
            if not item["trashed"] and item["mimeType"] in (
                DOC,
                "application/pdf",
                "text/plain",
            ):
                yield item
