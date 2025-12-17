import os


def format_price(amount: float, currency: str = "USD") -> str:
    symbol = os.getenv("CURRENCY_SYMBOL", "$")
    return f"{symbol}{amount:0.2f} {currency}"