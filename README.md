<a href="https://crawlbase.com/signup?utm_source=github&utm_medium=readme&utm_campaign=crawling_api_banner" target="_blank">
  <img src="https://github.com/user-attachments/assets/afa4f6e7-25fb-442c-af2f-b4ddcfd62ab2" 
       alt="crawling-api-cta" 
       style="max-width: 100%; border: 0;">
</a>


# Web Scraping with Claude AI and Crawlbase

This example shows the shortest practical path from a website URL to Claude-ready
content:

1. Crawlbase fetches the page.
2. Crawlbase returns the page as markdown.
3. Claude optionally extracts useful details from that markdown.

## Setup

Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

Copy the example environment file and add your own keys:

```bash
copy .env.example .env
```

Required Crawlbase keys:

```env
CRAWLBASE_REGULAR_TOKEN=your_regular_token_here
CRAWLBASE_JS_TOKEN=your_javascript_token_here
```

Claude analysis is optional. Add this only if you want the script to send the
markdown to Claude:

```env
ANTHROPIC_API_KEY=your_anthropic_api_key_here
ANTHROPIC_MODEL=claude-sonnet-4-5
```

## Run

Fetch a page with the regular Crawlbase token and save markdown:

```bash
python scrape_with_crawlbase.py "https://example.com" --skip-claude
```

Use the JavaScript token for pages that need browser rendering:

```bash
python scrape_with_crawlbase.py "https://www.amazon.com/s?k=wireless+mouse" --use-js --page-wait 3000 --ajax-wait
```

Save the markdown to a custom file:

```bash
python scrape_with_crawlbase.py "https://example.com" --output output/example.md --skip-claude
```

For article-style pages, you can ask Crawlbase to return the main readable
content:

```bash
python scrape_with_crawlbase.py "https://example.com/blog-post" --readability
```

## Notes

- Use `--skip-claude` when you only want to test Crawlbase or save markdown.
- Keep real API keys in `.env` or your shell environment, not in the Python file.
- Crawlbase recommends a timeout of at least 90 seconds for API calls; the script
  uses 90 seconds by default.
