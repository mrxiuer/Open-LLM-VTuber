"""Web Search and Browse MCP Server for Open-LLM-VTuber.

This server provides web search and browsing capabilities:
- Web search using Bing
- Web page content extraction and analysis

"""

import asyncio
import re
from typing import Any
from urllib.parse import urlparse

import httpx
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

# Create the MCP server
app = Server("web-operations")

# Default timeout for HTTP requests
DEFAULT_TIMEOUT = 30.0


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available web operation tools."""
    return [
        Tool(
            name="web_search",
            description="Search the web using Bing. Returns search results with titles, URLs, and descriptions. Good for finding any web content.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query string"},
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results to return (default: 10)",
                        "default": 10,
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="web_fetch",
            description="Fetch and extract content from a web page. Returns the page title, main text content, and key information. Good for reading articles, documentation, or any web page.",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The URL of the web page to fetch",
                    },
                    "extract_images": {
                        "type": "boolean",
                        "description": "Whether to extract image URLs from the page",
                        "default": False,
                    },
                },
                "required": ["url"],
            },
        ),
        Tool(
            name="web_summarize",
            description="Fetch a web page and provide a concise summary of its content. Best for long articles or pages where you want to understand the main points quickly.",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The URL of the web page to summarize",
                    }
                },
                "required": ["url"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls."""
    try:
        if name == "web_search":
            return await web_search(arguments)
        elif name == "web_fetch":
            return await web_fetch(arguments)
        elif name == "web_summarize":
            return await web_summarize(arguments)
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def web_search(args: dict) -> list[TextContent]:
    """Search the web using Bing."""
    query = args["query"]
    max_results = args.get("max_results", 10)

    try:
        async with httpx.AsyncClient(
            timeout=DEFAULT_TIMEOUT, follow_redirects=True
        ) as client:
            # Bing search
            response = await client.get(
                "https://www.bing.com/search",
                params={"q": query, "first": 0, "count": max_results},
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                },
            )

            if response.status_code != 200:
                return [
                    TextContent(
                        type="text",
                        text=f"Search failed with status: {response.status_code}",
                    )
                ]

            html = response.text
            results = []

            # Bing result patterns
            # Use h2 pattern which is more reliable
            h2_pattern = (
                r'<h2[^>]*>.*?<a[^>]+href="(https?://[^"&;]+)"[^>]*>([^<]+)</a>.*?</h2>'
            )
            matches = re.findall(h2_pattern, html, re.DOTALL)

            # Fallback: general result links
            if not matches:
                link_pattern = r'<a[^>]+href="(https?://[^"&;]+)"[^>]*>([^<]+)</a>'
                matches = re.findall(link_pattern, html, re.DOTALL)

            seen_urls = set()
            count = 0

            for url, title in matches:
                # Skip internal Bing links
                if any(
                    x in url
                    for x in [
                        "bing.com",
                        "microsoft.com",
                        "linkedin.com/ads",
                        "facebook.com/plugins",
                        "github.com/features/copilot",
                    ]
                ):
                    continue
                if url in seen_urls:
                    continue
                if not title or len(title.strip()) < 3:
                    continue

                # Clean title
                title = title.strip()

                # Try to find description in nearby p tag
                desc = ""
                url_escaped = re.escape(url)
                desc_pattern = rf"{url_escaped}.*?<p[^>]*>(.{{0,300}}?)</p>"
                desc_match = re.search(desc_pattern, html, re.DOTALL)
                if desc_match:
                    desc = re.sub(r"<[^>]+>", "", desc_match.group(1)).strip()
                    desc = re.sub(r"\s+", " ", desc)
                    if len(desc) > 150:
                        desc = desc[:150] + "..."

                if title and len(title) > 2 and count < max_results:
                    result_text = f"{count + 1}. **{title}**\n   {url}"
                    if desc:
                        result_text += f"\n   📝 {desc}"
                    results.append(result_text)
                    seen_urls.add(url)
                    count += 1

            if not results:
                return [TextContent(type="text", text=f"No results found for: {query}")]

            result_text = (
                f"🔍 Search results for: **{query}** (Bing)\n\n" + "\n\n".join(results)
            )
            return [TextContent(type="text", text=result_text)]

    except Exception as e:
        return [TextContent(type="text", text=f"Search error: {str(e)}")]


async def web_fetch(args: dict) -> list[TextContent]:
    """Fetch content from a web page."""
    url = args["url"]
    # Coerce to boolean in case string "True"/"False" is passed
    extract_images_raw = args.get("extract_images", False)
    if isinstance(extract_images_raw, str):
        extract_images = extract_images_raw.lower() in ("true", "1", "yes")
    else:
        extract_images = bool(extract_images_raw)

    # Validate URL
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return [TextContent(type="text", text=f"Invalid URL: {url}")]

    try:
        async with httpx.AsyncClient(
            timeout=DEFAULT_TIMEOUT, follow_redirects=True
        ) as client:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            response = await client.get(url, headers=headers)

            if response.status_code != 200:
                return [
                    TextContent(
                        type="text",
                        text=f"Failed to fetch page, status: {response.status_code}",
                    )
                ]

            html = response.text

            # Extract title
            title_match = re.search(r"<title[^>]*>([^<]+)</title>", html, re.IGNORECASE)
            title = title_match.group(1).strip() if title_match else "No title"

            # Clean up title
            title = re.sub(r"\s+", " ", title)

            # Remove script and style elements
            html_clean = re.sub(
                r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE
            )
            html_clean = re.sub(
                r"<style[^>]*>.*?</style>",
                "",
                html_clean,
                flags=re.DOTALL | re.IGNORECASE,
            )

            # Extract main text content
            # Remove HTML tags
            text = re.sub(r"<[^>]+>", " ", html_clean)
            # Normalize whitespace
            text = re.sub(r"\s+", " ", text)
            # Decode HTML entities
            text = text.replace("&nbsp;", " ")
            text = text.replace("&amp;", "&")
            text = text.replace("&lt;", "<")
            text = text.replace("&gt;", ">")
            text = text.replace("&quot;", '"')
            text = text.replace("&#39;", "'")

            # Truncate if too long
            max_chars = 8000
            if len(text) > max_chars:
                text = text[:max_chars] + "..."

            # Extract images if requested
            image_info = ""
            if extract_images:
                img_pattern = r'<img[^>]+src="([^"]+)"'
                images = re.findall(img_pattern, html, re.IGNORECASE)
                if images:
                    image_info = f"\n\n--- Images Found ({len(images)} total, showing first 10) ---\n"
                    for i, img in enumerate(images[:10]):
                        if not img.startswith("data:"):  # Skip inline images
                            image_info += f"{i + 1}. {img}\n"

            result = f"📄 **{title}**\n🔗 {url}\n\n--- Content ---\n{text}{image_info}"
            return [TextContent(type="text", text=result)]

    except Exception as e:
        return [TextContent(type="text", text=f"Error fetching page: {str(e)}")]


async def web_summarize(args: dict) -> list[TextContent]:
    """Summarize a web page."""
    url = args["url"]

    # First fetch the content
    fetch_result = await web_fetch({"url": url, "extract_images": False})

    if "Error" in fetch_result[0].text:
        return fetch_result

    # Parse out the content part
    content = fetch_result[0].text

    # Try to find content after "--- Content ---"
    if "--- Content ---" in content:
        content = content.split("--- Content ---")[1]

    # Basic summarization - extract first few paragraphs
    # Split into sentences/paragraphs
    paragraphs = content.split(". ")

    # Take first 5 sentences as summary
    summary_sentences = []
    for para in paragraphs[:5]:
        if para.strip() and len(para.strip()) > 20:
            summary_sentences.append(para.strip())

    summary = ". ".join(summary_sentences)
    if not summary.endswith("."):
        summary += "."

    # Get title from original
    title_match = re.search(r"\*\*(.+?)\*\*", content)
    title = title_match.group(1) if title_match else "Web Page"

    result = f"📄 **{title}**\n🔗 {url}\n\n--- Summary ---\n{summary}\n\n(For full content, use web_fetch tool)"
    return [TextContent(type="text", text=result)]


async def main():
    """Main entry point for the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
