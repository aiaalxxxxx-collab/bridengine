"""
engine/media/gif.py — BOSS 16: GIF search via Tenor/Giphy
"""
import json

T_GIF = 91

class GifSearcher:
    TENOR_URL = "https://tenor.googleapis.com/v2/search"
    GIPHY_URL = "https://api.giphy.com/v1/gifs/search"

    def __init__(self, tenor_key=None, giphy_key=None):
        self.tenor_key = tenor_key
        self.giphy_key = giphy_key

    async def search_tenor(self, query, limit=20):
        if not self.tenor_key:
            return []
        try:
            import httpx
            async with httpx.AsyncClient() as c:
                r = await c.get(self.TENOR_URL, params={
                    'q': query, 'key': self.tenor_key,
                    'limit': limit, 'media_filter': 'gif,tinygif'
                })
                data = r.json()
                return [
                    {'id': item['id'],
                     'url': item['media_formats']['gif']['url'],
                     'preview': item['media_formats']['tinygif']['url'],
                     'size': item['media_formats']['gif'].get('size', 0)}
                    for item in data.get('results', [])
                ]
        except Exception:
            return []

    async def search_giphy(self, query, limit=20):
        if not self.giphy_key:
            return []
        try:
            import httpx
            async with httpx.AsyncClient() as c:
                r = await c.get(self.GIPHY_URL, params={
                    'q': query, 'api_key': self.giphy_key, 'limit': limit
                })
                data = r.json()
                return [
                    {'id': item['id'],
                     'url': item['images']['original']['url'],
                     'preview': item['images']['fixed_width_small']['url'],
                     'size': int(item['images']['original'].get('size', 0))}
                    for item in data.get('data', [])
                ]
        except Exception:
            return []

    async def search(self, query, limit=20):
        results = await self.search_tenor(query, limit)
        if not results:
            results = await self.search_giphy(query, limit)
        return results