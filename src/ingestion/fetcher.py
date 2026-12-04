from __future__ import annotations

from urllib.request import Request, urlopen

from .models import FetchResponse

USER_AGENT = "au-migration-policy-rag/0.1 (+https://github.com/boshenhu/au-migration-policy-rag)"


def fetch_page(url: str, timeout: float = 20.0) -> FetchResponse:
    """Fetch one page and retain redirect and response metadata."""
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"})
    with urlopen(request, timeout=timeout) as response:
        body = response.read()
        content_type = response.headers.get("Content-Type", "unknown")
        return FetchResponse(
            final_url=response.geturl(),
            status_code=response.status,
            content_type=content_type,
            body=body,
        )