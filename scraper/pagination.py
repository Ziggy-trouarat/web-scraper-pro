"""Pagination handling for multi-page scraping."""

from abc import ABC, abstractmethod
from typing import Iterator, Optional, Callable, Any
from urllib.parse import urljoin, urlparse, parse_qs, urlencode, urlunparse

from bs4 import BeautifulSoup

from .selectors import Selector, CSSSelector


class Paginator(ABC):
    """Base class for pagination handlers."""

    def __init__(self, max_pages: Optional[int] = None):
        """
        Initialize the paginator.

        Args:
            max_pages: Maximum number of pages to scrape. None for unlimited.
        """
        self.max_pages = max_pages
        self.current_page = 0

    @abstractmethod
    def get_next_url(self, current_url: str, html: str) -> Optional[str]:
        """
        Get the next page URL.

        Args:
            current_url: The current page URL.
            html: The current page HTML content.

        Returns:
            The next page URL, or None if there are no more pages.
        """
        pass

    def iterate_pages(
        self,
        start_url: str,
        fetch_func: Callable[[str], str],
    ) -> Iterator[tuple[str, str]]:
        """
        Iterate through all pages.

        Args:
            start_url: The starting URL.
            fetch_func: Function that fetches a URL and returns HTML.

        Yields:
            Tuples of (url, html) for each page.
        """
        self.current_page = 0
        current_url: Optional[str] = start_url

        while current_url is not None:
            if self.max_pages and self.current_page >= self.max_pages:
                break

            html = fetch_func(current_url)
            self.current_page += 1
            yield current_url, html

            current_url = self.get_next_url(current_url, html)

    def reset(self) -> None:
        """Reset the paginator state."""
        self.current_page = 0


class NextButtonPaginator(Paginator):
    """Paginator that finds the next page link using a selector."""

    def __init__(
        self,
        selector: Selector | str,
        attr: str = "href",
        max_pages: Optional[int] = None,
    ):
        """
        Initialize the next button paginator.

        Args:
            selector: Selector for the next page link (CSS string or Selector object).
            attr: Attribute containing the URL (default: "href").
            max_pages: Maximum number of pages to scrape.
        """
        super().__init__(max_pages)
        if isinstance(selector, str):
            self.selector = CSSSelector(selector)
        else:
            self.selector = selector
        self.attr = attr

    def get_next_url(self, current_url: str, html: str) -> Optional[str]:
        """Get the next page URL from the next button/link."""
        soup = BeautifulSoup(html, "lxml")
        next_elem = self.selector.select_one(soup)

        if next_elem is None:
            return None

        if hasattr(next_elem, "get"):
            href = next_elem.get(self.attr)
            if href:
                return urljoin(current_url, str(href))

        return None


class PageNumberPaginator(Paginator):
    """Paginator that constructs URLs with page numbers."""

    def __init__(
        self,
        url_template: Optional[str] = None,
        param_name: str = "page",
        start_page: int = 1,
        max_pages: Optional[int] = None,
        has_more_check: Optional[Callable[[str], bool]] = None,
    ):
        """
        Initialize the page number paginator.

        Args:
            url_template: URL template with {page} placeholder.
            param_name: Query parameter name for page number.
            start_page: First page number (usually 0 or 1).
            max_pages: Maximum number of pages to scrape.
            has_more_check: Function to check if there are more pages.
        """
        super().__init__(max_pages)
        self.url_template = url_template
        self.param_name = param_name
        self.start_page = start_page
        self._page_number = start_page
        self.has_more_check = has_more_check

    def get_next_url(self, current_url: str, html: str) -> Optional[str]:
        """Get the next page URL by incrementing the page number."""
        if self.has_more_check and not self.has_more_check(html):
            return None

        self._page_number += 1

        if self.url_template:
            return self.url_template.format(page=self._page_number)

        parsed = urlparse(current_url)
        params = parse_qs(parsed.query)
        params[self.param_name] = [str(self._page_number)]
        new_query = urlencode(params, doseq=True)
        return urlunparse(parsed._replace(query=new_query))

    def reset(self) -> None:
        """Reset the paginator state."""
        super().reset()
        self._page_number = self.start_page


class InfiniteScrollPaginator(Paginator):
    """Paginator for infinite scroll pages (used with Selenium)."""

    def __init__(
        self,
        scroll_pause: float = 1.0,
        max_scrolls: Optional[int] = None,
        content_selector: Optional[str] = None,
    ):
        """
        Initialize the infinite scroll paginator.

        Args:
            scroll_pause: Seconds to wait after each scroll.
            max_scrolls: Maximum number of scroll actions.
            content_selector: Selector for content to check for new items.
        """
        super().__init__(max_scrolls)
        self.scroll_pause = scroll_pause
        self.content_selector = content_selector
        self._last_height = 0
        self._scroll_count = 0

    def get_next_url(self, current_url: str, html: str) -> Optional[str]:
        """
        For infinite scroll, always returns None.
        Use with SeleniumScraper's scroll methods instead.
        """
        return None

    def should_continue_scrolling(self, new_height: int) -> bool:
        """Check if scrolling should continue."""
        if self.max_pages and self._scroll_count >= self.max_pages:
            return False
        if new_height == self._last_height:
            return False
        self._last_height = new_height
        self._scroll_count += 1
        return True

    def reset(self) -> None:
        """Reset the paginator state."""
        super().reset()
        self._last_height = 0
        self._scroll_count = 0
