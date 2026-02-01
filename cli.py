#!/usr/bin/env python3
"""
Web Scraper Pro - CLI Interface

A professional command-line interface for web scraping.
"""

import json
import sys
from pathlib import Path
from typing import Optional

import click

from scraper import (
    Scraper,
    SeleniumScraper,
    CSSSelector,
    XPathSelector,
    NextButtonPaginator,
    PageNumberPaginator,
    CSVExporter,
    JSONExporter,
    RateLimiter,
)
from scraper.proxies import ProxyRotator
from scraper.user_agents import UserAgentRotator


@click.group()
@click.version_option(version="1.0.0", prog_name="Web Scraper Pro")
def cli() -> None:
    """Web Scraper Pro - A professional Python web scraping toolkit."""
    pass


@cli.command()
@click.argument("url")
@click.option(
    "-s", "--selector",
    multiple=True,
    help="CSS selector to extract (can be used multiple times).",
)
@click.option(
    "-x", "--xpath",
    multiple=True,
    help="XPath selector to extract (can be used multiple times).",
)
@click.option(
    "-o", "--output",
    type=click.Path(),
    help="Output file path (CSV or JSON based on extension).",
)
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["json", "csv", "text"]),
    default="text",
    help="Output format when not saving to file.",
)
@click.option(
    "-a", "--attr",
    multiple=True,
    help="Attribute to extract (format: selector:attr).",
)
@click.option(
    "--js/--no-js",
    default=False,
    help="Use Selenium for JavaScript-rendered pages.",
)
@click.option(
    "--wait",
    type=float,
    default=0,
    help="Seconds to wait for JS rendering (with --js).",
)
@click.option(
    "-H", "--header",
    multiple=True,
    help="Custom header (format: Name:Value).",
)
@click.option(
    "--proxy",
    help="Proxy URL to use.",
)
@click.option(
    "--delay",
    type=float,
    default=1.0,
    help="Delay between requests in seconds.",
)
@click.option(
    "-v", "--verbose",
    is_flag=True,
    help="Enable verbose output.",
)
def scrape(
    url: str,
    selector: tuple[str, ...],
    xpath: tuple[str, ...],
    output: Optional[str],
    output_format: str,
    attr: tuple[str, ...],
    js: bool,
    wait: float,
    header: tuple[str, ...],
    proxy: Optional[str],
    delay: float,
    verbose: bool,
) -> None:
    """
    Scrape a URL and extract data.

    Examples:

    \b
    # Extract all links from a page
    webscraper scrape https://example.com -s "a" -a "a:href"

    \b
    # Extract article titles and save to JSON
    webscraper scrape https://news.site -s "h2.title" -o articles.json

    \b
    # Scrape a JavaScript-rendered page
    webscraper scrape https://spa-site.com -s ".item" --js --wait 2
    """
    if verbose:
        click.echo(f"Scraping: {url}")

    custom_headers = {}
    for h in header:
        if ":" in h:
            name, value = h.split(":", 1)
            custom_headers[name.strip()] = value.strip()

    rate_limiter = RateLimiter(min_delay=delay, randomize=True)
    proxy_rotator = ProxyRotator([proxy]) if proxy else None

    results: list[dict[str, str]] = []

    try:
        if js:
            with SeleniumScraper(
                headless=True,
                rate_limiter=rate_limiter,
                proxy=proxy,
            ) as scraper:
                html = scraper.fetch(url, wait_time=wait)
                soup = scraper.parse(html)
        else:
            with Scraper(
                rate_limiter=rate_limiter,
                proxy_rotator=proxy_rotator,
            ) as scraper:
                soup = scraper.fetch_and_parse(url, headers=custom_headers)

        for css_sel in selector:
            sel = CSSSelector(css_sel)
            for elem in sel.select_all(soup):
                text = elem.get_text(strip=True) if hasattr(elem, "get_text") else str(elem)
                results.append({"selector": css_sel, "type": "css", "text": text})

        for xpath_sel in xpath:
            sel = XPathSelector(xpath_sel)
            for elem in sel.select_all(soup):
                text = elem.get_text(strip=True) if hasattr(elem, "get_text") else str(elem)
                results.append({"selector": xpath_sel, "type": "xpath", "text": text})

        for attr_spec in attr:
            if ":" in attr_spec:
                sel_str, attr_name = attr_spec.rsplit(":", 1)
                sel = CSSSelector(sel_str)
                value = sel.extract_attr(soup, attr_name)
                if value:
                    results.append({
                        "selector": sel_str,
                        "attribute": attr_name,
                        "value": value,
                    })

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    if output:
        path = Path(output)
        if path.suffix.lower() == ".csv":
            with CSVExporter(path) as exporter:
                exporter.write_rows(results)
        else:
            with JSONExporter(path) as exporter:
                exporter.write_rows(results)
        click.echo(f"Saved {len(results)} items to {output}")
    else:
        if output_format == "json":
            click.echo(json.dumps(results, indent=2))
        elif output_format == "csv":
            if results:
                keys = results[0].keys()
                click.echo(",".join(keys))
                for r in results:
                    click.echo(",".join(str(r.get(k, "")) for k in keys))
        else:
            for r in results:
                if "text" in r:
                    click.echo(r["text"])
                elif "value" in r:
                    click.echo(r["value"])


@cli.command()
@click.argument("url")
@click.option(
    "-s", "--selector",
    required=True,
    help="CSS selector for items to extract.",
)
@click.option(
    "-n", "--next-selector",
    help="CSS selector for the 'next page' link.",
)
@click.option(
    "-p", "--page-param",
    help="URL parameter name for page number.",
)
@click.option(
    "--max-pages",
    type=int,
    default=10,
    help="Maximum number of pages to scrape.",
)
@click.option(
    "-o", "--output",
    type=click.Path(),
    required=True,
    help="Output file path (CSV or JSON).",
)
@click.option(
    "--delay",
    type=float,
    default=2.0,
    help="Delay between requests in seconds.",
)
@click.option(
    "-v", "--verbose",
    is_flag=True,
    help="Enable verbose output.",
)
def paginate(
    url: str,
    selector: str,
    next_selector: Optional[str],
    page_param: Optional[str],
    max_pages: int,
    output: str,
    delay: float,
    verbose: bool,
) -> None:
    """
    Scrape multiple pages with pagination.

    Examples:

    \b
    # Scrape with next button pagination
    webscraper paginate https://blog.com -s ".post" -n ".next-page" -o posts.json

    \b
    # Scrape with page number parameter
    webscraper paginate https://shop.com/products -s ".product" -p "page" -o products.csv
    """
    if not next_selector and not page_param:
        click.echo("Error: Either --next-selector or --page-param is required.", err=True)
        sys.exit(1)

    rate_limiter = RateLimiter(min_delay=delay, randomize=True)

    if next_selector:
        paginator = NextButtonPaginator(next_selector, max_pages=max_pages)
    else:
        paginator = PageNumberPaginator(param_name=page_param, max_pages=max_pages)

    item_selector = CSSSelector(selector)
    all_items: list[dict[str, str]] = []

    try:
        with Scraper(rate_limiter=rate_limiter) as scraper:
            for page_url, html in paginator.iterate_pages(url, scraper.fetch):
                if verbose:
                    click.echo(f"Page {paginator.current_page}: {page_url}")

                soup = scraper.parse(html)
                items = item_selector.select_all(soup)

                for item in items:
                    text = item.get_text(strip=True) if hasattr(item, "get_text") else str(item)
                    all_items.append({
                        "page": paginator.current_page,
                        "url": page_url,
                        "text": text,
                    })

                if verbose:
                    click.echo(f"  Found {len(items)} items")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    path = Path(output)
    if path.suffix.lower() == ".csv":
        with CSVExporter(path) as exporter:
            exporter.write_rows(all_items)
    else:
        with JSONExporter(path) as exporter:
            exporter.write_rows(all_items)

    click.echo(f"Saved {len(all_items)} items from {paginator.current_page} pages to {output}")


@cli.command()
@click.argument("url")
@click.option(
    "-s", "--selector",
    required=True,
    help="CSS selector for items to extract.",
)
@click.option(
    "--max-scrolls",
    type=int,
    default=10,
    help="Maximum number of scroll actions.",
)
@click.option(
    "--scroll-pause",
    type=float,
    default=1.5,
    help="Pause between scrolls in seconds.",
)
@click.option(
    "-o", "--output",
    type=click.Path(),
    required=True,
    help="Output file path (CSV or JSON).",
)
@click.option(
    "-v", "--verbose",
    is_flag=True,
    help="Enable verbose output.",
)
def infinite(
    url: str,
    selector: str,
    max_scrolls: int,
    scroll_pause: float,
    output: str,
    verbose: bool,
) -> None:
    """
    Scrape infinite scroll pages using Selenium.

    Examples:

    \b
    # Scrape an infinite scroll feed
    webscraper infinite https://social-feed.com -s ".post" -o posts.json
    """
    if verbose:
        click.echo(f"Scraping infinite scroll page: {url}")

    item_selector = CSSSelector(selector)

    try:
        with SeleniumScraper(headless=True) as scraper:
            scraper.fetch(url)

            if verbose:
                click.echo("Scrolling page...")

            html = scraper.scroll_infinite(max_scrolls=max_scrolls, pause=scroll_pause)
            soup = scraper.parse(html)

            items = item_selector.select_all(soup)
            results = []

            for item in items:
                text = item.get_text(strip=True) if hasattr(item, "get_text") else str(item)
                results.append({"text": text})

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    path = Path(output)
    if path.suffix.lower() == ".csv":
        with CSVExporter(path) as exporter:
            exporter.write_rows(results)
    else:
        with JSONExporter(path) as exporter:
            exporter.write_rows(results)

    click.echo(f"Saved {len(results)} items to {output}")


@cli.command()
@click.argument("url")
@click.option(
    "-o", "--output",
    type=click.Path(),
    default="screenshot.png",
    help="Output file path for screenshot.",
)
@click.option(
    "--wait",
    type=float,
    default=2.0,
    help="Seconds to wait before taking screenshot.",
)
def screenshot(url: str, output: str, wait: float) -> None:
    """
    Take a screenshot of a webpage.

    Example:
        webscraper screenshot https://example.com -o page.png
    """
    click.echo(f"Taking screenshot of: {url}")

    try:
        with SeleniumScraper(headless=True) as scraper:
            scraper.fetch(url, wait_time=wait)
            scraper.screenshot(output)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    click.echo(f"Screenshot saved to: {output}")


@cli.command()
@click.argument("urls", nargs=-1, required=True)
@click.option(
    "-o", "--output",
    type=click.Path(),
    required=True,
    help="Output file path (CSV or JSON).",
)
@click.option(
    "--delay",
    type=float,
    default=1.0,
    help="Delay between requests in seconds.",
)
@click.option(
    "-v", "--verbose",
    is_flag=True,
    help="Enable verbose output.",
)
def batch(urls: tuple[str, ...], output: str, delay: float, verbose: bool) -> None:
    """
    Fetch multiple URLs and save their content.

    Example:
        webscraper batch url1.com url2.com url3.com -o results.json
    """
    rate_limiter = RateLimiter(min_delay=delay, randomize=True)
    results: list[dict[str, str]] = []

    with Scraper(rate_limiter=rate_limiter) as scraper:
        for url in urls:
            if verbose:
                click.echo(f"Fetching: {url}")
            try:
                html = scraper.fetch(url)
                soup = scraper.parse(html)
                title_elem = soup.find("title")
                title = title_elem.get_text(strip=True) if title_elem else ""
                results.append({
                    "url": url,
                    "title": title,
                    "status": "success",
                })
            except Exception as e:
                results.append({
                    "url": url,
                    "title": "",
                    "status": f"error: {e}",
                })

    path = Path(output)
    if path.suffix.lower() == ".csv":
        with CSVExporter(path) as exporter:
            exporter.write_rows(results)
    else:
        with JSONExporter(path) as exporter:
            exporter.write_rows(results)

    success_count = sum(1 for r in results if r["status"] == "success")
    click.echo(f"Processed {len(urls)} URLs ({success_count} successful), saved to {output}")


def main() -> None:
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
