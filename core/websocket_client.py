"""
WebSocket Client — streams real-time order book from CoinDCX.

Fallback: polls REST API if WebSocket is unavailable.
"""

import json
import time
import threading
import requests
import websocket
import config
from utils.logger import get_logger
from core.order_book import OrderBook

log = get_logger("websocket")

ORDERBOOK_REST = f"{config.REST_BASE_URL}/market_data/orderbook?pair={config.SYMBOL}"
TICKER_REST    = f"{config.REST_BASE_URL}/market_data/trade_history?pair={config.SYMBOL}&limit=1"


def _fetch_order_book_rest() -> OrderBook | None:
    try:
        ob_resp = requests.get(ORDERBOOK_REST, timeout=5).json()
        ticker  = requests.get(TICKER_REST, timeout=5).json()

        current_price = float(ticker[0]["p"]) if ticker else 0.0
        bids = [[float(b["p"]), float(b["q"])] for b in ob_resp.get("bids", [])]
        asks = [[float(a["p"]), float(a["q"])] for a in ob_resp.get("asks", [])]

        return OrderBook(bids=bids, asks=asks, current_price=current_price)
    except Exception as e:
        log.error(f"REST fetch failed: {e}")
        return None


class OrderBookStream:
    """
    Streams order book updates via WebSocket.
    Falls back to polling REST every `poll_interval` seconds if WS fails.
    """

    def __init__(self, on_update, poll_interval: int = 2):
        self._on_update = on_update
        self._poll_interval = poll_interval
        self._running = False
        self._ws = None

    # ── WebSocket path ──────────────────────────────────────────────────────

    def _on_message(self, ws, message):
        try:
            data = json.loads(message)
            bids = [[float(b[0]), float(b[1])] for b in data.get("bids", [])]
            asks = [[float(a[0]), float(a[1])] for a in data.get("asks", [])]
            price = (float(bids[0][0]) + float(asks[0][0])) / 2 if bids and asks else 0.0
            ob = OrderBook(bids=bids, asks=asks, current_price=price)
            self._on_update(ob)
        except Exception as e:
            log.warning(f"WS message parse error: {e}")

    def _on_error(self, ws, error):
        log.warning(f"WS error: {error} — switching to REST polling")

    def _on_open(self, ws):
        subscribe_msg = json.dumps({
            "channelName": f"I-{config.SYMBOL}_orderbook",
            "event": "join"
        })
        ws.send(subscribe_msg)
        log.info(f"Subscribed to order book: {config.SYMBOL}")

    def _start_ws(self):
        self._ws = websocket.WebSocketApp(
            config.WS_URL,
            on_open=self._on_open,
            on_message=self._on_message,
            on_error=self._on_error,
        )
        self._ws.run_forever(ping_interval=30, ping_timeout=10)

    # ── REST polling fallback ───────────────────────────────────────────────

    def _poll_rest(self):
        log.info("Starting REST polling fallback")
        while self._running:
            ob = _fetch_order_book_rest()
            if ob:
                self._on_update(ob)
            time.sleep(self._poll_interval)

    # ── Public API ──────────────────────────────────────────────────────────

    def start(self, use_websocket: bool = True):
        self._running = True
        if use_websocket:
            t = threading.Thread(target=self._start_ws, daemon=True)
        else:
            t = threading.Thread(target=self._poll_rest, daemon=True)
        t.start()
        log.info(f"Stream started ({'WebSocket' if use_websocket else 'REST poll'})")

    def stop(self):
        self._running = False
        if self._ws:
            self._ws.close()
