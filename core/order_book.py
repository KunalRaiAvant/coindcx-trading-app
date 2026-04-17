"""
Order Book Analyzer — detects liquidation clusters.

A liquidation cluster is a price level where a disproportionately large
volume of orders is concentrated. When price reaches such a level, a cascade
of forced liquidations pushes price further in that direction.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional
import config
from utils.logger import get_logger

log = get_logger("order_book")


@dataclass
class Cluster:
    price: float
    size_usd: float
    side: str           # "bid" (below price) or "ask" (above price)
    distance_pct: float # % away from current price


@dataclass
class OrderBook:
    bids: list[list[float]]  # [[price, qty], ...]
    asks: list[list[float]]
    current_price: float

    def _level_usd(self, price: float, qty: float) -> float:
        return price * qty

    def _avg_level_size(self, levels: list[list[float]]) -> float:
        if not levels:
            return 0
        sizes = [self._level_usd(p, q) for p, q in levels]
        return float(np.mean(sizes))

    def find_clusters(self) -> list[Cluster]:
        clusters: list[Cluster] = []

        for side, levels in [("bid", self.bids), ("ask", self.asks)]:
            if not levels:
                continue
            avg = self._avg_level_size(levels)
            if avg == 0:
                continue

            for price, qty in levels:
                size_usd = self._level_usd(price, qty)
                is_large_enough = size_usd >= config.MIN_CLUSTER_SIZE
                is_anomaly = size_usd >= avg * config.CLUSTER_MULTIPLIER

                if is_large_enough and is_anomaly:
                    distance_pct = abs(price - self.current_price) / self.current_price * 100
                    clusters.append(Cluster(
                        price=price,
                        size_usd=size_usd,
                        side=side,
                        distance_pct=distance_pct,
                    ))
                    log.debug(f"Cluster detected [{side}] @ {price:.2f} | ${size_usd:,.0f} | {distance_pct:.3f}% away")

        # Sort by proximity
        clusters.sort(key=lambda c: c.distance_pct)
        return clusters

    def nearest_cluster(self) -> Optional[Cluster]:
        clusters = self.find_clusters()
        return clusters[0] if clusters else None
