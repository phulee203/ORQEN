from decimal import Decimal

def total_amount(prices):
    return round(sum(Decimal(str(value)) for value in prices), 2)
