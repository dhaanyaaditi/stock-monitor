# 📈 Real-Time Stock Monitor with MA Crossover Signals

Fetches live stock data, computes moving averages, detects Golden/Death Cross signals, and lets you set price alerts.

## Features
- Live OHLCV data via yfinance (works for NSE stocks too — use RELIANCE.NS)
- Interactive candlestick chart with MA20 and MA50 overlays
- **MA Crossover Detection**:
  - 🟢 Golden Cross: MA20 crosses above MA50 → bullish signal
  - 🔴 Death Cross: MA20 crosses below MA50 → bearish signal
- Price threshold alerts with manual check
- Supports 1M / 3M / 6M / 1Y periods

## Setup
```bash
pip install flask yfinance pandas
python app.py
```

## API
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/stock/<ticker>` | GET | OHLCV + MAs + signals |
| `/api/alert/<ticker>` | POST | Set price alert |
| `/api/alert/<ticker>/check` | GET | Check if alert triggered |

## Key Concept: MA Crossover
Moving average crossovers are lagging indicators used in technical analysis. When the faster MA (20-day) crosses the slower MA (50-day), it signals a potential trend change. This project detects these crossovers by comparing the sign of (MA20 - MA50) between consecutive days.
