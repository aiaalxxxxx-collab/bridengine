"""MEGA TEST: DUNGEONS 10-13 — ALL 18 REMAINING BOSSES."""
import time

passed = 0
failed = 0
failed_names = []

def test(name, condition):
    global passed, failed
    if condition:
        print(f"  \u2705 {name}")
        passed += 1
    else:
        print(f"  \u274C {name}")
        failed += 1
        failed_names.append(name)

t0 = time.time()

# ═══════════════════════════════════════════════════════════
# DUNGEON 10: PLATFORM ECONOMY (8 bosses)
# ═══════════════════════════════════════════════════════════
print("\n\U0001F3F0 DUNGEON 10: PLATFORM ECONOMY")
print("=" * 55)

# --- BOSS 41: MINI APP RUNTIME ---
print("\n\u2694\uFE0F  BOSS 41: MINI APP RUNTIME")
from engine.platform.miniappruntime import (
    MiniAppInfo, BridAppSDK, MiniAppSandbox, ViewportSize
)
app_info = MiniAppInfo(app_id="game1", title="Flappy Brid", url="https://game.com",
                       permissions=["camera", "location"])
sandbox = MiniAppSandbox(app_info, user_id=42)
sandbox.start()
test("Sandbox running", sandbox.is_running)

sdk = sandbox.sdk
info = sdk.getUserInfo()
test("User info", info["id"] == 42)
sdk.sendData("score:100")
test("Data sent", len(sdk._data_sent) == 1)
sdk.showAlert("Hello!")
test("Alert shown", len(sdk._alerts) == 1)
test("Confirm", sdk.showConfirm("Sure?"))
p = sdk.requestPayment(50, "seller", "Coins")
test("Payment request", p["amount"] == 50)
sdk.expand()
test("Viewport expanded", sdk.viewport == ViewportSize.FULL)
sdk.setItem("key", "value")
test("LocalStorage set", sdk.getItem("key") == "value")
test("Storage count", sdk.storage_count == 1)
sandbox.grant_permission("camera")
test("Permission granted", sandbox.has_permission("camera"))
test("Permission denied", not sandbox.has_permission("location"))
sandbox.stop()
test("Sandbox stopped", not sandbox.is_running)

# --- BOSS 42: BRIDPAY ---
print("\n\u2694\uFE0F  BOSS 42: BRIDPAY P2P")
from engine.platform.payments import (
    PaymentSystem, Currency, TxStatus, InsufficientFunds
)
ps = PaymentSystem()
w1 = ps.create_wallet(1)
w2 = ps.create_wallet(2)
w1.deposit(1000, Currency.BRIDCOIN)
test("Wallet balance", w1.balance() == 1000)
tx = ps.transfer(1, 2, 300, description="Gift")
test("Transfer done", tx.status == TxStatus.CONFIRMED)
test("Sender balance", w1.balance() == 700)
test("Receiver balance", w2.balance() == 300)
test("TX has ID", len(tx.tx_id) > 0)
test("History", len(ps.get_history(1)) == 1)
try:
    ps.transfer(2, 1, 999)
    test("Insufficient funds", False)
except InsufficientFunds:
    test("Insufficient funds", True)
w1.deposit(500, Currency.TON)
test("Multi-currency", w1.balance(Currency.TON) == 500)

# --- BOSS 43: BRIDSTARS ---
print("\n\u2694\uFE0F  BOSS 43: BRIDSTARS")
from engine.platform.stars import StarSystem, StarAction
ss = StarSystem(creator_share=0.85)
ss.purchase_stars(1, 1000)
test("Stars purchased", ss.get_or_create(1).balance == 1000)
ok = ss.send_stars(1, 2, 100, "Tip")
test("Stars sent", ok)
test("Sender balance", ss.get_or_create(1).balance == 900)
test("Creator share 85%", ss.get_or_create(2).balance == 85)
ok2 = ss.paid_reaction(1, 3, 5)
test("Paid reaction", ok2)
test("Total earned", ss.get_or_create(1).total_earned == 1000)
test("Total spent", ss.get_or_create(1).total_spent == 105)

# --- BOSS 44: CREATOR TOOLS ---
print("\n\u2694\uFE0F  BOSS 44: CREATOR TOOLS")
from engine.platform.creator import CreatorPlatform
cp = CreatorPlatform()
sub = cp.create_subscription(100, 299, "Premium Channel")
test("Subscription created", sub.price_stars == 299)
post = cp.create_paid_post(100, "Preview...", "Full article here!", 50)
test("Paid post", post.price_stars == 50)
post.purchases = 10
test("Post revenue", post.revenue == 500)
don = cp.setup_donations(100, [10, 50, 100])
test("Donations setup", len(don.amounts) == 3)
dash = cp.get_dashboard(1)
dash.subscriber_count = 5000
dash.avg_views = 2000
test("Engagement rate", dash.engagement_rate == 40.0)

# --- BOSS 45: BRIDADS ---
print("\n\u2694\uFE0F  BOSS 45: BRIDADS")
from engine.platform.ads import AdSystem
ads = AdSystem()
c = ads.create_campaign(1, "Buy BridCoins!", "Get coins now", budget=100.0, cpm=10.0)
test("Campaign created", ads.active_campaigns == 1)
served = ads.serve_ad()
test("Ad served", served is not None)
test("Impression counted", served.impressions == 1)
served.record_click()
test("CTR > 0", served.ctr > 0)
test("Revenue share", ads.creator_revenue(served) == served.spent * 0.50)

# --- BOSS 46: BRIDBUSINESS ---
print("\n\u2694\uFE0F  BOSS 46: BRIDBUSINESS")
from engine.platform.business import BusinessPlatform
bp = BusinessPlatform()
prof = bp.register(1, "Coffee Shop", "food")
test("Business registered", bp.business_count == 1)
ar = bp.add_auto_reply(1, "welcome", "Welcome! How can I help?")
test("Auto reply", bp.get_auto_reply(1, "welcome").message == "Welcome! How can I help?")
bp.add_quick_reply(1, "/hours", "We are open 9-18 Mon-Fri")
prod = bp.add_product(1, "Latte", 4.99, "Fresh latte")
test("Product added", len(bp.get_catalog(1)) == 1)
label = bp.add_label(1, "VIP", "#FFD700")
test("CRM label", label.name == "VIP")

# --- BOSS 47: APP STORE ---
print("\n\u2694\uFE0F  BOSS 47: APP STORE")
from engine.platform.appstore import AppStore, AppCategory, ReviewStatus
store = AppStore()
a1 = store.submit("game1", "Flappy Brid", 1, "https://game.com", AppCategory.GAMES, "Fun game")
a2 = store.submit("calc1", "BridCalc", 2, "https://calc.com", AppCategory.TOOLS, "Calculator")
test("Apps submitted", store.app_count == 2)
store.approve("game1")
test("Approved", a1.is_approved)
store.reject("calc1")
test("Rejected", a2.status == ReviewStatus.REJECTED)
test("Approved count", store.approved_count == 1)
results = store.search("flappy")
test("Search works", len(results) == 1)
cats = store.get_by_category(AppCategory.GAMES)
test("By category", len(cats) == 1)
review = store.add_review(42, "game1", 5, "Great!")
test("Review added", a1.rating == 5.0)

# --- BOSS 48: BRIDLOGIN ---
print("\n\u2694\uFE0F  BOSS 48: BRIDLOGIN")
from engine.platform.login import BridLogin
login = BridLogin()
client = login.register_client("MyApp", "https://myapp.com/callback")
test("Client registered", login.client_count == 1)
login.register_user(42, "aysen", display_name="Aysen", email="a@b.com")
code = login.authorize(client.client_id, 42, "profile email")
test("Auth code", code is not None)
token = login.exchange_token(code.code, client.client_id, client.client_secret)
test("Token exchanged", token is not None)
profile = login.get_user_info(token.token)
test("User info", profile.username == "aysen")
test("Email in profile", profile.email == "a@b.com")
# Used code should fail
token2 = login.exchange_token(code.code, client.client_id, client.client_secret)
test("Code reuse blocked", token2 is None)

# ═══════════════════════════════════════════════════════════
# DUNGEON 11: INFRASTRUCTURE (5 bosses)
# ═══════════════════════════════════════════════════════════
print("\n\n\U0001F3F0 DUNGEON 11: INFRASTRUCTURE")
print("=" * 55)

# --- BOSS 49: RELAY SERVER ---
print("\n\u2694\uFE0F  BOSS 49: RELAY SERVER")
from engine.infra.relay import RelayServer
relay = RelayServer()
blob = relay.store(42, b"encrypted_message_data", ttl=3600)
test("Blob stored", relay.stored_count == 1)
test("Blob ID", len(blob.blob_id) > 0)
relay.store(42, b"second_message")
fetched = relay.fetch(42)
test("Fetch messages", len(fetched) == 2)
test("Fetched data", fetched[0].data == b"encrypted_message_data")
empty = relay.fetch(999)
test("No messages for unknown", len(empty) == 0)

# --- BOSS 50: PUSH GATEWAY ---
print("\n\u2694\uFE0F  BOSS 50: PUSH GATEWAY")
from engine.infra.push import PushGateway, PushPriority
pg = PushGateway()
pg.register_token(42, "fcm_token_abc", "android")
pg.register_token(42, "apns_token_xyz", "ios")
test("Tokens registered", len(pg.get_tokens(42)) == 2)
pg.push(42, "New Message", "Alice: Hello!", priority=PushPriority.HIGH)
pg.push(42, "Update", "BridNet v2.1 available")
test("Queued", pg.queued == 2)
sent = pg.flush()
test("Flushed", sent == 2)
test("Sent count", pg.sent_count == 2)
test("Queue empty", pg.queued == 0)

# --- BOSS 51: FILE CDN ---
print("\n\u2694\uFE0F  BOSS 51: FILE CDN")
from engine.infra.cdn import CDN
cdn = CDN()
f1 = cdn.upload(b"photo_data_here" * 100, "image/jpeg")
test("File uploaded", cdn.file_count == 1)
test("Has hash", len(f1.content_hash) == 64)
# Dedup: same data = same file
f2 = cdn.upload(b"photo_data_here" * 100, "image/jpeg")
test("Dedup works", cdn.file_count == 1)
test("Same file ID", f1.file_id == f2.file_id)
f3 = cdn.upload(b"video_data" * 100, "video/mp4")
test("Different file", cdn.file_count == 2)
dl = cdn.download(f1.file_id)
test("Download", dl.download_count == 1)

# --- BOSS 52: CHANNEL BROADCAST ---
print("\n\u2694\uFE0F  BOSS 52: CHANNEL BROADCAST")
from engine.infra.broadcast import BroadcastSystem
bs = BroadcastSystem()
bs.create_channel(1)
for i in range(100):
    bs.subscribe(1, i)
test("100 subscribers", bs.subscriber_count(1) == 100)
post = bs.post(1, "Breaking news!")
test("Post created", bs.total_posts == 1)
test("Fan-out 100", len(bs.fan_out(post.post_id)) == 100)
test("View count", post.view_count == 100)
bs.unsubscribe(1, 0)
test("Unsubscribed", bs.subscriber_count(1) == 99)

# --- BOSS 53: MODERATION & SAFETY ---
print("\n\u2694\uFE0F  BOSS 53: MODERATION & SAFETY")
from engine.infra.moderation import ModerationSystem
mod = ModerationSystem()
mod.word_filter.add("spam")
mod.word_filter.add("scam")
test("Filter check", mod.word_filter.check("This is spam!") == ["spam"])
test("Clean text", mod.word_filter.clean("Buy scam stuff") == "Buy **** stuff")
r = mod.report(1, 2, "spam", "Selling fake coins")
test("Report filed", mod.total_reports == 1)
test("Pending", mod.pending_reports == 1)
mod.resolve_report(r.report_id)
test("Resolved", mod.pending_reports == 0)
tools = mod.get_group_tools(100)
tools.ban(5)
tools.mute(6)
test("User banned", tools.is_banned(5))
test("User muted", tools.is_muted(6))
tools.slow_mode_seconds = 30
test("Slow mode", tools.slow_mode_seconds == 30)
mod.block_user(1, 2)
test("User blocked", mod.is_blocked(1, 2))
test("Not blocked reverse", not mod.is_blocked(2, 1))

# ═══════════════════════════════════════════════════════════
# DUNGEON 12: IDENTITY (3 bosses)
# ═══════════════════════════════════════════════════════════
print("\n\n\U0001F3F0 DUNGEON 12: IDENTITY & ONBOARDING")
print("=" * 55)

# --- BOSS 54: IDENTITY SYSTEM ---
print("\n\u2694\uFE0F  BOSS 54: IDENTITY SYSTEM")
from engine.identity.account import IdentitySystem
ids = IdentitySystem()
acc = ids.create_account("aysen", "Aysen Dev")
test("Account created", ids.account_count == 1)
test("Has keypair", acc.has_crypto)
test("Has seed phrase", len(acc.seed_phrase.split()) == 12)
test("Anonymous", acc.is_anonymous)
test("Can link device", acc.can_link_device)
found = ids.get_by_username("aysen")
test("Find by username", found.user_id == acc.user_id)
ids.link_device(acc.user_id)
test("Device linked", acc.linked_devices == 2)
recovered = ids.recover(acc.seed_phrase)
test("Recovery works", recovered.username == "aysen")
try:
    ids.create_account("aysen")
    test("Duplicate rejected", False)
except ValueError:
    test("Duplicate rejected", True)

# --- BOSS 55: CONTACT DISCOVERY ---
print("\n\u2694\uFE0F  BOSS 55: CONTACT DISCOVERY")
from engine.identity.contacts import ContactDiscovery
cd = ContactDiscovery()
cd.register_phone(42, "+79001234567")
cd.register_username(42, "Aysen")
test("Phone registered", cd.registered_phones == 1)
found_id = cd.find_by_phone_hash("+79001234567")
test("Find by phone hash", found_id == 42)
test("Not found wrong phone", cd.find_by_phone_hash("+70000000000") is None)
found_u = cd.find_by_username("aysen")
test("Find by username", found_u == 42)
qr = cd.scan_qr("brid:42:aysen")
test("QR scan", qr is not None and qr.user_id == 42)
test("QR method", qr.method == "qr")
cd.report_nearby(1, [2, 3, 4])
test("Nearby peers", len(cd.get_nearby(1)) == 3)

# --- BOSS 56: MIGRATION TOOLS ---
print("\n\u2694\uFE0F  BOSS 56: MIGRATION TOOLS")
from engine.identity.migration import MigrationTools
mt = MigrationTools()
# Telegram import
tg_data = {"messages": [{"text": "Hello"}, {"text": "World"}, {"text": "!"}]}
tg_result = mt.telegram.import_json(tg_data)
test("TG import", tg_result.messages_imported == 3)
test("TG success", tg_result.success)
# WhatsApp import
wa_text = "01/01/2026, 12:00 - Alice: Hello\n01/01/2026, 12:01 - Bob: Hi"
wa_result = mt.whatsapp.import_txt(wa_text)
test("WA import", wa_result.messages_imported == 2)
# vCard import
vcf = "BEGIN:VCARD\nFN:Alice\nEND:VCARD\nBEGIN:VCARD\nFN:Bob\nEND:VCARD"
vcf_result = mt.vcard.import_vcf(vcf)
test("VCF import", vcf_result.contacts_imported == 2)
# Stickers
stk = mt.stickers.import_pack("https://t.me/addstickers/MyPack")
test("Sticker import", stk.stickers_imported == 1)
# Invite
inv = mt.create_invite(42)
test("Invite link", "brid.net" in inv.url)
test("Invite count", mt.invite_count == 1)

# ═══════════════════════════════════════════════════════════
# DUNGEON 13: PREMIUM & MONETIZATION (2 bosses)
# ═══════════════════════════════════════════════════════════
print("\n\n\U0001F3F0 DUNGEON 13: PREMIUM & MONETIZATION")
print("=" * 55)

# --- BOSS 57: BRIDNET PREMIUM ---
print("\n\u2694\uFE0F  BOSS 57: BRIDNET PREMIUM")
from engine.monetization.premium import PremiumSystem
pm = PremiumSystem()
test("Plan price", pm.plan.price == 3.99)
test("Plan features", "no_ads" in pm.plan.features)
pu = pm.subscribe(42, duration_days=30)
test("Subscribed", pm.is_premium(42))
test("Has feature", pm.has_feature(42, "voice_to_text"))
test("No feature for free", not pm.has_feature(99, "no_ads"))
test("Subscriber count", pm.subscriber_count == 1)
gift = pm.gift(42, 100, duration_days=7)
test("Gift premium", pm.is_premium(100))
test("Is gift", gift.is_gift)
pm.cancel(100)
test("Cancelled", not pm.is_premium(100))

# --- BOSS 58: ANALYTICS DASHBOARD ---
print("\n\u2694\uFE0F  BOSS 58: ANALYTICS DASHBOARD \U0001F480 FINAL BOSS")
from engine.monetization.analytics import AnalyticsDashboard
ad = AnalyticsDashboard()
ad.record_daily("2026-02-20", dau=10000, mau=50000, messages=100000, new_users=500)
ad.record_daily("2026-02-21", dau=12000, mau=52000, messages=120000, new_users=600)
test("Days recorded", ad.day_count == 2)
test("Latest DAU", ad.latest_dau == 12000)
ad.record_revenue("premium", 5000.0)
ad.record_revenue("stars", 3000.0)
ad.record_revenue("ads", 2000.0)
test("Total revenue", ad.total_revenue == 10000.0)
by_src = ad.revenue_by_source
test("Revenue breakdown", by_src["premium"] == 5000.0)
ch = ad.get_channel(1)
ch.subscribers = 10000
ch.views = 5000
ch.shares = 200
test("Channel engagement", ch.engagement_rate == 50.0)

# ═══════════════════════════════════════════════════════════
# FINAL RESULTS
# ═══════════════════════════════════════════════════════════
elapsed = time.time() - t0
total = passed + failed
print("\n" + "=" * 65)
if failed == 0:
    print(f"\n\U0001F3C6\U0001F3C6\U0001F3C6 ALL {total} TESTS PASSED in {elapsed:.2f}s \U0001F3C6\U0001F3C6\U0001F3C6")
    print()
    print("DUNGEON 10: PLATFORM ECONOMY \u2014 CLEARED! (8 bosses)")
    print("   Boss 41 \u2694\uFE0F  Mini App Runtime  \u2014 DEFEATED")
    print("   Boss 42 \u2694\uFE0F  BridPay P2P       \u2014 DEFEATED")
    print("   Boss 43 \u2694\uFE0F  BridStars         \u2014 DEFEATED")
    print("   Boss 44 \u2694\uFE0F  Creator Tools     \u2014 DEFEATED")
    print("   Boss 45 \u2694\uFE0F  BridAds           \u2014 DEFEATED")
    print("   Boss 46 \u2694\uFE0F  BridBusiness      \u2014 DEFEATED")
    print("   Boss 47 \u2694\uFE0F  App Store         \u2014 DEFEATED")
    print("   Boss 48 \u2694\uFE0F  BridLogin         \u2014 DEFEATED")
    print()
    print("DUNGEON 11: INFRASTRUCTURE \u2014 CLEARED! (5 bosses)")
    print("   Boss 49 \u2694\uFE0F  Relay Server      \u2014 DEFEATED")
    print("   Boss 50 \u2694\uFE0F  Push Gateway      \u2014 DEFEATED")
    print("   Boss 51 \u2694\uFE0F  File CDN          \u2014 DEFEATED")
    print("   Boss 52 \u2694\uFE0F  Channel Broadcast \u2014 DEFEATED")
    print("   Boss 53 \u2694\uFE0F  Moderation Safety \u2014 DEFEATED")
    print()
    print("DUNGEON 12: IDENTITY \u2014 CLEARED! (3 bosses)")
    print("   Boss 54 \u2694\uFE0F  Identity System   \u2014 DEFEATED")
    print("   Boss 55 \u2694\uFE0F  Contact Discovery \u2014 DEFEATED")
    print("   Boss 56 \u2694\uFE0F  Migration Tools   \u2014 DEFEATED")
    print()
    print("DUNGEON 13: MONETIZATION \u2014 CLEARED! (2 bosses)")
    print("   Boss 57 \u2694\uFE0F  BridNet Premium   \u2014 DEFEATED")
    print("   Boss 58 \u2694\uFE0F  Analytics Dashboard \u2014 DEFEATED")
    print()
    print("\U0001F451\U0001F451\U0001F451 ALL 58 BOSSES DEFEATED! ENGINE FORGE COMPLETE! \U0001F451\U0001F451\U0001F451")
    print("\U0001F525 TITLE: ENGINE ARCHITECT \u2022 PRODUCT TITAN \u2022 INDUSTRY DISRUPTOR \U0001F525")
else:
    print(f"\U0001F480 {passed}/{total} passed, {failed} failed ({elapsed:.2f}s)")
    for name in failed_names:
        print(f"   \u274C {name}")
print("=" * 65)
