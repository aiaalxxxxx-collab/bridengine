""""Chat Games — dice, darts, basketball, slot, random animation."""
import random


class ChatGame:
    GAMES = {
        "dice": (1, 6),
        "darts": (1, 6),  # 6=bullseye
        "basketball": (1, 5),  # 5=swish
        "slot": (1, 64),
    }

    def __init__(self, game_type):
        self.type = game_type
        self.result = 0
        self.animation_frames = 20

    def roll(self):
        low, high = self.GAMES.get(self.type, (1, 6))
        self.result = random.randint(low, high)
        return self.result

    def get_emoji(self):
        if self.type == "dice":
            return ["⚀","⚁","⚂","⚃","⚄","⚅"][self.result - 1]
        elif self.type == "darts":
            return "🎯"
        elif self.type == "basketball":
            return "🏀"
        elif self.type == "slot":
            return "🎰"
        return "🎲"
