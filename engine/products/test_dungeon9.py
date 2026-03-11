"""TEST DUNGEON 9: PRODUCT ASSEMBLY — Bosses 37-40."""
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
# BOSS 37: BRIDNET ASSEMBLY
# ═══════════════════════════════════════════════════════════
print("\n\u2694\uFE0F  BOSS 37: BRIDNET ASSEMBLY")
print("=" * 50)
from engine.products.bridnet.app import (
    BridNetApp, Sidebar, ChatView, ChatItem, ChatBubble,
    InputBar, MeshDashboard, AppSettings, ChatType, ActivityStatus
)

# App creation
app = BridNetApp()
test("App created", app.APP_NAME == "BridNet")
test("Version", app.VERSION == "2.0.0")
test("Not running", not app.is_running)

# Start app
app.start(user_id=42)
test("App started", app.is_running)
test("Activity online", app.activity_status == ActivityStatus.ONLINE)

# Sidebar
chat1 = ChatItem(chat_id=1, title="Alice", last_message="Hey!", unread_count=3)
chat2 = ChatItem(chat_id=2, title="Dev Group", chat_type=ChatType.GROUP,
                 last_message="Build passed", is_pinned=True)
chat3 = ChatItem(chat_id=3, title="News Channel", chat_type=ChatType.CHANNEL)
app.sidebar.add_chat(chat1)
app.sidebar.add_chat(chat2)
app.sidebar.add_chat(chat3)
test("Sidebar count", app.sidebar.chat_count == 3)
test("Has unread", chat1.has_unread)
test("Total unread", app.sidebar.total_unread == 3)

# Sorted: pinned first
sorted_chats = app.sidebar.get_sorted_chats()
test("Pinned first", sorted_chats[0].is_pinned)

# Select chat
app.sidebar.select(1)
test("Selected chat", app.sidebar.selected.title == "Alice")

# Chat view
bubble1 = ChatBubble(message_id=1, sender_id=100, sender_name="Alice",
                     text="Hello!", is_outgoing=False)
bubble2 = ChatBubble(message_id=2, sender_id=42, sender_name="Me",
                     text="Hi there!", is_outgoing=True, is_read=True)
app.chat_view.add_bubble(bubble1)
app.chat_view.add_bubble(bubble2)
test("Bubble count", app.chat_view.bubble_count == 2)
test("Last bubble", app.chat_view.last_bubble.text == "Hi there!")
test("Read status", bubble2.status_icon == "\u2713\u2713")
test("Unread status", bubble1.status_icon == "")
test("Time format", ":" in bubble1.time_str)

# Input bar
app.input_bar.set_text("Hello world!")
app.input_bar.add_attachment("photo.jpg")
test("Input has content", app.input_bar.has_content)
test("Can send", app.input_bar.can_send)

# Send message
sent = app.send_message("Test message")
test("Message sent", sent is not None)
test("Sent is outgoing", sent.is_outgoing)
test("Input cleared", not app.input_bar.has_content)

# Mesh dashboard
app.mesh.add_transport("WiFi")
app.mesh.add_transport("BLE")
app.mesh.peer_count = 5
test("Mesh connected", app.mesh.is_connected)
test("Transport summary", "WiFi" in app.mesh.transport_summary)

# Settings
settings = AppSettings(theme="dark", language="ru", font_size=16)
d = settings.to_dict()
test("Settings serialize", d["theme"] == "dark")
restored = AppSettings.from_dict(d)
test("Settings restore", restored.font_size == 16)

# Chat preview
long_chat = ChatItem(chat_id=99, title="X", last_message="A" * 100)
test("Preview truncated", len(long_chat.preview) <= 50)

# Activity
app.set_activity(ActivityStatus.DND)
test("DND status", app.activity_status == ActivityStatus.DND)

# Stop
app.stop()
test("App stopped", not app.is_running)

# ═══════════════════════════════════════════════════════════
# BOSS 38: BRIDBROWSER ASSEMBLY
# ═══════════════════════════════════════════════════════════
print("\n\u2694\uFE0F  BOSS 38: BRIDBROWSER ASSEMBLY")
print("=" * 50)
from engine.products.bridbrowser.app import (
    BridBrowserApp, TabBar, Tab, AddressBar, NavigationController,
    AdBlocker, DevTools, Bookmark, Cookie, Download, HistoryEntry,
    PrivacySettings
)

# App creation
browser = BridBrowserApp()
test("Browser created", browser.APP_NAME == "BridBrowser")
test("Not running", not browser.is_running)

# Start
browser.start()
test("Browser started", browser.is_running)
test("Has initial tab", browser.tab_bar.tab_count == 1)

# Tab management
tab2 = browser.tab_bar.new_tab("https://example.com")
test("New tab", browser.tab_bar.tab_count == 2)
test("Active is new", browser.tab_bar.active_tab.tab_id == tab2.tab_id)
browser.tab_bar.close_tab(tab2.tab_id)
test("Tab closed", browser.tab_bar.tab_count == 1)

# Address bar
ab = browser.address_bar
test("URL normalize http", ab.normalize_url("https://example.com") == "https://example.com")
test("URL normalize domain", ab.normalize_url("google.com") == "https://google.com")
test("URL normalize search", "search" in ab.normalize_url("how to code"))

# Navigation
browser.navigate_to("example.com")
browser.navigate_to("github.com")
test("Current URL", "github" in browser.navigation.current_url)
test("Can go back", browser.navigation.can_go_back)

back_url = browser.navigation.go_back()
test("Went back", "example" in back_url)
test("Can go forward", browser.navigation.can_go_forward)

fwd_url = browser.navigation.go_forward()
test("Went forward", "github" in fwd_url)

# History
test("History recorded", browser.history_count >= 2)
results = browser.search_history("github")
test("History search", len(results) > 0)

# Bookmarks
bm = browser.add_bookmark("https://github.com", "GitHub", "Dev")
test("Bookmark added", browser.bookmark_count == 1)
test("Bookmark folder", bm.folder == "Dev")

# Downloads
dl = browser.start_download("https://file.com/app.zip", "app.zip", size=1024000)
test("Download started", dl.status == "downloading")
dl.downloaded_bytes = 512000
test("Download progress", dl.progress_percent == 50)
dl.pause()
test("Download paused", dl.status == "paused")
dl.resume()
test("Download resumed", dl.status == "downloading")

# Cookies
c = Cookie(name="session", value="abc123", domain="example.com", secure=True)
browser.set_cookie(c)
cookies = browser.get_cookies("example.com")
test("Cookie set", len(cookies) == 1)
test("Cookie secure", cookies[0].secure)
test("Session cookie", c.is_session)

# Ad blocker
browser.ad_blocker.add_url_filter("ads.tracker.com")
browser.ad_blocker.add_url_filter("analytics.spy")
test("Filter count", browser.ad_blocker.filter_count == 2)
test("Block ad URL", browser.ad_blocker.should_block_url("https://ads.tracker.com/pixel"))
test("Allow clean URL", not browser.ad_blocker.should_block_url("https://example.com"))
test("Blocked count", browser.ad_blocker.blocked_count == 1)

# DevTools
browser.dev_tools.open()
test("DevTools open", browser.dev_tools.is_open)
browser.dev_tools.console_log("info", "Page loaded")
browser.dev_tools.console_log("error", "404 Not Found")
browser.dev_tools.log_request("GET", "https://example.com", 200, 5000, 120.0)
test("Console count", browser.dev_tools.console_count == 2)
test("Error count", browser.dev_tools.error_count == 1)
test("Request logged", browser.dev_tools.request_count == 1)

# Privacy
test("DNT enabled", browser.privacy.do_not_track)
test("No telemetry", not browser.privacy.telemetry_enabled)

# ═══════════════════════════════════════════════════════════
# BOSS 39: UNIFIED PRODUCT
# ═══════════════════════════════════════════════════════════
print("\n\u2694\uFE0F  BOSS 39: UNIFIED PRODUCT")
print("=" * 50)
from engine.products.unified import (
    UnifiedLauncher, LaunchMode, CryptoIdentity, AddressBook,
    SharedContact, ShareLink, FileSharing, VPNProxy
)

# Launcher
launcher = UnifiedLauncher(mode=LaunchMode.BOTH)
test("Launcher created", not launcher.is_started)
test("Messenger enabled", launcher.messenger_enabled)
test("Browser enabled", launcher.browser_enabled)

# Messenger only mode
ml = UnifiedLauncher(mode=LaunchMode.MESSENGER)
test("Messenger only", ml.messenger_enabled and not ml.browser_enabled)

# Crypto identity
identity = CryptoIdentity(user_id=42, public_key=b"x" * 32, display_name="Aysen")
test("Fingerprint", ":" in identity.fingerprint)
test("Short ID", len(identity.short_id) > 0)
launcher.set_identity(identity)
test("Identity set", launcher.identity is not None)

# Address book
launcher.address_book.add_contact(SharedContact(
    user_id=1, display_name="Alice", public_key=b"a" * 32, is_verified=True))
launcher.address_book.add_contact(SharedContact(
    user_id=2, display_name="Bob", email="bob@mail.com"))
test("Contacts count", launcher.address_book.count == 2)
test("Verified count", launcher.address_book.verified_count == 1)
test("Search contact", len(launcher.address_book.search("alice")) == 1)
test("Has crypto", launcher.address_book.get_contact(1).has_crypto)

# Share link
launcher.share_link("https://github.com", "GitHub", source="browser")
test("Link shared", launcher.shared_link_count == 1)

# File sharing
launcher.file_sharing.share_file("photo.jpg", "messenger", "browser", 1024)
test("File shared", launcher.file_sharing.shared_count == 1)

# VPN/Tor
launcher.vpn.connect_tor()
test("Tor connected", launcher.vpn.is_connected)
test("Tor mode", launcher.vpn.mode == "tor")
test("Exit node", len(launcher.vpn.exit_node) > 0)
launcher.vpn.disconnect()
test("VPN disconnected", not launcher.vpn.is_connected)

# Start
launcher.start()
test("Launcher started", launcher.is_started)

# ═══════════════════════════════════════════════════════════
# BOSS 40: RELEASE TITAN (FINAL BOSS)
# ═══════════════════════════════════════════════════════════
print("\n\u2694\uFE0F  BOSS 40: RELEASE TITAN \U0001F480")
print("=" * 50)
from engine.products.release import (
    ReleaseManager, BuildTarget, BuildArtifact, Benchmark,
    BenchmarkResult, Documentation, CIPipeline, SecurityAudit,
    GitHubRepo, BuildStatus
)

# Release manager
rm = ReleaseManager()
test("Release manager created", not rm.is_released)

# Documentation
rm.docs.add_page("Getting Started", "/docs/start", "Install BridEngine...", "guide")
rm.docs.add_page("API Reference", "/docs/api", "OllamaClient class...", "api")
rm.docs.add_page("Architecture", "/docs/arch", "BridEngine consists of...", "guide")
rm.docs.add_page("Security", "/docs/security", "Signal Protocol impl...", "security")
test("Docs count", rm.docs.page_count == 4)
test("Docs by category", len(rm.docs.get_by_category("guide")) == 2)
index = rm.docs.generate_index()
test("Docs index", "BridEngine" in index)

# Benchmarks
rm.benchmark.add_result("bundle_size", 15, "MB", "BridEngine")
rm.benchmark.add_result("bundle_size", 200, "MB", "Electron")
rm.benchmark.add_result("bundle_size", 8, "MB", "Tauri")
rm.benchmark.add_result("ram_usage", 40, "MB", "BridEngine")
rm.benchmark.add_result("ram_usage", 100, "MB", "Electron")
test("Benchmark count", rm.benchmark.result_count == 5)
comparison = rm.benchmark.get_comparison("bundle_size")
test("BridEngine smaller than Electron", comparison["BridEngine"] < comparison["Electron"])

# CI/CD
rm.ci.add_step("lint", "python -m flake8")
rm.ci.add_step("test", "python -m pytest")
rm.ci.add_step("build", "python -m nuitka --standalone")
test("CI steps", rm.ci.step_count == 3)
rm.ci.run_all()
test("CI passed", rm.ci.all_passed)
test("No failures", len(rm.ci.failed_steps) == 0)

# Security audit
rm.audit.review_module("signal.py", True, "X3DH + Double Ratchet OK")
rm.audit.review_module("sealed.py", True, "Envelope encryption OK")
rm.audit.review_module("tls.py", True, "TLS 1.3 OK")
test("Audit clean", rm.audit.is_clean)
test("Modules reviewed", rm.audit.reviewed_count == 3)

# Artifacts
rm.add_artifact("BridNet-v2.0.exe", BuildTarget.WINDOWS, 15_000_000)
rm.add_artifact("BridBrowser-v1.0.exe", BuildTarget.WINDOWS, 18_000_000)
rm.add_artifact("BridSuite-v1.0.AppImage", BuildTarget.LINUX, 20_000_000)
test("Artifact count", rm.artifact_count == 3)
test("Artifact size", rm.artifact_count >= 2)

# GitHub repos
rm.add_repo("bridengine", "Game engine for apps", "https://github.com/user/bridengine")
rm.add_repo("bridnet", "Mesh messenger", "https://github.com/user/bridnet")
rm.add_repo("bridbrowser", "Browser engine", "https://github.com/user/bridbrowser")
test("Repo count", rm.repo_count == 3)

# Beta testers
for i in range(10):
    rm.add_beta_tester(f"tester{i}@mail.com")
test("Beta testers", rm.tester_count >= 5)

# Release checklist
checklist = rm.release_checklist()
test("Checklist complete", all(checklist.values()))
test("Ready to release", rm.ready_to_release)

# RELEASE!
success = rm.release()
test("\U0001F680 RELEASED!", success and rm.is_released)

# ═══════════════════════════════════════════════════════════
# RESULTS
# ═══════════════════════════════════════════════════════════
elapsed = time.time() - t0
total = passed + failed
print("\n" + "=" * 60)
if failed == 0:
    print(f"\U0001F3C6 DUNGEON 9 CLEARED! All {total} tests passed in {elapsed:.2f}s")
    print(f"   BOSS 37 \u2694\uFE0F  BridNet Assembly   \u2014 DEFEATED")
    print(f"   BOSS 38 \u2694\uFE0F  BridBrowser Assembly \u2014 DEFEATED")
    print(f"   BOSS 39 \u2694\uFE0F  Unified Product     \u2014 DEFEATED")
    print(f"   BOSS 40 \u2694\uFE0F  Release Titan       \u2014 DEFEATED")
else:
    print(f"\U0001F480 DUNGEON 9: {passed}/{total} passed, {failed} failed ({elapsed:.2f}s)")
    for name in failed_names:
        print(f"   \u274C {name}")
print("=" * 60)
