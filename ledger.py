from helper import format_money

class Ledger():

    def __init__(self, mid_price, fee):
        self.cash = 0
        self.inventory = 0
        self.total_fees = 0
        self.mid_price = mid_price
        self.fee = fee

    def execute_trade(self, quantity, price):
        transaction_cost = abs(quantity) * self.fee
        self.total_fees += transaction_cost
        self.cash -=  quantity * price + transaction_cost
        self.inventory += quantity

    def update_mid_price(self, new_mid_price):
        self.mid_price = new_mid_price

    def calculate_equity(self):
        return self.cash + self.inventory * self.mid_price

    def display_status(self):
        print("========== PORTFOLIO STATUS ==========")
        print(f"Mid Price: {format_money(self.mid_price)}")
        print(f"Cash Balance: {format_money(self.cash)}")
        print(f"Inventory: {self.inventory}")
        print(f"Market Value: {format_money(self.inventory * self.mid_price)}")
        print(f"Total Fees: {format_money(self.total_fees)}")
        print(f"Total Equity: {format_money(self.calculate_equity())}")
        print("======================================")