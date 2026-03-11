# Changelog

## v1.0.0 — The Final Forge

### Zone I — Wire Core
- DB Migration: 20+ tables, FTS5 full-text search
- Protocol V2: 18 new message types (80-120)
- Net Heartbeat: TCP keepalive, rate limiting, priority queue
- Event Bus: pub/sub for all module communication
- Storage Engine: save/get/search API
- Cache Layer: L1/L2 with invalidation
- File Engine: 256KB chunks, dedup store
- Sync Engine: vector clocks, delta sync, LWW conflict resolution

### Zone II — Crypto Real
- X3DH: Offline key agreement with 100 one-time prekeys
- Double Ratchet: Per-message forward secrecy
- Sender Keys: 1-encrypt N-decrypt for groups
- Sealed Sender: Hidden sender identity on relay
- Safety Numbers: 60-digit verification
- TLS 1.3: Transport encryption

### Zone III — Mesh Alive
- BLE GATT: Fragment/reassemble, bonding, adaptive scan
- WiFi mDNS: Service discovery, TCP pool, UPnP
- DTN: Store-carry-forward, Bloom filter, Spray-and-Wait
- DHT UDP: Kademlia-style, STUN NAT traversal
- Mesh Router: RTT scoring, auto-failover
- Tor/LoRa/QR transports

### Zone IV-XV
- UI Forge, Chat Core, Media Pipeline, Calls Engine
- Group Fortress, Social Layer, Privacy Vault
- Bot Kingdom, AI Nexus, Beyond Realm
- Polish Arena, Ship It

**100 bosses defeated. Game complete.**
