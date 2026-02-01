"""User-agent rotation for avoiding detection."""

import random
from typing import Optional

try:
    from fake_useragent import UserAgent
    HAS_FAKE_UA = True
except ImportError:
    HAS_FAKE_UA = False


DEFAULT_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
]


class UserAgentRotator:
    """Rotates user agents to avoid detection."""

    def __init__(
        self,
        user_agents: Optional[list[str]] = None,
        use_fake_ua: bool = True,
    ):
        """
        Initialize the user agent rotator.

        Args:
            user_agents: Custom list of user agents. If None, uses defaults.
            use_fake_ua: Whether to use fake-useragent library if available.
        """
        self._custom_agents = user_agents
        self._use_fake_ua = use_fake_ua and HAS_FAKE_UA
        self._fake_ua = UserAgent() if self._use_fake_ua else None
        self._index = 0

    def get_random(self) -> str:
        """Get a random user agent."""
        if self._custom_agents:
            return random.choice(self._custom_agents)
        if self._use_fake_ua and self._fake_ua:
            return self._fake_ua.random
        return random.choice(DEFAULT_USER_AGENTS)

    def get_next(self) -> str:
        """Get the next user agent in rotation."""
        agents = self._custom_agents or DEFAULT_USER_AGENTS
        agent = agents[self._index % len(agents)]
        self._index += 1
        return agent

    def get_chrome(self) -> str:
        """Get a Chrome user agent."""
        if self._use_fake_ua and self._fake_ua:
            return self._fake_ua.chrome
        return DEFAULT_USER_AGENTS[0]

    def get_firefox(self) -> str:
        """Get a Firefox user agent."""
        if self._use_fake_ua and self._fake_ua:
            return self._fake_ua.firefox
        return DEFAULT_USER_AGENTS[2]
