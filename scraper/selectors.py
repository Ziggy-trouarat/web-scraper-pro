"""CSS and XPath selector utilities."""

from abc import ABC, abstractmethod
from typing import Any, Optional
from bs4 import BeautifulSoup, Tag
from lxml import etree


class Selector(ABC):
    """Base class for selectors."""

    def __init__(self, expression: str):
        """
        Initialize the selector.

        Args:
            expression: The selector expression (CSS or XPath).
        """
        self.expression = expression

    @abstractmethod
    def select_one(self, content: BeautifulSoup | Tag | str) -> Optional[Tag | str]:
        """Select a single element."""
        pass

    @abstractmethod
    def select_all(self, content: BeautifulSoup | Tag | str) -> list[Tag | str]:
        """Select all matching elements."""
        pass

    def extract_text(
        self, content: BeautifulSoup | Tag | str, strip: bool = True
    ) -> Optional[str]:
        """Extract text from the first matching element."""
        result = self.select_one(content)
        if result is None:
            return None
        if isinstance(result, str):
            return result.strip() if strip else result
        text = result.get_text()
        return text.strip() if strip else text

    def extract_all_text(
        self, content: BeautifulSoup | Tag | str, strip: bool = True
    ) -> list[str]:
        """Extract text from all matching elements."""
        results = self.select_all(content)
        texts = []
        for result in results:
            if isinstance(result, str):
                text = result.strip() if strip else result
            else:
                text = result.get_text()
                text = text.strip() if strip else text
            texts.append(text)
        return texts

    def extract_attr(
        self, content: BeautifulSoup | Tag | str, attr: str
    ) -> Optional[str]:
        """Extract an attribute from the first matching element."""
        result = self.select_one(content)
        if result is None or isinstance(result, str):
            return None
        value = result.get(attr)
        if isinstance(value, list):
            return " ".join(value)
        return value


class CSSSelector(Selector):
    """CSS selector implementation."""

    def select_one(self, content: BeautifulSoup | Tag | str) -> Optional[Tag]:
        """Select a single element using CSS selector."""
        if isinstance(content, str):
            content = BeautifulSoup(content, "lxml")
        return content.select_one(self.expression)

    def select_all(self, content: BeautifulSoup | Tag | str) -> list[Tag]:
        """Select all matching elements using CSS selector."""
        if isinstance(content, str):
            content = BeautifulSoup(content, "lxml")
        return content.select(self.expression)


class XPathSelector(Selector):
    """XPath selector implementation."""

    def _to_tree(self, content: BeautifulSoup | Tag | str) -> etree._Element:
        """Convert content to lxml tree."""
        if isinstance(content, str):
            return etree.HTML(content)
        return etree.HTML(str(content))

    def select_one(self, content: BeautifulSoup | Tag | str) -> Optional[Any]:
        """Select a single element using XPath."""
        tree = self._to_tree(content)
        results = tree.xpath(self.expression)
        if not results:
            return None
        result = results[0]
        if isinstance(result, str):
            return result
        return BeautifulSoup(etree.tostring(result, encoding="unicode"), "lxml").body.contents[0] if result is not None else None

    def select_all(self, content: BeautifulSoup | Tag | str) -> list[Any]:
        """Select all matching elements using XPath."""
        tree = self._to_tree(content)
        results = tree.xpath(self.expression)
        parsed = []
        for result in results:
            if isinstance(result, str):
                parsed.append(result)
            else:
                soup = BeautifulSoup(etree.tostring(result, encoding="unicode"), "lxml")
                if soup.body and soup.body.contents:
                    parsed.append(soup.body.contents[0])
        return parsed


class SelectorChain:
    """Chain multiple selectors together."""

    def __init__(self, *selectors: Selector):
        """
        Initialize with a chain of selectors.

        Args:
            selectors: Selectors to chain, applied in order.
        """
        self.selectors = list(selectors)

    def select_one(self, content: BeautifulSoup | Tag | str) -> Optional[Tag | str]:
        """Apply selectors in chain, returning first match at each level."""
        current = content
        for selector in self.selectors:
            result = selector.select_one(current)
            if result is None:
                return None
            current = result
        return current

    def select_all(self, content: BeautifulSoup | Tag | str) -> list[Tag | str]:
        """Apply selectors, getting all matches at the final level."""
        if not self.selectors:
            return []

        current_items = [content]
        for selector in self.selectors[:-1]:
            next_items = []
            for item in current_items:
                result = selector.select_one(item)
                if result is not None:
                    next_items.append(result)
            current_items = next_items

        final_results = []
        for item in current_items:
            final_results.extend(self.selectors[-1].select_all(item))
        return final_results


def css(expression: str) -> CSSSelector:
    """Shorthand for creating a CSS selector."""
    return CSSSelector(expression)


def xpath(expression: str) -> XPathSelector:
    """Shorthand for creating an XPath selector."""
    return XPathSelector(expression)
