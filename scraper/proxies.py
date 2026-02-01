"""Proxy management for web scraping."""

import random
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlparse


@dataclass
class Proxy:
    """Represents a proxy server."""

    host: str
    port: int
    username: Optional[str] = None
    password: Optional[str] = None
    protocol: str = "http"

    @property
    def url(self) -> str:
        """Get the full proxy URL."""
        if self.username and self.password:
            return f"{self.protocol}://{self.username}:{self.password}@{self.host}:{self.port}"
        return f"{self.protocol}://{self.host}:{self.port}"

    @property
    def requests_format(self) -> dict[str, str]:
        """Get proxy in requests library format."""
        return {
            "http": self.url,
            "https": self.url,
        }

    @classmethod
    def from_url(cls, url: str) -> "Proxy":
        """Create a Proxy from a URL string."""
        parsed = urlparse(url)
        return cls(
            host=parsed.hostname or "",
            port=parsed.port or 80,
            username=parsed.username,
            password=parsed.password,
            protocol=parsed.scheme or "http",
        )


class ProxyRotator:
    """Manages and rotates proxies."""

    def __init__(self, proxies: Optional[list[Proxy | str]] = None):
        """
        Initialize the proxy rotator.

        Args:
            proxies: List of Proxy objects or proxy URL strings.
        """
        self._proxies: list[Proxy] = []
        self._index = 0
        self._failed: set[str] = set()

        if proxies:
            for proxy in proxies:
                if isinstance(proxy, str):
                    self._proxies.append(Proxy.from_url(proxy))
                else:
                    self._proxies.append(proxy)

    def add(self, proxy: Proxy | str) -> None:
        """Add a proxy to the pool."""
        if isinstance(proxy, str):
            self._proxies.append(Proxy.from_url(proxy))
        else:
            self._proxies.append(proxy)

    def get_random(self) -> Optional[Proxy]:
        """Get a random working proxy."""
        available = [p for p in self._proxies if p.url not in self._failed]
        if not available:
            return None
        return random.choice(available)

    def get_next(self) -> Optional[Proxy]:
        """Get the next proxy in rotation."""
        available = [p for p in self._proxies if p.url not in self._failed]
        if not available:
            return None
        proxy = available[self._index % len(available)]
        self._index += 1
        return proxy

    def mark_failed(self, proxy: Proxy) -> None:
        """Mark a proxy as failed."""
        self._failed.add(proxy.url)

    def reset_failed(self) -> None:
        """Reset all failed proxies."""
        self._failed.clear()

    @property
    def available_count(self) -> int:
        """Get the number of available proxies."""
        return len([p for p in self._proxies if p.url not in self._failed])

    @property
    def total_count(self) -> int:
        """Get the total number of proxies."""
        return len(self._proxies)
