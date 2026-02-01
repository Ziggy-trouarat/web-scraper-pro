# Web Scraper Pro

A professional Python web scraping toolkit with support for static and dynamic pages, intelligent rate limiting, proxy rotation, and multiple export formats.

## Features

- **Dual Engine Support**: BeautifulSoup for static pages, Selenium for JavaScript-rendered content
- **Flexible Selectors**: Both CSS and XPath selector support
- **Smart Pagination**: Handle next-button, page-number, and infinite scroll patterns
- **Export Formats**: CSV and JSON with streaming support
- **Proxy Rotation**: Automatic proxy rotation with failure detection
- **User-Agent Rotation**: Randomized user agents to avoid detection
- **Rate Limiting**: Respectful crawling with adaptive rate limiting
- **CLI Interface**: Full-featured command-line tool

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/web-scraper-pro.git
cd web-scraper-pro

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

### Python API

```python
from scraper import Scraper, CSSSelector, JSONExporter

# Basic scraping
with Scraper() as scraper:
    soup = scraper.fetch_and_parse("https://example.com")

    # Extract data using CSS selectors
    titles = scraper.select(soup, "h2.title")
    for title in titles:
        print(title.get_text(strip=True))
```

### CLI

```bash
# Extract links from a page
python cli.py scrape https://example.com -s "a" -a "a:href"

# Scrape and save to JSON
python cli.py scrape https://news.site -s "article h2" -o headlines.json
```

## Usage Examples

### Static Page Scraping

```python
from scraper import Scraper, CSSSelector, RateLimiter

# Configure rate limiting (1 request per 2 seconds)
rate_limiter = RateLimiter(min_delay=2.0, randomize=True)

with Scraper(rate_limiter=rate_limiter) as scraper:
    soup = scraper.fetch_and_parse("https://quotes.toscrape.com")

    # Extract quotes
    quotes = []
    for quote in soup.select(".quote"):
        quotes.append({
            "text": quote.select_one(".text").get_text(strip=True),
            "author": quote.select_one(".author").get_text(strip=True),
        })

    print(f"Found {len(quotes)} quotes")
```

### JavaScript-Rendered Pages

```python
from scraper import SeleniumScraper

with SeleniumScraper(headless=True, browser="chrome") as scraper:
    # Wait for JavaScript to render
    soup = scraper.fetch_and_parse("https://spa-example.com", wait_time=3)

    # Or wait for specific element
    scraper.fetch("https://spa-example.com")
    scraper.wait_for_element(".dynamic-content", timeout=10)

    # Extract rendered content
    items = soup.select(".item")
```

### Pagination

```python
from scraper import Scraper, NextButtonPaginator, CSVExporter

# Handle "Next" button pagination
paginator = NextButtonPaginator(
    selector=".pagination .next",
    max_pages=5
)

def extract_products(url, soup):
    products = []
    for item in soup.select(".product"):
        products.append({
            "name": item.select_one(".name").get_text(strip=True),
            "price": item.select_one(".price").get_text(strip=True),
        })
    return products

with Scraper() as scraper:
    all_products = scraper.scrape_with_pagination(
        "https://shop.example.com/products",
        paginator,
        extract_products
    )

# Export to CSV
with CSVExporter("products.csv") as exporter:
    exporter.write_rows(all_products)
```

### Page Number Pagination

```python
from scraper import Scraper, PageNumberPaginator

# URL pattern: https://example.com/page/1, /page/2, etc.
paginator = PageNumberPaginator(
    url_template="https://example.com/page/{page}",
    start_page=1,
    max_pages=10
)

# Or using query parameters: ?page=1, ?page=2, etc.
paginator = PageNumberPaginator(
    param_name="page",
    start_page=1,
    max_pages=10
)
```

### Infinite Scroll

```python
from scraper import SeleniumScraper

with SeleniumScraper(headless=True) as scraper:
    scraper.fetch("https://infinite-scroll-site.com")

    # Scroll until no new content or max scrolls reached
    html = scraper.scroll_infinite(max_scrolls=20, pause=1.5)
    soup = scraper.parse(html)

    items = soup.select(".feed-item")
    print(f"Loaded {len(items)} items")
```

### Proxy Rotation

```python
from scraper import Scraper
from scraper.proxies import ProxyRotator, Proxy

# Create proxy pool
proxies = ProxyRotator([
    "http://proxy1.example.com:8080",
    "http://user:pass@proxy2.example.com:8080",
    Proxy(host="proxy3.example.com", port=8080, protocol="socks5"),
])

with Scraper(proxy_rotator=proxies) as scraper:
    # Proxies rotate automatically
    for url in urls:
        soup = scraper.fetch_and_parse(url)
        # Failed proxies are automatically marked and skipped
```

### Custom User Agents

```python
from scraper import Scraper
from scraper.user_agents import UserAgentRotator

# Use custom user agents
ua_rotator = UserAgentRotator(user_agents=[
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Safari/605.1.15",
])

# Or use fake-useragent library (auto-detected)
ua_rotator = UserAgentRotator(use_fake_ua=True)

with Scraper(user_agent_rotator=ua_rotator) as scraper:
    soup = scraper.fetch_and_parse("https://example.com")
```

### XPath Selectors

```python
from scraper import Scraper, XPathSelector

with Scraper() as scraper:
    soup = scraper.fetch_and_parse("https://example.com")

    # Use XPath for complex selections
    xpath = XPathSelector("//div[@class='content']//a[contains(@href, 'article')]")
    links = xpath.select_all(soup)

    # Extract text and attributes
    for link in links:
        print(xpath.extract_text(link))
        print(xpath.extract_attr(link, "href"))
```

### Data Export

```python
from scraper import CSVExporter, JSONExporter
from scraper.exporters import export_to_csv, export_to_json

data = [
    {"name": "Item 1", "price": 19.99},
    {"name": "Item 2", "price": 29.99},
]

# Quick export
export_to_csv(data, "output.csv")
export_to_json(data, "output.json", pretty=True)

# Streaming export (memory efficient)
with JSONExporter("large_output.json", include_metadata=True) as exporter:
    for item in fetch_items():  # Generator
        exporter.write_row(item)
```

### Adaptive Rate Limiting

```python
from scraper import Scraper
from scraper.rate_limiter import AdaptiveRateLimiter

# Automatically slows down if server is overloaded
rate_limiter = AdaptiveRateLimiter(
    min_delay=1.0,
    max_delay=10.0,
    backoff_factor=1.5,
)

with Scraper(rate_limiter=rate_limiter) as scraper:
    for url in urls:
        soup = scraper.fetch_and_parse(url)
        # Rate automatically adjusts based on response times
```

## CLI Reference

### Basic Scraping

```bash
# Extract text content
python cli.py scrape https://example.com -s "h1" -s "p.intro"

# Extract attributes
python cli.py scrape https://example.com -a "a:href" -a "img:src"

# Save to file
python cli.py scrape https://example.com -s ".item" -o items.json

# Use XPath
python cli.py scrape https://example.com -x "//div[@class='content']//p"

# JavaScript-rendered pages
python cli.py scrape https://spa-site.com -s ".dynamic" --js --wait 3
```

### Pagination

```bash
# Next button pagination
python cli.py paginate https://blog.com -s ".post" -n ".next-page" -o posts.json

# Page number pagination
python cli.py paginate https://shop.com/products -s ".product" -p "page" -o products.csv

# Limit pages
python cli.py paginate https://blog.com -s ".post" -n ".next" --max-pages 5 -o posts.json
```

### Infinite Scroll

```bash
python cli.py infinite https://feed.com -s ".item" --max-scrolls 20 -o feed.json
```

### Screenshots

```bash
python cli.py screenshot https://example.com -o page.png --wait 2
```

### Batch Processing

```bash
python cli.py batch url1.com url2.com url3.com -o results.json
```

## Project Structure

```
web-scraper-pro/
├── cli.py                 # Command-line interface
├── requirements.txt       # Dependencies
├── README.md             # Documentation
└── scraper/
    ├── __init__.py       # Package exports
    ├── core.py           # Scraper and SeleniumScraper classes
    ├── selectors.py      # CSS and XPath selector utilities
    ├── pagination.py     # Pagination handlers
    ├── exporters.py      # CSV and JSON exporters
    ├── proxies.py        # Proxy management
    ├── user_agents.py    # User-agent rotation
    └── rate_limiter.py   # Rate limiting
```

## Best Practices

1. **Respect robots.txt**: Always check and follow the site's robots.txt
2. **Rate Limiting**: Use appropriate delays between requests (2+ seconds recommended)
3. **Error Handling**: Implement retries with exponential backoff
4. **Identify Yourself**: Consider adding contact info to your User-Agent
5. **Cache Responses**: Avoid re-fetching unchanged content
6. **Legal Compliance**: Ensure your scraping complies with terms of service

## Requirements

- Python 3.10+
- Chrome or Firefox (for Selenium features)

## License

MIT License - See LICENSE file for details.
