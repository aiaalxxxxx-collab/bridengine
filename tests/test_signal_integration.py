"""Signal Protocol integration test — KeyPair, MessageCrypto, SealedSender."""
import unittest


class TestSignalIntegration(unittest.TestCase):

    def test_full_flow(self):
        from engine.crypto.real_crypto import KeyPair, MessageCrypto

        alice = KeyPair()
        bob = KeyPair()

        # Shared secret via X25519 DH
        alice_secret = alice.shared_secret(bob.public_bytes())
        bob_secret = bob.shared_secret(alice.public_bytes())
        self.assertEqual(alice_secret, bob_secret)

        # Encrypt/decrypt
        mc = MessageCrypto()
        key = mc.derive_key(alice_secret)
        ct = mc.encrypt(key, "Hello Bob!")
        pt = mc.decrypt(key, ct)
        self.assertEqual(pt, "Hello Bob!")

    def test_sealed_sender(self):
        from engine.crypto.real_crypto import KeyPair
        from engine.crypto.sealed import SealedSender

        alice = KeyPair()
        bob = KeyPair()
        ss = SealedSender()

        sealed = SealedSender.seal_simple(bob.public_bytes(), alice.public_bytes(), b"secret msg")
        self.assertIsInstance(sealed, bytes)
        self.assertTrue(len(sealed) > 0)


if __name__ == "__main__":
    unittest.main()
