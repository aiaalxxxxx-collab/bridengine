""""Link Preview — og:title, og:image, og:description."""
import re


class LinkPreview:
    URL_REGEX = re.compile(r'https?://[^\s<>]+')

    def extract_urls(self, text):
        return self.URL_REGEX.findall(text)

    async def fetch_preview(self, url):
        try:
            import aiohttp
            from html.parser import HTMLParser

            async with aiohttp.ClientSession() as s:
                async with s.get(url, timeout=aiohttp.ClientTimeout(total=5)) as r:
                    html = await r.text()

            og = {}
            for tag in ["og:title", "og:description", "og:image"]:
                match = re.search(f'property="{tag}"\s+content="([^"]*)"', html)
                if not match:
                    match = re.search(f'content="([^"]*)"\s+property="{tag}"', html)
                if match:
                    og[tag.split(":")[1]] = match.group(1)

            if not og.get("title"):
                match = re.search(r"<title>([^<]*)</title>", html)
                if match:
                    og["title"] = match.group(1)

            return og or None
        except Exception:
            return None
