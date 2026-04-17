"""
Risk Manager — calculates position size based on account balance and risk %.
"""

from utils.logger import get_logger
import config

log = get_logger("risk_manager")


def calculate_position_size(balance_usdt: float, entry_price: float, stop_loss_price: float) -> float:
    """
    Returns quantity (in base asset) to trade.

    Formula:
        risk_amount = balance * RISK_PER_TRADE%
        price_risk  = |entry - stop_loss|
        qty         = (risk_amount / price_risk) * leverage
    """
    risk_amount = balance_usdt * (config.RISK_PER_TRADE / 100)
    price_risk = abs(entry_price - stop_loss_price)

    if price_risk == 0:
        log.error("Stop loss equals entry price — cannot calculate position size")
        return 0.0

    qty = (risk_amount / price_risk) * config.LEVERAGE
    log.info(
        f"Position size: {qty:.4f} | Risk: ${risk_amount:.2f} | "
        f"Price risk: ${price_risk:.2f} | Leverage: {config.LEVERAGE}x"
    )
    return round(qty, 4)


def validate_balance(balance_usdt: float, min_balance: float = 10.0) -> bool:
    if balance_usdt < min_balance:
        log.warning(f"Balance ${balance_usdt:.2f} below minimum ${min_balance:.2f}")
        return False
    return True
