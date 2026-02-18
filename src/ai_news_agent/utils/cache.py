"""HTTP caching utilities with ETag/If-Modified-Since support."""

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional


@dataclass
class CacheEntry:
    """Represents a cached HTTP response."""
    url: str
    content: str
    etag: Optional[str]
    last_modified: Optional[str]
    cached_at: datetime
    expires_at: datetime

    def is_expired(self) -> bool:
        """Check if the cache entry has expired."""
        return datetime.now() > self.expires_at

    def to_dict(self) -> dict:
        """Convert cache entry to dictionary."""
        return {
            "url": self.url,
            "content": self.content,
            "etag": self.etag,
            "last_modified": self.last_modified,
            "cached_at": self.cached_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CacheEntry":
        """Create a CacheEntry from a dictionary."""
        return cls(
            url=data["url"],
            content=data["content"],
            etag=data.get("etag"),
            last_modified=data.get("last_modified"),
            cached_at=datetime.fromisoformat(data["cached_at"]),
            expires_at=datetime.fromisoformat(data["expires_at"]),
        )


class HTTPCache:
    """
    HTTP response cache with ETag and If-Modified-Since support.

    Stores cached responses on disk and provides conditional request headers
    for efficient HTTP caching.
    """

    def __init__(self, cache_dir: str = ".cache", ttl_seconds: int = 3600):
        """
        Initialize the HTTP cache.

        Args:
            cache_dir: Directory to store cache files
            ttl_seconds: Time-to-live for cache entries in seconds
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl_seconds = ttl_seconds
        self._cache: dict[str, CacheEntry] = {}
        self._load_cache()

    def _get_cache_file(self) -> Path:
        """Get the path to the cache file."""
        return self.cache_dir / "http_cache.json"

    def _load_cache(self):
        """Load cache from disk."""
        cache_file = self._get_cache_file()
        if cache_file.exists():
            try:
                with open(cache_file, "r") as f:
                    data = json.load(f)
                    for url, entry_data in data.items():
                        entry = CacheEntry.from_dict(entry_data)
                        if not entry.is_expired():
                            self._cache[url] = entry
            except (json.JSONDecodeError, KeyError):
                # Invalid cache file, start fresh
                self._cache = {}

    def _save_cache(self):
        """Save cache to disk."""
        cache_file = self._get_cache_file()
        data = {url: entry.to_dict() for url, entry in self._cache.items()}
        with open(cache_file, "w") as f:
            json.dump(data, f, indent=2)

    def get(self, url: str) -> Optional[CacheEntry]:
        """
        Get a cached response for a URL.

        Args:
            url: The URL to look up

        Returns:
            CacheEntry if found and not expired, None otherwise
        """
        entry = self._cache.get(url)
        if entry and not entry.is_expired():
            return entry
        return None

    def get_conditional_headers(self, url: str) -> dict[str, str]:
        """
        Get conditional request headers for a URL.

        Args:
            url: The URL to get headers for

        Returns:
            Dictionary with If-None-Match and/or If-Modified-Since headers
        """
        headers = {}
        entry = self._cache.get(url)
        if entry:
            if entry.etag:
                headers["If-None-Match"] = entry.etag
            if entry.last_modified:
                headers["If-Modified-Since"] = entry.last_modified
        return headers

    def set(
        self,
        url: str,
        content: str,
        etag: Optional[str] = None,
        last_modified: Optional[str] = None,
    ):
        """
        Store a response in the cache.

        Args:
            url: The URL of the response
            content: The response content
            etag: ETag header value from response
            last_modified: Last-Modified header value from response
        """
        now = datetime.now()
        entry = CacheEntry(
            url=url,
            content=content,
            etag=etag,
            last_modified=last_modified,
            cached_at=now,
            expires_at=now + timedelta(seconds=self.ttl_seconds),
        )
        self._cache[url] = entry
        self._save_cache()

    def invalidate(self, url: str):
        """
        Invalidate a cached entry.

        Args:
            url: The URL to invalidate
        """
        if url in self._cache:
            del self._cache[url]
            self._save_cache()

    def clear(self):
        """Clear all cached entries."""
        self._cache = {}
        self._save_cache()
