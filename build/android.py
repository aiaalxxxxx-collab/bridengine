""""Android Build — flet build apk, FCM push, adaptive UI."""
import subprocess

class AndroidBuilder:
    def __init__(self, app_name="BridNet", version="1.0.0", package="net.bridnet.app"):
        self.app_name = app_name
        self.version = version
        self.package = package

    def build_apk(self):
        cmd = ["flet", "build", "apk", "--product", self.app_name,
               "--org", self.package, "--build-version", self.version]
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.returncode == 0

    def setup_fcm(self, server_key):
        config = {
            "type": "service_account",
            "project_id": "bridnet",
            "messaging": {"server_key": server_key},
        }
        return config


class AdaptiveUI:
    """Responsive layout: sidebar → bottom nav on mobile."""

    @staticmethod
    def get_layout(width):
        if width >= 768:
            return "desktop"  # sidebar + main
        elif width >= 480:
            return "tablet"   # collapsible sidebar
        else:
            return "mobile"   # bottom nav, full screen views
