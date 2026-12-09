MODEL_NAME = "PS5 Pro 2TB"

MIN_CONSOLE_PRICE = 400.0
MAX_CONSOLE_PRICE = 1000.0

STATE_FILE = "state.json"
REQUEST_TIMEOUT = 30

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "image/avif,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "en-GB,en;q=0.9",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}

STORES = [
    {
        "store": "PlayStation Direct",
        "model": MODEL_NAME,
        "url": "https://www.playstation.com/en-gb/ps5/ps5-pro/buy-now/",
    },
]
