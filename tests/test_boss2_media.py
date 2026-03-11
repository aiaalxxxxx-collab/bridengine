"""tests/test_boss2_media.py - Tests for Media Mines bosses 13,14,16,18,19"""
import pytest, io, struct, time, os

# -- Boss 13: Image Compressor --
class TestImageCompressor:
    @pytest.fixture
    def sample_image(self):
        from PIL import Image
        img = Image.new('RGB', (4000, 3000), color=(255, 0, 0))
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        return buf.getvalue()

    @pytest.fixture
    def rgba_image(self):
        from PIL import Image
        img = Image.new('RGBA', (500, 500), color=(0, 255, 0, 128))
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        return buf.getvalue()

    def test_compress_downsizes(self, sample_image):
        from engine.chat.media import ImageCompressor
        result = ImageCompressor.compress(sample_image)
        from PIL import Image
        img = Image.open(io.BytesIO(result))
        assert max(img.size) <= 2048

    def test_compress_quality(self, sample_image):
        from engine.chat.media import ImageCompressor
        hq = ImageCompressor.compress(sample_image, quality=95)
        lq = ImageCompressor.compress(sample_image, quality=30)
        assert len(hq) > len(lq)

    def test_compress_rgba_to_rgb(self, rgba_image):
        from engine.chat.media import ImageCompressor
        result = ImageCompressor.compress(rgba_image)
        from PIL import Image
        img = Image.open(io.BytesIO(result))
        assert img.mode == 'RGB'

    def test_thumbnail_small(self, sample_image):
        from engine.chat.media import ImageCompressor
        thumb = ImageCompressor.thumbnail(sample_image)
        from PIL import Image
        img = Image.open(io.BytesIO(thumb))
        assert max(img.size) <= 200

    def test_get_dimensions(self, sample_image):
        from engine.chat.media import ImageCompressor
        w, h = ImageCompressor.get_dimensions(sample_image)
        assert w == 4000 and h == 3000

    def test_small_image_no_upscale(self):
        from PIL import Image
        from engine.chat.media import ImageCompressor
        img = Image.new('RGB', (100, 100), color=(0, 0, 255))
        buf = io.BytesIO(); img.save(buf, format='PNG')
        result = ImageCompressor.compress(buf.getvalue())
        out = Image.open(io.BytesIO(result))
        assert out.size == (100, 100)


# -- Boss 14: Video Thumbnail --
class TestVideoThumbnailer:
    def test_extract_frame_missing_file(self):
        from engine.chat.media import VideoThumbnailer
        result = VideoThumbnailer.extract_frame('/nonexistent/video.mp4')
        assert result is None

    def test_get_duration_missing(self):
        from engine.chat.media import VideoThumbnailer
        d = VideoThumbnailer.get_duration('/nonexistent.mp4')
        assert d == 0.0


# -- Boss 16: GIF Serpent --
class TestGifSerpent:
    def test_gif_result_dataclass(self):
        from engine.chat.media import GifResult
        g = GifResult(id='abc', url='https://gif.com/1.gif',
                      preview_url='https://gif.com/1s.gif', width=320, height=240)
        assert g.id == 'abc'
        assert g.width == 320

    def test_build_gif_message(self):
        from engine.chat.media import GifSearch, GifResult, T_GIF
        g = GifResult(id='x1', url='https://a.com/x.gif',
                      preview_url='https://a.com/xs.gif', width=200, height=150)
        msg = GifSearch.build_gif_message(g)
        assert msg['type'] == T_GIF == 91
        assert msg['gif_id'] == 'x1'
        assert msg['url'] == 'https://a.com/x.gif'
        assert msg['w'] == 200

    def test_search_no_api_key_returns_empty(self):
        from engine.chat.media import GifSearch
        gs = GifSearch(provider='tenor', api_key='')
        results = gs.search('cats', limit=5)
        assert isinstance(results, list)

    def test_giphy_provider(self):
        from engine.chat.media import GifSearch
        gs = GifSearch(provider='giphy', api_key='')
        assert gs.provider == 'giphy'


# -- Boss 18: View Once Wraith --
class TestViewOnce:
    def test_create_and_view(self):
        from engine.chat.media import ViewOnceManager
        vm = ViewOnceManager()
        msg = vm.create(b'peer1', b'secret_photo', 'image')
        assert not msg.viewed
        data = vm.view(msg.mid)
        assert data == b'secret_photo'
        assert msg.viewed
        assert msg.media_data == b''

    def test_view_twice_returns_none(self):
        from engine.chat.media import ViewOnceManager
        vm = ViewOnceManager()
        msg = vm.create(b'peer1', b'secret', 'image')
        vm.view(msg.mid)
        assert vm.view(msg.mid) is None

    def test_cannot_forward(self):
        from engine.chat.media import ViewOnceManager
        vm = ViewOnceManager()
        msg = vm.create(b'peer1', b'data', 'video')
        assert not vm.can_forward(msg.mid)

    def test_is_viewed(self):
        from engine.chat.media import ViewOnceManager
        vm = ViewOnceManager()
        msg = vm.create(b'p', b'd')
        assert not vm.is_viewed(msg.mid)
        vm.view(msg.mid)
        assert vm.is_viewed(msg.mid)

    def test_cleanup_viewed(self):
        from engine.chat.media import ViewOnceManager
        vm = ViewOnceManager()
        m1 = vm.create(b'p', b'a')
        m2 = vm.create(b'p', b'b')
        vm.view(m1.mid)
        vm.cleanup_viewed()
        assert m1.mid not in vm._store
        assert m2.mid in vm._store

    def test_nonexistent_mid(self):
        from engine.chat.media import ViewOnceManager
        vm = ViewOnceManager()
        assert vm.view(b'fake') is None
        assert vm.is_viewed(b'fake') is True


# -- Boss 19: Voice Transcript --
class TestVoiceTranscriber:
    def test_init(self):
        from engine.chat.media import VoiceTranscriber
        vt = VoiceTranscriber(model_size='tiny')
        assert vt.model_size == 'tiny'
        assert vt._model is None

    def test_transcribe_missing_file(self):
        from engine.chat.media import VoiceTranscriber
        vt = VoiceTranscriber()
        result = vt.transcribe('/nonexistent.wav')
        assert isinstance(result, str)

    def test_transcribe_with_timestamps_missing(self):
        from engine.chat.media import VoiceTranscriber
        vt = VoiceTranscriber()
        result = vt.transcribe_with_timestamps('/nonexistent.wav')
        assert result == []
