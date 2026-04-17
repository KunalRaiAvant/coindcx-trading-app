"""
Executor — places and manages futures orders via CoinDCX REST API.
"""

import hmac
import hashlib
import json
import time
import requests
import config
from utils.logger import get_logger
from utils.notifier import send_telegram

log = get_logger("executor")

BASE = config.FUTURES_BASE_URL


def _sign(payload: dict) -> dict:
    body = json.dumps(payload, separators=(",", ":"))
    signature = hmac.new(
        config.API_SECRET.encode("utf-8"),
        body.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return {
        "Content-Type": "application/json",
        "X-AUTH-APIKEY": config.API_KEY,
        "X-AUTH-SIGNATURE": signature,
    }


def get_balance() -> float:
    payload = {"timestamp": int(time.time() * 1000)}
    try:
        resp = requests.post(
            f"{BASE}/exchange/v1/users/balances",
            json=payload,
            headers=_sign(payload),
            timeout=10,
        )
        data = resp.json()
        for asset in data:
            if asset.get("currency") == "USDT":
                return float(asset.get("balance", 0))
    except Exception as e:
        log.error(f"Failed to fetch balance: {e}")
    return 0.0


def place_order(
    symbol: str,
    side: str,       # "buy" or "sell"
    quantity: float,
    order_type: str = "market_order",
    price: float = None,
) -> dict:
    payload = {
        "side": side,
        "order_type": order_type,
        "market": symbol,
        "total_quantity": quantity,
        "timestamp": int(time.time() * 1000),
    }
    if price and order_type == "limit_order":
        payload["price_per_unit"] = price

    try:
        resp = requests.post(
            f"{BASE}/exchange/v1/orders/create",
            json=payload,
            headers=_sign(payload),
            timeout=10,
        )
        result = resp.json()
        log.info(f"Order placed: {side.upper()} {quantity} {symbol} → {result}")
        msg = f"<b>ORDER</b> {side.upper()} {quantity} {symbol}\nStatus: {result.get('status', 'unknown')}"
        send_telegram(msg)
        return result
    except Exception as e:
        log.error(f"Order failed: {e}")
        return {}


def cancel_order(order_id: str) -> dict:
    payload = {"id": order_id, "timestamp": int(time.time() * 1000)}
    try:
        resp = requests.delete(
            f"{BASE}/exchange/v1/orders/cancel",
            json=payload,
            headers=_sign(payload),
            timeout=10,
        )
        return resp.json()
    except Exception as e:
        log.error(f"Cancel failed: {e}")
        return {}


def execute_signal(signal, quantity: float) -> None:
    """Entry + stop-loss + take-profit orders for a signal."""
    side = "buy" if signal.direction == "long" else "sell"

    # Entry (market)
    entry = place_order(config.SYMBOL, side, quantity)
    if not entry:
        return

    # Stop-loss (opposite side, limit)
    sl_side = "sell" if signal.direction == "long" else "buy"
    place_order(config.SYMBOL, sl_side, quantity, "limit_order", signal.stop_loss)

    # Take-profit (opposite side, limit)
    place_order(config.SYMBOL, sl_side, quantity, "limit_order", signal.take_profit)

    log.info(
        f"Trade open: {signal.direction.upper()} | Entry ~{signal.entry_price:.2f} | "
        f"SL {signal.stop_loss:.2f} | TP {signal.take_profit:.2f}"
    )
    send_telegram(
        f"<b>TRADE OPEN</b>\nDirection: {signal.direction.upper()}\n"
        f"Entry: {signal.entry_price:.2f}\nSL: {signal.stop_loss:.2f}\nTP: {signal.take_profit:.2f}\n"
        f"Reason: {signal.reason}"
    )
