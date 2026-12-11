from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import time
from typing import List, Optional
from urllib.parse import urljoin


@dataclass
class DiscoveredDocument:
    source_url: str
    document_url: str
    title: str
    issuing_authority: str
    document_format: str
    content_bytes: bytes = b""
    content_text: str = ""
    publication_date: Optional[datetime] = None
    detected_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def content_hash(self) -> str:
        payload = self.content_bytes if self.content_bytes else self.content_text.encode("utf-8")
        return hashlib.sha256(payload).hexdigest()


class BaseSourceConnector(ABC):
    """Abstract connector interface for official policy sources.
    Respects rate limits, retries, and never bypasses auth or CAPTCHAs.
    """

    def __init__(self, source_url: str, issuing_authority: str, timeout: int = 20, max_retries: int = 2):
        self.source_url = source_url
        self.issuing_authority = issuing_authority
        self.timeout = timeout
        self.max_retries = max_retries

    @abstractmethod
    def fetch_documents(self) -> List[DiscoveredDocument]:
        raise NotImplementedError

    def _http_get(self, url: str) -> bytes:
        import httpx

        last_exc: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout, follow_redirects=True, headers={
                    "User-Agent": "RuleWeaveAI-PolicyMonitor/1.0 (+https://ruleweave.ai/bot)"
                }) as client:
                    resp = client.get(url)
                    resp.raise_for_status()
                    return resp.content
            except Exception as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"Failed to fetch {url} after {self.max_retries + 1} attempts: {last_exc}")


class RSSSourceConnector(BaseSourceConnector):
    def fetch_documents(self) -> List[DiscoveredDocument]:
        import feedparser

        raw = self._http_get(self.source_url)
        feed = feedparser.parse(raw)
        docs: List[DiscoveredDocument] = []
        for entry in feed.entries[:25]:
            link = entry.get("link", self.source_url)
            title = entry.get("title", "Untitled Policy Notice")
            summary = entry.get("summary", "")
            docs.append(
                DiscoveredDocument(
                    source_url=self.source_url,
                    document_url=link,
                    title=title,
                    issuing_authority=self.issuing_authority,
                    document_format="pdf" if link.lower().endswith(".pdf") else "html",
                    content_text=f"{title}\n\n{summary}",
                )
            )
        return docs


class HTMLAnnouncementConnector(BaseSourceConnector):
    def fetch_documents(self) -> List[DiscoveredDocument]:
        from bs4 import BeautifulSoup

        raw = self._http_get(self.source_url)
        soup = BeautifulSoup(raw, "html.parser")
        docs: List[DiscoveredDocument] = []
        seen = set()
        for a in soup.find_all("a", href=True):
            href = urljoin(self.source_url, a["href"])
            text = a.get_text(strip=True)
            if href in seen or not text:
                continue
            if href.lower().endswith(".pdf") or any(k in text.lower() for k in ("policy", "notification", "circular", "scheme", "guideline")):
                seen.add(href)
                docs.append(
                    DiscoveredDocument(
                        source_url=self.source_url,
                        document_url=href,
                        title=text[:450],
                        issuing_authority=self.issuing_authority,
                        document_format="pdf" if href.lower().endswith(".pdf") else "html",
                        content_text=text,
                    )
                )
        return docs[:25]


class DirectPDFConnector(BaseSourceConnector):
    def fetch_documents(self) -> List[DiscoveredDocument]:
        raw = self._http_get(self.source_url)
        return [
            DiscoveredDocument(
                source_url=self.source_url,
                document_url=self.source_url,
                title=self.source_url.split("/")[-1] or "Official Policy PDF",
                issuing_authority=self.issuing_authority,
                document_format="pdf",
                content_bytes=raw,
            )
        ]


def get_connector(connector_type: str, source_url: str, issuing_authority: str) -> BaseSourceConnector:
    mapping = {
        "rss": RSSSourceConnector,
        "html": HTMLAnnouncementConnector,
        "pdf": DirectPDFConnector,
    }
    cls = mapping.get(connector_type.lower())
    if not cls:
        raise ValueError(f"Unsupported connector type: {connector_type}")
    return cls(source_url=source_url, issuing_authority=issuing_authority)
