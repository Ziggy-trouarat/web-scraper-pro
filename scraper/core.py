"""Core scraper classes with BeautifulSoup and Selenium support."""

import time
from typing import Any, Callable, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .user_agents import UserAgentRotator
from .proxies import Proxy, ProxyRotator
from .rate_limiter import RateLimiter, AdaptiveRateLimiter
from .selectors import Selector, CSSSelector
from .pagination import Paginator


class ScraperConfig:
    """Configuration for the scraper."""

    def __init__(
        self,
        timeout: int = 30,
        retries: int = 3,
        retry_delay: float = 1.0,
        verify_ssl: bool = True,
        follow_redirects: bool = True,
    ):
        self.timeout = timeout
        self.retries = retries
        self.retry_delay = retry_delay
        self.verify_ssl = verify_ssl
        self.follow_redirects = follow_redirects


class Scraper:
    """
    BeautifulSoup-based web scraper with professional features.

    Supports proxy rotation, user-agent rotation, rate limiting,
    and pagination handling.
    """

    def __init__(
        self,
        config: Optional[ScraperConfig] = None,
        rate_limiter: Optional[RateLimiter] = None,
        proxy_rotator: Optional[ProxyRotator] = None,
        user_agent_rotator: Optional[UserAgentRotator] = None,
    ):
        """
        Initialize the scraper.

        Args:
            config: Scraper configuration.
            rate_limiter: Rate limiter instance.
            proxy_rotator: Proxy rotator instance.
            user_agent_rotator: User agent rotator instance.
        """
        self.config = config or ScraperConfig()
        self.rate_limiter = rate_limiter or RateLimiter()
        self.proxy_rotator = proxy_rotator
        self.ua_rotator = user_agent_rotator or UserAgentRotator()
        self._session = requests.Session()
        self._last_response: Optional[requests.Response] = None

    def _get_headers(self) -> dict[str, str]:
        """Get headers with rotated user agent."""
        return {
            "User-Agent": self.ua_rotator.get_random(),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }

    def _get_proxies(self) -> Optional[dict[str, str]]:
        """Get current proxy configuration."""
        if self.proxy_rotator:
            proxy = self.proxy_rotator.get_next()
            if proxy:
                return proxy.requests_format
        return None

    def fetch(self, url: str, **kwargs: Any) -> str:
        """
        Fetch a URL and return the HTML content.

        Args:
            url: The URL to fetch.
            **kwargs: Additional arguments passed to requests.get.

        Returns:
            The HTML content of the page.

        Raises:
            requests.RequestException: If the request fails after retries.
        """
        self.rate_limiter.wait()

        headers = self._get_headers()
        headers.update(kwargs.pop("headers", {}))

        proxies = kwargs.pop("proxies", None) or self._get_proxies()

        last_error: Optional[Exception] = None

        for attempt in range(self.config.retries):
            try:
                start_time = time.time()
                response = self._session.get(
                    url,
                    headers=headers,
                    proxies=proxies,
                    timeout=self.config.timeout,
                    verify=self.config.verify_ssl,
                    allow_redirects=self.config.follow_redirects,
                    **kwargs,
                )
                response.raise_for_status()
                self._last_response = response

                if isinstance(self.rate_limiter, AdaptiveRateLimiter):
                    self.rate_limiter.record_response_time(time.time() - start_time)

                return response.text

            except requests.RequestException as e:
                last_error = e

                if isinstance(self.rate_limiter, AdaptiveRateLimiter):
                    self.rate_limiter.record_error()

                if self.proxy_rotator and proxies:
                    proxy_url = proxies.get("http", "")
                    self.proxy_rotator.mark_failed(Proxy.from_url(proxy_url))
                    proxies = self._get_proxies()

                if attempt < self.config.retries - 1:
                    time.sleep(self.config.retry_delay * (attempt + 1))

        raise last_error or requests.RequestException("Failed to fetch URL")

    def parse(self, html: str, parser: str = "lxml") -> BeautifulSoup:
        """
        Parse HTML content into a BeautifulSoup object.

        Args:
            html: The HTML content to parse.
            parser: The parser to use (default: "lxml").

        Returns:
            A BeautifulSoup object.
        """
        return BeautifulSoup(html, parser)

    def fetch_and_parse(self, url: str, **kwargs: Any) -> BeautifulSoup:
        """
        Fetch a URL and parse it into a BeautifulSoup object.

        Args:
            url: The URL to fetch.
            **kwargs: Additional arguments passed to fetch.

        Returns:
            A BeautifulSoup object.
        """
        html = self.fetch(url, **kwargs)
        return self.parse(html)

    def select(
        self,
        content: BeautifulSoup | str,
        selector: Selector | str,
    ) -> list[Any]:
        """
        Select elements using a selector.

        Args:
            content: BeautifulSoup object or HTML string.
            selector: Selector object or CSS selector string.

        Returns:
            List of matching elements.
        """
        if isinstance(content, str):
            content = self.parse(content)
        if isinstance(selector, str):
            selector = CSSSelector(selector)
        return selector.select_all(content)

    def select_one(
        self,
        content: BeautifulSoup | str,
        selector: Selector | str,
    ) -> Optional[Any]:
        """
        Select a single element using a selector.

        Args:
            content: BeautifulSoup object or HTML string.
            selector: Selector object or CSS selector string.

        Returns:
            The first matching element, or None.
        """
        if isinstance(content, str):
            content = self.parse(content)
        if isinstance(selector, str):
            selector = CSSSelector(selector)
        return selector.select_one(content)

    def extract_text(
        self,
        content: BeautifulSoup | str,
        selector: Selector | str,
        strip: bool = True,
    ) -> Optional[str]:
        """Extract text from the first matching element."""
        if isinstance(selector, str):
            selector = CSSSelector(selector)
        return selector.extract_text(content, strip)

    def extract_attr(
        self,
        content: BeautifulSoup | str,
        selector: Selector | str,
        attr: str,
    ) -> Optional[str]:
        """Extract an attribute from the first matching element."""
        if isinstance(selector, str):
            selector = CSSSelector(selector)
        return selector.extract_attr(content, attr)

    def scrape_with_pagination(
        self,
        start_url: str,
        paginator: Paginator,
        extractor: Callable[[str, BeautifulSoup], list[dict[str, Any]]],
    ) -> list[dict[str, Any]]:
        """
        Scrape multiple pages using a paginator.

        Args:
            start_url: The starting URL.
            paginator: The paginator to use.
            extractor: Function that extracts data from each page.
                      Takes (url, soup) and returns list of dicts.

        Returns:
            List of all extracted data items.
        """
        all_data: list[dict[str, Any]] = []

        for url, html in paginator.iterate_pages(start_url, self.fetch):
            soup = self.parse(html)
            data = extractor(url, soup)
            all_data.extend(data)

        return all_data

    def close(self) -> None:
        """Close the scraper session."""
        self._session.close()

    def __enter__(self) -> "Scraper":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    @property
    def last_response(self) -> Optional[requests.Response]:
        """Get the last HTTP response."""
        return self._last_response


class SeleniumScraper:
    """
    Selenium-based web scraper for JavaScript-rendered pages.

    Supports the same features as Scraper plus JavaScript execution
    and infinite scroll handling.
    """

    def __init__(
        self,
        headless: bool = True,
        browser: str = "chrome",
        rate_limiter: Optional[RateLimiter] = None,
        proxy: Optional[Proxy | str] = None,
        user_agent: Optional[str] = None,
    ):
        """
        Initialize the Selenium scraper.

        Args:
            headless: Whether to run in headless mode.
            browser: Browser to use ("chrome" or "firefox").
            rate_limiter: Rate limiter instance.
            proxy: Proxy to use.
            user_agent: User agent string.
        """
        self.headless = headless
        self.browser = browser
        self.rate_limiter = rate_limiter or RateLimiter()
        self.proxy = Proxy.from_url(proxy) if isinstance(proxy, str) else proxy
        self.user_agent = user_agent or UserAgentRotator().get_chrome()
        self._driver: Any = None

    def _init_driver(self) -> None:
        """Initialize the WebDriver."""
        if self._driver is not None:
            return

        if self.browser == "chrome":
            self._init_chrome()
        elif self.browser == "firefox":
            self._init_firefox()
        else:
            raise ValueError(f"Unsupported browser: {self.browser}")

    def _init_chrome(self) -> None:
        """Initialize Chrome WebDriver."""
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service
        from webdriver_manager.chrome import ChromeDriverManager

        options = Options()
        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument(f"--user-agent={self.user_agent}")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")

        if self.proxy:
            options.add_argument(f"--proxy-server={self.proxy.url}")

        service = Service(ChromeDriverManager().install())
        self._driver = webdriver.Chrome(service=service, options=options)

    def _init_firefox(self) -> None:
        """Initialize Firefox WebDriver."""
        from selenium import webdriver
        from selenium.webdriver.firefox.options import Options
        from selenium.webdriver.firefox.service import Service
        from webdriver_manager.firefox import GeckoDriverManager

        options = Options()
        if self.headless:
            options.add_argument("--headless")
        options.set_preference("general.useragent.override", self.user_agent)

        if self.proxy:
            options.set_preference("network.proxy.type", 1)
            options.set_preference("network.proxy.http", self.proxy.host)
            options.set_preference("network.proxy.http_port", self.proxy.port)

        service = Service(GeckoDriverManager().install())
        self._driver = webdriver.Firefox(service=service, options=options)

    @property
    def driver(self) -> Any:
        """Get the WebDriver instance."""
        self._init_driver()
        return self._driver

    def fetch(self, url: str, wait_time: float = 0) -> str:
        """
        Fetch a URL and return the rendered HTML.

        Args:
            url: The URL to fetch.
            wait_time: Time to wait after page load for JS rendering.

        Returns:
            The rendered HTML content.
        """
        self.rate_limiter.wait()
        self.driver.get(url)

        if wait_time > 0:
            time.sleep(wait_time)

        return self.driver.page_source

    def parse(self, html: str) -> BeautifulSoup:
        """Parse HTML content into a BeautifulSoup object."""
        return BeautifulSoup(html, "lxml")

    def fetch_and_parse(self, url: str, wait_time: float = 0) -> BeautifulSoup:
        """Fetch a URL and parse it."""
        html = self.fetch(url, wait_time)
        return self.parse(html)

    def wait_for_element(
        self,
        selector: str,
        timeout: float = 10,
        by: str = "css",
    ) -> Any:
        """
        Wait for an element to be present.

        Args:
            selector: The selector for the element.
            timeout: Maximum time to wait.
            by: Selector type ("css" or "xpath").

        Returns:
            The element when found.
        """
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        locator_type = By.CSS_SELECTOR if by == "css" else By.XPATH
        return WebDriverWait(self.driver, timeout).until(
            EC.presence_of_element_located((locator_type, selector))
        )

    def click(self, selector: str, by: str = "css") -> None:
        """Click an element."""
        from selenium.webdriver.common.by import By

        locator_type = By.CSS_SELECTOR if by == "css" else By.XPATH
        element = self.driver.find_element(locator_type, selector)
        element.click()

    def scroll_to_bottom(self, pause: float = 1.0) -> None:
        """Scroll to the bottom of the page."""
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(pause)

    def scroll_infinite(
        self,
        max_scrolls: int = 10,
        pause: float = 1.0,
    ) -> str:
        """
        Handle infinite scroll pages.

        Args:
            max_scrolls: Maximum number of scroll actions.
            pause: Seconds to pause between scrolls.

        Returns:
            The final page HTML.
        """
        last_height = self.driver.execute_script("return document.body.scrollHeight")

        for _ in range(max_scrolls):
            self.scroll_to_bottom(pause)
            new_height = self.driver.execute_script("return document.body.scrollHeight")

            if new_height == last_height:
                break
            last_height = new_height

        return self.driver.page_source

    def execute_script(self, script: str) -> Any:
        """Execute JavaScript on the page."""
        return self.driver.execute_script(script)

    def screenshot(self, filepath: str) -> None:
        """Take a screenshot of the current page."""
        self.driver.save_screenshot(filepath)

    def close(self) -> None:
        """Close the browser."""
        if self._driver:
            self._driver.quit()
            self._driver = None

    def __enter__(self) -> "SeleniumScraper":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()
