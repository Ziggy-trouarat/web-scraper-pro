"""
Web Scraper Pro - A professional Python web scraping toolkit.

Features:
- BeautifulSoup + Selenium support
- CSS & XPath selector support
- Pagination handling
- Export to CSV/JSON
- Proxy support
- User-agent rotation
- Respectful rate limiting
"""

from .core import Scraper, SeleniumScraper
from .selectors import Selector, CSSSelector, XPathSelector
from .pagination import Paginator, NextButtonPaginator, PageNumberPaginator
from .exporters import CSVExporter, JSONExporter
from .rate_limiter import RateLimiter

__version__ = "1.0.0"
__all__ = [
    "Scraper",
    "SeleniumScraper",
    "Selector",
    "CSSSelector",
    "XPathSelector",
    "Paginator",
    "NextButtonPaginator",
    "PageNumberPaginator",
    "CSVExporter",
    "JSONExporter",
    "RateLimiter",
]
