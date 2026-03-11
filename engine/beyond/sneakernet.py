""""Sneakernet — export encrypted bundle to USB, import on other device."""
import os, json, base64, time
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305


class SneakernetExporter:
    def __init__(self, key=None):
        self.key = key or ChaCha20Poly1305.generate_key()

    def export_messages(self, messages, output_path):
        payload = json.dumps(messages, default=str).encode()
        nonce = os.urandom(12)
        aead = ChaCha20Poly1305(self.key)
        ct = aead.encrypt(nonce, payload, None)

        bundle = {
            "version": 1,
            "ts": int(time.time()),
            "nonce": base64.b64encode(nonce).decode(),
            "data": base64.b64encode(ct).decode(),
            "count": len(messages),
        }
        with open(output_path, "w") as f:
            json.dump(bundle, f)
        return self.key


class SneakernetImporter:
    def __init__(self, key):
        self.key = key

    def import_bundle(self, input_path):
        with open(input_path) as f:
            bundle = json.load(f)
        nonce = base64.b64decode(bundle["nonce"])
        ct = base64.b64decode(bundle["data"])
        aead = ChaCha20Poly1305(self.key)
        payload = aead.decrypt(nonce, ct, None)
        return json.loads(payload)
