"""ДАНЖОН 6: MEDIACORE — Full Test. Run: python -m engine.media.test_dungeon6"""
import sys, os, time, struct, math

def main():
    print("\n" + "=" * 65)
    print("  ⚔️  ДАНЖОН 6: MEDIACORE — BOSS RUSH  ⚔️")
    print("=" * 65 + "\n")

    ok = total = 0

    # ══════════════════════════════════════════════
    print("💀 BOSS 25: AUDIO PIPELINE")
    from engine.media.audio import (AudioPipeline, AudioConfig, OpusCodec,
                                     VAD, RNNoiseDenoise, AGC, AEC,
                                     JitterBuffer, FRAME_SIZE, FRAME_BYTES)

    def gen_pcm(freq=440, duration_ms=20, amplitude=0.5, sr=48000):
        n = sr * duration_ms // 1000
        samples = [int(amplitude * 32767 * math.sin(2 * math.pi * freq * i / sr))
                   for i in range(n)]
        return struct.pack(f"<{n}h", *samples)

    def gen_silence(duration_ms=20, sr=48000):
        n = sr * duration_ms // 1000
        return b"\x00" * (n * 2)

    total += 1
    vad = VAD(threshold=0.01)
    voice_frame = gen_pcm(440, 20, 0.5)
    silence_frame = gen_silence(20)
    for _ in range(12):
        vad.process(silence_frame)
    assert vad.process(voice_frame) == True
    vad.reset()
    for _ in range(20):
        vad.process(silence_frame)
    assert vad.is_speaking == False
    print("  ✅ VAD: voice=True, silence=False")
    ok += 1

    total += 1
    denoise = RNNoiseDenoise()
    for _ in range(12):
        denoise.process(gen_silence())
    denoised = denoise.process(voice_frame)
    assert len(denoised) == len(voice_frame)
    print(f"  ✅ RNNoise denoise: {len(voice_frame)}B → {len(denoised)}B")
    ok += 1

    total += 1
    agc = AGC(target_db=-18.0)
    quiet = gen_pcm(440, 20, 0.01)
    amplified = agc.process(quiet)
    assert len(amplified) == len(quiet)
    quiet_rms = math.sqrt(sum(s*s for s in struct.unpack(f"<{len(quiet)//2}h", quiet)) / (len(quiet)//2))
    amp_rms = math.sqrt(sum(s*s for s in struct.unpack(f"<{len(amplified)//2}h", amplified)) / (len(amplified)//2))
    assert amp_rms >= quiet_rms
    print(f"  ✅ AGC: quiet RMS {quiet_rms:.0f} → {amp_rms:.0f}")
    ok += 1

    total += 1
    aec = AEC(filter_length=256)
    mic_pcm = gen_pcm(440, 20, 0.3)
    speaker_pcm = gen_pcm(440, 20, 0.5)
    cancelled = aec.process(mic_pcm, speaker_pcm)
    assert len(cancelled) == len(mic_pcm)
    print(f"  ✅ AEC: echo cancellation ({len(cancelled)}B)")
    ok += 1

    total += 1
    codec = OpusCodec(bitrate=32000)
    pcm = gen_pcm(440, 20, 0.5)
    encoded = codec.encode(pcm)
    decoded = codec.decode(encoded)
    assert len(encoded) < len(pcm)
    assert len(decoded) > 0
    ratio = len(pcm) / max(len(encoded), 1)
    print(f"  ✅ Opus codec: {len(pcm)}B → {len(encoded)}B ({ratio:.1f}x compression)")
    ok += 1

    total += 1
    jitter = JitterBuffer(target_ms=60, max_ms=200)
    jitter.push(0, b"frame0")
    jitter.push(1, b"frame1")
    jitter.push(3, b"frame3")
    assert jitter.pop() == b"frame0"
    assert jitter.pop() == b"frame1"
    assert jitter.depth == 1
    print(f"  ✅ Jitter buffer: depth={jitter.depth}, stats={jitter.stats}")
    ok += 1

    total += 1
    pipe = AudioPipeline(AudioConfig(enable_vad=True, enable_denoise=True, enable_agc=True))
    for _ in range(15):
        result = pipe.process_capture(gen_silence())
    assert result is None

    for _ in range(5):
        result = pipe.process_capture(gen_pcm(440, 20, 0.5))
    assert result is not None and len(result) > 0
    print(f"  ✅ Full pipeline: silence→None, voice→{len(result)}B")
    ok += 1

    total += 1
    seq = 0
    for _ in range(5):
        seq += 1
        encoded_a = codec.encode(gen_pcm(440, 20, 0.5))
        decoded_a = pipe.process_receive(seq, encoded_a)
    assert pipe.stats["jitter"]["received"] >= 5
    print(f"  ✅ Receive pipeline: {pipe.stats['jitter']['received']} frames")
    ok += 1

    print("  ☠️  BOSS 25 DEFEATED!\n")

    # ══════════════════════════════════════════════
    print("💀 BOSS 26: VIDEO PIPELINE")
    from engine.media.video import (VideoPipeline, VideoCodec, VideoFrame,
                                     VideoConfig, VideoResolution, AdaptiveBitrate)

    # Generate realistic test frame (gradient, not random)
    def gen_video_frame(w=320, h=240, seed=0):
        data = bytearray()
        for y in range(h):
            for x in range(w):
                r = (x * 255 // max(w - 1, 1)) & 0xFF
                g = (y * 255 // max(h - 1, 1)) & 0xFF
                b = ((x + y + seed) * 3) & 0xFF
                data.extend([r, g, b])
        return bytes(data)

    total += 1
    raw = gen_video_frame(320, 240, seed=1)
    frame = VideoFrame(data=raw, width=320, height=240, timestamp=time.time(),
                       frame_number=1)
    assert frame.size_bytes == len(raw)
    print(f"  ✅ VideoFrame: {frame.width}x{frame.height} ({frame.size_bytes:,}B)")
    ok += 1

    total += 1
    vc = VideoCodec("h264", bitrate=1_000_000)
    keyframe = vc.encode(frame)
    assert keyframe.is_keyframe == True
    assert len(keyframe.data) < len(raw)  # zlib compresses gradients well
    ratio_v = len(raw) / len(keyframe.data)
    print(f"  ✅ Keyframe: {len(raw):,}B → {len(keyframe.data):,}B ({ratio_v:.1f}x)")
    ok += 1

    total += 1
    raw2 = gen_video_frame(320, 240, seed=2)  # Slightly different
    frame2 = VideoFrame(data=raw2, width=320, height=240, timestamp=time.time(),
                        frame_number=2)
    delta = vc.encode(frame2)
    assert delta.is_keyframe == False
    assert len(delta.data) < len(keyframe.data)  # Delta < keyframe
    print(f"  ✅ Delta frame: {len(delta.data):,}B (< keyframe {len(keyframe.data):,}B)")
    ok += 1

    total += 1
    # Reset codec for clean decode test
    vc2 = VideoCodec("h264")
    key_enc = vc2.encode(frame)  # Keyframe
    decoded_key = vc2.decode(key_enc)
    assert decoded_key.data == raw  # Lossless roundtrip
    assert decoded_key.encoding == "raw"
    print(f"  ✅ Decode roundtrip: lossless ({len(decoded_key.data):,}B)")
    ok += 1

    total += 1
    # Delta decode roundtrip
    delta_enc = vc2.encode(frame2)
    decoded_delta = vc2.decode(delta_enc)
    assert decoded_delta.data == raw2  # Lossless
    print(f"  ✅ Delta decode: lossless roundtrip")
    ok += 1

    total += 1
    config = VideoConfig(resolution=VideoResolution.HD, bitrate=1_500_000)
    abr = AdaptiveBitrate(config)
    settings = abr.update(packet_loss=0.01, rtt_ms=20, bandwidth_bps=5_000_000)
    assert settings["bitrate"] >= 1_500_000
    print(f"  ✅ ABR good: {settings['resolution']} @ {settings['bitrate']//1000}kbps")
    ok += 1

    total += 1
    for _ in range(3):
        settings = abr.update(packet_loss=0.15, rtt_ms=300, bandwidth_bps=200_000)
    assert settings["bitrate"] < 1_500_000
    print(f"  ✅ ABR bad: {settings['resolution']} @ {settings['bitrate']//1000}kbps (reduced)")
    ok += 1

    total += 1
    vpipe = VideoPipeline(VideoConfig(resolution=VideoResolution.VGA))
    vpipe.start()
    test_frame = vpipe.generate_test_frame(64, 48)
    enc_vf = vpipe.process_capture(test_frame)
    dec_vf = vpipe.process_receive(enc_vf)
    assert dec_vf.encoding == "raw" and len(dec_vf.data) > 0
    assert dec_vf.data == test_frame.data  # Lossless
    vpipe.stop()
    print(f"  ✅ VideoPipeline: capture→encode→decode ({vpipe.codec.stats['compression']:.1f}x)")
    ok += 1

    total += 1
    vpipe2 = VideoPipeline(VideoConfig(enable_adaptive=True))
    result = vpipe2.update_network(0.05, 100, 2_000_000)
    assert result is not None and "bitrate" in result
    print(f"  ✅ VideoPipeline: adaptive update → {result['resolution']}")
    ok += 1

    print("  ☠️  BOSS 26 DEFEATED!\n")

    # ══════════════════════════════════════════════
    print("💀 BOSS 27: MEDIA PLAYER")
    from engine.media.player import (MediaPlayer, AudioPlayer, VideoPlayer,
                                      WaveformGenerator, MediaInfo, PlaybackState)

    total += 1
    pcm_voice = gen_pcm(300, 500, 0.6)
    bars = WaveformGenerator.from_pcm(pcm_voice, num_bars=32)
    assert len(bars) == 32
    assert all(0.0 <= b <= 1.0 for b in bars)
    assert max(bars) == 1.0
    print(f"  ✅ Waveform: 32 bars, max={max(bars):.2f}, min={min(bars):.2f}")
    ok += 1

    total += 1
    svg = WaveformGenerator.to_svg(bars, width=200, height=40)
    assert "<svg" in svg and "<rect" in svg
    assert svg.count("<rect") == 32
    print(f"  ✅ Waveform SVG: {len(svg)} chars, 32 rects")
    ok += 1

    total += 1
    sim_bars = WaveformGenerator.from_file_simulation(5.0, num_bars=64)
    assert len(sim_bars) == 64
    print(f"  ✅ Simulated waveform: 64 bars")
    ok += 1

    total += 1
    ap = AudioPlayer()
    pcm_data = gen_pcm(440, 2000, 0.5)
    info = ap.load(pcm_data)
    assert info.duration > 1.5
    assert ap.state == PlaybackState.STOPPED
    assert ap.waveform is not None and len(ap.waveform) == 64
    print(f"  ✅ AudioPlayer load: {info.duration_str}, waveform={len(ap.waveform)} bars")
    ok += 1

    total += 1
    progress_log = []
    ap.play(on_progress=lambda pos, prog: progress_log.append(prog))
    assert ap.state == PlaybackState.PLAYING
    for _ in range(10):
        ap.advance(0.1)
    assert ap.position > 0.9
    assert len(progress_log) == 10
    print(f"  ✅ AudioPlayer play: pos={ap.position:.1f}s, progress={ap.progress:.0%}")
    ok += 1

    total += 1
    ap.pause()
    assert ap.state == PlaybackState.PAUSED
    old_pos = ap.position
    ap.advance(0.1)
    assert ap.position == old_pos
    print(f"  ✅ AudioPlayer pause: pos frozen at {ap.position:.1f}s")
    ok += 1

    total += 1
    ap.seek(0.5)
    assert abs(ap.position - 0.5) < 0.01
    ap.play()
    ap.speed = 2.0
    ap.advance(0.1)
    assert ap.position > 0.65
    print(f"  ✅ Seek + 2x speed: pos={ap.position:.1f}s")
    ok += 1

    total += 1
    ap.volume = 0.5
    assert ap.volume == 0.5
    ap.volume = -1.0
    assert ap.volume == 0.0
    ap.volume = 2.0
    assert ap.volume == 1.0
    print(f"  ✅ Volume control: clamped [0.0, 1.0]")
    ok += 1

    total += 1
    vp = VideoPlayer()
    frames = [f"frame_{i}" for i in range(90)]
    vinfo = MediaInfo(duration=3.0, width=640, height=480, fps=30.0)
    vp.load(frames, vinfo)
    assert vp.state == PlaybackState.STOPPED
    vp.play()
    for _ in range(30):
        vp.advance(1/30)
    assert vp.progress > 0.3
    assert vp.current_frame_index >= 28
    print(f"  ✅ VideoPlayer: frame={vp.current_frame_index}, progress={vp.progress:.0%}")
    ok += 1

    total += 1
    fs = vp.toggle_fullscreen()
    assert fs == True
    assert vp.is_fullscreen == True
    vp.toggle_fullscreen()
    assert vp.is_fullscreen == False
    print("  ✅ Fullscreen toggle")
    ok += 1

    total += 1
    mp = MediaPlayer()
    mp.load_audio(gen_pcm(440, 1000, 0.5))
    assert mp.active_type == "audio"
    mp.play()
    mp.advance(0.1)
    assert mp.state == PlaybackState.PLAYING
    mp.pause()
    assert mp.state == PlaybackState.PAUSED
    mp.stop()
    assert mp.state == PlaybackState.STOPPED
    print(f"  ✅ MediaPlayer unified: audio play/pause/stop")
    ok += 1

    total += 1
    mp.load_video(frames, vinfo)
    assert mp.active_type == "video"
    mp.play()
    mp.advance(0.5)
    assert mp.progress > 0.1
    mp.seek(1.5)
    assert mp.stats["position"] == 1.5
    print(f"  ✅ MediaPlayer unified: video seek to {mp.stats['position']}s")
    ok += 1

    print("  ☠️  BOSS 27 DEFEATED!\n")

    # ══════════════════════════════════════════════
    print("💀 BOSS 28: WEBRTC LAYER")
    from engine.media.webrtc import (WebRTCEngine, ICEAgent, ICECandidate,
                                      SDPSession, DTLSTransport, ICEState,
                                      CallState, CandidateType)

    total += 1
    c = ICECandidate(candidate_id="", transport="tcp", address="192.168.1.5",
                     port=9000, priority=100000)
    assert c.foundation != ""
    assert c.candidate_id != ""
    d = c.to_dict()
    c2 = ICECandidate.from_dict(d)
    assert c2.transport == "tcp" and c2.address == "192.168.1.5"
    sdp_line = c.to_sdp_line()
    assert "candidate:" in sdp_line
    print(f"  ✅ ICE Candidate: {sdp_line[:60]}...")
    ok += 1

    total += 1
    ice = ICEAgent(is_controlling=True)
    local_cands = ice.gather_candidates(["tcp", "wifi-direct", "ble"])
    assert len(local_cands) >= 3
    assert ice.state == ICEState.CHECKING
    print(f"  ✅ ICE gather: {len(local_cands)} candidates")
    ok += 1

    total += 1
    remote_cands = [ICECandidate(candidate_id="", transport=t,
                                  address=f"remote_{t}", port=9000+i, priority=100000-i)
                    for i, t in enumerate(["tcp", "wifi-direct", "ble"])]
    ice.add_remote_candidates(remote_cands)
    pair = ice.run_checks()
    assert pair is not None
    assert ice.state == ICEState.CONNECTED
    print(f"  ✅ ICE connected: {pair[0].transport} ↔ {pair[1].transport}")
    ok += 1

    total += 1
    ice.close()
    assert ice.state == ICEState.CLOSED
    print("  ✅ ICE close")
    ok += 1

    total += 1
    sdp_a = SDPSession()
    offer = sdp_a.create_offer(audio=True, video=True, candidates=local_cands)
    assert offer["type"] == "offer"
    assert len(offer["media"]) == 2
    assert SDPSession.validate(offer) == True
    print(f"  ✅ SDP offer: {len(offer['media'])} media, "
          f"{len(offer.get('candidates', []))} candidates")
    ok += 1

    total += 1
    sdp_b = SDPSession()
    answer = sdp_b.create_answer(offer, candidates=remote_cands)
    assert answer["type"] == "answer"
    assert answer["session_id"] == offer["session_id"]
    assert len(answer["media"]) >= 1
    assert SDPSession.validate(answer) == True
    print(f"  ✅ SDP answer: codecs negotiated, "
          f"{len(answer.get('candidates', []))} candidates")
    ok += 1

    total += 1
    dtls_a = DTLSTransport()
    dtls_b = DTLSTransport()
    key_a = dtls_a.handshake(dtls_b._local_key)
    key_b = dtls_b.handshake(key_a)
    assert dtls_a.is_established and dtls_b.is_established
    print("  ✅ DTLS handshake: both established")
    ok += 1

    total += 1
    media = b"audio_frame_pcm_data_48khz_mono" * 10
    protected = dtls_a.protect(media)
    assert protected != media
    assert len(protected) > len(media)
    decrypted = dtls_b.unprotect(protected)
    assert decrypted == media
    print(f"  ✅ DTLS-SRTP: {len(media)}B → {len(protected)}B → {len(decrypted)}B")
    ok += 1

    total += 1
    tampered = bytearray(protected)
    tampered[10] ^= 0xFF
    assert dtls_b.unprotect(bytes(tampered)) is None
    print("  ✅ DTLS-SRTP: tamper detection OK")
    ok += 1

    total += 1
    alice = WebRTCEngine("alice")
    bob = WebRTCEngine("bob")
    offer = alice.create_offer("bob", audio=True, video=False)
    assert alice.call_state == CallState.OFFERING
    answer = bob.handle_offer(offer, "alice")
    assert bob.call_state == CallState.RINGING
    alice.handle_answer(answer)
    assert alice.call_state == CallState.ACTIVE
    print(f"  ✅ WebRTC call: alice={alice.call_state.value}, bob={bob.call_state.value}")
    ok += 1

    total += 1
    bob.accept()
    assert bob.call_state == CallState.ACTIVE
    bob.dtls.handshake(alice.dtls._local_key)
    alice.dtls.handshake(bob.dtls._local_key)
    sent = alice.send_media(b"hello from alice")
    assert sent is not None
    received = bob.receive_media(sent)
    assert received == b"hello from alice"
    print("  ✅ Bidirectional media: Alice→Bob OK")
    ok += 1

    total += 1
    alice.hangup()
    assert alice.call_state == CallState.ENDED
    assert alice.stats["state"] == "ended"
    print(f"  ✅ Hangup: {alice.stats['state']}")
    ok += 1

    print("  ☠️  BOSS 28 DEFEATED!\n")

    # ══════════════════════════════════════════════
    print("=" * 65)
    if ok == total:
        print(f"  ✅ ALL {ok}/{total} PASSED!")
        print("  ☠️☠️☠️☠️ ALL 4 BOSSES DEFEATED! ☠️☠️☠️☠️")
        print("  🏰 ДАНЖОН 6: MEDIACORE — ПРОЙДЕН! 🏰")
        print(f"  🔥 БОССОВ: 28/40 (70%) 🔥")
        print("  ⚡ ДАНЖОН 7: WEBCORE — РАЗБЛОКИРОВАН! ⚡")
    else:
        print(f"  ❌ {ok}/{total} PASSED")
    print("=" * 65)
    return 0 if ok == total else 1

if __name__ == "__main__":
    sys.exit(main())
