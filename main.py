# ---------------------------
# Task 3: API Integration (CoinGecko) — Colab-ready


!pip install --quiet requests pandas matplotlib

import requests, json, time
import pandas as pd
import matplotlib.pyplot as plt
from typing import List, Dict

BASE_URL = "https://api.coingecko.com/api/v3"

def fetch_prices(ids: List[str], vs_currencies: List[str]=["usd"], include_change: bool=True, timeout: int=10) -> Dict:
    """
    Fetch simple current price from CoinGecko.
    ids: list of coin ids (e.g. ["bitcoin","ethereum"])
    vs_currencies: list of currencies (e.g. ["usd","eur"])
    Returns JSON dict on success, raises on error.
    """
    ids_param = ",".join(ids)
    vs_param = ",".join(vs_currencies)
    params = {
        "ids": ids_param,
        "vs_currencies": vs_param,
        "include_24hr_change": "true" if include_change else "false",
        "include_last_updated_at": "true"
    }
    url = f"{BASE_URL}/simple/price"
    resp = requests.get(url, params=params, timeout=timeout)
    resp.raise_for_status()
    return resp.json()

def build_dataframe(price_json: Dict, vs_currencies: List[str]) -> pd.DataFrame:
    """
    Convert CoinGecko 'simple/price' response into a pandas DataFrame.
    """
    rows = []
    for coin, data in price_json.items():
        row = {"coin": coin}
        for cur in vs_currencies:
            row[f"price_{cur}"] = data.get(cur)
        # optional 24h change field (CoinGecko returns e.g. 'usd_24h_change')
        for cur in vs_currencies:
            change_key = f"{cur}_24h_change"
            if change_key in data:
                row[f"change_24h_{cur}"] = data.get(change_key)
        if "last_updated_at" in data:
            row["last_updated_at_unix"] = data.get("last_updated_at")
        rows.append(row)
    df = pd.DataFrame(rows).set_index("coin")
    return df

def safe_fetch(ids, vs_currencies=["usd","eur"], retries=2):
    for attempt in range(retries+1):
        try:
            j = fetch_prices(ids, vs_currencies)
            return j
        except requests.exceptions.RequestException as e:
            print(f"Attempt {attempt+1} failed: {e}")
            if attempt < retries:
                time.sleep(1 + 2*attempt)
            else:
                raise

# ---- User config: change coins here ----
coins = ["bitcoin", "ethereum", "cardano", "dogecoin", "matic-network"]  # coin ids (CoinGecko)
vs_currencies = ["usd","eur"]

print("Fetching prices for:", coins)
price_json = safe_fetch(coins, vs_currencies)
df = build_dataframe(price_json, vs_currencies)

# Show dataframe
pd.set_option("display.float_format", "{:.6f}".format)
print("\nCurrent prices (CoinGecko):")
display(df)

# Plot USD prices (bar chart)
if "price_usd" in df.columns:
    plt.figure(figsize=(8,4))
    df_sorted = df.sort_values("price_usd", ascending=False)
    df_sorted["price_usd"].plot(kind="bar")
    plt.title("Current price (USD)")
    plt.ylabel("USD")
    plt.xticks(rotation=45)
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.show()

# Save a reusable helper script
script_code = r'''
# crypto_api_integration.py
# Simple CoinGecko price fetcher (no API key)
import requests, sys
def fetch(ids, vs=["usd"]):
    url = "https://api.coingecko.com/api/v3/simple/price"
    params = {"ids": ",".join(ids), "vs_currencies": ",".join(vs), "include_24hr_change":"true"}
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()
    return r.json()
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python crypto_api_integration.py coin1 coin2 ...")
    else:
        ids = sys.argv[1:]
        print(fetch(ids, ["usd","eur"]))
'''
open("/content/crypto_api_integration.py","w").write(script_code)
print("\nSaved helper script to /content/crypto_api_integration.py")

# Example: fetch single coin historical data (market_chart) for last 7 days (optional)
def fetch_market_chart(coin_id: str, vs_currency: str="usd", days: int=7):
    url = f"{BASE_URL}/coins/{coin_id}/market_chart"
    params = {"vs_currency": vs_currency, "days": days}
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json()

# (Optional) show small example for bitcoin
try:
    chart = fetch_market_chart("bitcoin","usd",7)
    # chart['prices'] is list of [timestamp, price]
    last_prices = chart.get("prices", [])[-5:]
    print("\nBitcoin — last 5 datapoints (timestamp, price):")
    for t,p in last_prices:
        print(t, round(p,2))
except Exception as e:
    print("Could not fetch market_chart:", e)

print("\nDone.")
