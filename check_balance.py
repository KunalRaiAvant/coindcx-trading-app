"""
Quick script to check CoinDCX wallet balances.
Run: uv run check_balance.py
"""

import hmac
import hashlib
import json
import time
import requests
import config

def sign(payload: dict):
    body = json.dumps(payload, separators=(",", ":"))
    signature = hmac.new(
        config.API_SECRET.strip().encode("utf-8"),
        body.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    headers = {
        "Content-Type": "application/json",
        "X-AUTH-APIKEY": config.API_KEY.strip(),
        "X-AUTH-SIGNATURE": signature,
    }
    return body, headers

payload = {"timestamp": int(round(time.time() * 1000))}
body, headers = sign(payload)

endpoints = [
    ("Spot Balances",     "POST", "https://api.coindcx.com/exchange/v1/users/balances"),
    ("Futures Positions", "POST", "https://api.coindcx.com/exchange/v1/derivatives/futures/positions"),
    ("Futures Orders",    "POST", "https://api.coindcx.com/exchange/v1/derivatives/futures/orders"),
    ("User Info",         "POST", "https://api.coindcx.com/exchange/v1/users/info"),
]

for label, method, url in endpoints:
    print(f"\n{'='*55}")
    print(f"  {label}")
    print(f"  {url}")
    print(f"{'='*55}")
    try:
        resp = requests.request(method, url, data=body, headers=headers, timeout=10)
        print(f"  Status : {resp.status_code}")
        data = resp.json()
        if isinstance(data, list):
            nonzero = [a for a in data if
                       float(a.get("balance", 0)) > 0 or
                       float(a.get("locked_balance", 0)) > 0 or
                       float(a.get("locked_order_margin", 0)) > 0 or
                       float(a.get("active_pos", 0)) != 0]
            if nonzero:
                for a in nonzero:
                    if "currency" in a:
                        print(f"  {a.get('currency', '?'):10s}  balance={a.get('balance')}  locked={a.get('locked_balance')}")
                    else:
                        print(f"  {a.get('pair','?'):15s}  active={a.get('active_pos')}  locked_margin={a.get('locked_order_margin')}  leverage={a.get('leverage')}x")
            else:
                print("  (no active positions / all zero)")
        else:
            print(f"  Response: {json.dumps(data, indent=2)}")
    except Exception as e:
        print(f"  ERROR: {e}")
