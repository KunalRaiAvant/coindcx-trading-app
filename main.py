"""
CoinDCX Futures — Liquidation Hunter Bot
=========================================
Detects large order book clusters (liquidation zones) and enters trades
in the direction of the expected cascade.

Usage:
    uv run main.py [--dry-run] [--rest-poll]

Flags:
    --dry-run     Log signals but do not place real orders
    --rest-poll   Use REST polling instead of WebSocket
"""

import sys
import time
import argparse
import config
from core.websocket_client import OrderBookStream
from core.order_book import OrderBook
from core import signal_engine, risk_manager, executor
from utils.logger import get_logger
from utils.notifier import send_telegram

log = get_logger("main")

DRY_RUN = False
COOLDOWN = 60          # seconds between trades to avoid overtrading
_last_trade_time = 0


def on_order_book_update(ob: OrderBook) -> None:
    global _last_trade_time

    if not ob.current_price:
        return

    signal = signal_engine.evaluate(ob)
    if not signal:
        return

    now = time.time()
    if now - _last_trade_time < COOLDOWN:
        log.info(f"Signal suppressed — cooldown ({COOLDOWN}s)")
        return

    balance = executor.get_balance() if not DRY_RUN else 1000.0
    if not risk_manager.validate_balance(balance):
        return

    qty = risk_manager.calculate_position_size(
        balance_usdt=balance,
        entry_price=signal.entry_price,
        stop_loss_price=signal.stop_loss,
    )
    if qty <= 0:
        return

    log.info(
        f"\n{'='*60}\n"
        f"  SIGNAL   : {signal.direction.upper()}\n"
        f"  Entry    : {signal.entry_price:.4f}\n"
        f"  Stop-Loss: {signal.stop_loss:.4f}\n"
        f"  Take-Prof: {signal.take_profit:.4f}\n"
        f"  Quantity : {qty}\n"
        f"  Reason   : {signal.reason}\n"
        f"{'='*60}"
    )

    if DRY_RUN:
        log.info("[DRY RUN] Order NOT placed")
        send_telegram(f"[DRY RUN] {signal.direction.upper()} {qty} {config.SYMBOL}\n{signal.reason}")
    else:
        executor.execute_signal(signal, qty)
        _last_trade_time = now


def main():
    global DRY_RUN

    parser = argparse.ArgumentParser(description="CoinDCX Liquidation Hunter Bot")
    parser.add_argument("--dry-run",   action="store_true", help="Simulate trades without placing orders")
    parser.add_argument("--rest-poll", action="store_true", help="Use REST polling instead of WebSocket")
    args = parser.parse_args()

    DRY_RUN = args.dry_run

    log.info("="*60)
    log.info("  CoinDCX Futures — Liquidation Hunter Bot")
    log.info(f"  Symbol   : {config.SYMBOL}")
    log.info(f"  Leverage : {config.LEVERAGE}x")
    log.info(f"  Risk/Trade: {config.RISK_PER_TRADE}%")
    log.info(f"  Mode     : {'DRY RUN' if DRY_RUN else 'LIVE'}")
    log.info("="*60)

    if not config.API_KEY and not DRY_RUN:
        log.error("API_KEY not set. Copy .env.example to .env and fill in your credentials.")
        sys.exit(1)

    stream = OrderBookStream(on_update=on_order_book_update)
    stream.start(use_websocket=not args.rest_poll)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        log.info("Shutting down...")
        stream.stop()


if __name__ == "__main__":
    main()
