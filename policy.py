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

class InventorySkewPolicy:

    def __init__(
        self,
        half_spread=15,
        inventory_limit=10,
        skew_coefficient=1
    ):

        if half_spread <= 0:
            raise ValueError("Half spread must be positive")

        if inventory_limit <= 0:
            raise ValueError("Inventory limit must be positive")
        
        if skew_coefficient < 0:
            raise ValueError("Skew Cofficient must be nonnegative")

        if skew_coefficient * inventory_limit >= half_spread:
            raise ValueError("Maximum inventory skew must be less than half-spread")

        self.half_spread=half_spread
        self.inventory_limit=inventory_limit
        self.skew_coefficient=skew_coefficient

    def reservation_price(self, mid_price, inventory):

        adjustment = round(self.skew_coefficient * inventory)

        return mid_price - adjustment

    def generate_quotes(self, mid_price, inventory):

        res_price = self.reservation_price(mid_price, inventory)

        bid = res_price - self.half_spread
        ask = res_price + self.half_spread

        if inventory >= self.inventory_limit:
            bid = None

        if inventory <= -self.inventory_limit:
            ask = None

        return bid, ask

if __name__ == "__main__":

    policy = InventorySkewPolicy()

    for inventory in range(-10, 11):

        reservation = policy.reservation_price(100000, inventory)
        bid, ask = policy.generate_quotes(100000, inventory)

        print(
            f"Inventory: {inventory:3} | "
            f"Reservation: {reservation} | "
            f"Bid: {str(bid):>6} | "
            f"Ask: {str(ask):>6}"
        )