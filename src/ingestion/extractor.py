from __future__ import annotations

import json
import re
from html import unescape
from html.parser import HTMLParser
from typing import Any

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
HEADING_TAGS = {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}
HIDDEN_VALUE_MIN_LENGTH = 100
HIDDEN_NAME_EXCLUDE_TOKENS = ("__", "image", "banner", "viewstate", "eventvalidation")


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
        if tag in BLOCK_TAGS and self._text_parts:
            separator = "\n\n\n" if tag in HEADING_TAGS else "\n"
            if not self._text_parts[-1].endswith(separator):
                self._text_parts.append(separator)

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
        if not data.strip() and '\n' in data:
            return
        if self._in_title:
            self._title_parts.append(data)
        else:
            self._text_parts.append(data)


class _HiddenInputParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "input":
            return
        attributes = {key.lower(): value for key, value in attrs}
        if attributes.get("type", "").lower() != "hidden":
            return
        name = attributes.get("name") or attributes.get("id") or ""
        value = attributes.get("value") or ""
        if len(value) < HIDDEN_VALUE_MIN_LENGTH:
            return
        lowered_name = name.lower()
        if any(token in lowered_name for token in HIDDEN_NAME_EXCLUDE_TOKENS):
            return
        self.items.append((name, value))


class _FragmentTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._text_parts: list[str] = []
        self._skip_depth = 0

    @property
    def text(self) -> str:
        return normalize_text("".join(self._text_parts))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in SKIP_TAGS:
            self._skip_depth += 1
        elif tag.lower() in BLOCK_TAGS and self._text_parts:
            separator = "\n\n\n" if tag.lower() in HEADING_TAGS else "\n"
            if not self._text_parts[-1].endswith(separator):
                self._text_parts.append(separator)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1
        elif tag.lower() in BLOCK_TAGS and self._text_parts and not self._text_parts[-1].endswith("\n"):
            self._text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if not data.strip() and '\n' in data:
            return
        self._text_parts.append(data)


def normalize_text(value: str) -> str:
    value = unescape(value)
    value = value.replace("\xa0", " ")
    value = re.sub(r"[ \t\r\f\v]+", " ", value)
    value = re.sub(r"\n[ ]+", "\n", value)
    value = re.sub(r"\n{4,}", "\n\n\n", value)
    return value.strip()


def _strip_html_fragment(value: str) -> str:
    parser = _FragmentTextParser()
    parser.feed(value)
    parser.close()
    return parser.text


def _collect_json_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        strings: list[str] = []
        for child in value.values():
            strings.extend(_collect_json_strings(child))
        return strings
    if isinstance(value, list):
        strings = []
        for child in value:
            strings.extend(_collect_json_strings(child))
        return strings
    return []


def _json_blocks(value: Any) -> list[str]:
    if isinstance(value, str):
        text = _strip_html_fragment(value)
        return [text] if text else []
    if isinstance(value, list):
        return [block for child in value for block in _json_blocks(child)]
    if isinstance(value, dict):
        blocks: list[str] = []
        direct_strings = [child for child in value.values() if isinstance(child, str)]
        if direct_strings:
            texts = [_strip_html_fragment(child) for child in direct_strings]
            direct_block = '\n'.join(text for text in texts if text)
            if direct_block:
                blocks.append(direct_block)
        for child in value.values():
            if not isinstance(child, str):
                blocks.extend(_json_blocks(child))
        return blocks
    return []


def _hidden_value_text(value: str) -> str:
    decoded = unescape(value).strip()
    if decoded.startswith(("{", "[")):
        try:
            parsed = json.loads(decoded)
        except json.JSONDecodeError:
            pass
        else:
            return "\n\n\n".join(block for block in _json_blocks(parsed) if block)
    return _strip_html_fragment(decoded)



def _title_from_hidden_values(items: list[tuple[str, str]]) -> str:
    for _, value in items:
        decoded = unescape(value).strip()
        if not decoded.startswith(("{", "[")):
            continue
        try:
            parsed = json.loads(decoded)
        except json.JSONDecodeError:
            continue
        if not isinstance(parsed, dict):
            continue
        heading = parsed.get("visaSubclassHeading")
        title = parsed.get("title")
        if isinstance(heading, str) and isinstance(title, str) and heading and title:
            return normalize_text(f"{heading} - {title}")
        if isinstance(heading, str) and heading:
            return normalize_text(heading)
        if isinstance(title, str) and title:
            return normalize_text(title)
    return ""

def extract_html(raw_html: str) -> tuple[str, str]:
    """Extract a page title and readable text from visible HTML and hidden page-schema fields."""
    parser = _PolicyHTMLParser()
    hidden_parser = _HiddenInputParser()
    parser.feed(raw_html)
    hidden_parser.feed(raw_html)
    parser.close()
    hidden_parser.close()

    hidden_texts = [_hidden_value_text(value) for _, value in hidden_parser.items]
    visible_text = parser.text
    hidden_text = "\n\n\n".join(text for text in hidden_texts if text)
    combined_text = "\n\n\n".join(part for part in (visible_text, hidden_text) if part)

    title = parser.title or _title_from_hidden_values(hidden_parser.items)
    return title, normalize_text(combined_text)
