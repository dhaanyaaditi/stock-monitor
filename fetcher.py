import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

def fetch_stock_data(ticker: str, period: str = '3mo') -> pd.DataFrame:
    """Fetch OHLCV data for a ticker."""
    stock = yf.Ticker(ticker)
    df = stock.history(period=period)
    df.index = df.index.tz_localize(None)
    return df[['Open', 'High', 'Low', 'Close', 'Volume']].round(2)

def compute_moving_averages(df: pd.DataFrame, short: int = 20, long: int = 50) -> pd.DataFrame:
    df = df.copy()
    df[f'MA{short}'] = df['Close'].rolling(short).mean().round(2)
    df[f'MA{long}'] = df['Close'].rolling(long).mean().round(2)
    return df

def detect_crossovers(df: pd.DataFrame, short: int = 20, long: int = 50) -> list:
    """
    Detect MA crossover signals (Golden Cross / Death Cross).
    Golden Cross: short MA crosses above long MA -> Buy signal
    Death Cross: short MA crosses below long MA -> Sell signal
    """
    ma_short = f'MA{short}'
    ma_long = f'MA{long}'
    signals = []

    df = df.dropna(subset=[ma_short, ma_long])

    for i in range(1, len(df)):
        prev_diff = df[ma_short].iloc[i-1] - df[ma_long].iloc[i-1]
        curr_diff = df[ma_short].iloc[i] - df[ma_long].iloc[i]

        if prev_diff < 0 and curr_diff > 0:
            signals.append({
                'date': df.index[i].strftime('%Y-%m-%d'),
                'type': 'Golden Cross (BUY)',
                'price': df['Close'].iloc[i],
                'ma_short': df[ma_short].iloc[i],
                'ma_long': df[ma_long].iloc[i]
            })
        elif prev_diff > 0 and curr_diff < 0:
            signals.append({
                'date': df.index[i].strftime('%Y-%m-%d'),
                'type': 'Death Cross (SELL)',
                'price': df['Close'].iloc[i],
                'ma_short': df[ma_short].iloc[i],
                'ma_long': df[ma_long].iloc[i]
            })

    return signals

def check_alert(ticker: str, threshold: float) -> dict:
    """Check if current price crossed a threshold."""
    stock = yf.Ticker(ticker)
    info = stock.fast_info
    current_price = info.last_price
    return {
        'ticker': ticker,
        'current_price': round(current_price, 2),
        'threshold': threshold,
        'alert_triggered': current_price >= threshold,
        'checked_at': datetime.utcnow().isoformat()
    }
