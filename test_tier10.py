#!/usr/bin/env python3
"""
BridEngine TIER 10 — 100 HARDCORE TESTS
BLOCK 8: PLATFORM & ENGAGEMENT (#81-90)
"""
import time, os

t0 = time.time()
P, F, E = 0, 0, []

def test(name):
    def dec(fn):
        global P, F
        try:
            fn(); P += 1; print(f"  \u2705 {name}")
        except Exception as e:
            F += 1; E.append(f"{name}: {e}"); print(f"  \u274c {name}: {e}")
    return dec

print("=" * 58)
print("  BRIDENGINE TIER 10 \u2014 100 HARDCORE TESTS")
print("  BLOCK 8: PLATFORM & ENGAGEMENT (#81-90)")
print("=" * 58)

# ═══ #81 CUSTOM EMOJI REACTIONS ═══
print("\n--- #81 CUSTOM EMOJI REACTIONS ---")
from engine.platform.reactions import ReactionManager

@test("RE01. Upload emoji")
def _():
    rm = ReactionManager()
    e = rm.upload_emoji("fire", "alice")
    assert e and rm.emoji_count == 1

@test("RE02. React to message")
def _():
    rm = ReactionManager()
    e = rm.upload_emoji("fire", "a")
    assert rm.react("msg1", "bob", e.emoji_id)

@test("RE03. No double reaction")
def _():
    rm = ReactionManager()
    e = rm.upload_emoji("fire", "a")
    rm.react("msg1", "bob", e.emoji_id)
    assert not rm.react("msg1", "bob", e.emoji_id)

@test("RE04. Unreact")
def _():
    rm = ReactionManager()
    e = rm.upload_emoji("fire", "a")
    rm.react("msg1", "bob", e.emoji_id)
    assert rm.unreact("msg1", "bob", e.emoji_id)
    assert rm.get_reaction_count("msg1") == 0

@test("RE05. Invalid emoji rejected")
def _():
    rm = ReactionManager()
    assert not rm.react("msg1", "bob", "fake_id")

@test("RE06. Get reactions grouped")
def _():
    rm = ReactionManager()
    e1 = rm.upload_emoji("fire", "a"); e2 = rm.upload_emoji("heart", "a")
    rm.react("m1", "u1", e1.emoji_id); rm.react("m1", "u2", e1.emoji_id)
    rm.react("m1", "u1", e2.emoji_id)
    r = rm.get_reactions("m1")
    assert len(r[e1.emoji_id]) == 2 and len(r[e2.emoji_id]) == 1

@test("RE07. Search emoji")
def _():
    rm = ReactionManager()
    rm.upload_emoji("fire", "a"); rm.upload_emoji("ice", "a")
    assert len(rm.search_emoji("fire")) == 1

@test("RE08. Delete emoji")
def _():
    rm = ReactionManager()
    e = rm.upload_emoji("x", "a"); rm.delete_emoji(e.emoji_id)
    assert rm.emoji_count == 0

@test("RE09. Animated emoji")
def _():
    rm = ReactionManager()
    e = rm.upload_emoji("dance", "a", animated=True)
    assert e.animated

@test("RE10. Stats")
def _():
    rm = ReactionManager()
    e = rm.upload_emoji("fire", "a")
    rm.react("m1", "u1", e.emoji_id); rm.react("m2", "u1", e.emoji_id)
    s = rm.stats()
    assert s['emojis'] == 1 and s['reactions'] == 2

# ═══ #82 VOICE ROOMS ═══
print("\n--- #82 VOICE ROOMS (ALWAYS-ON) ---")
from engine.platform.voicerooms import VoiceRoomManager, VoiceState

@test("VR01. Create room")
def _():
    vm = VoiceRoomManager()
    r = vm.create("General", "group1")
    assert r and r.persistent

@test("VR02. Join room")
def _():
    vm = VoiceRoomManager()
    r = vm.create("G", "g1"); vm.join(r.room_id, "u1")
    assert vm.get_user_count(r.room_id) == 1

@test("VR03. Leave room")
def _():
    vm = VoiceRoomManager()
    r = vm.create("G", "g1"); vm.join(r.room_id, "u1")
    vm.leave(r.room_id, "u1")
    assert vm.get_user_count(r.room_id) == 0

@test("VR04. Max users enforced")
def _():
    vm = VoiceRoomManager()
    r = vm.create("G", "g1", max_users=1); vm.join(r.room_id, "u1")
    assert not vm.join(r.room_id, "u2")

@test("VR05. Mute/unmute")
def _():
    vm = VoiceRoomManager()
    r = vm.create("G", "g1"); vm.join(r.room_id, "u1")
    vm.mute(r.room_id, "u1")
    assert r.users["u1"].state == VoiceState.MUTED
    vm.unmute(r.room_id, "u1")
    assert r.users["u1"].state == VoiceState.CONNECTED

@test("VR06. Deafen")
def _():
    vm = VoiceRoomManager()
    r = vm.create("G", "g1"); vm.join(r.room_id, "u1")
    vm.deafen(r.room_id, "u1")
    assert r.users["u1"].state == VoiceState.DEAFENED

@test("VR07. Speaking indicator")
def _():
    vm = VoiceRoomManager()
    r = vm.create("G", "g1"); vm.join(r.room_id, "u1")
    vm.set_speaking(r.room_id, "u1", True)
    assert r.users["u1"].speaking

@test("VR08. No double join")
def _():
    vm = VoiceRoomManager()
    r = vm.create("G", "g1"); vm.join(r.room_id, "u1")
    assert not vm.join(r.room_id, "u1")

@test("VR09. Delete room")
def _():
    vm = VoiceRoomManager()
    r = vm.create("G", "g1"); vm.delete(r.room_id)
    assert vm.room_count == 0

@test("VR10. Stats")
def _():
    vm = VoiceRoomManager()
    r = vm.create("G", "g1"); vm.join(r.room_id, "u1"); vm.join(r.room_id, "u2")
    s = vm.stats()
    assert s['rooms'] == 1 and s['connected'] == 2

# ═══ #83 PROXIMITY CHAT ═══
print("\n--- #83 PROXIMITY CHAT ---")
from engine.platform.proximity import ProximityChat

@test("PC01. Register user")
def _():
    pc = ProximityChat()
    u = pc.register("u1", 55.7558, 37.6173, "Alice")
    assert u and pc.user_count == 1

@test("PC02. Find nearby users")
def _():
    pc = ProximityChat(radius_m=1000)
    pc.register("u1", 55.7558, 37.6173)
    pc.register("u2", 55.7559, 37.6174)
    assert len(pc.get_nearby("u1")) == 1

@test("PC03. Far user not found")
def _():
    pc = ProximityChat(radius_m=100)
    pc.register("u1", 55.7558, 37.6173)
    pc.register("u2", 56.0, 38.0)
    assert len(pc.get_nearby("u1")) == 0

@test("PC04. Send message to nearby")
def _():
    pc = ProximityChat(radius_m=1000)
    pc.register("u1", 55.7558, 37.6173)
    pc.register("u2", 55.7559, 37.6174)
    count = pc.send_message("u1", "Hello!")
    assert count == 1

@test("PC05. Get messages")
def _():
    pc = ProximityChat(radius_m=1000)
    pc.register("u1", 55.0, 37.0); pc.register("u2", 55.0, 37.0)
    pc.send_message("u1", "Hi!")
    assert len(pc.get_messages("u2")) == 1

@test("PC06. Invisible user not found")
def _():
    pc = ProximityChat(radius_m=1000)
    pc.register("u1", 55.0, 37.0); pc.register("u2", 55.0, 37.0)
    pc.set_visible("u2", False)
    assert len(pc.get_nearby("u1")) == 0

@test("PC07. Update location")
def _():
    pc = ProximityChat(radius_m=100)
    pc.register("u1", 55.0, 37.0); pc.register("u2", 56.0, 38.0)
    assert len(pc.get_nearby("u1")) == 0
    pc.update_location("u2", 55.0, 37.0)
    assert len(pc.get_nearby("u1")) == 1

@test("PC08. Remove user")
def _():
    pc = ProximityChat()
    pc.register("u1", 0, 0); pc.remove("u1")
    assert pc.user_count == 0

@test("PC09. Custom radius")
def _():
    pc = ProximityChat(radius_m=50)
    pc.set_radius(5000)
    assert pc._radius == 5000

@test("PC10. Stats")
def _():
    pc = ProximityChat(radius_m=1000)
    pc.register("u1", 55.0, 37.0); pc.register("u2", 55.0, 37.0)
    pc.send_message("u1", "Hi!")
    s = pc.stats()
    assert s['users'] == 2 and s['messages'] == 1

# ═══ #84 DIGITAL BUSINESS CARD ═══
print("\n--- #84 DIGITAL BUSINESS CARD ---")
from engine.platform.bizcard import BusinessCardManager

@test("BC01. Create card")
def _():
    bm = BusinessCardManager()
    c = bm.create("alice", "Alice Smith", title="Dev", company="BridNet")
    assert c and c.name == "Alice Smith"

@test("BC02. Generate QR data")
def _():
    bm = BusinessCardManager()
    c = bm.create("a", "Alice")
    qr = bm.generate_qr_data(c.card_id)
    assert qr and "Alice" in qr

@test("BC03. Share card")
def _():
    bm = BusinessCardManager()
    c = bm.create("a", "Alice")
    bm.share(c.card_id, "bob"); bm.share(c.card_id, "charlie")
    assert c.views == 2

@test("BC04. Update card")
def _():
    bm = BusinessCardManager()
    c = bm.create("a", "Alice")
    bm.update(c.card_id, title="CTO")
    assert c.title == "CTO"

@test("BC05. Add socials")
def _():
    bm = BusinessCardManager()
    c = bm.create("a", "Alice")
    bm.add_social(c.card_id, "github", "alice123")
    assert c.socials["github"] == "alice123"

@test("BC06. Add crypto address")
def _():
    bm = BusinessCardManager()
    c = bm.create("a", "Alice")
    bm.add_crypto(c.card_id, "ETH", "0xAlice")
    assert c.crypto_addresses["ETH"] == "0xAlice"

@test("BC07. Get user card")
def _():
    bm = BusinessCardManager()
    bm.create("alice", "Alice")
    c = bm.get_user_card("alice")
    assert c and c.name == "Alice"

@test("BC08. Delete card")
def _():
    bm = BusinessCardManager()
    c = bm.create("a", "Alice"); bm.delete(c.card_id)
    assert bm.card_count == 0

@test("BC09. No card for unknown user")
def _():
    bm = BusinessCardManager()
    assert bm.get_user_card("nobody") is None

@test("BC10. Stats")
def _():
    bm = BusinessCardManager()
    c = bm.create("a", "Alice"); bm.share(c.card_id, "bob")
    s = bm.stats()
    assert s['cards'] == 1 and s['shares'] == 1 and s['views'] == 1

# ═══ #85 SHARED ALBUMS ═══
print("\n--- #85 SHARED ALBUMS ---")
from engine.platform.albums import AlbumManager

@test("AL01. Create album")
def _():
    am = AlbumManager()
    a = am.create("Vacation", "group1", "alice")
    assert a and "alice" in a.contributors

@test("AL02. Add photo")
def _():
    am = AlbumManager()
    a = am.create("V", "g1", "a")
    p = am.add_photo(a.album_id, "bob", "photo.jpg", 500)
    assert p and am.photo_count(a.album_id) == 1

@test("AL03. Multi-contributor")
def _():
    am = AlbumManager()
    a = am.create("V", "g1", "alice")
    am.add_photo(a.album_id, "bob", "b.jpg")
    assert "bob" in a.contributors

@test("AL04. Like photo")
def _():
    am = AlbumManager()
    a = am.create("V", "g1", "a"); p = am.add_photo(a.album_id, "a", "x.jpg")
    am.like_photo(a.album_id, p.photo_id, "bob")
    assert "bob" in p.likes

@test("AL05. Remove photo")
def _():
    am = AlbumManager()
    a = am.create("V", "g1", "a"); p = am.add_photo(a.album_id, "a", "x.jpg")
    am.remove_photo(a.album_id, p.photo_id)
    assert am.photo_count(a.album_id) == 0

@test("AL06. Group albums")
def _():
    am = AlbumManager()
    am.create("A1", "g1", "a"); am.create("A2", "g1", "a"); am.create("A3", "g2", "a")
    assert len(am.get_group_albums("g1")) == 2

@test("AL07. Add to nonexistent album")
def _():
    am = AlbumManager()
    assert am.add_photo("fake", "a", "x.jpg") is None

@test("AL08. Caption on photo")
def _():
    am = AlbumManager()
    a = am.create("V", "g1", "a")
    p = am.add_photo(a.album_id, "a", "x.jpg", caption="Sunset")
    assert p.caption == "Sunset"

@test("AL09. Delete album")
def _():
    am = AlbumManager()
    a = am.create("V", "g1", "a"); am.delete(a.album_id)
    assert am.album_count == 0

@test("AL10. Stats")
def _():
    am = AlbumManager()
    a = am.create("V", "g1", "a"); am.add_photo(a.album_id, "a", "x.jpg")
    s = am.stats()
    assert s['albums'] == 1 and s['photos'] == 1

# ═══ #86 LOCATION-BASED GROUPS ═══
print("\n--- #86 LOCATION-BASED GROUPS ---")
from engine.platform.locgroups import LocationGroupManager

@test("LG01. Create location group")
def _():
    lg = LocationGroupManager()
    g = lg.create("Campus Chat", "alice", 55.7558, 37.6173, 500)
    assert g and "alice" in g.members

@test("LG02. Join if nearby")
def _():
    lg = LocationGroupManager()
    g = lg.create("Cafe", "a", 55.0, 37.0, 500)
    assert lg.join(g.group_id, "bob", 55.0, 37.0)

@test("LG03. Reject if far")
def _():
    lg = LocationGroupManager()
    g = lg.create("Cafe", "a", 55.0, 37.0, 100)
    assert not lg.join(g.group_id, "bob", 56.0, 38.0)

@test("LG04. Send message")
def _():
    lg = LocationGroupManager()
    g = lg.create("G", "a", 0, 0); lg.join(g.group_id, "b", 0, 0)
    assert lg.send(g.group_id, "b", "Hello!")
    assert len(lg.get_messages(g.group_id)) == 1

@test("LG05. Non-member can't send")
def _():
    lg = LocationGroupManager()
    g = lg.create("G", "a", 0, 0)
    assert not lg.send(g.group_id, "stranger", "spam")

@test("LG06. Discover nearby groups")
def _():
    lg = LocationGroupManager()
    lg.create("G1", "a", 55.0, 37.0, 1000)
    lg.create("G2", "a", 56.0, 38.0, 100)
    assert len(lg.discover_nearby(55.0, 37.0)) == 1

@test("LG07. Leave group")
def _():
    lg = LocationGroupManager()
    g = lg.create("G", "a", 0, 0); lg.join(g.group_id, "b", 0, 0)
    lg.leave(g.group_id, "b")
    assert lg.member_count(g.group_id) == 1

@test("LG08. Member count")
def _():
    lg = LocationGroupManager()
    g = lg.create("G", "a", 0, 0)
    lg.join(g.group_id, "b", 0, 0); lg.join(g.group_id, "c", 0, 0)
    assert lg.member_count(g.group_id) == 3

@test("LG09. Get messages limit")
def _():
    lg = LocationGroupManager()
    g = lg.create("G", "a", 0, 0)
    for i in range(5): lg.send(g.group_id, "a", f"msg{i}")
    assert len(lg.get_messages(g.group_id, 3)) == 3

@test("LG10. Stats")
def _():
    lg = LocationGroupManager()
    g = lg.create("G", "a", 0, 0); lg.join(g.group_id, "b", 0, 0)
    s = lg.stats()
    assert s['groups'] == 1 and s['members'] == 2

# ═══ #87 CUSTOM THEMES SDK ═══
print("\n--- #87 CUSTOM THEMES SDK ---")
from engine.platform.themes import ThemeSDK

@test("TM01. Create theme")
def _():
    ts = ThemeSDK()
    t = ts.create("Dark Mode", "alice", {"bg": "#111", "text": "#eee"})
    assert t and t.colors["bg"] == "#111"

@test("TM02. Publish theme")
def _():
    ts = ThemeSDK()
    t = ts.create("X", "a"); ts.publish(t.theme_id)
    assert t.published

@test("TM03. Install theme")
def _():
    ts = ThemeSDK()
    t = ts.create("X", "a"); ts.publish(t.theme_id)
    assert ts.install(t.theme_id, "user1")
    assert t.installs == 1

@test("TM04. Can't install unpublished")
def _():
    ts = ThemeSDK()
    t = ts.create("X", "a")
    assert not ts.install(t.theme_id, "u1")

@test("TM05. Rate theme")
def _():
    ts = ThemeSDK()
    t = ts.create("X", "a")
    ts.rate(t.theme_id, 5.0); ts.rate(t.theme_id, 3.0)
    assert t.rating == 4.0

@test("TM06. Search theme")
def _():
    ts = ThemeSDK()
    ts.create("Dark", "a"); ts.create("Light", "a")
    ts.publish(ts._themes[list(ts._themes.keys())[0]].theme_id)
    ts.publish(ts._themes[list(ts._themes.keys())[1]].theme_id)
    assert len(ts.search("dark")) == 1

@test("TM07. Get user theme")
def _():
    ts = ThemeSDK()
    t = ts.create("X", "a"); ts.publish(t.theme_id)
    ts.install(t.theme_id, "u1")
    assert ts.get_user_theme("u1").name == "X"

@test("TM08. Top themes")
def _():
    ts = ThemeSDK()
    t1 = ts.create("A", "a"); ts.publish(t1.theme_id)
    t2 = ts.create("B", "a"); ts.publish(t2.theme_id)
    ts.install(t1.theme_id, "u1"); ts.install(t1.theme_id, "u2")
    ts.install(t2.theme_id, "u3")
    top = ts.top_themes()
    assert top[0].name == "A"

@test("TM09. Paid theme")
def _():
    ts = ThemeSDK()
    t = ts.create("Premium", "a", price=5.0)
    assert t.price == 5.0

@test("TM10. Stats")
def _():
    ts = ThemeSDK()
    t = ts.create("X", "a"); ts.publish(t.theme_id); ts.install(t.theme_id, "u1")
    s = ts.stats()
    assert s['published'] == 1 and s['installs'] == 1

# ═══ #88 MARKETPLACE ═══
print("\n--- #88 MARKETPLACE ---")
from engine.platform.marketplace import Marketplace, ListingState

@test("MK01. List item")
def _():
    mp = Marketplace()
    l = mp.list_item("alice", "Laptop", "MacBook Pro", 500)
    assert l and l.state == ListingState.ACTIVE

@test("MK02. Buy item")
def _():
    mp = Marketplace()
    l = mp.list_item("a", "X", "d", 100)
    assert mp.buy(l.listing_id, "bob")
    assert l.state == ListingState.SOLD

@test("MK03. Can't buy own item")
def _():
    mp = Marketplace()
    l = mp.list_item("a", "X", "d", 100)
    assert not mp.buy(l.listing_id, "a")

@test("MK04. Can't buy sold item")
def _():
    mp = Marketplace()
    l = mp.list_item("a", "X", "d", 100)
    mp.buy(l.listing_id, "bob")
    assert not mp.buy(l.listing_id, "charlie")

@test("MK05. Search items")
def _():
    mp = Marketplace()
    mp.list_item("a", "Laptop", "d", 500); mp.list_item("a", "Phone", "d", 200)
    assert len(mp.search("laptop")) == 1

@test("MK06. Search by category")
def _():
    mp = Marketplace()
    mp.list_item("a", "X", "d", 100, category="electronics")
    mp.list_item("a", "Y", "d", 50, category="clothing")
    assert len(mp.search(category="electronics")) == 1

@test("MK07. Reserve item")
def _():
    mp = Marketplace()
    l = mp.list_item("a", "X", "d", 100)
    mp.reserve(l.listing_id, "bob")
    assert l.state == ListingState.RESERVED

@test("MK08. Remove listing")
def _():
    mp = Marketplace()
    l = mp.list_item("a", "X", "d", 100)
    mp.remove(l.listing_id)
    assert l.state == ListingState.REMOVED

@test("MK09. Seller listings")
def _():
    mp = Marketplace()
    mp.list_item("alice", "X", "d", 100); mp.list_item("alice", "Y", "d", 50)
    assert len(mp.get_seller_listings("alice")) == 2

@test("MK10. Stats")
def _():
    mp = Marketplace()
    l = mp.list_item("a", "X", "d", 100); mp.buy(l.listing_id, "b")
    s = mp.stats()
    assert s['sold'] == 1

# ═══ #89 EVENT TICKETS ═══
print("\n--- #89 EVENT TICKETS ---")
from engine.platform.events import EventManager, RSVPStatus

@test("EV01. Create event")
def _():
    em = EventManager()
    e = em.create_event("Hackathon", "alice", location="Yakutsk")
    assert e and e.title == "Hackathon"

@test("EV02. RSVP")
def _():
    em = EventManager()
    e = em.create_event("H", "a")
    em.rsvp(e.event_id, "bob", RSVPStatus.GOING)
    assert em.get_going_count(e.event_id) == 1

@test("EV03. Buy ticket")
def _():
    em = EventManager()
    e = em.create_event("H", "a", ticket_tiers={"vip": 50.0, "general": 10.0})
    t = em.buy_ticket(e.event_id, "bob", "vip")
    assert t and t.price == 50.0

@test("EV04. Max tickets enforced")
def _():
    em = EventManager()
    e = em.create_event("H", "a", max_tickets=1)
    em.buy_ticket(e.event_id, "u1")
    assert em.buy_ticket(e.event_id, "u2") is None

@test("EV05. Use ticket")
def _():
    em = EventManager()
    e = em.create_event("H", "a")
    t = em.buy_ticket(e.event_id, "bob")
    assert em.use_ticket(t.ticket_id) and t.used

@test("EV06. Can't use twice")
def _():
    em = EventManager()
    e = em.create_event("H", "a")
    t = em.buy_ticket(e.event_id, "bob"); em.use_ticket(t.ticket_id)
    assert not em.use_ticket(t.ticket_id)

@test("EV07. Invalid tier rejected")
def _():
    em = EventManager()
    e = em.create_event("H", "a", ticket_tiers={"general": 0.0})
    assert em.buy_ticket(e.event_id, "bob", "platinum") is None

@test("EV08. Get event tickets")
def _():
    em = EventManager()
    e = em.create_event("H", "a")
    em.buy_ticket(e.event_id, "u1"); em.buy_ticket(e.event_id, "u2")
    assert len(em.get_tickets(e.event_id)) == 2

@test("EV09. User tickets")
def _():
    em = EventManager()
    e1 = em.create_event("A", "a"); e2 = em.create_event("B", "a")
    em.buy_ticket(e1.event_id, "bob"); em.buy_ticket(e2.event_id, "bob")
    assert len(em.get_user_tickets("bob")) == 2

@test("EV10. Stats")
def _():
    em = EventManager()
    e = em.create_event("H", "a", ticket_tiers={"general": 10.0})
    em.buy_ticket(e.event_id, "u1", "general")
    s = em.stats()
    assert s['events'] == 1 and s['tickets'] == 1 and s['revenue'] == 10.0

# ═══ #90 ADMIN DASHBOARD ═══
print("\n--- #90 ADMIN DASHBOARD ---")
from engine.platform.admin import AdminDashboard, AdminRole, ActionType

@test("AD01. Add admin")
def _():
    ad = AdminDashboard()
    a = ad.add_admin("alice", AdminRole.SUPER)
    assert a and ad.is_admin("alice")

@test("AD02. Ban user")
def _():
    ad = AdminDashboard()
    ad.add_admin("admin", AdminRole.SUPER)
    assert ad.ban("admin", "spammer", "spam")
    assert ad.is_banned("spammer")

@test("AD03. Non-admin can't ban")
def _():
    ad = AdminDashboard()
    assert not ad.ban("nobody", "target")

@test("AD04. Unban user")
def _():
    ad = AdminDashboard()
    ad.add_admin("a", AdminRole.SUPER); ad.ban("a", "x")
    ad.unban("a", "x")
    assert not ad.is_banned("x")

@test("AD05. Mute user")
def _():
    ad = AdminDashboard()
    ad.add_admin("a", AdminRole.MODERATOR)
    ad.mute("a", "loud_user")
    assert ad.is_muted("loud_user")

@test("AD06. Warning system")
def _():
    ad = AdminDashboard()
    ad.add_admin("a", AdminRole.SUPER)
    ad.warn("a", "u1"); ad.warn("a", "u1"); ad.warn("a", "u1")
    assert ad.get_warnings("u1") == 3

@test("AD07. Action log")
def _():
    ad = AdminDashboard()
    ad.add_admin("a", AdminRole.SUPER)
    ad.ban("a", "x"); ad.mute("a", "y")
    assert len(ad.get_actions()) == 2

@test("AD08. Actions by admin")
def _():
    ad = AdminDashboard()
    ad.add_admin("a1", AdminRole.SUPER); ad.add_admin("a2", AdminRole.MODERATOR)
    ad.ban("a1", "x"); ad.mute("a2", "y")
    assert len(ad.get_actions_by_admin("a1")) == 1

@test("AD09. System stats")
def _():
    ad = AdminDashboard()
    ad.set_system_stat("users", 10000); ad.set_system_stat("messages", 500000)
    s = ad.get_system_stats()
    assert s['users'] == 10000 and s['messages'] == 500000

@test("AD10. Stats")
def _():
    ad = AdminDashboard()
    ad.add_admin("a", AdminRole.SUPER); ad.ban("a", "x"); ad.mute("a", "y")
    s = ad.stats()
    assert s['admins'] == 1 and s['banned'] == 1 and s['muted'] == 1

# ═══ REPORT ═══
dt = time.time() - t0
total = P + F
print()
print("=" * 58)
if E:
    print(f"  RESULTS: {P}/{total} passed in {dt:.2f}s")
    print(f"  FAILED ({F}):")
    for e in E: print(f"    \u274c {e}")
else:
    print(f"  \U0001f525 ALL {total}/100 TESTS PASSED in {dt:.2f}s")
    print(f"  \u26a1 BRIDENGINE TIER 10 \u2014 BLOCK 8 COMPLETE!")
    print(f"  \U0001f3c6 90/100 FEATURES! PLATFORM GOD! (900+ TESTS)")
print("=" * 58)
