"""Article dataclass for AI News Agent."""

from dataclasses import dataclass, field
from datetime import datetime
from hashlib import md5
from typing import Optional
from urllib.parse import urlparse


@dataclass
class Article:
    """Represents a news article."""
    title: str
    url: str
    source_name: str
    category: str
    published_date: Optional[datetime] = None
    summary: Optional[str] = None
    content: Optional[str] = None
    author: Optional[str] = None

    # Computed fields for deduplication
    canonical_id: str = field(init=False)
    content_hash: str = field(init=False)

    def __post_init__(self):
        """Compute deduplication fields after initialization."""
        self.canonical_id = self._compute_canonical_id()
        self.content_hash = self._compute_content_hash()

    def _compute_canonical_id(self) -> str:
        """
        Compute canonical ID from URL.

        Normalizes the URL by removing query parameters and fragments,
        then hashes the result for a consistent identifier.
        """
        parsed = urlparse(self.url)
        # Normalize: lowercase host, remove trailing slash, ignore query/fragment
        normalized = f"{parsed.scheme}://{parsed.netloc.lower()}{parsed.path.rstrip('/')}"
        return md5(normalized.encode()).hexdigest()

    def _compute_content_hash(self) -> str:
        """
        Compute content hash from title and summary/content.

        This catches cross-posts where the same article appears
        on different URLs with the same content.
        """
        content_text = f"{self.title.lower().strip()}"
        if self.summary:
            content_text += f"|{self.summary.lower().strip()}"
        elif self.content:
            # Use first 500 chars of content for hashing
            content_text += f"|{self.content[:500].lower().strip()}"
        return md5(content_text.encode()).hexdigest()

    def to_dict(self) -> dict:
        """Convert article to dictionary for JSON serialization."""
        return {
            "title": self.title,
            "url": self.url,
            "source_name": self.source_name,
            "category": self.category,
            "published_date": self.published_date.isoformat() if self.published_date else None,
            "summary": self.summary,
            "author": self.author,
            "canonical_id": self.canonical_id,
            "content_hash": self.content_hash,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Article":
        """Create an Article from a dictionary."""
        published_date = None
        if data.get("published_date"):
            published_date = datetime.fromisoformat(data["published_date"])

        return cls(
            title=data["title"],
            url=data["url"],
            source_name=data["source_name"],
            category=data["category"],
            published_date=published_date,
            summary=data.get("summary"),
            content=data.get("content"),
            author=data.get("author"),
        )
