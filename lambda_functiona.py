import json
import os
import alpaca_trade_api as tradeapi
import pandas as pd
#import pandas_ta as ta
from ta.trend import SMAIndicator
from ta.momentum import RSIIndicator
from datetime import datetime, timedelta
import time

# --- CONFIGURATION ---
# Keys are pulled from Environment Variables for security
API_KEY = os.environ.get('APCA_API_KEY_ID')
SECRET_KEY = os.environ.get('APCA_API_SECRET_KEY')
BASE_URL = os.environ.get('APCA_API_BASE_URL')

# Strategy Settings
SMA_LONG_TERM = 250  # The "Trend" Filter (Red/Green)
SMA_SHORT_TERM = 50  # The "Pullback" Filter (Traffic Light)
RSI_PERIOD = 14      # Lazy Mode RSI (Slower/Smoother)
MIN_TRADE_AMOUNT = 150

# --- ASSET PAIRS CONFIGURATION ---
# This defines how we split the portfolio.
# 'alloc_pct': 0.5 means this pair gets 50% of the Total Account Value.
STRATEGY_PAIRS = [
    {
        "name": "Tech_Growth",
        "signal_ticker": "QQQ",
        "bull_ticker": "TQQQ",
        "bear_ticker": "SQQQ",
        "alloc_pct": 0.50
    },
    {
        "name": "Broad_Market",
        "signal_ticker": "SPY",   # The S&P 500 Index
        "bull_ticker": "SPXL",    # 3x Bull S&P 500
        "bear_ticker": "SPXS",    # 3x Bear S&P 500 (The Hedge)
        "alloc_pct": 0.50
    }
]

api = tradeapi.REST(API_KEY, SECRET_KEY, BASE_URL, api_version='v2')

def get_market_data(ticker):
    """Fetch Data and calculate Indicators (250 SMA, 50 SMA, RSI 14) for a specific signal ticker (QQQ or SPY)"""
    print(f"Fetching data for signal: {ticker}...")

    # Calculate a start date 700 days ago to ensure we get at least 250 trading days
    # (Weekends/Holidays mean 400 calendar days isn't always 250 trading days)
    start_date = (datetime.now() - timedelta(days=700)).strftime('%Y-%m-%d')

    # Fetch 400 days to ensure we have enough for 250 SMA
    bars = api.get_bars(ticker, tradeapi.TimeFrame.Day, start=start_date, limit=None).df

    # CRITICAL CHECK: Did we get enough data?
    if len(bars) < 300:
        raise Exception(f"Insufficient data for {ticker}. Got {len(bars)} bars.")

    # --- CALCULATE INDICATORS ---
    # 1. The "Trend" Line (250 SMA)
    bars['SMA_250'] = SMAIndicator(close=bars['close'], window=SMA_LONG_TERM).sma_indicator()

    # 2. The "Traffic Light" Line (50 SMA)
    bars['SMA_50'] = SMAIndicator(close=bars['close'], window=SMA_SHORT_TERM).sma_indicator()

    # 3. The "Thermometer" (RSI 14)
    bars['RSI'] = RSIIndicator(close=bars['close'], window=RSI_PERIOD).rsi()

    latest = bars.iloc[-1]

    # Safety Check
    if pd.isna(latest['SMA_250']) or pd.isna(latest['SMA_50']) or pd.isna(latest['RSI']):
        raise Exception(f"Indicators returned NaN for {ticker}. Data might be incomplete.")

    return latest

def calculate_pair_decision(data, pair_config):
    """
    Traffic Light Logic:
    - RED: Price < 250 SMA (Bear Mode)
    - GREEN: Price > 50 SMA (Strong Momentum)
    - YELLOW: Price between 50 and 250 SMA (Pullback / Buy Dip Zone)
    """
    price = data['close']
    sma_250 = data['SMA_250']
    sma_50 = data['SMA_50']
    rsi = data['RSI']

    print(f"[{pair_config['name']}] {pair_config['signal_ticker']} Price: ${price:.2f}")
    print(f"   Indicators -> SMA250: ${sma_250:.2f} | SMA50: ${sma_50:.2f} | RSI: {rsi:.2f}")

    # --- DECISION TREE ---

    # 1. CHECK RED LIGHT (Bear Trend)
    if price < sma_250:
        target_ticker = pair_config['bear_ticker']
        # Bear Mode Logic
        if rsi > 30:
            scale = 0.5
            reason = "RED LIGHT: Bear Trend (Hedge Mode 50%)"
        else:
            scale = 1.0
            reason = "RED LIGHT: Bear Trend + Oversold (Crash Mode 100%)"

    # 2. CHECK BULL TREND (Price > 250 SMA)
    else:
        target_ticker = pair_config['bull_ticker']

        # A. CHECK YELLOW LIGHT (Pullback Zone)
        # Price is above 250 SMA but has dropped below 50 SMA.
        # This is often the BEST time to add exposure.
        if price < sma_50:
            if rsi < 55: # If RSI is decent, we buy the dip aggressively
                scale = 1.0
                reason = "YELLOW LIGHT: Bull Trend Pullback (Buy the Dip!)"
            else:
                scale = 0.7
                reason = "YELLOW LIGHT: Price < 50SMA but RSI still high"

        # B. CHECK GREEN LIGHT (Momentum Zone)
        # Price is above both 50 SMA and 250 SMA.
        else:
            # We are flying high. Be careful of buying the exact top.
            if rsi < 45:
                scale = 1.0
                reason = "GREEN LIGHT: Strong Trend + Cheap RSI"
            elif 45 <= rsi < 75:
                scale = 0.7
                reason = "GREEN LIGHT: Strong Trend (Standard Size)"
            else:
                scale = 0.3
                reason = "GREEN LIGHT: Overheated (Taking Profits / Reducing Size)"

    return target_ticker, scale, reason

def execute_rebalance(pair_config):
    """Main execution logic for a single pair"""

    # 1. Get Account Info (Fresh every loop)
    account = api.get_account()
    total_equity = float(account.equity)
    cash = float(account.cash)

    # 2. Analyze Market
    try:
        data = get_market_data(pair_config['signal_ticker'])
        target_ticker, scale_factor, reason = calculate_pair_decision(data, pair_config)
    except Exception as e:
        print(f"Skipping {pair_config['name']} due to data error: {e}")
        return

    inverse_ticker = pair_config['bear_ticker'] if target_ticker == pair_config['bull_ticker'] else pair_config['bull_ticker']

    print(f"--- Processing {pair_config['name']} ---")
    print(f"Target: {target_ticker} (Scale: {scale_factor}) | Reason: {reason}")

    # Liquidate Inverse Asset immediately
    try:
        inv_pos = api.get_position(inverse_ticker)
        qty = float(inv_pos.qty)
        if qty > 0:
            print(f"Selling Inverse: {inverse_ticker}")
            api.submit_order(symbol=inverse_ticker, qty=qty, side='sell', type='market')
            time.sleep(10) # Wait for fill
            # Refresh cash after sale
            cash = float(api.get_account().cash)
    except:
        pass

    # 4. Calculate Math for Rebalancing
    # Step A: How much of the TOTAL account belongs to this pair?
    # e.g. $5000 * 0.50 = $2500 max budget for this pair
    pair_budget = total_equity * pair_config['alloc_pct']

    # Step B: How much of that budget should be invested right now?
    # e.g. $2500 * 0.7 (Scale) = $1750 Target Market Value
    target_market_value = pair_budget * scale_factor

    # Step C: What do we hold currently?
    try:
        pos = api.get_position(target_ticker)
        current_mv = float(pos.market_value)
    except:
        current_mv = 0.0

    # Step D: Difference (Buy or Sell?)
    diff_value = target_market_value - current_mv

    print(f"Budget: ${pair_budget:.2f} | Target MV: ${target_market_value:.2f} | Current MV: ${current_mv:.2f} | Diff: ${diff_value:.2f}")

    # 5. Execute Order
    if abs(diff_value) > MIN_TRADE_AMOUNT:
        # Get live price
        bar = api.get_latest_trade(target_ticker)
        price = float(bar.price)

        # Use fractional shares for precision
        shares = round(diff_value / price, 3)

        if abs(shares) >= 0.001:
            if shares > 0:
                if cash >= diff_value:
                    print(f"BUYING {shares} shares of {target_ticker}")
                    api.submit_order(symbol=target_ticker, qty=shares, side='buy', type='market')
                else:
                    print(f"Error: Insufficient cash. Need ${diff_value}, Have ${cash}")
            else:
                shares_to_sell = abs(shares)
                print(f"SELLING {shares_to_sell} shares of {target_ticker}")
                api.submit_order(symbol=target_ticker, qty=shares_to_sell, side='sell', type='market')
        else:
            print(f"Calculated share count ({shares}) is too small to trade.")
    else:
        print("Drift is too small. No Trade.")

    print("------------------------------------------------")

def lambda_handler(event, context):
    print(f"### Algo Run Started: {datetime.now()} ###")

    try:
        clock = api.get_clock()
        if not clock.is_open:
            print("Market closed. Exiting.")
            return {'statusCode': 200, 'body': 'Closed'}

        # Iterate through all configured pairs
        for pair in STRATEGY_PAIRS:
            execute_rebalance(pair)
            time.sleep(3) # Short pause between pairs to be nice to API

        return {'statusCode': 200, 'body': 'All Strategies Executed'}

    except Exception as e:
        print(f"CRITICAL ERROR: {str(e)}")
        # We re-raise the error so AWS marks the execution as 'Failed' in logs
        raise e
