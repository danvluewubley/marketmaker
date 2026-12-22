import numpy as np

class Market():
    def  __init__(self, start_price, duration, seed):
        self.start_price = start_price
        self.duration = duration
        self.seed = seed
        self.rng = np.random.default_rng(seed=self.seed)

    def generate_price_movements(self):
        return self.rng.choice([-10, 0, 10], self.duration, p=[0.25, 0.5, 0.25])

    def generate_order_flow(self):
        bid_random = self.rng.random(self.duration)
        ask_random = self.rng.random(self.duration)

        return bid_random, ask_random