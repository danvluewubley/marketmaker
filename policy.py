class FixedSpreadPolicy:

    def __init__(self, half_spread, inventory_limit):

        self.half_spread = half_spread
        self.inventory_limit = inventory_limit

    def generate_quotes(self, mid_price, inventory):

        bid = mid_price - self.half_spread
        ask = mid_price + self.half_spread

        if inventory >= self.inventory_limit:
            bid = None

        if inventory <= -self.inventory_limit:
            ask = None

        return bid, ask