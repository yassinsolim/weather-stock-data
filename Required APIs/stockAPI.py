from net import get_json

ALPHANUMERIC = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def stock_url(ticker, token):
    ticker = ticker.strip().upper()
    if not ticker or any(char not in ALPHANUMERIC + "-." for char in ticker):
        raise ValueError("STOCK_TICKER is not a valid ticker")
    # Also catches leftover placeholders and stray spaces.
    if not token or any(char not in ALPHANUMERIC for char in token.upper()):
        raise ValueError("TIINGO_TOKEN is missing or invalid")
    return "https://api.tiingo.com/tiingo/daily/{}/prices?token={}".format(ticker, token)


def parse_prices(prices):
    # Returns None when the reply has no usable price record.
    try:
        record = prices[0]
        open_price = record["adjOpen"]
        percent = (record["adjClose"] - open_price) / open_price * 100
        data = "Close: {:.2f} Open: {:.2f} High: {:.2f} Low: {:.2f}".format(
            record["close"], record["open"], record["high"], record["low"])
    except (IndexError, KeyError, TypeError, ValueError, ZeroDivisionError):
        return None
    return {"percent": percent, "data": data}


def get_stock_change(url):
    # Returns {"percent": float, "data": str}, or None if the data is unavailable.
    prices = get_json(url, "Stock")
    if prices is None:
        return None
    stock = parse_prices(prices)
    if stock is None:
        print("Stock reply has no usable price data")
    return stock
