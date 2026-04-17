import os
from dotenv import load_dotenv

load_dotenv()

# API credentials
API_KEY = os.getenv("COINDCX_APIKEY", "")
API_SECRET = os.getenv("COINDCX_SECRET_KEY", "")

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# CoinDCX endpoints
REST_BASE_URL = "https://public.coindcx.com"
FUTURES_BASE_URL = "https://api.coindcx.com/exchange/v1/derivatives/futures"
WS_URL = "wss://stream.coindcx.com"

# Trading parameters
SYMBOL = os.getenv("SYMBOL", "B-BTC_USDT")
LEVERAGE = int(os.getenv("LEVERAGE", "5"))
RISK_PER_TRADE = float(os.getenv("RISK_PER_TRADE", "1.0"))       # % of balance
TAKE_PROFIT_PCT = float(os.getenv("TAKE_PROFIT_PCT", "1.5"))
STOP_LOSS_PCT = float(os.getenv("STOP_LOSS_PCT", "0.5"))
MIN_CLUSTER_SIZE = float(os.getenv("MIN_CLUSTER_SIZE", "50000"))  # USD

# Detection thresholds
ORDER_BOOK_DEPTH = 50          # Levels to fetch
CLUSTER_PROXIMITY_PCT = 0.3    # Enter when price is within 0.3% of cluster
CLUSTER_MULTIPLIER = 3.0       # Cluster must be Nx the average level size
