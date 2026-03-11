""""Safety Numbers — fingerprint verification for key pairs."""
import hashlib


def compute_safety_number(pub_a: bytes, pub_b: bytes) -> str:
    """Generate 60-digit safety number from two public keys."""
    combined = b"".join(sorted([pub_a, pub_b]))
    digest = hashlib.sha256(combined).digest()
    # Convert to 60 decimal digits (5 groups of 12)
    num = int.from_bytes(digest, "big")
    digits = str(num)[-60:].zfill(60)
    # Format: 12345 12345 12345 12345 12345 12345 12345 12345 12345 12345 12345 12345
    return " ".join(digits[i:i+5] for i in range(0, 60, 5))


def safety_number_qr(pub_a: bytes, pub_b: bytes) -> bytes:
    """QR payload for safety number verification."""
    combined = b"".join(sorted([pub_a, pub_b]))
    return hashlib.sha256(combined).digest()


def verify_safety_number(displayed: str, pub_a: bytes, pub_b: bytes) -> bool:
    """Verify displayed number matches keys."""
    expected = compute_safety_number(pub_a, pub_b)
    return displayed == expected
