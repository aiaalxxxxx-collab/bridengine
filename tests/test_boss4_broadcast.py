"""tests/test_boss4_broadcast.py - Dungeon 4: Broadcast Tower (Bosses 26-31)"""
import pytest

# -- Boss 26: Channel Herald --
class TestChannelHerald:
    def test_create_channel(self):
        from engine.chat.channels import ChannelManager
        cm = ChannelManager()
        ch = cm.create_channel('news', b'creator1', 'Daily news')
        assert ch.name == 'news'
        assert b'creator1' in ch.subscribers

    def test_subscribe_unsubscribe(self):
        from engine.chat.channels import ChannelManager
        cm = ChannelManager()
        ch = cm.create_channel('ch', b'c')
        cm.subscribe(ch.id, b'user1')
        assert b'user1' in cm.get_subscribers(ch.id)
        cm.unsubscribe(ch.id, b'user1')
        assert b'user1' not in cm.get_subscribers(ch.id)

    def test_creator_cannot_unsub(self):
        from engine.chat.channels import ChannelManager
        cm = ChannelManager()
        ch = cm.create_channel('ch', b'c')
        assert not cm.unsubscribe(ch.id, b'c')

    def test_post_only_creator(self):
        from engine.chat.channels import ChannelManager
        cm = ChannelManager()
        ch = cm.create_channel('ch', b'c')
        p = cm.post(ch.id, b'c', b'hello world')
        assert p is not None
        assert cm.post(ch.id, b'rando', b'spam') is None

    def test_get_posts(self):
        from engine.chat.channels import ChannelManager
        cm = ChannelManager()
        ch = cm.create_channel('ch', b'c')
        cm.post(ch.id, b'c', b'p1')
        cm.post(ch.id, b'c', b'p2')
        assert len(cm.get_posts(ch.id)) == 2

# -- Boss 27: Comment Thread --
class TestCommentThread:
    def test_link_discussion(self):
        from engine.chat.channels import ChannelManager
        cm = ChannelManager()
        ch = cm.create_channel('ch', b'c')
        p = cm.post(ch.id, b'c', b'data')
        assert cm.link_discussion(p.id, b'group123')
        assert cm.get_discussion(p.id) == b'group123'

    def test_no_discussion_by_default(self):
        from engine.chat.channels import ChannelManager
        cm = ChannelManager()
        ch = cm.create_channel('ch', b'c')
        p = cm.post(ch.id, b'c', b'data')
        assert cm.get_discussion(p.id) is None

    def test_link_nonexistent_post(self):
        from engine.chat.channels import ChannelManager
        cm = ChannelManager()
        assert not cm.link_discussion(b'fake', b'g')

# -- Boss 28: Channel Analytics --
class TestChannelAnalytics:
    def test_record_view(self):
        from engine.chat.channels import ChannelManager
        cm = ChannelManager()
        ch = cm.create_channel('ch', b'c')
        p = cm.post(ch.id, b'c', b'data')
        assert cm.record_view(p.id, b'v1') == 1
        assert cm.record_view(p.id, b'v2') == 2
        assert cm.record_view(p.id, b'v1') == 2  # no duplicate

    def test_get_analytics(self):
        from engine.chat.channels import ChannelManager
        cm = ChannelManager()
        ch = cm.create_channel('ch', b'c')
        p = cm.post(ch.id, b'c', b'data')
        cm.record_view(p.id, b'v1')
        cm.record_view(p.id, b'v2')
        a = cm.get_analytics(ch.id)
        assert a['total_posts'] == 1
        assert a['total_views'] == 2
        assert a['subscribers'] == 1

# -- Boss 29: Community Emperor --
class TestCommunityEmperor:
    def test_create_community(self):
        from engine.chat.communities import CommunityManager
        cm = CommunityManager()
        c = cm.create_community('BridNet Hub', b'admin')
        assert c.name == 'BridNet Hub'
        assert b'admin' in c.members

    def test_add_remove_member(self):
        from engine.chat.communities import CommunityManager
        cm = CommunityManager()
        c = cm.create_community('c', b'a')
        cm.add_member(c.id, b'u1')
        assert b'u1' in c.members
        cm.remove_member(c.id, b'u1')
        assert b'u1' not in c.members

    def test_creator_cannot_be_removed(self):
        from engine.chat.communities import CommunityManager
        cm = CommunityManager()
        c = cm.create_community('c', b'a')
        assert not cm.remove_member(c.id, b'a')

    def test_add_groups_max_100(self):
        from engine.chat.communities import CommunityManager, MAX_GROUPS
        cm = CommunityManager()
        c = cm.create_community('c', b'a')
        for i in range(MAX_GROUPS):
            assert cm.add_group(c.id, f'g{i}'.encode())
        assert not cm.add_group(c.id, b'overflow')
        assert len(cm.get_groups(c.id)) == MAX_GROUPS

# -- Boss 30: Announcement Horn --
class TestAnnouncementHorn:
    def test_set_announce_group(self):
        from engine.chat.communities import CommunityManager
        cm = CommunityManager()
        c = cm.create_community('c', b'a')
        assert cm.set_announce_group(c.id, b'ann_group')
        assert cm.get_announce_group(c.id) == b'ann_group'
        assert cm.is_announce_group(c.id, b'ann_group')

    def test_not_announce_group(self):
        from engine.chat.communities import CommunityManager
        cm = CommunityManager()
        c = cm.create_community('c', b'a')
        assert not cm.is_announce_group(c.id, b'random')

# -- Boss 31: Event Planner --
class TestEventPlanner:
    def test_create_event(self):
        from engine.chat.communities import CommunityManager
        cm = CommunityManager()
        c = cm.create_community('c', b'a')
        ev = cm.create_event(c.id, 'BridNet Meetup', '2026-04-01', 'Tokyo')
        assert ev.title == 'BridNet Meetup'
        assert ev.location == 'Tokyo'

    def test_rsvp(self):
        from engine.chat.communities import CommunityManager, RSVPStatus
        cm = CommunityManager()
        c = cm.create_community('c', b'a')
        ev = cm.create_event(c.id, 'Party', '2026-05-01')
        cm.rsvp(ev.id, b'u1', RSVPStatus.GOING)
        cm.rsvp(ev.id, b'u2', RSVPStatus.MAYBE)
        cm.rsvp(ev.id, b'u3', RSVPStatus.NOT_GOING)
        rsvps = cm.get_rsvps(ev.id)
        assert rsvps[b'u1'] == RSVPStatus.GOING
        assert rsvps[b'u2'] == RSVPStatus.MAYBE
        assert len(rsvps) == 3

    def test_get_events(self):
        from engine.chat.communities import CommunityManager
        cm = CommunityManager()
        c = cm.create_community('c', b'a')
        cm.create_event(c.id, 'E1', '2026-04-01')
        cm.create_event(c.id, 'E2', '2026-04-02')
        assert len(cm.get_events(c.id)) == 2

    def test_event_nonexistent_community(self):
        from engine.chat.communities import CommunityManager
        cm = CommunityManager()
        assert cm.create_event(b'fake', 'E', '2026-01-01') is None
