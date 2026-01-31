# QQQ_SPY_Trading_Bot
A serverless algorithmic trading bot for AWS Lambda that executes a "Trend Following + Crash Protection" strategy on TQQQ/SQQQ and SPXL/SPXS using Alpaca API

# 📈 TQQQ/SPXL Trend-Following Bot (AWS Lambda)

A serverless algorithmic trading bot designed for "FIRE" investors who want exposure to 3x Leveraged ETFs (TQQQ, SPXL) during bull markets but require a mechanical safety net during crashes.

It runs on **AWS Lambda** (Free Tier eligible) and executes trades via the **Alpaca Markets API** (Paper or Live).

## 🚀 The Strategy: "Traffic Light" Trend Following

This is not a day-trading bot. It is a **Position Trading** system that checks the market **once per day** (20 mins before close) and adjusts exposure based on long-term trends.

### The "Dual Engine" Portfolio
The bot splits your capital 50/50 between two sector pairs:
1.  **Tech Growth:** Signal `QQQ` $\to$ Trades `TQQQ` (Bull) or `SQQQ` (Bear)
2.  **Broad Market:** Signal `SPY` $\to$ Trades `SPXL` (Bull) or `SPXS` (Bear)

### The Logic Checks (Per Pair)
The bot analyzes the "Signal" ticker (e.g., QQQ) using three indicators:
* **250 SMA:** Long-Term Trend Line (The "Safety Valve").
* **50 SMA:** Short-Term Momentum (The "Traffic Light").
* **RSI (14):** Overbought/Oversold Meter (The "Sizing" Tool).

#### 🚦 Decision Tree
| Regime | Signal | Action | Logic |
| :--- | :--- | :--- | :--- |
| **RED LIGHT** | Price < 250 SMA | **Switch to Bear/Hedge** | The long-term trend is broken. Sell all TQQQ. Buy SQQQ (Inverse) or hold Cash. |
| **YELLOW LIGHT** | Price < 50 SMA (but > 250) | **AGGRESSIVE BUY** | "Buy the Dip" mode. The long-term trend is up, but price pulled back. |
| **GREEN LIGHT** | Price > 50 SMA | **Scale In/Out** | Strong uptrend. If RSI > 75, trim position (Take Profit). If RSI < 50, hold full size. |

---

## 🛠️ Tech Stack
* **Language:** Python 3.10
* **Cloud:** AWS Lambda (Serverless) + EventBridge (Scheduler)
* **Broker:** Alpaca Markets (API-first)
* **Libraries:** `alpaca-trade-api`, `pandas`, `ta` (Technical Analysis Lib)

---

## ⚙️ Installation & Deployment

### 1. Local Setup (for Testing)
```bash
git clone [https://github.com/YOUR_USERNAME/tqqq-trading-bot.git](https://github.com/YOUR_USERNAME/tqqq-trading-bot.git)
cd tqqq-trading-bot
pip3 install -r requirements.txt
```
## AWS Lambda Deployment (Production)
Create Function: Go to AWS Lambda -> Create Function -> Python 3.10.

Add Layers: You must add the following layers to your function:

- `AWSSDKPandas-Python310` - AWS SDK for Pandas (Pre-built AWS Layer).
- `AlpacaSlimLayer` - Custom Layer: A zip containing alpaca-trade-api and ta (See requirements.txt). `arn:aws:lambda:us-east-1:728483114992:layer:AlpacaSlimLayer:2`

Environment Variables: Go to Configuration -> Environment variables and add:
```
APCA_API_KEY_ID: Your Alpaca Key
APCA_API_SECRET_KEY: Your Alpaca Secret
APCA_API_BASE_URL: https://paper-api.alpaca.markets (for testing) or https://api.alpaca.markets (live).
```
Paste Code: Copy the content of lambda_function.py into the editor.

Schedule: Set up an Amazon EventBridge Scheduler to trigger the Lambda Mon-Fri at 3:40 PM EST (20 mins before market close).

## ⚠️ Disclaimer
I AM NOT A FINANCIAL ADVISOR. This software is for educational purposes only. Do not trade with money you cannot afford to lose.

Leverage Risk: TQQQ/SPXL can drop 20-30% in a single day.

Volatility Decay: Holding leveraged ETFs in choppy markets will erode capital.

Algorithmic Risk: Bugs, API outages, or cloud failures can result in missed trades or unintended losses.

ALWAYS run this on a Paper Trading account for at least 3 months before risking real capital.
