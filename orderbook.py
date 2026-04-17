"""
Show futures order book for any CoinDCX pair.

Usage:
    uv run orderbook.py              # default: BTC/USDT, 10 levels
    uv run orderbook.py ETH          # ETH/USDT, 10 levels
    uv run orderbook.py SOL 20       # SOL/USDT, 20 levels
"""

import sys
import requests
from colorama import Fore, Style, init

init(autoreset=True)

def fetch_orderbook(symbol: str, depth: int = 50) -> dict:
    instrument = f"B-{symbol}_USDT-futures"
    url = f"https://public.coindcx.com/market_data/v3/orderbook/{instrument}/{depth}"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return r.json()

def display(symbol: str, data: dict, levels: int):
    asks_raw = data.get("asks", {})
    bids_raw = data.get("bids", {})

    asks = sorted([(float(p), float(q)) for p, q in asks_raw.items()])[:levels]
    bids = sorted([(float(p), float(q)) for p, q in bids_raw.items()], reverse=True)[:levels]

    mid = (asks[0][0] + bids[0][0]) / 2 if asks and bids else 0
    spread = asks[0][0] - bids[0][0] if asks and bids else 0

    width = 50
    print(f"\n{'=' * width}")
    print(f"  {Fore.CYAN}B-{symbol}_USDT Futures Order Book{Style.RESET_ALL}  (top {levels} levels)")
    print(f"  Mid: {Fore.YELLOW}{mid:,.2f}{Style.RESET_ALL}  Spread: {spread:.2f}")
    print(f"{'=' * width}")

    print(f"  {Fore.RED}{'PRICE':>12}  {'QTY':>12}  {'SIDE'}{Style.RESET_ALL}")
    print(f"  {'-' * 40}")

    # Asks (lowest first = closest to mid on top)
    for price, qty in reversed(asks):
        usd_val = price * qty
        print(f"  {Fore.RED}{price:>12,.2f}  {qty:>12.4f}  ${usd_val:,.0f}{Style.RESET_ALL}")

    print(f"  ------- MID {mid:,.2f} -------")

    # Bids (highest first = closest to mid on top)
    for price, qty in bids:
        usd_val = price * qty
        print(f"  {Fore.GREEN}{price:>12,.2f}  {qty:>12.4f}  ${usd_val:,.0f}{Style.RESET_ALL}")

    print(f"{'=' * width}\n")

    # Largest clusters
    all_levels = [(p, q, "ASK") for p, q in asks] + [(p, q, "BID") for p, q in bids]
    top = sorted(all_levels, key=lambda x: x[0] * x[1], reverse=True)[:3]
    print(f"  {Fore.YELLOW}Top clusters (largest USD walls):{Style.RESET_ALL}")
    for price, qty, side in top:
        print(f"    [{side}] {price:,.2f}  qty={qty:.4f}  ${price*qty:,.0f}")
    print()


def main():
    symbol = sys.argv[1].upper() if len(sys.argv) > 1 else "BTC"
    levels = int(sys.argv[2]) if len(sys.argv) > 2 else 10

    try:
        data = fetch_orderbook(symbol, depth=50)
        if not data.get("asks") and not data.get("bids"):
            print(f"No data for B-{symbol}_USDT. Check the symbol name.")
            sys.exit(1)
        display(symbol, data, levels)
    except requests.HTTPError as e:
        print(f"HTTP error: {e}")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
