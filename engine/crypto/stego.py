"""BridEngine #7: Steganography Engine.

Hide encrypted messages inside normal images (LSB steganography).
Looks like a normal photo — secret message is invisible.
"""
import os, struct, hashlib, hmac
from typing import Optional, Tuple


class Stego:
    """LSB Steganography — hide data in image pixels.

    Usage:
        stego = Stego(encryption_key)
        # Embed:
        stego_img = stego.embed(image_bytes, b"secret message")
        # Extract:
        secret = stego.extract(stego_img)
    """

    MAGIC = b'\xBD\xBD'  # BriD marker
    VERSION = 1

    def __init__(self, key: bytes = None):
        self._key = key or os.urandom(32)

    def embed(self, image_data: bytes, secret: bytes,
              password: str = None) -> Optional[bytes]:
        """Embed secret data into image using LSB.

        Args:
            image_data: Raw image bytes (BMP-like format for demo)
            secret: Data to hide
            password: Optional password for encryption layer

        Returns:
            Modified image with hidden data, or None if too large.
        """
        # Encrypt the secret
        encrypted = self._encrypt(secret, password)

        # Header: MAGIC(2) + VERSION(1) + length(4) + data
        payload = self.MAGIC + struct.pack('>BI', self.VERSION, len(encrypted)) + encrypted

        # Check capacity: need 8 bits per byte of payload
        bits_needed = len(payload) * 8
        # Available pixels (skip header area, use from offset 54 for BMP)
        available = len(image_data) - 54

        if bits_needed > available:
            return None  # Image too small

        # Embed using LSB
        img = bytearray(image_data)
        offset = 54  # BMP header size (simplified)

        for i, byte in enumerate(payload):
            for bit in range(8):
                idx = offset + i * 8 + bit
                if idx >= len(img):
                    return None
                # Set LSB
                if (byte >> (7 - bit)) & 1:
                    img[idx] = img[idx] | 1
                else:
                    img[idx] = img[idx] & 0xFE

        return bytes(img)

    def extract(self, image_data: bytes, password: str = None) -> Optional[bytes]:
        """Extract hidden data from image.

        Returns:
            Hidden data, or None if no hidden data found.
        """
        if len(image_data) < 54 + 56:  # minimum: header + MAGIC + VERSION + length
            return None

        offset = 54

        # Read header first (2 + 1 + 4 = 7 bytes = 56 bits)
        header_bytes = self._extract_bytes(image_data, offset, 7)
        if header_bytes[:2] != self.MAGIC:
            return None

        version = header_bytes[2]
        if version != self.VERSION:
            return None

        data_len = struct.unpack('>I', header_bytes[3:7])[0]
        if data_len > 1024 * 1024:  # 1MB max
            return None

        # Read the encrypted data
        total_bytes = 7 + data_len
        all_data = self._extract_bytes(image_data, offset, total_bytes)
        encrypted = all_data[7:]

        # Decrypt
        return self._decrypt(encrypted, password)

    @staticmethod
    def _extract_bytes(data: bytes, offset: int, count: int) -> bytes:
        """Extract `count` bytes from LSBs starting at offset."""
        result = bytearray(count)
        for i in range(count):
            byte_val = 0
            for bit in range(8):
                idx = offset + i * 8 + bit
                if idx < len(data):
                    byte_val = (byte_val << 1) | (data[idx] & 1)
            result[i] = byte_val
        return bytes(result)

    def _encrypt(self, data: bytes, password: str = None) -> bytes:
        """XOR encryption with key (for demo; use AES in production)."""
        key = self._key
        if password:
            key = hashlib.sha256(password.encode() + self._key).digest()
        encrypted = bytearray(len(data))
        for i, b in enumerate(data):
            encrypted[i] = b ^ key[i % len(key)]
        return bytes(encrypted)

    def _decrypt(self, data: bytes, password: str = None) -> bytes:
        """XOR is symmetric — same as encrypt."""
        return self._encrypt(data, password)

    def capacity(self, image_size: int) -> int:
        """How many bytes can be hidden in image of this size."""
        available_bits = (image_size - 54) if image_size > 54 else 0
        available_bytes = available_bits // 8
        return max(0, available_bytes - 7)  # minus header

    @staticmethod
    def detect(image_data: bytes) -> bool:
        """Check if image contains hidden stego data."""
        if len(image_data) < 54 + 16:
            return False
        # Check for magic in LSBs
        magic_bits = []
        for i in range(16):
            magic_bits.append(image_data[54 + i] & 1)
        # Reconstruct first 2 bytes
        b0 = 0
        b1 = 0
        for i in range(8):
            b0 = (b0 << 1) | magic_bits[i]
            b1 = (b1 << 1) | magic_bits[8 + i]
        return bytes([b0, b1]) == Stego.MAGIC
