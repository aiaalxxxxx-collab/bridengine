"""
BridNet — Orchestrator: connects QR → MeshMap → DTN → BLE into one pipeline.

Full flow:
  QR scan → peer added → Mesh Map shows new peer
       ↓
  Send message, peer offline → DTN Queue stores
       ↓
  Peer appears (BLE discover) → on_peer_discovered() → auto-send
       ↓
  Mesh Map pulses during transfer → message delivered ✅
"""
import time
import hashlib
import os as _os
from typing import Optional, List, Callable, Dict

from engine.crypto.real_crypto import KeyPair, MessageCrypto, Signer
from engine.net.real_ble import MeshPacket, Fragmenter, MeshScanner
from engine.visualization.mesh_map import MeshMap
from engine.onboarding.qr_onboard import QROnboarding, PeerInfo
from engine.dtn.message_queue import OfflineMessageQueue, MessageStatus


class BridNetOrchestrator:
    """
    Central coordinator that wires everything together.
    One instance per running app.
    """

    def __init__(self, my_name: str = "User", db_path: str = ":memory:"):
        # Core crypto identity
        self.keypair = KeyPair()
        self.signer = Signer()
        self.my_name = my_name
        self.my_id = hashlib.sha256(self.keypair.public_bytes()).hexdigest()[:16]

        # Subsystems
        self.mesh_map = MeshMap(my_node_id=self.my_id, my_name=my_name)
        self.qr = QROnboarding(self.keypair, self.signer, my_name)
        self.dtn_queue = OfflineMessageQueue(db_path=db_path)
        self.scanner = MeshScanner()

        # Peer registry: node_id → {info, aes_key, ble_address, online}
        self._peers: Dict[str, dict] = {}

        # Event callbacks
        self._callbacks: Dict[str, list] = {
            "on_message_sent": [],
            "on_message_received": [],
            "on_message_delivered": [],
            "on_peer_added": [],
            "on_peer_online": [],
            "on_peer_offline": [],
        }

        # Wire up DTN callbacks
        self.dtn_queue.on("on_delivered", self._on_dtn_delivered)

        # Message log for testing/debugging
        self.event_log: List[dict] = []

    # ═══════════════════════════════════════
    # STEP 1: QR ONBOARDING → ADD PEER
    # ═══════════════════════════════════════

    def get_my_qr_data(self) -> str:
        """Generate QR data to show on screen."""
        return self.qr.generate_qr_data()

    def scan_peer_qr(self, qr_data: str) -> tuple:
        """
        Scan friend's QR code → full onboarding.
        Returns: (success, peer_id, message)
        """
        ok, peer_info, msg = self.qr.verify_and_add_peer(qr_data)
        if not ok:
            return False, None, msg

        # Derive shared AES key
        shared_secret = self.keypair.shared_secret(peer_info.public_key)
        aes_key = MessageCrypto.derive_key(shared_secret)

        # Register peer
        peer_entry = {
            "info": peer_info,
            "aes_key": aes_key,
            "ble_address": None,
            "online": False,
            "added_at": time.time(),
        }
        self._peers[peer_info.node_id] = peer_entry

        # Add to mesh map (initially far, will update when BLE discovers)
        self.mesh_map.add_peer(
            node_id=peer_info.node_id,
            name=peer_info.name,
            rssi=-85,  # unknown distance initially
            transport="QR",
        )

        self._log("peer_added", peer_id=peer_info.node_id, name=peer_info.name)
        self._fire("on_peer_added", peer_entry)

        return True, peer_info.node_id, f"✅ {peer_info.name} added!"

    # ═══════════════════════════════════════
    # STEP 2: SEND MESSAGE (online or queue)
    # ═══════════════════════════════════════

    def send_message(self, peer_id: str, text: str) -> dict:
        """
        Send message to peer.
        If online → encrypt + send via BLE
        If offline → encrypt + store in DTN queue
        """
        peer = self._peers.get(peer_id)
        if not peer:
            return {"ok": False, "error": "Unknown peer", "queued": False}

        # Encrypt
        encrypted = MessageCrypto.encrypt(peer["aes_key"], text)

        # Create mesh packet
        recipient_id_bytes = bytes.fromhex(peer_id.ljust(16, '0'))[:8]
        my_id_bytes = bytes.fromhex(self.my_id.ljust(16, '0'))[:8]
        packet = MeshPacket.create(
            MeshPacket.TYPE_MESSAGE, my_id_bytes, recipient_id_bytes, encrypted
        )

        if peer["online"] and peer.get("ble_address"):
            # ONLINE → send directly
            self._log("message_sent_direct", peer_id=peer_id, text=text)
            self.mesh_map.trigger_pulse(self.my_id, peer_id, duration=1.0)
            self._fire("on_message_sent", {
                "peer_id": peer_id, "text": text,
                "method": "direct", "queued": False,
            })
            return {
                "ok": True, "method": "direct", "queued": False,
                "packet_size": len(packet),
                "encrypted_size": len(encrypted),
            }
        else:
            # OFFLINE → store in DTN queue
            queued_msg = self.dtn_queue.enqueue(
                recipient_id=peer_id,
                encrypted_payload=packet,
                recipient_name=peer["info"].name,
            )
            self._log("message_queued", peer_id=peer_id, text=text,
                      msg_id=queued_msg.msg_id)
            self._fire("on_message_sent", {
                "peer_id": peer_id, "text": text,
                "method": "queued", "queued": True,
                "msg_id": queued_msg.msg_id,
            })
            return {
                "ok": True, "method": "queued", "queued": True,
                "msg_id": queued_msg.msg_id,
                "queue_size": len(self.dtn_queue.get_pending_for(peer_id)),
            }

    # ═══════════════════════════════════════
    # STEP 3: PEER DISCOVERED → AUTO-DELIVER
    # ═══════════════════════════════════════

    def on_ble_peer_discovered(self, peer_id: str, ble_address: str,
                                rssi: int = -70) -> dict:
        """
        Called when BLE scanner finds a peer.
        Triggers: map update + DTN queue flush.
        """
        result = {
            "peer_id": peer_id,
            "was_offline": False,
            "messages_delivered": 0,
            "delivery_details": [],
        }

        if peer_id not in self._peers:
            return result

        peer = self._peers[peer_id]
        was_offline = not peer["online"]
        result["was_offline"] = was_offline

        # Update peer status
        peer["online"] = True
        peer["ble_address"] = ble_address

        # Update mesh map with real RSSI
        self.mesh_map.add_peer(
            node_id=peer_id,
            name=peer["info"].name,
            rssi=rssi,
            transport="BLE",
        )

        if was_offline:
            self._log("peer_online", peer_id=peer_id, name=peer["info"].name)
            self._fire("on_peer_online", peer)

        # *** THE MAGIC: flush DTN queue ***
        pending = self.dtn_queue.on_peer_discovered(peer_id)
        for msg in pending:
            self.dtn_queue.mark_sending(msg.msg_id)

            # Simulate BLE delivery (in real app, MeshSender.send())
            # For now, mark as delivered
            self.dtn_queue.mark_delivered(msg.msg_id)

            # Pulse on map!
            self.mesh_map.trigger_pulse(
                self.my_id, peer_id,
                duration=0.8,
                color="#2ed573",  # green = delivered
            )

            result["messages_delivered"] += 1
            result["delivery_details"].append({
                "msg_id": msg.msg_id,
                "waited_seconds": round(time.time() - msg.created_at, 1),
            })

            self._log("message_delivered_dtn", peer_id=peer_id,
                      msg_id=msg.msg_id)

        return result

    def on_ble_peer_lost(self, peer_id: str):
        """Called when peer disappears from BLE range."""
        if peer_id in self._peers:
            self._peers[peer_id]["online"] = False
            self._peers[peer_id]["ble_address"] = None
            if peer_id in self.mesh_map.nodes:
                self.mesh_map.nodes[peer_id].is_online = False
            self._log("peer_offline", peer_id=peer_id)
            self._fire("on_peer_offline", self._peers[peer_id])

    # ═══════════════════════════════════════
    # STEP 4: RECEIVE MESSAGE
    # ═══════════════════════════════════════

    def on_message_received(self, sender_id: str, encrypted_payload: bytes) -> Optional[dict]:
        """
        Called when BLE receiver gets data.
        Decrypt + verify + show in UI.
        """
        peer = self._peers.get(sender_id)
        if not peer:
            return None

        # Parse mesh packet
        parsed = MeshPacket.parse(encrypted_payload)
        if not parsed or not parsed["valid"]:
            return None

        # Decrypt
        try:
            text = MessageCrypto.decrypt(peer["aes_key"], parsed["payload"])
        except Exception:
            return None

        # Pulse on map (incoming message)
        self.mesh_map.trigger_pulse(
            sender_id, self.my_id,
            duration=0.8,
            color="#7c5ce7",  # purple = incoming
        )

        result = {
            "sender_id": sender_id,
            "sender_name": peer["info"].name,
            "text": text,
            "timestamp": parsed["timestamp"],
        }

        self._log("message_received", **result)
        self._fire("on_message_received", result)
        return result

    # ═══════════════════════════════════════
    # STATUS & STATS
    # ═══════════════════════════════════════

    def get_status(self) -> dict:
        """Full system status."""
        online_count = sum(1 for p in self._peers.values() if p["online"])
        return {
            "my_id": self.my_id,
            "my_name": self.my_name,
            "total_peers": len(self._peers),
            "online_peers": online_count,
            "offline_peers": len(self._peers) - online_count,
            "dtn_queue": self.dtn_queue.get_queue_stats(),
            "mesh_map": self.mesh_map.get_topology()["stats"],
            "event_count": len(self.event_log),
        }

    def get_peer(self, peer_id: str) -> Optional[dict]:
        """Get peer info."""
        peer = self._peers.get(peer_id)
        if not peer:
            return None
        return {
            "id": peer["info"].node_id,
            "name": peer["info"].name,
            "online": peer["online"],
            "ble_address": peer["ble_address"],
            "added_at": peer["added_at"],
            "pending_messages": len(self.dtn_queue.get_pending_for(peer["info"].node_id)),
        }

    def get_all_peers(self) -> List[dict]:
        return [self.get_peer(pid) for pid in self._peers]

    # ═══════════════════════════════════════
    # INTERNAL
    # ═══════════════════════════════════════

    def on(self, event: str, callback: Callable):
        if event in self._callbacks:
            self._callbacks[event].append(callback)

    def _fire(self, event: str, data):
        for cb in self._callbacks.get(event, []):
            try:
                cb(data)
            except Exception:
                pass

    def _log(self, event_type: str, **kwargs):
        self.event_log.append({
            "type": event_type,
            "time": time.time(),
            **kwargs,
        })

    def _on_dtn_delivered(self, msg):
        self._fire("on_message_delivered", {
            "msg_id": msg.msg_id,
            "recipient_id": msg.recipient_id,
        })
