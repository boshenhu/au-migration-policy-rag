from __future__ import annotations

import re
from html import unescape
from html.parser import HTMLParser

SKIP_TAGS = {"script", "style", "noscript", "template"}
LAYOUT_TAGS = {"header", "footer", "nav", "aside"}
BLOCK_TAGS = {
    "address",
    "article",
    "blockquote",
    "dd",
    "div",
    "dl",
    "dt",
    "fieldset",
    "figcaption",
    "figure",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "hr",
    "li",
    "main",
    "ol",
    "p",
    "pre",
    "section",
    "table",
    "tbody",
    "td",
    "tfoot",
    "th",
    "thead",
    "tr",
    "ul",
}


class _PolicyHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._text_parts: list[str] = []
        self._title_parts: list[str] = []
        self._in_title = False
        self._skip_depth = 0
        self._layout_depth = 0

    @property
    def text(self) -> str:
        return normalize_text("".join(self._text_parts))

    @property
    def title(self) -> str:
        return normalize_text("".join(self._title_parts))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in SKIP_TAGS:
            self._skip_depth += 1
            return
        if tag in LAYOUT_TAGS:
            self._layout_depth += 1
            return
        if tag == "title":
            self._in_title = True
        if tag in BLOCK_TAGS and self._text_parts and not self._text_parts[-1].endswith("\n"):
            self._text_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1
            return
        if tag in LAYOUT_TAGS and self._layout_depth:
            self._layout_depth -= 1
            if not self._layout_depth:
                self._text_parts.append("\n")
            return
        if tag == "title":
            self._in_title = False
        if tag in BLOCK_TAGS and self._text_parts and not self._text_parts[-1].endswith("\n"):
            self._text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth or self._layout_depth:
            return
        if self._in_title:
            self._title_parts.append(data)
        else:
            self._text_parts.append(data)


def normalize_text(value: str) -> str:
    value = unescape(value)
    value = value.replace("\xa0", " ")
    value = re.sub(r"[ \t\r\f\v]+", " ", value)
    value = re.sub(r"\n[ ]+", "\n", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def extract_html(raw_html: str) -> tuple[str, str]:
    """Extract a page title and readable text from raw HTML."""
    parser = _PolicyHTMLParser()
    parser.feed(raw_html)
    parser.close()
    return parser.title, parser.text