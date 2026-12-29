import math

class Execution:

    def check_fill(self, quote, mid_price, random_number):

        if quote is None:
            return False

        distance = abs(mid_price - quote)

        if distance == 10:
            return random_number < 0.4
        elif distance == 20:
            return random_number < 0.10
        else:
            return random_number < 0.04


class ExponentialExecution:

    def __init__(self, A=0.40, k=70):

        if 0 <= A <= 1:
            self.A = A
        else:
            raise ValueError("A must be between 0 and 1")

        if k > 0:
            self.k = k
        else:
            raise ValueError("k must be greater than 0")

    def fill_probability(self, quote, mid_price):

        if quote is None:

            return 0

        distance = abs(quote - mid_price)

        distance = distance / 1000

        probability = self.A * math.exp(-self.k * distance)

        return probability

    def check_fill(self, quote, mid_price, random_number):
        return random_number < self.fill_probability(quote,mid_price)