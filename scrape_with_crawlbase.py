"""Scrape a web page with Crawlbase and summarize it with Claude.

This example keeps the scraping layer intentionally small:
1. Crawlbase fetches the target page.
2. Crawlbase returns the page as markdown.
3. Claude optionally extracts structured insights from that markdown.
"""

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass
from pathlib import Path

import requests
from dotenv import load_dotenv


CRAWLBASE_API_URL = "https://api.crawlbase.com/"
DEFAULT_MODEL = "claude-sonnet-4-5"
DEFAULT_PROMPT = (
    "Extract the most useful product or page details from this markdown. "
    "Return concise bullet points and include the page title, price, rating, "
    "availability, and important notes when they are present."
)


@dataclass(frozen=True)
class CrawlbaseResult:
    """Important pieces returned by the Crawlbase Crawling API."""

    markdown: str
    crawled_url: str
    original_status: str
    cb_status: str


def fetch_with_crawlbase(
    url: str,
    token: str,
    *,
    use_js: bool = False,
    page_wait: int | None = None,
    ajax_wait: bool = False,
    readability: bool = False,
    timeout: int = 90,
) -> CrawlbaseResult:
    """Fetch a URL through Crawlbase and return markdown content."""

    params: dict[str, str | int] = {
        "token": token,
        "url": url,
        "format": "md",
    }

    if readability:
        params["md_readability"] = "true"

    if use_js:
        if page_wait is not None:
            params["page_wait"] = page_wait
        if ajax_wait:
            params["ajax_wait"] = "true"

    response = requests.get(CRAWLBASE_API_URL, params=params, timeout=timeout)
    response.raise_for_status()

    original_status = response.headers.get("original_status", "unknown")
    cb_status = response.headers.get("cb_status", "unknown")

    if cb_status != "200":
        raise RuntimeError(
            "Crawlbase could not crawl the page successfully. "
            f"cb_status={cb_status}, original_status={original_status}"
        )

    return CrawlbaseResult(
        markdown=response.text,
        crawled_url=response.headers.get("url", url),
        original_status=original_status,
        cb_status=cb_status,
    )


def save_markdown(markdown: str, output_path: Path) -> None:
    """Save markdown output so readers can inspect what Claude receives."""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")


def analyze_with_claude(markdown: str, prompt: str, *, model: str = DEFAULT_MODEL) -> str:
    """Ask Claude to extract useful information from the Crawlbase markdown."""

    try:
        from anthropic import Anthropic
    except ImportError as exc:
        raise RuntimeError(
            "Install the Anthropic SDK with `pip install anthropic` to use Claude analysis."
        ) from exc

    client = Anthropic()
    message = client.messages.create(
        model=model,
        max_tokens=700,
        temperature=0,
        messages=[
            {
                "role": "user",
                "content": (
                    f"{prompt}\n\n"
                    "Here is the markdown from Crawlbase:\n\n"
                    f"{markdown[:20000]}"
                ),
            }
        ],
    )

    return "\n".join(
        block.text for block in message.content if getattr(block, "type", None) == "text"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scrape a web page with Crawlbase markdown and optionally analyze it with Claude."
    )
    parser.add_argument("url", help="The page URL to scrape.")
    parser.add_argument(
        "--use-js",
        action="store_true",
        help="Use the Crawlbase JavaScript token for pages that need browser rendering.",
    )
    parser.add_argument(
        "--page-wait",
        type=int,
        default=None,
        help="Milliseconds to wait before Crawlbase captures JavaScript-rendered HTML.",
    )
    parser.add_argument(
        "--ajax-wait",
        action="store_true",
        help="Ask Crawlbase to wait for AJAX requests before returning content.",
    )
    parser.add_argument(
        "--readability",
        action="store_true",
        help="Use Crawlbase md_readability=true for article-style pages.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("crawlbase_output.md"),
        help="Where to save the markdown returned by Crawlbase.",
    )
    parser.add_argument(
        "--prompt",
        default=DEFAULT_PROMPT,
        help="Prompt Claude should use to analyze the markdown.",
    )
    parser.add_argument(
        "--skip-claude",
        action="store_true",
        help="Only fetch and save markdown; do not call Claude.",
    )
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    args = parse_args()

    regular_token = os.getenv("CRAWLBASE_REGULAR_TOKEN")
    js_token = os.getenv("CRAWLBASE_JS_TOKEN")
    token = js_token if args.use_js else regular_token

    if not token:
        env_name = "CRAWLBASE_JS_TOKEN" if args.use_js else "CRAWLBASE_REGULAR_TOKEN"
        raise SystemExit(f"Missing {env_name}. Add it to your environment or .env file.")

    result = fetch_with_crawlbase(
        args.url,
        token,
        use_js=args.use_js,
        page_wait=args.page_wait,
        ajax_wait=args.ajax_wait,
        readability=args.readability,
    )
    save_markdown(result.markdown, args.output)

    print(f"Crawled URL: {result.crawled_url}")
    print(f"Crawlbase status: cb_status={result.cb_status}, original_status={result.original_status}")
    print(f"Markdown saved to: {args.output}")

    if args.skip_claude:
        return

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY is not set, so Claude analysis was skipped.")
        return

    model = os.getenv("ANTHROPIC_MODEL", DEFAULT_MODEL)
    analysis = analyze_with_claude(result.markdown, args.prompt, model=model)
    print("\nClaude analysis:\n")
    print(analysis)


if __name__ == "__main__":
    main()
