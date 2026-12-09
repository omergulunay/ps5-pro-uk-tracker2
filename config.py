MODEL_NAME = "PS5 Pro 2TB"

MIN_CONSOLE_PRICE = 400.0
MAX_CONSOLE_PRICE = 1000.0

STATE_FILE = "state.json"
REQUEST_TIMEOUT = 25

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
    "DNT": "1",
    "Upgrade-Insecure-Requests": "1",
}

STORES = [
    {"store": "PlayStation Direct", "model": MODEL_NAME, "url": "https://www.playstation.com/en-gb/ps5/ps5-pro/buy-now/"},
    {"store": "Smyths Toys", "model": MODEL_NAME, "url": "https://www.smythstoys.com/uk/en-gb/video-games-and-tablets/playstation-5/playstation-5-consoles/playstation-5-pro-console/p/242856"},
    {"store": "GAME", "model": MODEL_NAME, "url": "https://www.game.co.uk/"},
    {"store": "ShopTo", "model": MODEL_NAME, "url": "https://www.shopto.net/"},
    {"store": "Currys", "model": MODEL_NAME, "url": "https://www.currys.co.uk/"},
    {"store": "Argos", "model": MODEL_NAME, "url": "https://www.argos.co.uk/product/7797426"},
    {"store": "Very", "model": MODEL_NAME, "url": "https://www.very.co.uk/"},
    {"store": "AO", "model": MODEL_NAME, "url": "https://ao.com/"},
    {"store": "EE", "model": MODEL_NAME, "url": "https://ee.co.uk/products/ps5-pro-console-b-chassis?capacity=2TB&color=color-code-F4F4F2"},
    {"store": "Vodafone UK", "model": MODEL_NAME, "url": "https://www.vodafone.co.uk/"},
    {"store": "O2", "model": MODEL_NAME, "url": "https://www.o2.co.uk/"},
    {"store": "Three UK", "model": MODEL_NAME, "url": "https://www.three.co.uk/"},
    {"store": "Sky Mobile", "model": MODEL_NAME, "url": "https://www.sky.com/shop/mobile"},
    {"store": "Amazon UK", "model": MODEL_NAME, "url": "https://www.amazon.co.uk/"},
    {"store": "John Lewis", "model": MODEL_NAME, "url": "https://www.johnlewis.com/"},
    {"store": "Tesco", "model": MODEL_NAME, "url": "https://www.tesco.com/groceries/"},
    {"store": "Asda", "model": MODEL_NAME, "url": "https://groceries.asda.com/"},
    {"store": "Sainsbury's", "model": MODEL_NAME, "url": "https://www.sainsburys.co.uk/"},
]
