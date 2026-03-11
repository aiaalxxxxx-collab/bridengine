""""Relay Gamification — earn ranks by relaying mesh messages."""

RANKS = [
    (0, "Rookie", "🌱"),
    (10, "Helper", "🤝"),
    (50, "Relay Pro", "📡"),
    (100, "Mesh Hero", "🦸"),
    (500, "Network Legend", "🏆"),
    (1000, "Mesh God", "⚡"),
]


class RelayScore:
    def __init__(self, peer_id):
        self.peer_id = peer_id
        self.relayed = 0

    def add(self, count=1):
        self.relayed += count

    @property
    def rank(self):
        for threshold, name, icon in reversed(RANKS):
            if self.relayed >= threshold:
                return f"{icon} {name}"
        return "🌱 Rookie"

    @property
    def next_rank_progress(self):
        for threshold, name, icon in RANKS:
            if self.relayed < threshold:
                prev = 0
                for t2, _, _ in RANKS:
                    if t2 < threshold:
                        prev = t2
                return (self.relayed - prev) / max(threshold - prev, 1)
        return 1.0
