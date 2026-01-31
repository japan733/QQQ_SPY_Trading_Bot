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
