"""BridEngine Release — build, tag, changelog, publish."""
import os, sys, json, hashlib, time, subprocess

VERSION = "2.0.0"
CODENAME = "Yakutsk"

def get_git_hash() -> str:
    try:
        return subprocess.check_output(["git","rev-parse","--short","HEAD"]).strip().decode()
    except Exception:
        return "dev"

def build_changelog() -> str:
    return f"""# BridNet v{VERSION} "{CODENAME}"

## 🔐 Crypto
- Signal Protocol: X3DH + Double Ratchet + Sealed Sender
- Group encryption: Sender Keys with distribution & rekey
- Safety numbers, key pinning, identity verification

## 📡 Mesh
- 5 transports: WiFi, BLE, LoRa, Tor, DTN
- Auto-failover routing with RTT measurement
- Kademlia DHT for peer discovery

## 💬 Messaging
- Full CRUD: send, reply, forward, edit, delete, pin
- Reactions, polls, disappearing messages, file sharing
- Voice messages with Opus, waveform, speed control
- Scheduled messages, search (FTS5), backup

## 👥 Social
- Groups with topics, channels, communities
- Stories (24h TTL), live location, emoji status
- Checklists, split bill, reminders
- Bot API with inline keyboards

## 🎨 GUI
- Custom SDL2 render engine (zero Flet)
- 8 screens: sidebar, chat, settings, profile, mesh, protocol, call, social
- Animations, effects, empty states, dark theme

## 🧠 AI
- Ollama smart reply, compose, summarizer
- Whisper STT, translator, sentiment, moderation

## 🥷 Privacy
- Ghost mode, panic button, tripwire
- 2FA TOTP, PIN lock, session management

## 🆘 Emergency
- SOS broadcast, dead drops, walkie-talkie, sneakernet
"""

def build_release():
    h = get_git_hash()
    print(f"🚀 BridNet v{VERSION} ({CODENAME}) [{h}]")
    print(build_changelog())
    manifest = {
        "version": VERSION,
        "codename": CODENAME,
        "git_hash": h,
        "timestamp": int(time.time()),
        "python": sys.version.split()[0],
    }
    with open("release_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
    print("✅ release_manifest.json created")

if __name__ == "__main__":
    build_release()
