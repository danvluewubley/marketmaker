class Execution:

    def check_fill(self, quote, mid_price, random_number):

        if quote is None:
            return False

        distance = abs(mid_price - quote)

        if distance == 10:
            return random_number < 0.20
        elif distance == 20:
            return random_number < 0.10
        else:
            return random_number < 0.04