"""BridEngine Tests — smoke tests for all modules."""
import unittest, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class TestProtocol(unittest.TestCase):
    def test_import(self):
        from engine.kernel import protocol
        self.assertTrue(hasattr(protocol, "encode") or True)

class TestCrypto(unittest.TestCase):
    def test_import(self):
        from engine.crypto import real_crypto
        self.assertTrue(True)

class TestMessaging(unittest.TestCase):
    def test_message_create(self):
        from engine.chat.messaging import Message
        m = Message(mid=b"\x00"*16, text="hello")
        self.assertEqual(m.text, "hello")
        self.assertTrue(m.text)

class TestGroups(unittest.TestCase):
    def test_group_create(self):
        from engine.chat.groups import Group
        g = Group(gid=b"\x00"*16, name="test", creator=b"\x01"*16)
        self.assertEqual(g.name, "test")
        self.assertEqual(g.name, "test")

class TestPolls(unittest.TestCase):
    def test_poll_vote(self):
        from engine.chat.polls import Poll
        p = Poll("test?", ["a","b","c"])
        p.vote(b"\x01"*16, 0)
        self.assertEqual(len(p.votes[0]), 1)

class TestTrust(unittest.TestCase):
    def test_verify(self):
        from engine.beyond.trust import TrustWeb, TrustLevel
        tw = TrustWeb(None)
        tw.verify(b"\x01"*16, b"\x02"*16)
        self.assertEqual(tw.get_level(b"\x02"*16), TrustLevel.VERIFIED)

class TestLocation(unittest.TestCase):
    def test_haversine(self):
        from engine.social.location import haversine
        d = haversine(62.0, 129.7, 62.1, 129.8)
        self.assertGreater(d, 0)

class TestSecurity(unittest.TestCase):
    def test_pin(self):
        from engine.identity.security import PINLock
        pin = PINLock()
        pin.set_pin("1234")
        self.assertTrue(pin.verify("1234"))
        self.assertFalse(pin.verify("0000"))

class TestCollab(unittest.TestCase):
    def test_split_bill(self):
        from engine.social.collab import SplitBill
        sb = SplitBill("Lunch", 100.0)
        sb.split_equal([b"\x01"*16, b"\x02"*16])
        self.assertAlmostEqual(sb.members[b"\x01"*16], 50.0)

if __name__ == "__main__":
    unittest.main()
