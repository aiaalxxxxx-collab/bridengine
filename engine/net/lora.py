""""LoRa Transport — 50km range, 300bps for emergency mesh."""
import logging, time
log = logging.getLogger("BridEngine.lora")

MAX_PAYLOAD = 255  # LoRa max
BAUD_RATE = 300


class LoRaTransport:
    def __init__(self, port=None, freq=868.0):
        self.port = port
        self.freq = freq
        self._serial = None
        self._duty_cycle = 0.01  # 1% duty cycle
        self._last_tx = 0

    def connect(self):
        if self.port:
            try:
                import serial
                self._serial = serial.Serial(self.port, 9600, timeout=1)
                return True
            except Exception:
                pass
        return False

    def can_transmit(self) -> bool:
        elapsed = time.time() - self._last_tx
        return elapsed > (1.0 / self._duty_cycle)

    def send(self, data: bytes) -> bool:
        if len(data) > MAX_PAYLOAD:
            return False
        if not self.can_transmit():
            return False
        if self._serial:
            self._serial.write(data)
        self._last_tx = time.time()
        return True

    def receive(self) -> bytes:
        if self._serial and self._serial.in_waiting:
            return self._serial.read(self._serial.in_waiting)
        return b""
