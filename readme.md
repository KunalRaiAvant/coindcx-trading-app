# Liquidation Hunter Bot

## How to Run

### 1. Copy and fill your API keys
```bash
cp .env.example .env
```

### 2. Dry run (no real orders)
```bash
uv run main.py --dry-run --rest-poll
```

### 3. Live trading
```bash
uv run main.py
```

---

## How the Liquidation Hunter Bot Works

### Core Concept

In futures markets, traders use leverage. When price moves against them enough, the exchange force-closes (liquidates) their position. If many traders are clustered at the same price level, their liquidations all trigger together — pushing price even further. This is called a **liquidation cascade**.

The bot finds these clusters before the cascade and trades in the cascade direction.

---

### Step-by-Step Flow

```
Market Data (WebSocket/REST)
        │
        ▼
  Order Book Snapshot
  [bids: buyers, asks: sellers]
        │
        ▼
  Cluster Detection
  "Is there an abnormally large wall?"
        │
   YES  │  NO → wait for next update
        ▼
  Signal Generation
  "Which direction will cascade?"
        │
        ▼
  Risk Check
  "How much can I safely trade?"
        │
        ▼
  Place Orders
  Entry + Stop-Loss + Take-Profit
```

---

### Cluster Detection (core/order_book.py)

The bot scans all bid/ask levels and computes the average level size. A cluster is flagged when a level is:
- Worth more than `MIN_CLUSTER_SIZE` (e.g. $50,000)
- AND is 3x larger than the average level

**Example:**
```
avg level = $8,000
cluster   = $839,000  ← 100x average → FLAGGED
```

---

### Signal Logic (core/signal_engine.py)

| Cluster Location | Who gets liquidated | Trade Direction |
|---|---|---|
| Large BID wall below price | Leveraged longs → forced to sell | SHORT |
| Large ASK wall above price | Leveraged shorts → forced to buy | LONG |

Entry only triggers when cluster is within 0.3% of current price (configurable).

---

### Risk Management (core/risk_manager.py)

Position size is calculated so you only risk 1% of balance per trade:

```
risk_amount = balance × 1%
price_risk  = |entry - stop_loss|
quantity    = (risk_amount / price_risk) × leverage
```

**Example:** $1000 balance, 5x leverage, $50 price risk → qty = (10/50) × 5 = 1 unit

---

### Order Execution (core/executor.py)

3 orders placed simultaneously:
1. Market order → enters immediately at current price
2. Limit order (SL) → closes trade if wrong direction (caps loss)
3. Limit order (TP) → closes trade at profit target

---

### Config Knobs (.env)

| Setting | Default | What it does |
|---|---|---|
| LEVERAGE | 5x | Multiplies position size |
| RISK_PER_TRADE | 1% | Max % of balance to lose per trade |
| STOP_LOSS_PCT | 0.5% | How far SL is from entry |
| TAKE_PROFIT_PCT | 1.5% | How far TP is from entry |
| MIN_CLUSTER_SIZE | $50,000 | Ignore small walls |
| CLUSTER_PROXIMITY_PCT | 0.3% | Only signal when cluster is this close |

The risk/reward ratio is 3:1 (1.5% TP vs 0.5% SL) by default — you need to win only 1 in 3 trades to break even.
