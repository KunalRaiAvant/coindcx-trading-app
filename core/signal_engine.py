"""
Signal Engine — decides when to enter/exit based on cluster proximity.

Logic:
  - If a large BID cluster is within CLUSTER_PROXIMITY_PCT% BELOW current price
    → price will sweep bids, liquidate longs → SHORT signal
  - If a large ASK cluster is within CLUSTER_PROXIMITY_PCT% ABOVE current price
    → price will sweep asks, liquidate shorts → LONG signal
"""

from dataclasses import dataclass
from typing import Optional
from core.order_book import OrderBook, Cluster
import config
from utils.logger import get_logger

log = get_logger("signal_engine")


@dataclass
class Signal:
    direction: str      # "long" or "short"
    entry_price: float
    stop_loss: float
    take_profit: float
    cluster: Cluster
    reason: str


def evaluate(order_book: OrderBook) -> Optional[Signal]:
    cluster = order_book.nearest_cluster()
    if not cluster:
        return None

    if cluster.distance_pct > config.CLUSTER_PROXIMITY_PCT:
        log.debug(f"Nearest cluster at {cluster.distance_pct:.3f}% — too far (threshold {config.CLUSTER_PROXIMITY_PCT}%)")
        return None

    price = order_book.current_price

    if cluster.side == "bid":
        # Large bids below → longs will get liquidated → SHORT
        direction = "short"
        stop_loss   = price * (1 + config.STOP_LOSS_PCT / 100)
        take_profit = price * (1 - config.TAKE_PROFIT_PCT / 100)
        reason = f"Large BID cluster ${cluster.size_usd:,.0f} @ {cluster.price:.2f} ({cluster.distance_pct:.3f}% below)"

    else:
        # Large asks above → shorts will get liquidated → LONG
        direction = "long"
        stop_loss   = price * (1 - config.STOP_LOSS_PCT / 100)
        take_profit = price * (1 + config.TAKE_PROFIT_PCT / 100)
        reason = f"Large ASK cluster ${cluster.size_usd:,.0f} @ {cluster.price:.2f} ({cluster.distance_pct:.3f}% above)"

    signal = Signal(
        direction=direction,
        entry_price=price,
        stop_loss=stop_loss,
        take_profit=take_profit,
        cluster=cluster,
        reason=reason,
    )
    log.info(f"SIGNAL [{direction.upper()}] {reason}")
    return signal
