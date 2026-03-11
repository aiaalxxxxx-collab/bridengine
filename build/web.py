""""Web PWA — flet build web, manifest.json, service worker."""
import subprocess, json

class WebBuilder:
    def __init__(self, app_name="BridNet"):
        self.app_name = app_name

    def build(self):
        cmd = ["flet", "build", "web"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.returncode == 0

    def generate_manifest(self):
        manifest = {
            "name": self.app_name,
            "short_name": self.app_name,
            "start_url": "/",
            "display": "standalone",
            "background_color": "#0d0d15",
            "theme_color": "#7c5ce7",
            "icons": [
                {"src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
                {"src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
            ],
        }
        with open("build/web/manifest.json", "w") as f:
            json.dump(manifest, f, indent=2)
        return manifest
