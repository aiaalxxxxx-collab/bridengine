"""tests/test_boss5_ux.py - Dungeon 5: UX Labyrinth (Bosses 32-42)"""
import pytest, json

# -- Boss 32: Custom Theme Painter --
class TestThemePainter:
    def test_default_theme(self):
        from engine.chat.ux import ThemeConfig, DEFAULT_THEME
        t = ThemeConfig()
        assert t.colors == DEFAULT_THEME

    def test_set_valid_color(self):
        from engine.chat.ux import ThemeConfig
        t = ThemeConfig()
        assert t.set_color('bg', '#ff0000')
        assert t.colors['bg'] == '#ff0000'

    def test_reject_invalid_color(self):
        from engine.chat.ux import ThemeConfig
        t = ThemeConfig()
        assert not t.set_color('bg', 'not-a-color')
        assert not t.set_color('fake_key', '#ff0000')

    def test_wallpaper(self):
        from engine.chat.ux import ThemeConfig
        t = ThemeConfig()
        assert t.set_wallpaper('/img/wall.png', 'tiled')
        assert t.wallpaper_mode == 'tiled'
        assert not t.set_wallpaper('/img/wall.png', 'invalid')

    def test_export_import_json(self):
        from engine.chat.ux import ThemeConfig
        t = ThemeConfig()
        t.set_color('bg', '#112233')
        j = t.export_json()
        t2 = ThemeConfig.from_json(j)
        assert t2.colors['bg'] == '#112233'

    def test_reset(self):
        from engine.chat.ux import ThemeConfig, DEFAULT_THEME
        t = ThemeConfig()
        t.set_color('bg', '#ffffff')
        t.reset()
        assert t.colors == DEFAULT_THEME

# -- Boss 33: Link Preview Spider --
class TestLinkPreview:
    def test_find_urls(self):
        from engine.chat.ux import LinkPreviewExtractor
        urls = LinkPreviewExtractor.find_urls('Check https://example.com and http://test.org ok')
        assert len(urls) == 2

    def test_parse_og(self):
        from engine.chat.ux import LinkPreviewExtractor
        html = '<meta property="og:title" content="Hello World" /><meta property="og:description" content="Desc" /><meta property="og:image" content="https://img.com/1.jpg" />'
        lp = LinkPreviewExtractor.parse_og(html, 'https://example.com')
        assert lp.title == 'Hello World'
        assert lp.description == 'Desc'
        assert lp.image == 'https://img.com/1.jpg'

    def test_no_og_tags(self):
        from engine.chat.ux import LinkPreviewExtractor
        lp = LinkPreviewExtractor.parse_og('<html></html>', 'https://x.com')
        assert lp.title == ''

# -- Boss 34: Notification Bell --
class TestNotificationBell:
    def test_mute_unmute(self):
        from engine.chat.ux import NotificationSettings
        ns = NotificationSettings()
        ns.mute_chat(b'peer1')
        assert ns.is_muted(b'peer1')
        assert not ns.should_notify(b'peer1')
        ns.unmute_chat(b'peer1')
        assert ns.should_notify(b'peer1')

    def test_global_toggle(self):
        from engine.chat.ux import NotificationSettings
        ns = NotificationSettings()
        ns.toggle(False)
        assert not ns.should_notify(b'peer1')

    def test_preview_toggle(self):
        from engine.chat.ux import NotificationSettings
        ns = NotificationSettings()
        ns.toggle_preview(False)
        assert not ns.preview

# -- Boss 35: Drag & Drop Catcher --
class TestDragDrop:
    def test_accept_file(self):
        from engine.chat.ux import DropZone
        dz = DropZone()
        dz.activate()
        assert dz.accept_file('photo.jpg')
        assert dz.accept_file('doc.pdf')
        assert not dz.accept_file('virus.exe')

    def test_inactive_rejects(self):
        from engine.chat.ux import DropZone
        dz = DropZone()
        assert not dz.accept_file('photo.jpg')

    def test_accept_any(self):
        from engine.chat.ux import DropZone
        dz = DropZone()
        dz.activate()
        assert dz.accept_any('anything.xyz')

# -- Boss 36: Mention Oracle --
class TestMentionOracle:
    def test_find_mentions(self):
        from engine.chat.ux import MentionParser
        m = MentionParser.find_mentions('Hey @alice and @bob!')
        assert m == ['alice', 'bob']

    def test_autocomplete(self):
        from engine.chat.ux import MentionParser
        users = ['alice', 'alex', 'bob', 'alina']
        assert MentionParser.autocomplete('al', users) == ['alice', 'alex', 'alina']

    def test_highlight(self):
        from engine.chat.ux import MentionParser
        parts = MentionParser.highlight_mentions('Hi @alice ok')
        assert ('Hi ', False) in parts
        assert ('@alice', True) in parts

# -- Boss 37: Hashtag Tracker --
class TestHashtagTracker:
    def test_find_hashtags(self):
        from engine.chat.ux import HashtagTracker
        tags = HashtagTracker.find_hashtags('Hello #bridnet and #mesh')
        assert tags == ['bridnet', 'mesh']

    def test_index_and_search(self):
        from engine.chat.ux import HashtagTracker
        ht = HashtagTracker()
        ht.index_message(b'm1', 'Hello #bridnet')
        ht.index_message(b'm2', 'Also #bridnet #mesh')
        assert len(ht.search('bridnet')) == 2
        assert len(ht.search('mesh')) == 1

    def test_trending(self):
        from engine.chat.ux import HashtagTracker
        ht = HashtagTracker()
        for i in range(5): ht.index_message(f'm{i}'.encode(), '#hot')
        for i in range(2): ht.index_message(f'n{i}'.encode(), '#cold')
        top = ht.trending(2)
        assert top[0][0] == 'hot'
        assert top[0][1] == 5

# -- Boss 38: Search Engine --
class TestSearchEngine:
    def test_search(self):
        from engine.chat.ux import MessageSearch
        ms = MessageSearch()
        ms.add_message(b'm1', b'p1', 'Hello world')
        ms.add_message(b'm2', b'p1', 'Goodbye world')
        ms.add_message(b'm3', b'p2', 'Hello again')
        assert len(ms.search('hello')) == 2
        assert len(ms.search('hello', peer=b'p1')) == 1

    def test_search_count(self):
        from engine.chat.ux import MessageSearch
        ms = MessageSearch()
        ms.add_message(b'm1', b'p', 'test msg')
        assert ms.search_count('test') == 1
        assert ms.search_count('nope') == 0

# -- Boss 39: Keyboard Ninja --
class TestKeyboardNinja:
    def test_default_shortcuts(self):
        from engine.chat.ux import ShortcutManager
        sm = ShortcutManager()
        assert sm.handle('n', ctrl=True) == 'new_chat'
        assert sm.handle('f', ctrl=True) == 'search'
        assert sm.handle('Escape') == 'close'
        assert sm.handle('Enter') == 'send'

    def test_custom_shortcut(self):
        from engine.chat.ux import ShortcutManager
        sm = ShortcutManager()
        sm.register('k', 'custom_action', ctrl=True)
        assert sm.handle('k', ctrl=True) == 'custom_action'

    def test_unknown_shortcut(self):
        from engine.chat.ux import ShortcutManager
        sm = ShortcutManager()
        assert sm.handle('z', ctrl=True, alt=True) == ''

# -- Boss 40: Unread Badge Counter --
class TestUnreadBadge:
    def test_increment_and_read(self):
        from engine.chat.ux import UnreadCounter
        uc = UnreadCounter()
        uc.increment(b'p1', 3)
        uc.increment(b'p2', 1)
        assert uc.get_count(b'p1') == 3
        assert uc.total_unread() == 4
        uc.mark_read(b'p1')
        assert uc.get_count(b'p1') == 0
        assert uc.total_unread() == 1

    def test_unread_peers(self):
        from engine.chat.ux import UnreadCounter
        uc = UnreadCounter()
        uc.increment(b'p1')
        uc.increment(b'p2')
        assert set(uc.get_unread_peers()) == {b'p1', b'p2'}

# -- Boss 41: Text Formatter --
class TestTextFormatter:
    def test_bold(self):
        from engine.chat.ux import TextFormatter
        spans = TextFormatter.parse('Hello **world**')
        assert ('world', 'bold') in spans

    def test_italic(self):
        from engine.chat.ux import TextFormatter
        spans = TextFormatter.parse('Hello *world*')
        assert ('world', 'italic') in spans

    def test_code(self):
        from engine.chat.ux import TextFormatter
        spans = TextFormatter.parse(chr(85)+chr(115)+chr(101)+chr(32)+chr(96)+chr(99)+chr(111)+chr(100)+chr(101)+chr(96)+chr(32)+chr(104)+chr(101)+chr(114)+chr(101))
        assert ('code', 'code') in spans

    def test_strike(self):
        from engine.chat.ux import TextFormatter
        spans = TextFormatter.parse('~~deleted~~')
        assert ('deleted', 'strike') in spans

    def test_to_html(self):
        from engine.chat.ux import TextFormatter
        h = TextFormatter.to_html('**bold** and *italic*')
        assert '<b>bold</b>' in h
        assert '<i>italic</i>' in h

# -- Boss 42: Export Mage --
class TestExportMage:
    def _msgs(self):
        return [
            {'ts': '2026-03-01 10:00', 'sender': 'Alice', 'text': 'Hello'},
            {'ts': '2026-03-01 10:01', 'sender': 'Bob', 'text': 'Hi there'},
        ]

    def test_export_json(self):
        from engine.chat.ux import ChatExporter
        out = ChatExporter.export(self._msgs(), 'json')
        data = json.loads(out)
        assert len(data) == 2

    def test_export_txt(self):
        from engine.chat.ux import ChatExporter
        out = ChatExporter.export(self._msgs(), 'txt')
        assert 'Alice: Hello' in out
        assert 'Bob: Hi there' in out

    def test_export_html(self):
        from engine.chat.ux import ChatExporter
        out = ChatExporter.export(self._msgs(), 'html')
        assert '<html>' in out
        assert 'Alice' in out

    def test_export_unknown_format(self):
        from engine.chat.ux import ChatExporter
        with pytest.raises(ValueError):
            ChatExporter.export([], 'xml')
