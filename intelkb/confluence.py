"""Bulk Confluence ingestion over the REST API (Server/Data Center or Cloud).

Only pages whose version changed since the last run are returned, so nightly runs are cheap.
Attachments (docx, pptx, pdf, ...) are downloaded to a temp folder and routed like files.
"""
from __future__ import annotations

import email.utils
import random
import tempfile
import time
from pathlib import Path
from typing import Iterator

import httpx

from .config import Settings
from .parsers import SUPPORTED


RETRY_STATUS = {429, 500, 502, 503, 504}


class Confluence:
    def __init__(self, s: Settings):
        c = s["confluence"]
        self.base = c["base_url"].rstrip("/")
        self.cloud = c.get("api_flavor") == "cloud"
        tok = s.secret("confluence.token_env")
        self.headers = {"Authorization": f"Bearer {tok}"} if tok else {}
        self.api = f"{self.base}/wiki/rest/api" if self.cloud else f"{self.base}/rest/api"
        # retries with exponential backoff (429, 5xx, timeouts, dropped connections); 0 = off
        self.retries = max(0, int(c.get("retries", 4)))
        self.backoff_s = float(c.get("retry_backoff_s", 2.0))
        self.backoff_max_s = float(c.get("retry_max_s", 60.0))
        self.timeout_s = float(c.get("timeout_s", 120))
        self.sleep = time.sleep                     # tests replace it

    def _wait(self, attempt: int, r: httpx.Response | None) -> float:
        """Seconds before the next try: Retry-After when the server sends it, else 2^n backoff with jitter."""
        if r is not None and r.headers.get("Retry-After"):
            v = r.headers["Retry-After"].strip()
            try:
                return min(self.backoff_max_s, max(0.0, float(v)))
            except ValueError:
                try:
                    when = email.utils.parsedate_to_datetime(v).timestamp()
                    return min(self.backoff_max_s, max(0.0, when - time.time()))
                except (TypeError, ValueError):
                    pass
        base = min(self.backoff_max_s, self.backoff_s * (2 ** attempt))
        return base * (0.5 + random.random() / 2)

    def _request(self, url: str, timeout: float | None = None, **kw) -> httpx.Response:
        """GET with retries. Retries 429, 500, 502, 503, 504, timeouts and connection errors;
        other errors (401, 403, 404) fail at once."""
        for attempt in range(self.retries + 1):
            r = None
            try:
                r = httpx.get(url, headers=self.headers, timeout=timeout or self.timeout_s, **kw)
                if r.status_code not in RETRY_STATUS:
                    return r
            except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError):
                if attempt >= self.retries:
                    raise
            if attempt >= self.retries:
                return r
            self.sleep(self._wait(attempt, r))
        raise AssertionError("unreachable")

    def _get(self, url: str, **params) -> dict:
        r = self._request(url, params=params)
        r.raise_for_status()
        return r.json()

    def pages(self, space: str, since: str | None = None) -> Iterator[dict]:
        """Yield {page_id, title, version, url, html, space, updated} for pages in a space."""
        cql = f'space = "{space}" and type = page'
        if since:
            cql += f' and lastmodified >= "{since}"'
        start = 0
        while True:
            js = self._get(f"{self.api}/content/search", cql=cql, start=start, limit=50,
                           expand="body.storage,version,space")
            for p in js.get("results", []):
                yield self._page(p, space)
            if js.get("size", 0) < 50:
                break
            start += 50

    def _page(self, p: dict, space: str) -> dict:
        return {"page_id": str(p["id"]), "title": p["title"], "version": p["version"]["number"],
                "updated": p["version"].get("when"), "space": space,
                "url": self.base + (p.get("_links", {}).get("webui") or f"/pages/viewpage.action?pageId={p['id']}"),
                "html": p.get("body", {}).get("storage", {}).get("value", "")}

    def page(self, page_id: str, space: str) -> dict | None:
        """One page by id (retrying a page whose processing failed). None when it is gone."""
        try:
            js = self._get(f"{self.api}/content/{page_id}", expand="body.storage,version,space")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            raise
        return self._page(js, space)

    def attachments(self, page_id: str) -> Iterator[tuple[dict, Path]]:
        js = self._get(f"{self.api}/content/{page_id}/child/attachment", limit=100, expand="version")
        tmp = Path(tempfile.mkdtemp(prefix="intelkb-att-"))
        for a in js.get("results", []):
            name = a["title"]
            if Path(name).suffix.lower() not in SUPPORTED:
                continue
            link = self.base + (("/wiki" if self.cloud else "") + a["_links"]["download"])
            r = self._request(link, timeout=max(300.0, self.timeout_s), follow_redirects=True)
            if r.status_code in RETRY_STATUS:
                r.raise_for_status()                # still failing after retries: the page is retried next run
            if r.status_code != 200:
                continue                            # gone or not allowed: skip this attachment
            p = tmp / name
            p.write_bytes(r.content)
            yield {"attachment_id": str(a["id"]), "title": name, "version": a.get("version", {}).get("number", 1),
                   "url": link, "page_id": page_id}, p
