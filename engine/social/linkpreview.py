"""
engine/social/linkpreview.py — BOSS 33: Link preview (og:title, og:image, og:description)
"""
import re

URL_REGEX = re.compile(r'https?://[^\s<>"{}|\\^`\[\]]+')

class LinkPreview:
    def __init__(self, url, title='', image='', description=''):
        self.url = url
        self.title = title
        self.image = image
        self.description = description

class LinkPreviewFetcher:
    @staticmethod
    def find_urls(text):
        return URL_REGEX.findall(text)

    @staticmethod
    async def fetch(url):
        try:
            import httpx
            from html.parser import HTMLParser

            class OGParser(HTMLParser):
                def __init__(self):
                    super().__init__()
                    self.og = {}
                def handle_starttag(self, tag, attrs):
                    if tag == 'meta':
                        d = dict(attrs)
                        prop = d.get('property', '')
                        if prop.startswith('og:'):
                            self.og[prop[3:]] = d.get('content', '')

            async with httpx.AsyncClient(timeout=5, follow_redirects=True) as c:
                r = await c.get(url, headers={'User-Agent': 'BridNet/1.0'})
                p = OGParser()
                p.feed(r.text[:50000])
                return LinkPreview(
                    url=url,
                    title=p.og.get('title', ''),
                    image=p.og.get('image', ''),
                    description=p.og.get('description', ''),
                )
        except Exception:
            return LinkPreview(url=url)