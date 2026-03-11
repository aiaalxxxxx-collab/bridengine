# 🌐 BridNet v2.0 — Decentralized Mesh Messenger

> **Built by Aysen, 13, Yakutsk 🇷🇺 | Powered by BridEngine**

## ✨ Features

- 🔐 **Signal Protocol E2E** — X3DH + Double Ratchet + Sealed Sender
- 📡 **5 Mesh Transports** — WiFi, BLE, LoRa, Tor, DTN (store-carry-forward)
- 💬 **Full Messaging** — reply, forward, edit, delete, reactions, polls
- 🎨 **Custom SDL2 GUI** — zero Flet, 100% own render engine
- 🧠 **AI** — Ollama smart reply, Whisper STT, translator, summarizer
- 👥 **Social** — groups, channels, communities, stories, presence
- 🤖 **Bot API** — create bots, inline keyboards, webhooks
- 🥷 **Privacy** — ghost mode, panic button, tripwire, sealed sender
- 🆘 **Emergency SOS** — broadcast GPS to all mesh peers
- 🎮 **Games** — dice, darts, basketball, slots

## 🚀 Install

```bash
git clone https://github.com/aysen/bridnet.git
cd bridnet
pip install -e .
python main.py --mode messenger --dev
```

## ⌨️ Controls

| Key | Action |
|-----|--------|
| Tab | Switch chat |
| Enter | Send message |
| F1 | Settings |
| F2 | Profile |
| F3 | Mesh Dashboard |
| F4 | Protocol Analyzer |
| F5 | Call Screen |
| F6 | Social |
| ESC | Back / Quit |

## 📊 Stats

- 80 bosses / 8 dungeons
- Signal-level encryption
- Works offline (DTN + LoRa)
- MIT License

## 🏆 Tech

Python 3.11 + SDL2 + SQLite + X25519 + ChaCha20 + Kademlia DHT
