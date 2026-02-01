"""Rate limiting for respectful web scraping."""

import time
import random
from collections import deque
from threading import Lock
from typing import Optional


class RateLimiter:
    """
    Implements respectful rate limiting for web scraping.

    Supports both fixed delays and sliding window rate limiting.
    """

    def __init__(
        self,
        requests_per_second: Optional[float] = None,
        min_delay: float = 1.0,
        max_delay: Optional[float] = None,
        randomize: bool = True,
    ):
        """
        Initialize the rate limiter.

        Args:
            requests_per_second: Maximum requests per second. If set, overrides min_delay.
            min_delay: Minimum delay between requests in seconds.
            max_delay: Maximum delay for randomization. If None, uses min_delay * 1.5.
            randomize: Whether to randomize delays to appear more human-like.
        """
        if requests_per_second:
            self._min_delay = 1.0 / requests_per_second
        else:
            self._min_delay = min_delay

        self._max_delay = max_delay or (self._min_delay * 1.5)
        self._randomize = randomize
        self._last_request_time: Optional[float] = None
        self._lock = Lock()
        self._request_times: deque[float] = deque(maxlen=100)

    def wait(self) -> float:
        """
        Wait the appropriate amount of time before the next request.

        Returns:
            The actual time waited in seconds.
        """
        with self._lock:
            if self._last_request_time is None:
                self._last_request_time = time.time()
                self._request_times.append(self._last_request_time)
                return 0.0

            if self._randomize:
                delay = random.uniform(self._min_delay, self._max_delay)
            else:
                delay = self._min_delay

            elapsed = time.time() - self._last_request_time
            wait_time = max(0, delay - elapsed)

            if wait_time > 0:
                time.sleep(wait_time)

            self._last_request_time = time.time()
            self._request_times.append(self._last_request_time)
            return wait_time

    def get_current_rate(self) -> float:
        """Get the current requests per second rate."""
        if len(self._request_times) < 2:
            return 0.0
        time_span = self._request_times[-1] - self._request_times[0]
        if time_span == 0:
            return 0.0
        return (len(self._request_times) - 1) / time_span

    def reset(self) -> None:
        """Reset the rate limiter state."""
        with self._lock:
            self._last_request_time = None
            self._request_times.clear()


class AdaptiveRateLimiter(RateLimiter):
    """
    Rate limiter that adapts based on server response times.

    Automatically slows down if the server appears overloaded.
    """

    def __init__(
        self,
        min_delay: float = 1.0,
        max_delay: float = 10.0,
        backoff_factor: float = 1.5,
        recovery_factor: float = 0.9,
    ):
        """
        Initialize the adaptive rate limiter.

        Args:
            min_delay: Minimum delay between requests.
            max_delay: Maximum delay (cap for backoff).
            backoff_factor: Factor to increase delay on slow responses.
            recovery_factor: Factor to decrease delay on fast responses.
        """
        super().__init__(min_delay=min_delay, max_delay=max_delay, randomize=True)
        self._backoff_factor = backoff_factor
        self._recovery_factor = recovery_factor
        self._current_delay = min_delay
        self._response_times: deque[float] = deque(maxlen=10)

    def record_response_time(self, response_time: float) -> None:
        """Record a response time to adapt the rate."""
        self._response_times.append(response_time)

        if len(self._response_times) >= 3:
            avg_time = sum(self._response_times) / len(self._response_times)

            if avg_time > 2.0:
                self._current_delay = min(
                    self._current_delay * self._backoff_factor,
                    self._max_delay,
                )
            elif avg_time < 0.5:
                self._current_delay = max(
                    self._current_delay * self._recovery_factor,
                    self._min_delay,
                )

        self._min_delay = self._current_delay

    def record_error(self) -> None:
        """Record an error to back off."""
        self._current_delay = min(
            self._current_delay * self._backoff_factor * 2,
            self._max_delay,
        )
        self._min_delay = self._current_delay
